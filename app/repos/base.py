"""极简仓储基类。

W1 只提供 JSON 序列化与通用查询；具体表仓储在 W3 按需扩展。
"""

from __future__ import annotations

import json
import sqlite3
from typing import Any, Iterable

JSON_SUFFIX = "_json"


def dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def loads(raw: str | bytes | None, default: Any) -> Any:
    if raw is None:
        return default
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8")
    return json.loads(raw)


def encode_row(data: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in data.items():
        if key.endswith(JSON_SUFFIX) and not isinstance(value, (str, bytes)):
            out[key] = dumps(value)
        elif hasattr(value, "value") and not isinstance(value, (str, bytes)):
            out[key] = value.value
        else:
            out[key] = value
    return out


def insert(conn: sqlite3.Connection, table: str, data: dict[str, Any]) -> None:
    row = encode_row(data)
    cols = ", ".join(f'"{k}"' for k in row)
    marks = ", ".join("?" for _ in row)
    conn.execute(f'INSERT INTO "{table}" ({cols}) VALUES ({marks})', tuple(row.values()))


def insert_many(conn: sqlite3.Connection, table: str, rows: Iterable[dict[str, Any]]) -> None:
    for row in rows:
        insert(conn, table, row)


def get(conn: sqlite3.Connection, table: str, pk: str, pk_col: str = "id") -> dict[str, Any] | None:
    row = conn.execute(f'SELECT * FROM "{table}" WHERE "{pk_col}" = ?', (pk,)).fetchone()
    return dict(row) if row else None


def all_rows(
    conn: sqlite3.Connection, table: str, where: str = "", params: tuple[Any, ...] = ()
) -> list[dict[str, Any]]:
    sql = f'SELECT * FROM "{table}"'
    if where:
        sql += f" WHERE {where}"
    return [dict(row) for row in conn.execute(sql, params).fetchall()]


def count(conn: sqlite3.Connection, table: str) -> int:
    return int(conn.execute(f'SELECT COUNT(*) AS n FROM "{table}"').fetchone()["n"])