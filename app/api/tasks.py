"""每日任务接口：确定性生成候选并排序，落库可回放。

纪律：
- 售后 / 延误候选必须按 farmer 归属过滤，不能把别人的单排进来。
- 任务标题面向农户，不直接暴露内部单号。
"""

from __future__ import annotations

import sqlite3
import uuid
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends

from app.api.deps import get_conn
from app.api.schemas import DailyTasksResponse
from app.domain.enums import TaskType
from app.repos.base import dumps
from app.services.tasks import TaskCandidate, build_daily_tasks

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("/daily", response_model=DailyTasksResponse)
def daily_tasks(
    farmer_id: str,
    biz_date: date | None = None,
    conn: sqlite3.Connection = Depends(get_conn),
) -> DailyTasksResponse:
    biz = biz_date or date.today()
    farm_ids = [
        row["id"]
        for row in conn.execute("SELECT id FROM farm WHERE farmer_id = ?", (farmer_id,)).fetchall()
    ]

    candidates: list[TaskCandidate] = []

    for farm_id in farm_ids:
        harvest_ready = conn.execute(
            """
            SELECT b.id, b.batch_no FROM batch b JOIN plot p ON p.id = b.plot_id
            WHERE p.farm_id = ? AND b.status = 'harvest_ready'
            """,
            (farm_id,),
        ).fetchall()
        for row in harvest_ready:
            candidates.append(
                TaskCandidate(
                    TaskType.HARVEST,
                    f"安排采摘：{row['batch_no']}",
                    {"farm_id": farm_id, "batch_id": row["id"]},
                    urgency=0.5,
                )
            )

        drafts = conn.execute(
            "SELECT id, title FROM listing WHERE farm_id = ? AND status = 'generated'", (farm_id,)
        ).fetchall()
        for row in drafts:
            candidates.append(
                TaskCandidate(
                    TaskType.LISTING,
                    f"发布商品：{row['title']}",
                    {"farm_id": farm_id, "listing_id": row["id"]},
                    urgency=0.3,
                )
            )

    after_sales = conn.execute(
        """
        SELECT DISTINCT o.id, l.title
        FROM "order" o
        JOIN listing l ON l.id = o.listing_id
        JOIN farm f ON f.id = l.farm_id
        WHERE o.status = 'after_sale' AND f.farmer_id = ?
        """,
        (farmer_id,),
    ).fetchall()
    for row in after_sales:
        candidates.append(
            TaskCandidate(
                TaskType.AFTER_SALE,
                f"处理售后：{row['title']}",
                {"order_id": row["id"]},
                urgency=1.0,
            )
        )

    delayed = conn.execute(
        """
        SELECT DISTINCT fl.id AS fulfillment_id, fl.order_id, l.title
        FROM fulfillment fl
        JOIN "order" o ON o.id = fl.order_id
        JOIN listing l ON l.id = o.listing_id
        JOIN farm fa ON fa.id = l.farm_id
        WHERE fl.status = 'delayed' AND fa.farmer_id = ?
        """,
        (farmer_id,),
    ).fetchall()
    for row in delayed:
        candidates.append(
            TaskCandidate(
                TaskType.FULFILLMENT,
                f"跟进延误：{row['title']}",
                {"fulfillment_id": row["fulfillment_id"], "order_id": row["order_id"]},
                urgency=0.8,
            )
        )

    planned = build_daily_tasks(farmer_id=farmer_id, biz_date=biz, candidates=candidates)

    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    conn.execute("DELETE FROM task WHERE farmer_id = ? AND biz_date = ?", (farmer_id, biz.isoformat()))
    for task in planned:
        conn.execute(
            """
            INSERT INTO task (id, farmer_id, biz_date, type, priority, title, reason_json, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                f"tk_{uuid.uuid4().hex[:10]}",
                farmer_id,
                biz.isoformat(),
                task.type.value,
                task.priority,
                task.title,
                dumps(task.reason),
                "open",
                now,
            ),
        )

    return DailyTasksResponse(
        farmer_id=farmer_id,
        biz_date=biz,
        tasks=[
            {
                "id": task.id,
                "type": task.type.value,
                "title": task.title,
                "priority": task.priority,
                "reason": task.reason,
            }
            for task in planned
        ],
    )