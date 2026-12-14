"""上架接口：批量生成、详情、发布。"""

from __future__ import annotations

import sqlite3
from typing import Any

from fastapi import APIRouter, Depends

from app.ai.gateway import get_client
from app.api.deps import get_conn, get_trace_id
from app.api.schemas import ListingBatchRequest, ListingBatchResponse, ListingConfirmRequest
from app.core.errors import ComplianceRejected, NotFound, ValidationFailed
from app.domain.compliance import check_text, missing_confirmations
from app.repos.base import dumps, loads
from app.services.listing_service import generate_listings

router = APIRouter(prefix="/listings", tags=["listings"])


def _compliance_text(listing: dict[str, Any], body: dict[str, Any]) -> str:
    """参与预检的文案 = 标题 + 正文 + 卖点。三处都可能出现违规说法。"""
    parts = [listing.get("title") or "", body.get("text") or ""]
    parts.extend(body.get("points") or [])
    return " ".join(part for part in parts if part)


def _certificates(conn: sqlite3.Connection, farm_id: str) -> list[dict]:
    rows = conn.execute("SELECT * FROM certificate WHERE farm_id = ?", (farm_id,)).fetchall()
    return [dict(row) for row in rows]


@router.post("/batch", response_model=ListingBatchResponse)
def batch_generate(
    payload: ListingBatchRequest,
    conn: sqlite3.Connection = Depends(get_conn),
    trace_id: str = Depends(get_trace_id),
) -> ListingBatchResponse:
    client = get_client() if payload.mode == "ai" else None
    result = generate_listings(
        conn,
        farm_id=payload.farm_id,
        supply_sku_ids=payload.supply_sku_ids,
        channel=payload.channel,
        mode=payload.mode,
        trace_id=trace_id,
        client=client,
    )

    # 生成后立刻跑一次合规预检，把结果落到 listing.compliance_json：
    # 这样列表页能提前看到「哪条文案过不了」，而不是等点上架才被拦。
    certificates = _certificates(conn, payload.farm_id)
    for item in result["items"]:
        listing_id = item.get("listing_id")
        if not listing_id:
            continue
        listing = conn.execute("SELECT * FROM listing WHERE id = ?", (listing_id,)).fetchone()
        if listing is None:
            continue
        content = conn.execute(
            "SELECT * FROM content_asset WHERE listing_id = ? ORDER BY created_at DESC LIMIT 1",
            (listing_id,),
        ).fetchone()
        body = loads(content["body_json"], {}) if content else {}
        outcome = check_text(_compliance_text(dict(listing), body), certificates)
        conn.execute(
            "UPDATE listing SET compliance_json = ? WHERE id = ?",
            (dumps(outcome.as_dict()), listing_id),
        )

    return ListingBatchResponse(**result)


@router.get("")
def list_listings(
    farm_id: str | None = None,
    conn: sqlite3.Connection = Depends(get_conn),
) -> list[dict[str, Any]]:
    if farm_id:
        rows = conn.execute(
            "SELECT * FROM listing WHERE farm_id = ? ORDER BY created_at DESC", (farm_id,)
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM listing ORDER BY created_at DESC").fetchall()
    return [dict(row) for row in rows]


@router.get("/{listing_id}")
def get_listing(
    listing_id: str,
    conn: sqlite3.Connection = Depends(get_conn),
) -> dict[str, Any]:
    listing = conn.execute("SELECT * FROM listing WHERE id = ?", (listing_id,)).fetchone()
    if listing is None:
        raise NotFound(f"商品不存在: {listing_id}")
    content = conn.execute(
        "SELECT * FROM content_asset WHERE listing_id = ? ORDER BY created_at DESC LIMIT 1",
        (listing_id,),
    ).fetchone()
    body = loads(content["body_json"], {}) if content else {}
    slots = loads(content["slot_refs_json"], {}) if content else {}
    return {
        "listing": dict(listing),
        "content": {
            "id": content["id"],
            "type": content["type"],
            "text": body.get("text", ""),
            "points": body.get("points", []),
            "source": body.get("source", "unknown"),
            "ai_trace_id": content["ai_trace_id"],
        },
        "slots": slots,
    }


@router.post("/{listing_id}/publish")
def publish_listing(
    listing_id: str,
    payload: ListingConfirmRequest | None = None,
    conn: sqlite3.Connection = Depends(get_conn),
) -> dict[str, Any]:
    """上架 = 提交。必须同时过两关：

    1. 合规预检（底线 3）：绝对化/功效/无证书的资质说法一律拦住
    2. 四项人工确认（底线 2）：价格 / 库存 / 资质宣称 / 检测结论
    """
    listing = conn.execute("SELECT * FROM listing WHERE id = ?", (listing_id,)).fetchone()
    if listing is None:
        raise NotFound(f"商品不存在: {listing_id}")
    if listing["status"] == "published":
        return {"listing_id": listing_id, "status": "published", "changed": False}
    if int(listing["stock"]) <= 0:
        raise ValidationFailed("库存为 0，不能上架")

    content = conn.execute(
        "SELECT * FROM content_asset WHERE listing_id = ? ORDER BY created_at DESC LIMIT 1",
        (listing_id,),
    ).fetchone()
    body = loads(content["body_json"], {}) if content else {}
    text = _compliance_text(dict(listing), body)

    outcome = check_text(text, _certificates(conn, listing["farm_id"]))
    confirm = (payload.confirm if payload else {}) or {}
    violations = [v.as_dict() for v in outcome.violations]
    violations.extend(v.as_dict() for v in missing_confirmations(confirm))

    if violations:
        raise ComplianceRejected(
            "合规预检未通过，禁止上架",
            detail={
                "listing_id": listing_id,
                "violations": violations,
                "matched_certificates": outcome.matched_certificates,
                "checked_text": text[:400],
            },
        )

    conn.execute(
        "UPDATE listing SET status = 'published', confirm_json = ?, compliance_json = ? WHERE id = ?",
        (
            dumps(confirm),
            dumps({"passed": True, "matched_certificates": outcome.matched_certificates}),
            listing_id,
        ),
    )
    return {
        "listing_id": listing_id,
        "status": "published",
        "changed": True,
        "conformed": confirm,
        "matched_certificates": outcome.matched_certificates,
    }