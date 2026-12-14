"""数字白名单校验测试。"""

from __future__ import annotations

from app.ai.validators import allowed_numbers, find_violations, passes
from app.services.listing_engine import build_slots, render_selling_points

SLOTS = build_slots(
    batch_no="B-FARM_LI",
    harvest_date="2025-10-29",
    grade="A",
    gdd=4119.5,
    measurements={"sugar_brix": 12.6, "fruit_diameter_mm": 72.0, "defect_ratio": 0.02},
)


def test_render_points_uses_only_slots() -> None:
    points = render_selling_points(SLOTS)
    assert len(points) == 5
    assert any("4119.5" in point for point in points)
    assert any("12.6" in point for point in points)


def test_rendered_points_pass_guard() -> None:
    for point in render_selling_points(SLOTS):
        assert passes(point, SLOTS), point


def test_invented_number_is_rejected() -> None:
    text = "生长期积温 4119.5℃，甜度比普通果高 30%"
    violations = find_violations(text, SLOTS)
    assert violations == ["30"]


def test_invented_date_is_rejected() -> None:
    text = "2025-11-15 采收，可扫码溯源"
    violations = find_violations(text, SLOTS)
    assert violations == ["2025-11-15"]


def test_number_inside_slot_string_is_allowed() -> None:
    text = "批次 B-FARM_LI 已通过抽检"
    assert passes(text, SLOTS)


def test_percentage_format_matches_slot() -> None:
    text = "外观缺陷率 2.0%"
    assert passes(text, SLOTS)


def test_normalization_accepts_trailing_zero() -> None:
    text = "糖度 12.60°Bx"
    assert passes(text, SLOTS)


def test_allowed_numbers_aggregates_all_slots() -> None:
    allowed = allowed_numbers(SLOTS)
    assert {"4119.5", "12.6", "72", "2"} <= allowed


def test_sentence_without_numbers_passes() -> None:
    assert passes("人工分选，出库前逐批抽检", SLOTS)