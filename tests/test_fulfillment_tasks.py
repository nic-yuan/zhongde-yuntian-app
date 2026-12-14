"""履约规则时效、售后归因与每日任务排序测试。"""

from __future__ import annotations

from datetime import date, datetime

import pytest

from app.domain.enums import AfterSaleConclusion, DelayReason, Grade, TaskType
from app.services.fulfillment_ops import (
    delay_reason_from_facts,
    diagnose_after_sale,
    is_delayed,
    promise_days,
    promised_at,
)
from app.services.tasks import TaskCandidate, build_daily_tasks


def test_promise_days_registered() -> None:
    assert promise_days("cold_chain_next_day") == 1


def test_promise_days_unknown_raises() -> None:
    with pytest.raises(ValueError, match="未登记"):
        promise_days("drone")


def test_promised_at_adds_days() -> None:
    created = datetime(2025, 10, 29, 10, 0)
    assert promised_at(created, "cold_chain_standard") == datetime(2025, 11, 1, 10, 0)


def test_is_delayed_boundary() -> None:
    promised = datetime(2025, 11, 1, 10, 0)
    assert is_delayed(datetime(2025, 11, 1, 10, 0), promised) is False
    assert is_delayed(datetime(2025, 11, 1, 10, 1), promised) is True
    assert is_delayed(None, promised) is False


def test_delay_reason_priority() -> None:
    assert delay_reason_from_facts(qc_hold=True, weather=True) == DelayReason.QC_HOLD
    assert delay_reason_from_facts(weather=True, capacity=True) == DelayReason.WEATHER
    assert delay_reason_from_facts(capacity=True) == DelayReason.CAPACITY
    assert delay_reason_from_facts() == DelayReason.NONE


def test_quality_outranks_logistics() -> None:
    result = diagnose_after_sale(qc_grade=Grade.C, delayed=True)
    assert result.conclusion is AfterSaleConclusion.PRODUCT_QUALITY


def test_description_outranks_logistics() -> None:
    result = diagnose_after_sale(description_mismatch=True, delayed=True)
    assert result.conclusion is AfterSaleConclusion.DESCRIPTION_MISMATCH


def test_logistics_when_only_delay() -> None:
    result = diagnose_after_sale(delayed=True)
    assert result.conclusion is AfterSaleConclusion.LOGISTICS


def test_buyer_reason_last() -> None:
    result = diagnose_after_sale(buyer_reason=True)
    assert result.conclusion is AfterSaleConclusion.BUYER_REASON


def test_unknown_when_no_evidence() -> None:
    result = diagnose_after_sale()
    assert result.conclusion is AfterSaleConclusion.UNKNOWN


def test_task_order_by_weight() -> None:
    tasks = build_daily_tasks(
        farmer_id="farmer_li",
        biz_date=date(2025, 10, 29),
        candidates=[
            TaskCandidate(TaskType.CONTENT, "发一条采摘视频"),
            TaskCandidate(TaskType.AFTER_SALE, "处理客诉"),
            TaskCandidate(TaskType.HARVEST, "安排采摘"),
        ],
    )
    assert [task.type for task in tasks] == [
        TaskType.AFTER_SALE,
        TaskType.HARVEST,
        TaskType.CONTENT,
    ]


def test_urgency_increases_priority() -> None:
    tasks = build_daily_tasks(
        farmer_id="farmer_li",
        biz_date=date(2025, 10, 29),
        candidates=[
            TaskCandidate(TaskType.LISTING, "上架常规批次"),
            TaskCandidate(TaskType.LISTING, "上架临期批次", urgency=0.5),
        ],
    )
    assert tasks[0].title == "上架临期批次"
    assert tasks[0].priority > tasks[1].priority


def test_same_input_same_order() -> None:
    candidates = [
        TaskCandidate(TaskType.CONTENT, "B 内容"),
        TaskCandidate(TaskType.CONTENT, "A 内容"),
    ]
    first = build_daily_tasks(farmer_id="f", biz_date=date(2025, 10, 29), candidates=candidates)
    second = build_daily_tasks(farmer_id="f", biz_date=date(2025, 10, 29), candidates=list(reversed(candidates)))
    assert [task.title for task in first] == [task.title for task in second]


def test_urgency_is_clamped() -> None:
    tasks = build_daily_tasks(
        farmer_id="f",
        biz_date=date(2025, 10, 29),
        candidates=[TaskCandidate(TaskType.AFTER_SALE, "超额紧急", urgency=9.0)],
    )
    assert tasks[0].priority == 200.0