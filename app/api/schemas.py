"""接口请求 / 响应模型。字段与 docs/api-contract.md 保持一致。"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class FarmCreateRequest(BaseModel):
    farmer_name: str = Field(min_length=1, max_length=32)
    farm_name: str = Field(min_length=1, max_length=64)
    region_code: str = "360703"
    lng: float = 114.76
    lat: float = 25.66
    total_mu: float = Field(gt=0, le=10000)
    crop_category: str = "柑橘"
    season_start: date


class FarmBuildResponse(BaseModel):
    farm_id: str
    plot_id: str
    batch_id: str
    monitor_rows: int
    coverage_days: int
    gdd_from_season_start: float
    gdd_required: float
    expected_harvest_date: str | None
    est_yield_kg: float
    harvest_inferred: bool
    trace_id: str
    reality: dict[str, str] = Field(
        default_factory=lambda: {"monitor": "real", "gdd": "derived", "batch": "derived"}
    )


class FarmDetailResponse(BaseModel):
    farm: dict[str, Any]
    plots: list[dict[str, Any]]
    batches: list[dict[str, Any]]
    monitor_days: int


class SupplySkuItem(BaseModel):
    id: str
    name: str
    category: str
    spec: str
    unit: str
    base_price_cent: int
    grade_std: str
    cold_chain: bool
    reality: str


class ListingBatchRequest(BaseModel):
    farm_id: str
    supply_sku_ids: list[str] = Field(min_length=1, max_length=50)
    channel: str = "community"
    mode: Literal["ai", "rule"] = "ai"


class ListingBatchItem(BaseModel):
    supply_sku_id: str
    listing_id: str | None = None
    status: str
    reason: str | None = None
    source: str | None = None


class ListingBatchResponse(BaseModel):
    trace_id: str
    generated: int
    skipped: int
    items: list[ListingBatchItem]


class QcInspectRequest(BaseModel):
    category: str
    batch_id: str | None = None
    measurements: dict[str, float]


class QcInspectResponse(BaseModel):
    trace_id: str
    category: str
    grade: str
    items: list[dict[str, Any]]
    reject_reasons: list[str]


class DailyTasksResponse(BaseModel):
    farmer_id: str
    biz_date: date
    tasks: list[dict[str, Any]]


class TraceResponse(BaseModel):
    code: str
    batch_no: str
    harvest_date: str | None
    grade: str | None
    qc_items: list[dict[str, Any]]
    logistics_status: str | None
    origin_region_name: str
    verify_count: int
    fetched_at: datetime
    # S2：扫码能看到的农事记录（最近几条，含照片）
    farm_logs: list[dict[str, Any]] = Field(default_factory=list)


# ---------------------------------------------------------------- 合规预检（底线 2、3）


class ComplianceCheckRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    farm_id: str | None = None


class ComplianceCheckResponse(BaseModel):
    passed: bool
    violations: list[dict[str, Any]] = Field(default_factory=list)
    matched_certificates: list[dict[str, Any]] = Field(default_factory=list)
    farm_id: str | None = None
    checked_at: datetime


class CertificateCreateRequest(BaseModel):
    farm_id: str
    cert_type: Literal[
        "organic", "green_food", "geographical_indication", "pesticide_free", "pollution_free", "gap"
    ]
    cert_no: str | None = Field(default=None, max_length=64)
    issuer: str | None = Field(default=None, max_length=64)
    valid_from: date | None = None
    valid_to: date
    evidence_note: str | None = Field(default=None, max_length=200)


class ListingConfirmRequest(BaseModel):
    """底线 2：价格 / 库存 / 资质宣称 / 检测结论 必须由人逐项确认。"""

    confirm: dict[str, bool] = Field(default_factory=dict)