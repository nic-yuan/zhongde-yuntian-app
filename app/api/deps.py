"""API 依赖：每请求一个 SQLite 连接，用完即关。"""

from __future__ import annotations

import sqlite3
from typing import Iterator

from fastapi import Depends, Request

from app.repos.db import connect


def get_conn() -> Iterator[sqlite3.Connection]:
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()


def get_trace_id(request: Request) -> str:
    return getattr(request.state, "trace_id", "")


Conn = Depends(get_conn)
Trace = Depends(get_trace_id)