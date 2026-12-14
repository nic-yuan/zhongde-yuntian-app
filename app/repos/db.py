"""SQLite 连接、建库与事务。"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from app.core.config import get_settings

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def _ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def connect(db_path: Path | None = None) -> sqlite3.Connection:
    """每请求一个连接；FastAPI 的同步依赖与端点在同一个连接上可能跨线程，故关闭线程校验。"""
    path = db_path or get_settings().db_path
    _ensure_parent(Path(path))
    conn = sqlite3.connect(
        str(path),
        timeout=10.0,
        isolation_level=None,
        check_same_thread=False,
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: Path | None = None) -> Path:
    path = Path(db_path or get_settings().db_path)
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    with open_db(path) as conn:
        conn.executescript(schema)
        _migrate(conn)
    return path


def _migrate(conn: sqlite3.Connection) -> None:
    """兼容旧库：补幂等键列、唯一索引，以及合规预检需要的证书表与确认列。"""
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(listing)")}
    if "idem_key" not in columns:
        conn.execute("ALTER TABLE listing ADD COLUMN idem_key TEXT")
    # 底线 2：四条人工确认（价格/库存/资质宣称/检测结论）
    if "confirm_json" not in columns:
        conn.execute("ALTER TABLE listing ADD COLUMN confirm_json TEXT")
    # 最近一次合规预检结果，供列表页直接展示
    if "compliance_json" not in columns:
        conn.execute("ALTER TABLE listing ADD COLUMN compliance_json TEXT")
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_listing_idem ON listing(idem_key) WHERE idem_key IS NOT NULL"
    )

    # 底线 3：资质证书。没有有效证书，相关说法一律在提交前拦住。
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS certificate (
            id            TEXT PRIMARY KEY,
            farm_id       TEXT NOT NULL,
            cert_type     TEXT NOT NULL,
            cert_no       TEXT,
            issuer        TEXT,
            valid_from    TEXT,
            valid_to      TEXT NOT NULL,
            status        TEXT NOT NULL DEFAULT 'valid',
            evidence_note TEXT,
            reality       TEXT NOT NULL DEFAULT 'simulated',
            created_at    TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (farm_id) REFERENCES farm(id) ON DELETE CASCADE
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_cert_farm ON certificate(farm_id, cert_type)"
    )

    # S2 农事记录：施肥/打药/灌溉都要能"拍张照+说一句话"记下来，并进溯源页。
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS farm_log (
            id          TEXT PRIMARY KEY,
            farm_id     TEXT NOT NULL,
            batch_id    TEXT,
            log_type    TEXT NOT NULL,
            note        TEXT,
            photo_path  TEXT,
            occurred_at TEXT NOT NULL,
            actor       TEXT,
            created_at  TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (farm_id) REFERENCES farm(id) ON DELETE CASCADE
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_farm_log ON farm_log(farm_id, occurred_at DESC)"
    )


@contextmanager
def open_db(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """保证连接关闭。Windows 下不关闭会锁住临时库文件。"""
    conn = connect(db_path)
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def transaction(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    conn = connect(db_path)
    try:
        conn.execute("BEGIN")
        yield conn
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def table_names(db_path: Path | None = None) -> set[str]:
    with open_db(db_path) as conn:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
    return {row["name"] for row in rows}