"""领域枚举。字符串枚举用于持久化与前端契约，禁止在业务层用魔法字符串。"""

from __future__ import annotations

from enum import Enum


class StrEnum(str, Enum):
    def __str__(self) -> str:  # pragma: no cover - 便于日志与拼接
        return self.value


class FarmStatus(StrEnum):
    DRAFT = "draft"
    ONLINE = "online"
    PAUSED = "paused"


class SiteStatus(StrEnum):
    DRAFT = "draft"
    PUBLISHED = "published"


class BatchStatus(StrEnum):
    PLANNED = "planned"
    GROWING = "growing"
    HARVEST_READY = "harvest_ready"
    HARVESTED = "harvested"
    QC_PASSED = "qc_passed"
    REJECTED = "rejected"
    CLOSED = "closed"


class ListingStatus(StrEnum):
    DRAFT = "draft"
    GENERATED = "generated"
    PUBLISHED = "published"
    OFF_SHELF = "off_shelf"


class OrderStatus(StrEnum):
    CREATED = "created"
    PAID = "paid"
    PICKING = "picking"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    AFTER_SALE = "after_sale"
    CLOSED = "closed"


class FulfillmentStatus(StrEnum):
    PENDING = "pending"
    PICKED = "picked"
    SHIPPED = "shipped"
    ARRIVED = "arrived"
    DELAYED = "delayed"
    RETURNED = "returned"


class QCType(StrEnum):
    INCOMING = "incoming"
    PROCESS = "process"
    OUTGOING = "outgoing"
    AFTER_SALE = "after_sale"


class Grade(StrEnum):
    A = "A"
    B = "B"
    C = "C"
    REJECT = "reject"


class TaskType(StrEnum):
    HARVEST = "harvest"
    LISTING = "listing"
    CONTENT = "content"
    FULFILLMENT = "fulfillment"
    AFTER_SALE = "after_sale"


class ContentType(StrEnum):
    DETAIL = "detail"
    STORY = "story"
    SELLING_POINTS = "selling_points"
    VIDEO_SCRIPT = "video_script"
    MOMENTS = "moments"
    LIVESTREAM = "livestream"


class DelayReason(StrEnum):
    NONE = "none"
    WEATHER = "weather"
    CAPACITY = "capacity"
    CARRIER = "carrier"
    QC_HOLD = "qc_hold"
    ADDRESS = "address"


class AfterSaleConclusion(StrEnum):
    PRODUCT_QUALITY = "product_quality"
    LOGISTICS = "logistics"
    DESCRIPTION_MISMATCH = "description_mismatch"
    BUYER_REASON = "buyer_reason"
    UNKNOWN = "unknown"


class DataReality(StrEnum):
    """数据真实性三分法，界面与文档必须依据该枚举标注。"""

    REAL = "real"
    DERIVED = "derived"
    SIMULATED = "simulated"


class Actor(StrEnum):
    RULE = "rule"
    AI = "ai"
    USER = "user"


class ValidationResult(StrEnum):
    PASS = "pass"
    FAIL = "fail"
    SKIPPED = "skipped"