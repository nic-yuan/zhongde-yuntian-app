"""建档链路测试：不依赖真实天气 CSV，用合成序列验证确定性与边界。"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from app.ingestion.weather_to_db import WeatherRow
from app.repos.db import init_db, open_db, transaction
from app.services.farm_builder import FarmDraft, build_farm


def make_weather(days: int, start: date = date(2025, 3, 1)) -> list[WeatherRow]:
    return [WeatherRow(start + timedelta(days=index), 20.0, 10.0) for index in range(days)]


def make_draft(season_start: date = date(2025, 3, 1)) -> FarmDraft:
    return FarmDraft(
        farmer_id="farmer_test",
        farmer_name="测试农户",
        farm_id="farm_test",
        farm_name="测试农场",
        region_code="360703",
        lng=114.76,
        lat=25.66,
        total_mu=4.0,
        crop_category="柑橘",
        season_start=season_start,
    )


def test_build_farm_writes_all_entities(tmp_path: Path) -> None:
    db_path = tmp_path / "t.db"
    init_db(db_path)
    with transaction(db_path) as conn:
        summary = build_farm(conn, make_draft(), make_weather(30))

    assert summary["monitor_rows"] == 30
    with open_db(db_path) as conn:
        assert conn.execute("SELECT COUNT(*) FROM farm").fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM plot").fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM batch").fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM monitor_daily").fetchone()[0] == 30


def test_missing_weather_fields_are_null_not_zero(tmp_path: Path) -> None:
    db_path = tmp_path / "t.db"
    init_db(db_path)
    with transaction(db_path) as conn:
        build_farm(conn, make_draft(), make_weather(5))
    with open_db(db_path) as conn:
        row = conn.execute("SELECT precip_mm, solar_mj FROM monitor_daily LIMIT 1").fetchone()
    assert row["precip_mm"] is None
    assert row["solar_mj"] is None


def test_harvest_inferred_when_gdd_reached(tmp_path: Path) -> None:
    db_path = tmp_path / "t.db"
    init_db(db_path)
    with transaction(db_path) as conn:
        summary = build_farm(conn, make_draft(), make_weather(1000))

    assert summary["harvest_inferred"] is True
    assert summary["expected_harvest_date"] is not None
    assert summary["gdd_from_season_start"] >= summary["gdd_required"]


def test_harvest_absent_when_data_insufficient(tmp_path: Path) -> None:
    db_path = tmp_path / "t.db"
    init_db(db_path)
    with transaction(db_path) as conn:
        summary = build_farm(conn, make_draft(), make_weather(10))

    assert summary["harvest_inferred"] is False
    assert summary["expected_harvest_date"] is None
    with open_db(db_path) as conn:
        status = conn.execute("SELECT status FROM batch").fetchone()["status"]
    assert status == "growing"


def test_build_farm_is_idempotent(tmp_path: Path) -> None:
    db_path = tmp_path / "t.db"
    init_db(db_path)
    weather = make_weather(20)
    with transaction(db_path) as conn:
        build_farm(conn, make_draft(), weather)
    with transaction(db_path) as conn:
        build_farm(conn, make_draft(), weather)
    with open_db(db_path) as conn:
        assert conn.execute("SELECT COUNT(*) FROM monitor_daily").fetchone()[0] == 20
        assert conn.execute("SELECT COUNT(*) FROM farm").fetchone()[0] == 1