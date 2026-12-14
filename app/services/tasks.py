"""每日经营任务（确定性排序，AI 只负责把结构翻译成人话）。

priority = 任务类型权重 × (1 + urgency)，urgency 被限制在 0~1。
同分时按类型名、标题排序，保证同一输入永远得到同一顺序。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any

from app.domain.enums import TaskType
from app.domain.rules import TASK_WEIGHT


@dataclass(frozen=True)
class TaskCandidate:
    type: TaskType
    title: str
    reason: dict[str, Any] = field(default_factory=dict)
    urgency: float = 0.0


@dataclass(frozen=True)
class PlannedTask:
    id: str
    type: TaskType
    title: str
    priority: float
    reason: dict[str, Any]


def _clamp(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


def build_daily_tasks(
    *,
    farmer_id: str,
    biz_date: date,
    candidates: list[TaskCandidate],
) -> list[PlannedTask]:
    scored: list[tuple[float, TaskCandidate]] = []
    for candidate in candidates:
        weight = TASK_WEIGHT.get(candidate.type.value, 0.0)
        priority = round(weight * (1.0 + _clamp(candidate.urgency)), 2)
        scored.append((priority, candidate))

    scored.sort(key=lambda item: (-item[0], item[1].type.value, item[1].title))

    return [
        PlannedTask(
            id=f"task_{farmer_id}_{biz_date.isoformat()}_{index}",
            type=candidate.type,
            title=candidate.title,
            priority=priority,
            reason=candidate.reason,
        )
        for index, (priority, candidate) in enumerate(scored)
    ]