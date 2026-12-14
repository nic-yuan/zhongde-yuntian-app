"""对象模型（16 张表）。

约定：
- 金额字段统一 `*_cent: int`；重量统一 `*_g: int`（本阶段产量用 kg，命名保留 `_kg`）。
- 所有持久化日期用 `date`，时间戳用 `datetime`。
- JSON 结构字段类型为 dict / list，落库时序列化为 TEXT。
- 真实性字段 `reality` 必须填，用于界面标注。
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import (
    Actor,
    AfterSaleConclusion,
    BatchStatus,
    ContentType,
    DataReality,
    DelayReason,
    FarmStatus,
    FulfillmentStatus,
    Grade,
    ListingStatus,
    OrderStatus,
    QCType,
    SiteStatus,
    TaskType,
    ValidationResult,
)


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")


# ---------------------------------------------------------------- 基础主数据
class Region(ORMModel):
    code: str
    name: str
    level: int = Field(ge=1, le=4, description="1省 2市 3县 4村")
    parent_code: str | None = None


class NewFarmer(ORMModel):
    id: str
    name: str
    phone_masked: str
    village_code: str
    level: int = 1
    status: str = "active"
    created_at: datetime


class CropVariety(ORMModel):
    id: str
    name: str
    category: str
    cycle_days: int
    gdd_required: float
    grade_rules_json: dict[str, Any] = Field(default_factory=dict)
    point_rules_json: list[dict[str, Any]] = Field(default_factory=list)
    reality: DataReality = DataReality.REAL


# ---------------------------------------------------------------- 农场与批次
class Farm(ORMModel):
    id: str
    farmer_id: str
    name: str
    region_code: str
    lng: float
    lat: float
    total_mu: float
    intro: str | None = None
    template_id: str | None = None
    site_status: SiteStatus = SiteStatus.DRAFT
    status: FarmStatus = FarmStatus.DRAFT
    created_at: datetime


class Plot(ORMModel):
    id: str
    farm_id: str
    name: str
    crop_variety_id: str
    area_mu: float
    lng: float
    lat: float
    plant_date: date | None = None
    expected_harvest_date: date | None = None


class Batch(ORMModel):
    id: str
    plot_id: str
    batch_no: str
    sow_date: date
    harvest_date: date | None = None
    est_yield_kg: float = 0.0
    actual_yield_kg: float | None = None
    grade: Grade | None = None
    status: BatchStatus = BatchStatus.PLANNED
    reality: DataReality = DataReality.DERIVED


class MonitorDaily(ORMModel):
    id: str
    plot_id: str
    obs_date: date
    temp_avg_c: float
    temp_max_c: float
    temp_min_c: float
    precip_mm: float | None = None
    solar_mj: float | None = None
    gdd: float
    soil_ph: float | None = None
    soil_oc: float | None = None
    reality: DataReality = DataReality.REAL


# ---------------------------------------------------------------- 供应链与商品
class SupplySku(ORMModel):
    id: str
    name: str
    category: str
    spec: str
    unit: str
    origin_region: str
    base_price_cent: int = Field(ge=0)
    grade_std: str
    shelf_life_days: int
    cold_chain: bool = False
    reality: DataReality = DataReality.REAL


class Listing(ORMModel):
    id: str
    farm_id: str
    batch_id: str
    supply_sku_id: str
    title: str
    price_cent: int = Field(ge=0)
    stock: int = Field(ge=0)
    status: ListingStatus = ListingStatus.DRAFT
    created_at: datetime


class ContentAsset(ORMModel):
    id: str
    farm_id: str | None = None
    listing_id: str | None = None
    type: ContentType
    body_json: dict[str, Any] = Field(default_factory=dict)
    slot_refs_json: dict[str, Any] = Field(default_factory=dict)
    ai_trace_id: str | None = None
    status: str = "draft"
    created_at: datetime


# ---------------------------------------------------------------- 订单与履约
class Order(ORMModel):
    id: str
    listing_id: str
    buyer_masked: str
    qty: int = Field(ge=1)
    amount_cent: int = Field(ge=0)
    status: OrderStatus = OrderStatus.CREATED
    promised_at: datetime
    created_at: datetime


class Fulfillment(ORMModel):
    id: str
    order_id: str
    warehouse: str
    carrier: str | None = None
    pick_at: datetime | None = None
    ship_at: datetime | None = None
    arrive_at: datetime | None = None
    delay_reason: DelayReason = DelayReason.NONE
    status: FulfillmentStatus = FulfillmentStatus.PENDING


class QCEvent(ORMModel):
    id: str
    batch_id: str | None = None
    order_id: str | None = None
    type: QCType
    item: str
    value: float
    std: str
    grade: Grade | None = None
    conclusion: AfterSaleConclusion | None = None
    created_at: datetime


class TraceCode(ORMModel):
    code: str
    batch_id: str
    qc_ids_json: list[str] = Field(default_factory=list)
    fulfillment_id: str | None = None
    verify_count: int = 0
    created_at: datetime


# ---------------------------------------------------------------- 运营与留痕
class Task(ORMModel):
    id: str
    farmer_id: str
    biz_date: date
    type: TaskType
    priority: float
    title: str
    reason_json: dict[str, Any] = Field(default_factory=dict)
    status: str = "open"
    created_at: datetime


class DecisionLog(ORMModel):
    id: str
    trace_id: str
    actor: Actor
    intent: str
    inputs_json: dict[str, Any] = Field(default_factory=dict)
    outputs_json: dict[str, Any] = Field(default_factory=dict)
    model: str | None = None
    prompt_hash: str | None = None
    validation: ValidationResult = ValidationResult.SKIPPED
    created_at: datetime


# ---------------------------------------------------------------- 接口 DTO
class BatchGenerateRequest(BaseModel):
    farm_id: str
    supply_sku_ids: list[str] = Field(min_length=1, max_length=50)
    channel: str = "community"


class BatchGenerateItem(BaseModel):
    supply_sku_id: str
    listing_id: str | None
    status: str
    reason: str | None = None


class BatchGenerateResponse(BaseModel):
    trace_id: str
    generated: int
    skipped: int
    items: list[BatchGenerateItem]