"""决策日志回放接口。"""

from __future__ import annotations

import sqlite3
from typing import Any

from fastapi import APIRouter, Depends

from app.api.deps import get_conn
from app.repos.base import loads

router = APIRouter(prefix="/logs", tags=["logs"])


@router.get("/{trace_id}")
def get_logs(trace_id: str, conn: sqlite3.Connection = Depends(get_conn)) -> dict[str, Any]:
    rows = conn.execute(
        "SELECT * FROM decision_log WHERE trace_id = ? ORDER BY created_at", (trace_id,)
    ).fetchall()
    return {
        "trace_id": trace_id,
        "count": len(rows),
        "entries": [
            {
                "id": row["id"],
                "actor": row["actor"],
                "intent": row["intent"],
                "inputs": loads(row["inputs_json"], {}),
                "outputs": loads(row["outputs_json"], {}),
                "model": row["model"],
                "validation": row["validation"],
                "created_at": row["created_at"],
            }
            for row in rows
        ],
    }