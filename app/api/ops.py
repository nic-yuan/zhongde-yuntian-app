"""履约、品控与售后接口。"""

from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends

from app.api.deps import get_conn, get_trace_id
from app.api.schemas import QcInspectRequest, QcInspectResponse
from app.core.errors import NotFound, ValidationFailed
from app.services.fulfillment_ops import diagnose_after_sale
from app.services.qc_grading import grade_batch

router = APIRouter(prefix="/ops", tags=["ops"])


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@router.post("/qc/inspect", response_model=QcInspectResponse)
def qc_inspect(
    payload: QcInspectRequest,
    conn: sqlite3.Connection = Depends(get_conn),
    trace_id: str = Depends(get_trace_id),
) -> QcInspectResponse:
    try:
        result = grade_batch(payload.category, payload.measurements)
    except ValueError as exc:
        raise ValidationFailed(str(exc)) from exc

    now = _now()
    for item in result.items:
        conn.execute(
            """
            INSERT INTO qc_event (id, batch_id, order_id, type, item, value, std, grade, conclusion, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                f"qc_{uuid.uuid4().hex[:10]}",
                payload.batch_id,
                None,
                "outgoing",
                item.item,
                item.value,
                item.std,
                item.grade.value,
                None,
                now,
            ),
        )

    if payload.batch_id:
        if result.grade.value == "reject":
            conn.execute(
                "UPDATE batch SET grade = ?, status = 'rejected' WHERE id = ?",
                (result.grade.value, payload.batch_id),
            )
        else:
            conn.execute(
                "UPDATE batch SET grade = ? WHERE id = ?",
                (result.grade.value, payload.batch_id),
            )
        if result.grade.value != "reject":
            code = f"TR-{uuid.uuid4().hex[:10].upper()}"
            conn.execute(
                "INSERT OR REPLACE INTO trace_code (code, batch_id, qc_ids_json, fulfillment_id, verify_count, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (code, payload.batch_id, "[]", None, 0, now),
            )

    return QcInspectResponse(
        trace_id=trace_id,
        category=result.category,
        grade=result.grade.value,
        items=[
            {"item": item.item, "value": item.value, "grade": item.grade.value, "std": item.std}
            for item in result.items
        ],
        reject_reasons=result.reject_reasons,
    )


@router.get("/orders")
def list_orders(conn: sqlite3.Connection = Depends(get_conn)) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT o.*, f.status AS fulfillment_status, f.delay_reason, f.arrive_at, f.carrier
        FROM "order" o LEFT JOIN fulfillment f ON f.order_id = o.id
        ORDER BY o.created_at DESC
        """
    ).fetchall()
    return [dict(row) for row in rows]


@router.get("/board")
def board(conn: sqlite3.Connection = Depends(get_conn)) -> dict[str, Any]:
    def count(sql: str, params: tuple = ()) -> int:
        return int(conn.execute(sql, params).fetchone()[0])

    return {
        "orders_total": count('SELECT COUNT(*) FROM "order"'),
        "orders_in_flight": count(
            'SELECT COUNT(*) FROM "order" WHERE status IN (?, ?, ?)', ("paid", "picking", "shipped")
        ),
        "pending_pick": count("SELECT COUNT(*) FROM fulfillment WHERE status = 'pending'"),
        "delayed": count("SELECT COUNT(*) FROM fulfillment WHERE status = 'delayed'"),
        "after_sales": count('SELECT COUNT(*) FROM "order" WHERE status = \'after_sale\''),
        "qc_events": count("SELECT COUNT(*) FROM qc_event"),
        "listings_published": count("SELECT COUNT(*) FROM listing WHERE status = 'published'"),
    }


@router.post("/after-sales/{order_id}/diagnose")
def diagnose(
    order_id: str,
    conn: sqlite3.Connection = Depends(get_conn),
    trace_id: str = Depends(get_trace_id),
) -> dict[str, Any]:
    order = conn.execute('SELECT * FROM "order" WHERE id = ?', (order_id,)).fetchone()
    if order is None:
        raise NotFound(f"订单不存在: {order_id}")

    fulfillment = conn.execute(
        "SELECT * FROM fulfillment WHERE order_id = ? ORDER BY id DESC LIMIT 1", (order_id,)
    ).fetchone()

    listing = conn.execute("SELECT * FROM listing WHERE id = ?", (order["listing_id"],)).fetchone()
    batch = None
    if listing is not None:
        batch = conn.execute("SELECT * FROM batch WHERE id = ?", (listing["batch_id"],)).fetchone()

    delayed = bool(fulfillment and fulfillment["status"] == "delayed")
    qc_grade = None
    if batch is not None and batch["grade"]:
        from app.domain.enums import Grade

        qc_grade = Grade(batch["grade"])

    result = diagnose_after_sale(qc_grade=qc_grade, delayed=delayed)

    return {
        "trace_id": trace_id,
        "order_id": order_id,
        "conclusion": result.conclusion.value,
        "reasons": result.reasons,
        "evidence": {
            "delayed": delayed,
            "qc_grade": qc_grade.value if qc_grade else None,
            "status": order["status"],
        },
    }