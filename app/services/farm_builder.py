"""建档链路：农场 → 地块 → 批次 → 监测数据 → 积温与采收期推算。

纪律：
- 全部确定性，不调用 LLM。
- 采收期推算不足数据覆盖时返回 None 并记录，不外推。
- 演示用的 id 固定，重复执行幂等。
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date, datetime, timezone

from app.domain.rules import CROP_VARIETIES, YIELD_PER_MU_KG
from app.ingestion.weather_to_db import WeatherRow, write_monitor_rows
from app.repos.base import dumps
from app.services.gdd import accumulated_gdd, coverage_days, harvest_date_by_gdd


@dataclass(frozen=True)
class FarmDraft:
    farmer_id: str
    farmer_name: str
    farm_id: str
    farm_name: str
    region_code: str
    lng: float
    lat: float
    total_mu: float
    crop_category: str
    season_start: date


def build_farm(
    conn: sqlite3.Connection,
    draft: FarmDraft,
    weather: list[WeatherRow],
) -> dict:
    if draft.crop_category not in CROP_VARIETIES:
        raise ValueError(f"未登记的作物: {draft.crop_category}")

    spec = CROP_VARIETIES[draft.crop_category]
    base_c = float(spec["base_temp_c"])
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")

    plot_id = f"plot_{draft.farm_id}"
    batch_id = f"batch_{draft.farm_id}"

    conn.execute(
        "INSERT OR IGNORE INTO region (code, name, level, parent_code) VALUES (?, ?, ?, ?)",
        (draft.region_code, "演示区县", 3, None),
    )
    conn.execute(
        """
        INSERT OR REPLACE INTO new_farmer (id, name, phone_masked, village_code, level, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (draft.farmer_id, draft.farmer_name, "138****0000", draft.region_code, 1, "active", now),
    )
    conn.execute(
        """
        INSERT OR REPLACE INTO crop_variety
            (id, name, category, cycle_days, gdd_required, grade_rules_json, point_rules_json, reality)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            spec["id"],
            spec["name"],
            spec["category"],
            spec["cycle_days"],
            spec["gdd_required"],
            dumps({}),
            dumps([]),
            "derived",
        ),
    )
    conn.execute(
        """
        INSERT OR REPLACE INTO farm
            (id, farmer_id, name, region_code, lng, lat, total_mu, intro, template_id, site_status, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            draft.farm_id,
            draft.farmer_id,
            draft.farm_name,
            draft.region_code,
            draft.lng,
            draft.lat,
            draft.total_mu,
            None,
            None,
            "draft",
            "draft",
            now,
        ),
    )
    conn.execute(
        """
        INSERT OR REPLACE INTO plot
            (id, farm_id, name, crop_variety_id, area_mu, lng, lat, plant_date, expected_harvest_date)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            plot_id,
            draft.farm_id,
            f"{draft.crop_category}一号地块",
            spec["id"],
            draft.total_mu,
            draft.lng,
            draft.lat,
            draft.season_start.isoformat(),
            None,
        ),
    )

    est_yield = round(draft.total_mu * YIELD_PER_MU_KG.get(draft.crop_category, 0.0), 1)
    conn.execute(
        """
        INSERT OR REPLACE INTO batch
            (id, plot_id, batch_no, sow_date, harvest_date, est_yield_kg, actual_yield_kg, grade, status, reality)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            batch_id,
            plot_id,
            f"B-{draft.farm_id.upper()}",
            draft.season_start.isoformat(),
            None,
            est_yield,
            None,
            None,
            "growing",
            "derived",
        ),
    )

    written = write_monitor_rows(conn, plot_id, weather, base_c=base_c)

    harvest_date = harvest_date_by_gdd(
        weather,
        required_gdd=float(spec["gdd_required"]),
        start=draft.season_start,
        base_c=base_c,
    )
    window_end = harvest_date or (weather[-1].obs_date if weather else draft.season_start)
    growth_rows = [
        row for row in weather if draft.season_start <= row.obs_date <= window_end
    ]
    gdd_total = accumulated_gdd(growth_rows, base_c=base_c)

    if harvest_date is not None:
        conn.execute(
            "UPDATE batch SET harvest_date = ?, status = ? WHERE id = ?",
            (harvest_date.isoformat(), "harvest_ready", batch_id),
        )
        conn.execute(
            "UPDATE plot SET expected_harvest_date = ? WHERE id = ?",
            (harvest_date.isoformat(), plot_id),
        )

    return {
        "farm_id": draft.farm_id,
        "plot_id": plot_id,
        "batch_id": batch_id,
        "monitor_rows": written,
        "coverage_days": coverage_days(weather),
        "gdd_from_season_start": gdd_total,
        "gdd_required": spec["gdd_required"],
        "expected_harvest_date": harvest_date.isoformat() if harvest_date else None,
        "est_yield_kg": est_yield,
        "harvest_inferred": harvest_date is not None,
    }