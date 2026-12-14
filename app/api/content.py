"""内容工坊：确定性 7 天选题模板。

说明：本接口不调用 LLM。它根据批次状态与采收日期生成选题与文案骨架，
前端明确标注「规则模板」。需要 AI 语言组织时走 `mode=ai`，由 W6 接入。
"""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends

from app.api.deps import get_conn
from app.core.errors import NotFound
from app.domain.rules import SELLING_POINT_RULES  # noqa: F401  口径对齐用

router = APIRouter(prefix="/content", tags=["content"])

TOPICS: list[tuple[str, str, str]] = [
    ("采收预告", "video_script", "拍一段果园采收现场：镜头从树到筐，口播说明批次与采收日期。"),
    ("产地故事", "moment", "讲这块地今年的生长期与采摘时间，配两张田间照片。"),
    ("品控过程", "moment", "展示糖度抽检与分级过程，说明为什么这一批能发。"),
    ("买家问答", "moment", "回答保存方式、到货时间、坏果处理三件事。"),
    ("节气农事", "video_script", "结合当前节气的田间管理，讲今年做了什么、没做什么。"),
    ("老客回访", "moment", "请老客晒单，配上复购理由。"),
    ("下周预告", "moment", "预告下一批上架时间与可选规格。"),
]


@router.get("/plan")
def content_plan(farm_id: str, conn: sqlite3.Connection = Depends(get_conn)) -> dict:
    farm = conn.execute("SELECT * FROM farm WHERE id = ?", (farm_id,)).fetchone()
    if farm is None:
        raise NotFound(f"农场不存在: {farm_id}")

    batch = conn.execute(
        """
        SELECT b.* FROM batch b JOIN plot p ON p.id = b.plot_id
        WHERE p.farm_id = ? ORDER BY b.sow_date DESC LIMIT 1
        """,
        (farm_id,),
    ).fetchone()

    batch_no = batch["batch_no"] if batch else "待定批次"
    harvest = batch["harvest_date"] if batch else None

    items = [
        {
            "day": index + 1,
            "topic": topic,
            "channel": channel,
            "script": f"{script}（批次 {batch_no}" + (f"，{harvest} 采收" if harvest else "") + "）",
            "source": "rule",
        }
        for index, (topic, channel, script) in enumerate(TOPICS)
    ]

    return {
        "farm_id": farm_id,
        "farm_name": farm["name"],
        "batch_no": batch_no,
        "harvest_date": harvest,
        "items": items,
        "notice": "规则模板生成，未经过 AI 语言组织",
    }