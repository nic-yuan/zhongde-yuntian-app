"""建库与表结构契约测试。"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from app.repos import db

EXPECTED_TABLES = {
    "region",
    "new_farmer",
    "crop_variety",
    "farm",
    "plot",
    "batch",
    "monitor_daily",
    "supply_sku",
    "listing",
    "content_asset",
    "order",
    "fulfillment",
    "qc_event",
    "trace_code",
    "task",
    "decision_log",
    "certificate",
    "farm_log",
}


def test_init_db_creates_all_tables(db_path: Path) -> None:
    assert db.table_names(db_path) == EXPECTED_TABLES


def test_init_db_is_idempotent(db_path: Path) -> None:
    db.init_db(db_path)
    db.init_db(db_path)
    assert db.table_names(db_path) == EXPECTED_TABLES


def test_key_columns_exist(db_path: Path) -> None:
    expected = {
        "batch": {"batch_no", "plot_id", "grade", "reality"},
        "listing": {"price_cent", "stock", "status", "batch_id"},
        "order": {"amount_cent", "promised_at", "listing_id"},
        "qc_event": {"value", "std", "grade", "conclusion"},
        "decision_log": {"trace_id", "actor", "validation", "prompt_hash"},
    }
    with db.open_db(db_path) as conn:
        for table, columns in expected.items():
            rows = conn.execute(f'PRAGMA table_info("{table}")').fetchall()
            actual = {row["name"] for row in rows}
            missing = columns - actual
            assert not missing, f"{table} 缺列: {missing}"


def test_foreign_keys_enabled(db_path: Path) -> None:
    with db.open_db(db_path) as conn:
        assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_batch_no_unique(db_path: Path) -> None:
    sql = (
        "INSERT INTO batch (id, plot_id, batch_no, sow_date, est_yield_kg, status, reality) "
        "VALUES (:id, :plot_id, :batch_no, :sow_date, :est_yield_kg, :status, :reality)"
    )
    first = {
        "id": "b1",
        "plot_id": "p1",
        "batch_no": "B-001",
        "sow_date": "2026-03-01",
        "est_yield_kg": 1200,
        "status": "planned",
        "reality": "derived",
    }
    with db.open_db(db_path) as conn:
        conn.execute("PRAGMA foreign_keys = OFF")
        conn.execute(sql, first)
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(sql, {**first, "id": "b2"})
        conn.execute("DELETE FROM batch WHERE batch_no = 'B-001'")
        conn.execute("PRAGMA foreign_keys = ON")