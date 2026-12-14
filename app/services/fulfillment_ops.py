"""履约与售后（确定性）。

纪律：
- 承诺时效来自规则表，不做概率分布。
- 延误事实由时间戳比较得出，不靠模型判断。
- 售后归因按优先级取最上游原因：质量 > 描述不符 > 物流 > 买家 > 未知。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from app.domain.enums import AfterSaleConclusion, DelayReason, Grade
from app.domain.rules import PROMISE_DAYS_BY_CARRIER


def promise_days(carrier_key: str) -> int:
    if carrier_key not in PROMISE_DAYS_BY_CARRIER:
        raise ValueError(f"未登记的运输方式: {carrier_key}")
    return PROMISE_DAYS_BY_CARRIER[carrier_key]


def promised_at(created_at: datetime, carrier_key: str) -> datetime:
    return created_at + timedelta(days=promise_days(carrier_key))


def is_delayed(arrive_at: datetime | None, promised: datetime) -> bool:
    return arrive_at is not None and arrive_at > promised


def delay_reason_from_facts(
    *,
    qc_hold: bool = False,
    weather: bool = False,
    capacity: bool = False,
    carrier_issue: bool = False,
) -> DelayReason:
    if qc_hold:
        return DelayReason.QC_HOLD
    if weather:
        return DelayReason.WEATHER
    if capacity:
        return DelayReason.CAPACITY
    if carrier_issue:
        return DelayReason.CARRIER
    return DelayReason.NONE


@dataclass(frozen=True)
class AfterSaleDiagnosis:
    conclusion: AfterSaleConclusion
    reasons: list[str] = field(default_factory=list)


def diagnose_after_sale(
    *,
    qc_grade: Grade | None = None,
    description_mismatch: bool = False,
    delayed: bool = False,
    buyer_reason: bool = False,
) -> AfterSaleDiagnosis:
    reasons: list[str] = []

    if qc_grade is Grade.REJECT or qc_grade is Grade.C:
        reasons.append(f"品控等级 {qc_grade.value}，低于承诺等级")
        return AfterSaleDiagnosis(AfterSaleConclusion.PRODUCT_QUALITY, reasons)

    if description_mismatch:
        reasons.append("商品页描述与实物不符")
        return AfterSaleDiagnosis(AfterSaleConclusion.DESCRIPTION_MISMATCH, reasons)

    if delayed:
        reasons.append("实际到货晚于承诺时效")
        return AfterSaleDiagnosis(AfterSaleConclusion.LOGISTICS, reasons)

    if buyer_reason:
        reasons.append("买家主观原因，商品与履约均无异常")
        return AfterSaleDiagnosis(AfterSaleConclusion.BUYER_REASON, reasons)

    reasons.append("证据不足，需人工复核")
    return AfterSaleDiagnosis(AfterSaleConclusion.UNKNOWN, reasons)