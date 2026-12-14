"""建档接口：农场 → 地块 → 批次 → 监测 → 积温与采收期。"""

from __future__ import annotations

import hashlib
import sqlite3

from fastapi import APIRouter, Depends

from app.api.deps import get_conn, get_trace_id
from app.api.schemas import FarmBuildResponse, FarmCreateRequest, FarmDetailResponse
from app.core.config import ROOT_DIR
from app.core.errors import NotFound, ValidationFailed
from app.ingestion.weather_to_db import load_weather_csv
from app.services.farm_builder import FarmDraft, build_farm

router = APIRouter(prefix="/farms", tags=["farms"])

WEATHER_PATH = ROOT_DIR / "data" / "raw" / "weather_ganzhou.csv"


def _weather():
    if not WEATHER_PATH.exists():
        raise ValidationFailed(f"缺少天气数据文件：{WEATHER_PATH}，先运行 scripts/fetch_weather.py")
    return load_weather_csv(WEATHER_PATH)


def _stable_id(prefix: str, *parts: str) -> str:
    """稳定短 ID：同名主体重复提交得到同一 ID，不使用中文姓名直接拼路径。"""
    digest = hashlib.sha1("|".join(parts).encode("utf-8")).hexdigest()[:8]
    return f"{prefix}_{digest}"


@router.post("", response_model=FarmBuildResponse)
def create_farm(
    payload: FarmCreateRequest,
    conn: sqlite3.Connection = Depends(get_conn),
    trace_id: str = Depends(get_trace_id),
) -> FarmBuildResponse:
    weather = _weather()
    draft = FarmDraft(
        farmer_id=_stable_id("farmer", payload.farmer_name),
        farmer_name=payload.farmer_name,
        farm_id=_stable_id("farm", payload.farmer_name, payload.farm_name),
        farm_name=payload.farm_name,
        region_code=payload.region_code,
        lng=payload.lng,
        lat=payload.lat,
        total_mu=payload.total_mu,
        crop_category=payload.crop_category,
        season_start=payload.season_start,
    )
    try:
        summary = build_farm(conn, draft, weather)
    except ValueError as exc:
        raise ValidationFailed(str(exc)) from exc
    return FarmBuildResponse(**summary, trace_id=trace_id)


@router.get("")
def list_farms(conn: sqlite3.Connection = Depends(get_conn)) -> list[dict]:
    rows = conn.execute(
        """
        SELECT f.*, nf.name AS farmer_name
        FROM farm f LEFT JOIN new_farmer nf ON nf.id = f.farmer_id
        ORDER BY f.created_at DESC
        """
    ).fetchall()
    return [dict(row) for row in rows]


@router.get("/{farm_id}", response_model=FarmDetailResponse)
def get_farm(farm_id: str, conn: sqlite3.Connection = Depends(get_conn)) -> FarmDetailResponse:
    farm = conn.execute("SELECT * FROM farm WHERE id = ?", (farm_id,)).fetchone()
    if farm is None:
        raise NotFound(f"农场不存在: {farm_id}")
    plots = conn.execute("SELECT * FROM plot WHERE farm_id = ?", (farm_id,)).fetchall()
    plot_ids = [row["id"] for row in plots]
    batches = []
    monitor_days = 0
    if plot_ids:
        marks = ",".join("?" for _ in plot_ids)
        batches = conn.execute(
            f"SELECT * FROM batch WHERE plot_id IN ({marks})", tuple(plot_ids)
        ).fetchall()
        monitor_days = conn.execute(
            f"SELECT COUNT(*) AS n FROM monitor_daily WHERE plot_id IN ({marks})",
            tuple(plot_ids),
        ).fetchone()["n"]
    return FarmDetailResponse(
        farm=dict(farm),
        plots=[dict(row) for row in plots],
        batches=[dict(row) for row in batches],
        monitor_days=int(monitor_days),
    )