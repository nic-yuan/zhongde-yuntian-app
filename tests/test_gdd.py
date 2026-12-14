"""积温与生育期推算测试。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from app.services.gdd import (
    accumulated_gdd,
    coverage_days,
    daily_gdd,
    gdd_series,
    harvest_date_by_gdd,
)


@dataclass(frozen=True)
class Row:
    obs_date: date
    temp_max_c: float
    temp_min_c: float


def make_rows(values: list[tuple[float, float]], start: date = date(2025, 3, 1)) -> list[Row]:
    return [
        Row(start + timedelta(days=index), tmax, tmin)
        for index, (tmax, tmin) in enumerate(values)
    ]


def test_daily_gdd_basic() -> None:
    assert daily_gdd(20, 17, 10) == 8.5


def test_daily_gdd_never_negative() -> None:
    assert daily_gdd(6, 2, 10) == 0.0


def test_accumulated_gdd_sums_only_in_range() -> None:
    rows = make_rows([(20, 17), (25, 15), (10, 5)])
    total = accumulated_gdd(rows, base_c=10, start=date(2025, 3, 2))
    assert total == 10.0


def test_series_cumulative_is_monotonic() -> None:
    rows = make_rows([(20, 17), (18, 12), (5, 1)])
    series = gdd_series(rows)
    cumulatives = [point.cumulative for point in series]
    assert cumulatives == sorted(cumulatives)
    assert cumulatives[0] == 8.5


def test_harvest_date_reached() -> None:
    rows = make_rows([(20, 17)] * 20)
    result = harvest_date_by_gdd(rows, required_gdd=25.0, start=date(2025, 3, 1))
    assert result == date(2025, 3, 3)


def test_harvest_date_returns_none_when_data_insufficient() -> None:
    rows = make_rows([(20, 17)] * 3)
    assert harvest_date_by_gdd(rows, required_gdd=9999.0, start=date(2025, 3, 1)) is None


def test_coverage_days_counts_distinct_dates() -> None:
    rows = make_rows([(20, 17)] * 3)
    assert coverage_days(rows + [rows[0]]) == 3