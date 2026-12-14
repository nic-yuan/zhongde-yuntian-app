"""品控分级（确定性，可复算）。

纪律：
1. 缺少任一必检项 → 拒绝出等级（抛 ValueError），不允许按部分项猜。
2. 未登记的检测项 → 拒绝（防止把无关指标混进分级）。
3. 等级取所有检测项中最差的一项，不取平均。
4. 阈值来自 `rules.GRADE_RULES`，判定代码不写死任何数值。
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.domain.enums import Grade
from app.domain.rules import GRADE_DIRECTION, GRADE_RULES

GRADE_ORDER: tuple[Grade, ...] = (Grade.REJECT, Grade.C, Grade.B, Grade.A)
_RANK = {Grade.REJECT: 0, Grade.C: 1, Grade.B: 2, Grade.A: 3}


@dataclass(frozen=True)
class QcItemResult:
    item: str
    value: float
    grade: Grade
    std: str


@dataclass(frozen=True)
class QcGradeResult:
    category: str
    grade: Grade
    items: list[QcItemResult] = field(default_factory=list)
    reject_reasons: list[str] = field(default_factory=list)


def _std_text(item: str, direction: str, threshold: float) -> str:
    symbol = "≥" if direction == "higher" else "≤"
    if item.endswith("_ratio"):
        return f"{symbol}{threshold * 100:.1f}%"
    return f"{symbol}{threshold:g}"


def _grade_item(item: str, value: float, direction: str, thresholds: dict[str, float]) -> Grade:
    for grade in ("A", "B", "C"):
        threshold = thresholds[grade]
        if direction == "higher" and value >= threshold:
            return Grade(grade)
        if direction == "lower" and value <= threshold:
            return Grade(grade)
    return Grade.REJECT


def grade_batch(category: str, measurements: dict[str, float]) -> QcGradeResult:
    if category not in GRADE_RULES or category not in GRADE_DIRECTION:
        raise ValueError(f"未登记的分级品类: {category}")

    thresholds_by_item = GRADE_RULES[category]
    direction_by_item = GRADE_DIRECTION[category]

    missing = sorted(set(thresholds_by_item) - set(measurements))
    if missing:
        raise ValueError(f"缺少必检项: {', '.join(missing)}")

    unknown = sorted(set(measurements) - set(thresholds_by_item))
    if unknown:
        raise ValueError(f"未登记的检测项: {', '.join(unknown)}")

    results: list[QcItemResult] = []
    reject_reasons: list[str] = []
    worst = Grade.A

    for item in thresholds_by_item:
        value = float(measurements[item])
        direction = direction_by_item[item]
        thresholds = thresholds_by_item[item]
        grade = _grade_item(item, value, direction, thresholds)
        results.append(QcItemResult(item, value, grade, _std_text(item, direction, thresholds["C"])))
        if _RANK[grade] < _RANK[worst]:
            worst = grade
        if grade is Grade.REJECT:
            reject_reasons.append(f"{item}={value:g} 低于 C 级线 {_std_text(item, direction, thresholds['C'])}")

    return QcGradeResult(category=category, grade=worst, items=results, reject_reasons=reject_reasons)