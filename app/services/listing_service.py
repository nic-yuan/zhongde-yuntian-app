"""批量上架服务：品控等级 → 槽位 → 文案（ai/rule）→ 定价 → 落库。"""

from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime, timezone

from app.ai.gateway import LLMClient
from app.ai.listing_writer import compose_listing_copy
from app.core.errors import AIGuardRejected, AINotAvailable, ValidationFailed
from app.domain.rules import CHANNEL_COEF, GRADE_COEF
from app.repos.base import dumps
from app.services.gdd import daily_gdd
from app.services.listing_engine import build_slots, render_selling_points


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _latest_batch(conn: sqlite3.Connection, farm_id: str) -> dict | None:
    row = conn.execute(
        """
        SELECT b.* FROM batch b JOIN plot p ON p.id = b.plot_id
        WHERE p.farm_id = ? ORDER BY b.sow_date DESC LIMIT 1
        """,
        (farm_id,),
    ).fetchone()
    return dict(row) if row else None


def _measurements(conn: sqlite3.Connection, batch_id: str) -> dict[str, float]:
    rows = conn.execute(
        "SELECT item, value FROM qc_event WHERE batch_id = ? AND type = 'outgoing' ORDER BY created_at, id",
        (batch_id,),
    ).fetchall()
    return {row["item"]: float(row["value"]) for row in rows}


def _season_gdd(conn: sqlite3.Connection, plot_id: str, season_start: str, harvest_date: str | None) -> float | None:
    sql = "SELECT temp_max_c, temp_min_c FROM monitor_daily WHERE plot_id = ?"
    params: list[object] = [plot_id]
    if season_start:
        sql += " AND obs_date >= ?"
        params.append(season_start)
    if harvest_date:
        sql += " AND obs_date <= ?"
        params.append(harvest_date)
    sql += " ORDER BY obs_date"

    rows = conn.execute(sql, tuple(params)).fetchall()
    if not rows:
        return None

    total = 0.0
    for row in rows:
        total = round(total + daily_gdd(float(row["temp_max_c"]), float(row["temp_min_c"]), 10.0), 2)
    return total


def generate_listings(
    conn: sqlite3.Connection,
    *,
    farm_id: str,
    supply_sku_ids: list[str],
    channel: str,
    mode: str,
    trace_id: str,
    client: LLMClient | None = None,
) -> dict:
    if channel not in CHANNEL_COEF:
        raise ValidationFailed(f"未登记的渠道: {channel}")

    batch = _latest_batch(conn, farm_id)
    if batch is None:
        raise ValidationFailed(f"农场没有批次: {farm_id}")

    plot = conn.execute(
        """
        SELECT p.*, cv.category AS variety_category
        FROM plot p JOIN crop_variety cv ON cv.id = p.crop_variety_id
        WHERE p.id = ?
        """,
        (batch["plot_id"],),
    ).fetchone()
    measurements = _measurements(conn, batch["id"])
    gdd = _season_gdd(conn, batch["plot_id"], plot["plant_date"] or plot["expected_harvest_date"] or "", batch["harvest_date"])

    items: list[dict] = []
    generated = 0
    skipped = 0

    for sku_id in supply_sku_ids:
        sku = conn.execute("SELECT * FROM supply_sku WHERE id = ?", (sku_id,)).fetchone()
        if sku is None:
            items.append({"supply_sku_id": sku_id, "status": "skipped", "reason": "供给库无此 SKU"})
            skipped += 1
            continue

        if sku["category"] != plot["variety_category"]:
            items.append(
                {
                    "supply_sku_id": sku_id,
                    "status": "skipped",
                    "reason": f"品类不匹配：农场为{plot['variety_category']}，商品为{sku['category']}",
                }
            )
            skipped += 1
            continue

        grade = batch.get("grade")
        if not grade:
            items.append(
                {
                    "supply_sku_id": sku_id,
                    "status": "skipped",
                    "reason": "批次尚无品控等级，先完成品控再上架",
                }
            )
            skipped += 1
            continue

        idem_key = f"{farm_id}:{batch['id']}:{sku_id}"
        existing = conn.execute("SELECT id FROM listing WHERE idem_key = ?", (idem_key,)).fetchone()
        if existing is not None:
            items.append(
                {
                    "supply_sku_id": sku_id,
                    "listing_id": existing["id"],
                    "status": "skipped",
                    "reason": "该批次此规格已上架",
                }
            )
            skipped += 1
            continue

        slots = build_slots(
            batch_no=batch["batch_no"],
            harvest_date=batch["harvest_date"],
            grade=grade,
            gdd=gdd,
            measurements=measurements,
        )
        facts = render_selling_points(slots)

        if mode == "rule":
            text = "；".join(facts) + "。"
            source = "rule"
        else:
            if client is None:
                items.append({"supply_sku_id": sku_id, "status": "skipped", "reason": "AI 未配置"})
                skipped += 1
                continue
            try:
                copy = compose_listing_copy(slots, client, trace_id=f"{trace_id}-{sku_id}")
            except (AINotAvailable, AIGuardRejected, ValidationFailed) as exc:
                items.append(
                    {
                        "supply_sku_id": sku_id,
                        "status": "skipped",
                        "reason": f"{type(exc).__name__}: {getattr(exc, 'detail', str(exc))}",
                    }
                )
                skipped += 1
                continue
            text = copy.text
            source = "ai"

        price_cent = round(
            float(sku["base_price_cent"]) * GRADE_COEF.get(grade, 1.0) * CHANNEL_COEF[channel]
        )
        listing_id = f"lst_{uuid.uuid4().hex[:10]}"
        content_id = f"cnt_{uuid.uuid4().hex[:10]}"
        now = _now()

        conn.execute(
            """
            INSERT INTO listing
                (id, farm_id, batch_id, supply_sku_id, title, price_cent, stock, status, idem_key, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                listing_id,
                farm_id,
                batch["id"],
                sku_id,
                f"{sku['name']} {sku['spec']}",
                price_cent,
                int(100),
                "generated",
                idem_key,
                now,
            ),
        )
        conn.execute(
            """
            INSERT INTO content_asset
                (id, farm_id, listing_id, type, body_json, slot_refs_json, ai_trace_id, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                content_id,
                farm_id,
                listing_id,
                "detail",
                dumps({"text": text, "points": facts, "source": source}),
                dumps(slots),
                trace_id if source == "ai" else None,
                "generated",
                now,
            ),
        )

        items.append(
            {"supply_sku_id": sku_id, "listing_id": listing_id, "status": "generated", "source": source}
        )
        generated += 1

    conn.execute(
        """
        INSERT INTO decision_log
            (id, trace_id, actor, intent, inputs_json, outputs_json, model, prompt_hash, validation, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            f"log_{uuid.uuid4().hex[:10]}",
            trace_id,
            "ai" if mode == "ai" else "rule",
            "listing.batch",
            dumps({"farm_id": farm_id, "sku_count": len(supply_sku_ids), "mode": mode}),
            dumps({"generated": generated, "skipped": skipped}),
            None,
            None,
            "pass" if generated else "fail",
            _now(),
        ),
    )

    return {"trace_id": trace_id, "generated": generated, "skipped": skipped, "items": items}