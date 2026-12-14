"""积温与生育期推算（确定性，可复算）。

口径：
- 日积温 GDD = max(0, (Tmax + Tmin) / 2 - Tbase)
- Tbase 由作物品种给出（柑橘常用 10℃）。
- 累计积温 = 区间内日积温之和。
- 采收期推算 = 从起始日累计到品种所需积温的那一天；数据不足以覆盖时返回 None，不猜。
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Iterable, Protocol


class TempRow(Protocol):
    obs_date: date
    temp_max_c: float
    temp_min_c: float


@dataclass(frozen=True)
class GddPoint:
    obs_date: date
    gdd: float
    cumulative: float


def daily_gdd(temp_max_c: float, temp_min_c: float, base_c: float = 10.0) -> float:
    mean = (temp_max_c + temp_min_c) / 2.0
    return max(0.0, round(mean - base_c, 2))


def gdd_series(
    rows: Iterable[TempRow],
    base_c: float = 10.0,
    start: date | None = None,
    end: date | None = None,
) -> list[GddPoint]:
    points: list[GddPoint] = []
    cumulative = 0.0
    for row in sorted(rows, key=lambda item: item.obs_date):
        if start and row.obs_date < start:
            continue
        if end and row.obs_date > end:
            continue
        value = daily_gdd(row.temp_max_c, row.temp_min_c, base_c)
        cumulative = round(cumulative + value, 2)
        points.append(GddPoint(row.obs_date, value, cumulative))
    return points


def accumulated_gdd(
    rows: Iterable[TempRow],
    base_c: float = 10.0,
    start: date | None = None,
    end: date | None = None,
) -> float:
    points = gdd_series(rows, base_c=base_c, start=start, end=end)
    return points[-1].cumulative if points else 0.0


def harvest_date_by_gdd(
    rows: Iterable[TempRow],
    required_gdd: float,
    start: date,
    base_c: float = 10.0,
) -> date | None:
    """累计积温首次达到 required_gdd 的日期。

    返回 None 表示观测数据未覆盖到该时点——此时必须报缺口，不允许外推猜测。
    """
    cumulative = 0.0
    for point in gdd_series(rows, base_c=base_c, start=start):
        cumulative = point.cumulative
        if cumulative >= required_gdd:
            return point.obs_date
    return None


def coverage_days(rows: Iterable[TempRow]) -> int:
    dates = {row.obs_date for row in rows}
    return len(dates)