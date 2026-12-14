"""合规预检：需求文档「四条底线」的第 2、3 条。

第 3 条原文：
    「有机」「绿色」「地理标志」「无农残」这类话，没有有效证书就是违规，
    系统要在提交前拦住，而不是事后下架。

第 2 条原文：
    价格、库存、资质宣称、检测结论四项，必须由人逐项点确认；AI 只能建议，不能代填。

所以本模块只做确定性判断，不调 LLM：
- 绝对化用语 / 功效宣称 → 无条件拦截（没有证书可豁免）
- 资质性说法 → 必须存在该农场、该类型、且有效期覆盖今天的证书，否则拦截
- 四条人工确认项 → 上架前必须逐项确认

判定结果包含「命中词 + 原因 + 可执行建议」，供前端直接展示。
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
# 自进化产出的增量规则（由 scripts/evolve_compliance.py 写入）
EVOLVED_RULES_PATH = ROOT_DIR / "data" / "compliance" / "evolved_rules.json"

# ---------------------------------------------------------------- 词表

# 资质性说法 → 需要的证书类型。
# 只在「没有对应证书」时才拦截；有有效证书则放行（并且提示证书编号）。
QUALIFICATION_TERMS: dict[str, list[str]] = {
    "organic": ["有机认证", "有机食品", "有机种植", "有机农场", "有机"],
    "green_food": ["绿色食品", "绿色认证"],
    "geographical_indication": ["地理标志", "地理标示", "原产地标志", "地标产品"],
    "pesticide_free": ["无农残", "零农残", "未检出农残", "农残未检出"],
    "pollution_free": ["无公害", "无公害农产品"],
    "gap": ["良好农业规范", "GAP认证"],
}

CERT_TYPE_LABELS: dict[str, str] = {
    "organic": "有机认证",
    "green_food": "绿色食品",
    "geographical_indication": "地理标志",
    "pesticide_free": "无农残检测",
    "pollution_free": "无公害农产品",
    "gap": "良好农业规范",
}

# 绝对化用语（广告法第九条一类）。
# 用词形而非裸字匹配，避免「第一批」「最高气温」这类正常表述被误杀。
BASE_ABSOLUTE_PATTERNS: list[str] = [
    # 「最高气温 / 最低气温」是正常气象表述，不是绝对化用语，用负向断言排除
    r"最(?:好|佳|优|强|低|高|先进|领先|新|受欢迎|具性价比)(?!气温|温度)",
    r"第一(?:品牌|名|选|家)?(?!批|次|阶段|时间|天|周|月|年|轮|条|步)",
    r"顶级|顶尖|极致|至尊|王牌|冠军|国家级|世界级|全球首|全国首|首创|独家",
    r"唯一|唯一一家|绝无仅有|史上(?:最|第一)",
    r"100\s*%|百分之百|百分百",
    r"纯天然|原生态|零添加|无添加|包治|根治|彻底(?:解决|治愈)",
]

# 功效宣称（食品/农产品不得宣称疗效）。
BASE_EFFICACY_TERMS: list[str] = [
    "降血压", "降压", "降血糖", "降血脂", "降尿酸", "降三高",
    "增强免疫", "提高免疫", "提升免疫", "抗癌", "防癌", "抑癌",
    "治疗", "治愈", "疗效", "药效", "根治", "预防疾病",
    "减肥", "瘦身", "排毒", "养颜", "抗衰老", "延年益寿", "壮阳",
]


def load_evolved_rules(path: Path | None = None) -> dict[str, list[str]]:
    """读自进化增量规则。文件不存在或损坏时返回空，不影响主流程。"""
    target = path or EVOLVED_RULES_PATH
    if not target.exists():
        return {}
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}
    out: dict[str, list[str]] = {}
    for key in ("absolute", "efficacy"):
        values = data.get(key) or []
        if isinstance(values, list):
            out[key] = [str(v) for v in values if str(v).strip()]
    return out


# 生效规则 = 基线 + 进化增量（模块级，reload_rules() 可热替换）
ABSOLUTE_PATTERNS: list[str] = []
EFFICACY_TERMS: list[str] = []


def reload_rules(path: Path | None = None) -> dict[str, list[str]]:
    """重算生效规则。进化脚本与测试都用它，保证"改规则→立刻生效"。"""
    global ABSOLUTE_PATTERNS, EFFICACY_TERMS
    evolved = load_evolved_rules(path)
    extra_abs = [re.escape(word) for word in evolved.get("absolute", [])]
    ABSOLUTE_PATTERNS = list(BASE_ABSOLUTE_PATTERNS) + extra_abs
    EFFICACY_TERMS = list(BASE_EFFICACY_TERMS) + list(evolved.get("efficacy", []))
    return evolved


reload_rules()

# 四条必须人工确认的事项（底线 2）。
REQUIRED_CONFIRMATIONS: dict[str, str] = {
    "price": "价格",
    "stock": "库存",
    "qualification": "资质宣称",
    "qc": "检测结论",
}


# ---------------------------------------------------------------- 结果模型


@dataclass
class Violation:
    kind: str          # absolute / efficacy / qualification / confirmation
    term: str
    message: str
    cert_type: str | None = None
    excerpt: str | None = None

    def as_dict(self) -> dict:
        data = {"kind": self.kind, "term": self.term, "message": self.message}
        if self.cert_type:
            data["cert_type"] = self.cert_type
            data["cert_label"] = CERT_TYPE_LABELS.get(self.cert_type, self.cert_type)
        if self.excerpt:
            data["excerpt"] = self.excerpt
        return data


@dataclass
class CheckResult:
    passed: bool
    violations: list[Violation] = field(default_factory=list)
    matched_certificates: list[dict] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "passed": self.passed,
            "violations": [v.as_dict() for v in self.violations],
            "matched_certificates": self.matched_certificates,
        }


# ---------------------------------------------------------------- 判定


def _excerpt(text: str, term: str, width: int = 12) -> str:
    idx = text.find(term)
    if idx < 0:
        return text[: width * 2]
    start = max(0, idx - width)
    end = min(len(text), idx + len(term) + width)
    return ("…" if start > 0 else "") + text[start:end] + ("…" if end < len(text) else "")


def scan_text(text: str) -> list[Violation]:
    """只做「文字层面」的判定，不看证书。"""
    if not text:
        return []
    found: list[Violation] = []
    seen: set[tuple[str, str]] = set()

    for pattern in ABSOLUTE_PATTERNS:
        for match in re.finditer(pattern, text):
            term = match.group()
            key = ("absolute", term)
            if key in seen:
                continue
            seen.add(key)
            found.append(
                Violation(
                    kind="absolute",
                    term=term,
                    message=f"绝对化用语「{term}」违反广告法，农产品不得使用，且无证书可豁免",
                    excerpt=_excerpt(text, term),
                )
            )

    for term in EFFICACY_TERMS:
        if term in text and ("efficacy", term) not in seen:
            seen.add(("efficacy", term))
            found.append(
                Violation(
                    kind="efficacy",
                    term=term,
                    message=f"功效宣称「{term}」属于医疗用语，食品/农产品不得声称疗效",
                    excerpt=_excerpt(text, term),
                )
            )

    for cert_type, terms in QUALIFICATION_TERMS.items():
        # 长词优先，避免「有机」重复命中「有机认证」
        for term in sorted(terms, key=len, reverse=True):
            if term in text and ("qualification", cert_type) not in seen:
                seen.add(("qualification", cert_type))
                found.append(
                    Violation(
                        kind="qualification",
                        term=term,
                        message=(
                            f"资质性说法「{term}」需要有效的{CERT_TYPE_LABELS.get(cert_type)}证书，"
                            f"当前农场未提供有效证书"
                        ),
                        cert_type=cert_type,
                        excerpt=_excerpt(text, term),
                    )
                )
                break  # 同一证书类型只报一次

    return found


def check_text(text: str, certificates: list[dict], today: date | None = None) -> CheckResult:
    """完整校验：文字命中资质词时，尝试用有效证书豁免。"""
    today = today or date.today()
    violations = scan_text(text)

    valid_certs: dict[str, dict] = {}
    for cert in certificates:
        if cert.get("status") not in (None, "valid", "active"):
            continue
        try:
            valid_to = date.fromisoformat(str(cert["valid_to"]))
            valid_from = date.fromisoformat(str(cert.get("valid_from") or "1970-01-01"))
        except (ValueError, KeyError):
            continue
        if valid_from <= today <= valid_to:
            valid_certs[str(cert["cert_type"])] = cert

    remaining: list[Violation] = []
    matched: list[dict] = []
    for violation in violations:
        if violation.kind == "qualification" and violation.cert_type in valid_certs:
            cert = valid_certs[violation.cert_type]
            matched.append(
                {
                    "cert_type": violation.cert_type,
                    "cert_label": CERT_TYPE_LABELS.get(violation.cert_type, violation.cert_type),
                    "cert_no": cert.get("cert_no"),
                    "valid_to": cert.get("valid_to"),
                    "term": violation.term,
                }
            )
            continue
        remaining.append(violation)

    return CheckResult(passed=not remaining, violations=remaining, matched_certificates=matched)


def missing_confirmations(confirm: dict | None) -> list[Violation]:
    """底线 2：四条必须由人逐项确认。"""
    confirm = confirm or {}
    missing = []
    for key, label in REQUIRED_CONFIRMATIONS.items():
        if confirm.get(key) is not True:
            missing.append(
                Violation(
                    kind="confirmation",
                    term=key,
                    message=f"「{label}」必须由人确认后才允许上架（AI 只能建议，不能代填）",
                )
            )
    return missing
