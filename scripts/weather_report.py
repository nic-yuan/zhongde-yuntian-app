"""天气数据体检：覆盖天数、逐年积温、生长期积温、缺失日期。

用法：
    python scripts/weather_report.py --city ganzhou
"""

from __future__ import annotations

import argparse
import csv
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.services.gdd import accumulated_gdd, coverage_days  # noqa: E402


@dataclass(frozen=True)
class Row:
    obs_date: date
    temp_max_c: float
    temp_min_c: float


def load_rows(path: Path) -> list[Row]:
    rows: list[Row] = []
    with path.open(encoding="utf-8") as handle:
        for item in csv.DictReader(handle):
            rows.append(
                Row(
                    obs_date=date.fromisoformat(item["obs_date"]),
                    temp_max_c=float(item["temp_max_c"]),
                    temp_min_c=float(item["temp_min_c"]),
                )
            )
    rows.sort(key=lambda row: row.obs_date)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--city", default="ganzhou")
    args = parser.parse_args()

    path = ROOT / "data" / "raw" / f"weather_{args.city}.csv"
    rows = load_rows(path)
    if not rows:
        print("[err] 无数据")
        return

    print(f"[all] {rows[0].obs_date} ~ {rows[-1].obs_date} days={coverage_days(rows)}")
    print(f"[all] gdd(base=10C)={accumulated_gdd(rows, base_c=10.0)}")

    years: dict[int, list[Row]] = {}
    for row in rows:
        years.setdefault(row.obs_date.year, []).append(row)
    for year in sorted(years):
        year_rows = years[year]
        missing = (year_rows[-1].obs_date - year_rows[0].obs_date).days + 1 - len(year_rows)
        print(
            f"[{year}] days={coverage_days(year_rows)} missing={missing} "
            f"gdd={accumulated_gdd(year_rows, base_c=10.0)}"
        )

    print("[growth] 每年 3-01 ~ 11-30 生长期积温（柑橘常用口径）")
    for year in sorted(years):
        start = date(year, 3, 1)
        end = date(year, 11, 30)
        window = [row for row in years[year] if start <= row.obs_date <= end]
        if not window:
            continue
        expected = (end - start).days + 1
        print(
            f"[growth {year}] days={len(window)}/{expected} "
            f"gdd={accumulated_gdd(window, base_c=10.0)}"
        )

    gaps: list[str] = []
    cursor = rows[0].obs_date
    present = {row.obs_date for row in rows}
    while cursor <= rows[-1].obs_date:
        if cursor not in present:
            gaps.append(cursor.isoformat())
        cursor += timedelta(days=1)
    print(f"[gaps] count={len(gaps)} sample={gaps[:10]}")


if __name__ == "__main__":
    main()