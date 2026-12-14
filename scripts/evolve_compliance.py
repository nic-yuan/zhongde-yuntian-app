# -*- coding: utf-8 -*-
"""合规规则自进化：跑批 → 挑错题 → 找共性 → 加 1~2 条规则 → 留出题门控 → 不涨就撤回。

为什么合规引擎适合自进化：
    它是"做判断"的系统——输入文案，输出通过/拦截 + 违规类型，
    对错可判定、有留出集、规则以数据形式存放。这三条正好满足自进化的前提。

三条铁律（来自 self-evolving-skill）：
    1. 限幅：一轮最多加 2 条规则，绝不整本重写
    2. 留出：门控只看 holdout，绝不看 dev
    3. 可撤：holdout 不涨就丢弃，并记入拒绝缓冲（下轮不再提同一候选）

用法：
    python scripts/evolve_compliance.py --report     # 看现状（不进化）
    python scripts/evolve_compliance.py --evolve     # 进化一轮
    python scripts/evolve_compliance.py --rollback   # 回滚到上一次快照
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.domain import compliance as C  # noqa: E402

DATA = ROOT / "data" / "compliance"
DEV = DATA / "dev.jsonl"
HOLDOUT = DATA / "holdout.jsonl"
RULES = C.EVOLVED_RULES_PATH
REJECTED = DATA / "rejected.json"
SNAPSHOTS = DATA / "snapshots"

MAX_NEW_RULES = 2          # 铁律 1：限幅
MIN_SUPPORT = 2            # 一个候选词至少要在 2 条错题里出现
FAMILIES = ("absolute", "efficacy")


def load_cases(path: Path) -> list[dict]:
    cases = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            cases.append(json.loads(line))
    return cases


def evaluate(cases: list[dict]) -> tuple[float, list[dict]]:
    """返回 (准确率, 错题列表)。

    判对的标准：通过/拦截判断一致；若应拦截，则命中的类型必须包含期望类型之一。
    """
    wrong: list[dict] = []
    correct = 0
    for case in cases:
        result = C.check_text(case["input"], certificates=[])
        predicted = "pass" if result.passed else "block"
        kinds = {v.kind for v in result.violations}
        expected_kinds = set(case.get("kinds") or [])
        ok = predicted == case["expect"] and (
            predicted == "pass" or not expected_kinds or bool(kinds & expected_kinds)
        )
        if ok:
            correct += 1
        else:
            wrong.append(
                {
                    "id": case["id"],
                    "input": case["input"],
                    "expect": case["expect"],
                    "predicted": predicted,
                    "expect_kinds": sorted(expected_kinds),
                    "got_kinds": sorted(kinds),
                    "type": "漏判" if case["expect"] == "block" and predicted == "pass" else "误判",
                }
            )
    return (correct / len(cases) if cases else 0.0), wrong


def _ngrams(text: str, lo: int = 2, hi: int = 6) -> set[str]:
    """中文没有空格，用 2~6 字滑窗当候选词。"""
    tokens: set[str] = set()
    for n in range(lo, hi + 1):
        for i in range(len(text) - n + 1):
            gram = text[i : i + n]
            if re.fullmatch(r"[\d\s\W_]+", gram):
                continue          # 纯数字/符号不当规则
            tokens.add(gram)
    return tokens


def mine_candidates(dev: list[dict], wrong: list[dict]) -> list[dict]:
    """找共性：在同类漏判里反复出现、且在"应通过"样例里从不出现的词。"""
    miss = [w for w in wrong if w["type"] == "漏判" and w["expect_kinds"]]
    pass_texts = [c["input"] for c in dev if c["expect"] == "pass"]

    support: dict[tuple[str, str], set[str]] = {}
    for item in miss:
        for kind in item["expect_kinds"]:
            if kind not in FAMILIES:
                continue
            for gram in _ngrams(item["input"]):
                support.setdefault((kind, gram), set()).add(item["id"])

    candidates: list[dict] = []
    for (kind, gram), ids in support.items():
        if len(ids) < MIN_SUPPORT:
            continue
        # 出现在"应通过"的样例里 → 一加就会造成误判，直接排除
        if any(gram in text for text in pass_texts):
            continue
        # 已经被现有规则命中过 → 不是缺失规则，跳过
        if _already_covered(kind, gram):
            continue
        candidates.append({"kind": kind, "term": gram, "support": len(ids), "length": len(gram)})

    # 长词优先（更具体），同长度看支持度
    candidates.sort(key=lambda x: (x["support"], x["length"]), reverse=True)
    return candidates


def _already_covered(kind: str, gram: str) -> bool:
    if kind == "absolute":
        return any(re.search(p, gram) for p in C.ABSOLUTE_PATTERNS)
    return any(t in gram or gram in t for t in C.EFFICACY_TERMS)


def _rejected_terms() -> set[str]:
    if not REJECTED.exists():
        return set()
    try:
        data = json.loads(REJECTED.read_text(encoding="utf-8"))
        return {item["term"] for item in data.get("items", [])}
    except (json.JSONDecodeError, OSError, KeyError):
        return set()


def _is_banned(term: str, banned: set[str]) -> bool:
    """被拒的词及其子串一律不再提。

    理由：若「遥遥领先」加进去不能让 holdout 变好，那么它的片段「领先」「遥遥」
    是同一信号的弱化版本，也同样不会变好；重复试只是浪费轮次。
    """
    return any(term == b or term in b or b in term for b in banned)


def _append_rejected(candidates: list[dict], reason: str) -> None:
    data = {"items": []}
    if REJECTED.exists():
        try:
            data = json.loads(REJECTED.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            data = {"items": []}
    for cand in candidates:
        data["items"].append(
            {
                "kind": cand["kind"],
                "term": cand["term"],
                "reason": reason,
                "at": datetime.now(timezone.utc).isoformat(),
            }
        )
    REJECTED.parent.mkdir(parents=True, exist_ok=True)
    REJECTED.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _snapshot() -> Path:
    SNAPSHOTS.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = SNAPSHOTS / f"evolved_rules-{stamp}.json"
    if RULES.exists():
        shutil.copyfile(RULES, dest)
    else:
        dest.write_text(json.dumps({"absolute": [], "efficacy": []}), encoding="utf-8")
    return dest


def write_rules(evolved: dict[str, list[str]]) -> None:
    RULES.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "version": int(evolved.get("version", 0)) if isinstance(evolved.get("version"), int) else 0,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "absolute": evolved.get("absolute", []),
        "efficacy": evolved.get("efficacy", []),
    }
    RULES.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def report() -> int:
    dev, hold = load_cases(DEV), load_cases(HOLDOUT)
    dev_acc, dev_wrong = evaluate(dev)
    hold_acc, hold_wrong = evaluate(hold)
    evolved = C.load_evolved_rules()
    print("=== 当前状态 ===")
    print("  已学规则：绝对化 %d 条 / 功效 %d 条" % (
        len(evolved.get("absolute", [])), len(evolved.get("efficacy", []))))
    print("  dev     %.1f%%（%d/%d）" % (dev_acc * 100, round(dev_acc * len(dev)), len(dev)))
    print("  holdout %.1f%%（%d/%d）" % (hold_acc * 100, round(hold_acc * len(hold)), len(hold)))
    if dev_wrong:
        print("\n  错题（dev）：")
        for w in dev_wrong:
            print("    [%s] %-10s %s → 期望 %s，实际 %s" % (
                w["type"], w["id"], w["input"][:26], w["expect"], w["predicted"]))
    return 0


def evolve() -> int:
    dev, hold = load_cases(DEV), load_cases(HOLDOUT)

    base_dev, dev_wrong = evaluate(dev)
    base_hold, _ = evaluate(hold)
    print("=== 基线 ===")
    print("  dev     %.1f%%   holdout %.1f%%" % (base_dev * 100, base_hold * 100))

    candidates = mine_candidates(dev, dev_wrong)
    banned = _rejected_terms()
    candidates = [c for c in candidates if not _is_banned(c["term"], banned)]
    if not candidates:
        print("\n没有可用的新候选（错题已被拒绝缓冲覆盖，或提不出共性）。停止。")
        return 0

    print("\n=== 候选规则（限幅最多 %d 条）===" % MAX_NEW_RULES)
    for cand in candidates[:6]:
        print("  %-10s %-8s 支持 %d 条错题" % (cand["kind"], cand["term"], cand["support"]))

    chosen = candidates[:MAX_NEW_RULES]

    # 试装：先快照，再试
    _snapshot()
    evolved = C.load_evolved_rules()
    trial = {
        "absolute": list(evolved.get("absolute", [])),
        "efficacy": list(evolved.get("efficacy", [])),
        "version": int(evolved.get("version", 0) or 0) + 1,
    }
    for cand in chosen:
        trial[cand["kind"]].append(cand["term"])
    write_rules(trial)
    C.reload_rules()

    new_dev, _ = evaluate(dev)
    new_hold, hold_wrong = evaluate(hold)
    print("\n=== 门控（只看 holdout）===")
    print("  dev     %.1f%% → %.1f%%" % (base_dev * 100, new_dev * 100))
    print("  holdout %.1f%% → %.1f%%" % (base_hold * 100, new_hold * 100))

    accepted = new_hold > base_hold
    if accepted:
        print("\n[✓] 采纳：holdout 提升 %.1f 个百分点" % ((new_hold - base_hold) * 100))
        print("    新增规则：%s" % "、".join("%s:%s" % (c["kind"], c["term"]) for c in chosen))
        print("    规则文件：%s" % RULES)
        return 0

    # 不涨 → 撤回并记入拒绝缓冲
    write_rules(
        {
            "absolute": evolved.get("absolute", []),
            "efficacy": evolved.get("efficacy", []),
            "version": int(evolved.get("version", 0) or 0),
        }
    )
    C.reload_rules()
    _append_rejected(chosen, reason="holdout 未提升")
    print("\n[×] 拒绝：holdout 未提升，已撤回并记入拒绝缓冲")
    print("    被拒规则：%s" % "、".join(c["term"] for c in chosen))
    if hold_wrong:
        print("    仍未通过的 holdout：%s" % "、".join(w["id"] for w in hold_wrong[:5]))
    return 0


def rollback() -> int:
    if not SNAPSHOTS.exists() or not any(SNAPSHOTS.glob("*.json")):
        print("没有可用快照。")
        return 1
    latest = sorted(SNAPSHOTS.glob("*.json"))[-1]
    shutil.copyfile(latest, RULES)
    C.reload_rules()
    print("[✓] 已回滚到 %s" % latest.name)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="合规规则自进化")
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--report", action="store_true")
    group.add_argument("--evolve", action="store_true")
    group.add_argument("--rollback", action="store_true")
    args = ap.parse_args(argv)

    if args.report:
        return report()
    if args.rollback:
        return rollback()
    return evolve()


if __name__ == "__main__":
    sys.exit(main())
