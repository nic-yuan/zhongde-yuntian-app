"""抓取历史天气并落 CSV。

用法：
    python scripts/fetch_weather.py --city ganzhou --start 2023-01 --end 2025-11

输出：data/raw/weather_{city}.csv
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.ingestion.tianqihoubao import fetch_range  # noqa: E402
from app.services.gdd import accumulated_gdd  # noqa: E402

FIELDS = [
    "obs_date",
    "temp_max_c",
    "temp_min_c",
    "weather",
    "wind",
    "city",
    "source",
    "fetched_at",
]


def parse_month(value: str) -> tuple[int, int]:
    year, month = value.split("-")
    return int(year), int(month)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--city", default="ganzhou")
    parser.add_argument("--start", default="2023-01")
    parser.add_argument("--end", default="2025-11")
    args = parser.parse_args()

    rows, failed = fetch_range(args.city, parse_month(args.start), parse_month(args.end))
    out = ROOT / "data" / "raw" / f"weather_{args.city}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "obs_date": row.obs_date.isoformat(),
                    "temp_max_c": row.temp_max_c,
                    "temp_min_c": row.temp_min_c,
                    "weather": row.weather,
                    "wind": row.wind,
                    "city": row.city,
                    "source": row.source,
                    "fetched_at": row.fetched_at,
                }
            )

    total = accumulated_gdd(rows)
    print(f"[ok] rows={len(rows)} failed_months={failed}")
    print(f"[ok] out={out}")
    print(f"[ok] accumulated_gdd(base=10C)={total}")


if __name__ == "__main__":
    main()