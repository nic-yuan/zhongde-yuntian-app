"""溯源码接口：只返回白名单字段，不暴露地块坐标与农户联系方式。

检测项按 item 取最新一条，避免重复品控导致溯源页出现重复行。
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from app.api.deps import get_conn
from app.api.farm_logs import recent_logs_for_batch
from app.api.schemas import TraceResponse
from app.core.errors import NotFound

router = APIRouter(tags=["trace"])


@router.get("/trace/{code}", response_model=TraceResponse)
def get_trace(code: str, conn: sqlite3.Connection = Depends(get_conn)) -> TraceResponse:
    record = conn.execute("SELECT * FROM trace_code WHERE code = ?", (code,)).fetchone()
    if record is None:
        raise NotFound(f"溯源码不存在: {code}")

    batch = conn.execute("SELECT * FROM batch WHERE id = ?", (record["batch_id"],)).fetchone()
    plot = conn.execute("SELECT * FROM plot WHERE id = ?", (batch["plot_id"],)).fetchone()
    farm = conn.execute("SELECT * FROM farm WHERE id = ?", (plot["farm_id"],)).fetchone()
    region = conn.execute("SELECT name FROM region WHERE code = ?", (farm["region_code"],)).fetchone()

    rows = conn.execute(
        """
        SELECT item, value, std, grade, created_at
        FROM qc_event
        WHERE batch_id = ? AND type = 'outgoing'
        ORDER BY created_at DESC, id DESC
        """,
        (batch["id"],),
    ).fetchall()

    latest: dict[str, dict] = {}
    for row in rows:
        if row["item"] not in latest:
            latest[row["item"]] = {
                "item": row["item"],
                "value": row["value"],
                "std": row["std"],
                "grade": row["grade"],
            }
    qc_items = [latest[key] for key in sorted(latest)]

    logistics_status = None
    if record["fulfillment_id"]:
        fulfillment = conn.execute(
            "SELECT status FROM fulfillment WHERE id = ?", (record["fulfillment_id"],)
        ).fetchone()
        logistics_status = fulfillment["status"] if fulfillment else None

    conn.execute(
        "UPDATE trace_code SET verify_count = verify_count + 1 WHERE code = ?", (code,)
    )

    # S2：扫码能看到这块地最近做过什么（施肥/打药/灌溉 + 照片）
    logs = recent_logs_for_batch(conn, batch["id"], limit=5)

    return TraceResponse(
        code=code,
        batch_no=batch["batch_no"],
        harvest_date=batch["harvest_date"],
        grade=batch["grade"],
        qc_items=qc_items,
        logistics_status=logistics_status,
        origin_region_name=region["name"] if region else "演示区县",
        verify_count=int(record["verify_count"]) + 1,
        fetched_at=datetime.now(timezone.utc),
        farm_logs=logs,
    )