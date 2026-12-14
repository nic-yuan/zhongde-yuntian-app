"""上架链路（确定性部分）：槽位组装 + 规则筛句。

LLM 只能在这个结果之上做语言组织，不能新增数字、不能新增事实。
"""

from __future__ import annotations

from datetime import date

from app.domain.rules import SELLING_POINT_RULES, format_slot


def _fmt(value: float) -> str:
    if float(value) == int(value):
        return str(int(value))
    return f"{value:.1f}"


def build_slots(
    *,
    batch_no: str,
    harvest_date: date | str | None,
    grade: str | None,
    gdd: float | None,
    measurements: dict[str, float] | None = None,
) -> dict[str, str]:
    slots: dict[str, str] = {"batch_no": batch_no}

    if harvest_date is not None:
        slots["harvest_date"] = str(harvest_date)
    if grade:
        slots["grade"] = grade
    if gdd is not None:
        slots["gdd"] = _fmt(gdd)

    for item, value in (measurements or {}).items():
        key, formatted = format_slot(item, value)
        slots[key] = formatted if isinstance(formatted, str) else _fmt(float(formatted))

    return slots


def available_point_keys(slots: dict[str, object]) -> list[str]:
    return [
        rule["key"]
        for rule in SELLING_POINT_RULES
        if all(slot in slots for slot in rule["requires"])
    ]


def render_selling_points(slots: dict[str, object]) -> list[str]:
    """只渲染槽位齐全的句子，缺失的句子直接不出现。"""
    points: list[str] = []
    for rule in SELLING_POINT_RULES:
        if all(slot in slots for slot in rule["requires"]):
            points.append(rule["template"].format(**slots))
    return points


def missing_slots(slots: dict[str, object]) -> list[str]:
    required: set[str] = set()
    for rule in SELLING_POINT_RULES:
        required.update(rule["requires"])
    return sorted(required - set(slots))