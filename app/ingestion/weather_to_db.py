"""把已采集的历史天气写入 monitor_daily。

纪律：
- 没有降水和日照数据就写 NULL，不写 0（0 是观测值，NULL 是未知，两者不能混淆）。
- 温度来自第三方观测，reality=real；由温度算出的 gdd 属于同一行的派生值。
- 重复写入按 (plot_id, obs_date) 幂等覆盖。
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from app.services.gdd import daily_gdd


@dataclass(frozen=True)
class WeatherRow:
    obs_date: date
    temp_max_c: float
    temp_min_c: float


def load_weather_csv(path: Path) -> list[WeatherRow]:
    rows: list[WeatherRow] = []
    with path.open(encoding="utf-8") as handle:
        for item in csv.DictReader(handle):
            rows.append(
                WeatherRow(
                    obs_date=date.fromisoformat(item["obs_date"]),
                    temp_max_c=float(item["temp_max_c"]),
                    temp_min_c=float(item["temp_min_c"]),
                )
            )
    rows.sort(key=lambda row: row.obs_date)
    return rows


def write_monitor_rows(conn, plot_id: str, rows: list[WeatherRow], base_c: float = 10.0) -> int:
    written = 0
    for row in rows:
        temp_avg = round((row.temp_max_c + row.temp_min_c) / 2.0, 2)
        gdd = daily_gdd(row.temp_max_c, row.temp_min_c, base_c)
        conn.execute(
            """
            INSERT OR REPLACE INTO monitor_daily (
                id, plot_id, obs_date, temp_avg_c, temp_max_c, temp_min_c,
                precip_mm, solar_mj, gdd, soil_ph, soil_oc, reality
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                f"md_{plot_id}_{row.obs_date.isoformat()}",
                plot_id,
                row.obs_date.isoformat(),
                temp_avg,
                row.temp_max_c,
                row.temp_min_c,
                None,
                None,
                gdd,
                None,
                None,
                "real",
            ),
        )
        written += 1
    return written