"""品控分级测试。"""

from __future__ import annotations

import pytest

from app.domain.enums import Grade
from app.services.qc_grading import grade_batch


def test_all_items_meet_a() -> None:
    result = grade_batch("柑橘", {"sugar_brix": 13.0, "fruit_diameter_mm": 72.0, "defect_ratio": 0.01})
    assert result.grade is Grade.A
    assert result.reject_reasons == []


def test_grade_takes_worst_item() -> None:
    result = grade_batch("柑橘", {"sugar_brix": 13.0, "fruit_diameter_mm": 55.0, "defect_ratio": 0.04})
    assert result.grade is Grade.C


def test_lower_direction_boundary() -> None:
    result = grade_batch("柑橘", {"sugar_brix": 12.0, "fruit_diameter_mm": 70.0, "defect_ratio": 0.05})
    assert result.grade is Grade.B


def test_reject_when_below_c_line() -> None:
    result = grade_batch("柑橘", {"sugar_brix": 8.0, "fruit_diameter_mm": 72.0, "defect_ratio": 0.01})
    assert result.grade is Grade.REJECT
    assert len(result.reject_reasons) == 1


def test_missing_required_item_raises() -> None:
    with pytest.raises(ValueError, match="缺少必检项"):
        grade_batch("柑橘", {"sugar_brix": 13.0})


def test_unknown_item_raises() -> None:
    with pytest.raises(ValueError, match="未登记的检测项"):
        grade_batch(
            "柑橘",
            {"sugar_brix": 13.0, "fruit_diameter_mm": 72.0, "defect_ratio": 0.01, "whatever": 1.0},
        )


def test_unknown_category_raises() -> None:
    with pytest.raises(ValueError, match="未登记的分级品类"):
        grade_batch("茶叶", {"sugar_brix": 1.0})


def test_egg_category_uses_own_rules() -> None:
    result = grade_batch("禽蛋", {"egg_weight_g": 61.0, "crack_ratio": 0.003})
    assert result.grade is Grade.A


def test_std_text_formats_ratio_as_percent() -> None:
    result = grade_batch("柑橘", {"sugar_brix": 13.0, "fruit_diameter_mm": 72.0, "defect_ratio": 0.01})
    defect = next(item for item in result.items if item.item == "defect_ratio")
    assert defect.std == "≤10.0%"