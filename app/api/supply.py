"""供给库接口。"""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends

from app.api.deps import get_conn
from app.api.schemas import SupplySkuItem

router = APIRouter(tags=["supply"])


@router.get("/supply-skus", response_model=list[SupplySkuItem])
def list_supply_skus(
    category: str | None = None,
    conn: sqlite3.Connection = Depends(get_conn),
) -> list[SupplySkuItem]:
    if category:
        rows = conn.execute(
            "SELECT * FROM supply_sku WHERE category = ? ORDER BY name, spec", (category,)
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM supply_sku ORDER BY name, spec").fetchall()

    return [
        SupplySkuItem(
            id=row["id"],
            name=row["name"],
            category=row["category"],
            spec=row["spec"],
            unit=row["unit"],
            base_price_cent=int(row["base_price_cent"]),
            grade_std=row["grade_std"],
            cold_chain=bool(row["cold_chain"]),
            reality=row["reality"],
        )
        for row in rows
    ]