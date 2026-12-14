"""补抓缺失月份并合并到已有 CSV。

特性：单月重试 3 次（指数退避），每补成功一个月立即落盘，避免再次超时丢结果。

用法：
    python scripts/patch_weather.py --months 2023-06,2023-09 --city ganzhou
"""

from __future__ import annotations

import argparse
import csv
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.ingestion.tianqihoubao import fetch_month  # noqa: E402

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


def load(path: Path) -> dict[str, dict[str, str]]:
    with path.open(encoding="utf-8") as handle:
        return {row["obs_date"]: row for row in csv.DictReader(handle)}


def write(path: Path, merged: dict[str, dict[str, str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        for key in sorted(merged):
            writer.writerow(merged[key])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--city", default="ganzhou")
    parser.add_argument("--months", required=True, help="逗号分隔，如 2023-06,2023-09")
    parser.add_argument("--attempts", type=int, default=3)
    args = parser.parse_args()

    path = ROOT / "data" / "raw" / f"weather_{args.city}.csv"
    merged = load(path)
    failed: list[str] = []

    for label in [item.strip() for item in args.months.split(",") if item.strip()]:
        year, month = (int(part) for part in label.split("-"))
        rows = []
        for attempt in range(1, args.attempts + 1):
            try:
                rows = fetch_month(args.city, year, month, timeout=30.0)
                break
            except Exception as exc:  # noqa: BLE001
                print(f"[retry] {label} attempt={attempt} err={type(exc).__name__}", flush=True)
                time.sleep(2 * attempt)
        if not rows:
            failed.append(label)
            continue
        for row in rows:
            merged[row.obs_date.isoformat()] = {
                "obs_date": row.obs_date.isoformat(),
                "temp_max_c": row.temp_max_c,
                "temp_min_c": row.temp_min_c,
                "weather": row.weather,
                "wind": row.wind,
                "city": row.city,
                "source": row.source,
                "fetched_at": row.fetched_at,
            }
        write(path, merged)
        print(f"[patch] {label} -> {len(rows)} rows, total={len(merged)}", flush=True)
        time.sleep(1.5)

    print(f"[done] total={len(merged)} failed={failed} out={path}", flush=True)


if __name__ == "__main__":
    main()