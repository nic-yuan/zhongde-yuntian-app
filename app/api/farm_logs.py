"""S2 农事记录：拍张照 + 说一句话，就记下一次施肥/打药/灌溉。

需求原文：
    农事记录要能「拍张照 + 说一句话」就记下来。
    农场对外是一张会生长的名片，对内是一本能查的账。

所以这里不是"能存文字"，而是：
- 有真实的上传接口（multipart），照片落盘并可访问
- 有类型与日期，能按时间线回看
- 记录会进溯源页——消费者扫码能看到这块地做过什么

存储：`data/uploads/<farm_id>/<uuid>.<ext>`，通过 `/uploads/...` 静态访问。
限制：只收图片，单张 ≤ 5 MB，扩展名白名单。
"""

from __future__ import annotations

import sqlite3
import uuid
from datetime import date, datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, UploadFile

from app.api.deps import get_conn
from app.core.config import ROOT_DIR
from app.core.errors import NotFound, ValidationFailed

router = APIRouter(prefix="/farms", tags=["farm-logs"])

UPLOAD_ROOT = ROOT_DIR / "data" / "uploads"

# 农事类型：与前端下拉一致，避免自由填写出脏数据
LOG_TYPES: dict[str, str] = {
    "fertilize": "施肥",
    "pesticide": "打药",
    "irrigate": "灌溉",
    "prune": "修剪",
    "harvest": "采收",
    "other": "其他",
}

ALLOWED_MIME = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
MAX_BYTES = 5 * 1024 * 1024


def _save_photo(farm_id: str, photo: UploadFile) -> str:
    ext = ALLOWED_MIME.get((photo.content_type or "").lower())
    if ext is None:
        raise ValidationFailed("只支持 JPG / PNG / WebP 图片")

    data = photo.file.read()
    if not data:
        raise ValidationFailed("图片为空")
    if len(data) > MAX_BYTES:
        raise ValidationFailed("图片超过 5 MB，请压缩后再传")

    target_dir = UPLOAD_ROOT / farm_id
    target_dir.mkdir(parents=True, exist_ok=True)
    name = uuid.uuid4().hex[:12] + ext
    (target_dir / name).write_bytes(data)
    return f"/uploads/{farm_id}/{name}"


def _row_to_dict(row: sqlite3.Row) -> dict:
    data = dict(row)
    data["log_type_label"] = LOG_TYPES.get(str(data["log_type"]), str(data["log_type"]))
    return data


@router.get("/{farm_id}/logs")
def list_logs(farm_id: str, conn: sqlite3.Connection = Depends(get_conn)) -> list[dict]:
    if conn.execute("SELECT 1 FROM farm WHERE id = ?", (farm_id,)).fetchone() is None:
        raise NotFound(f"农场不存在: {farm_id}")
    rows = conn.execute(
        "SELECT * FROM farm_log WHERE farm_id = ? ORDER BY occurred_at DESC, created_at DESC",
        (farm_id,),
    ).fetchall()
    return [_row_to_dict(row) for row in rows]


@router.post("/{farm_id}/logs")
def create_log(
    farm_id: str,
    log_type: str = Form(...),
    note: str = Form(default=""),
    occurred_at: str | None = Form(default=None),
    batch_id: str | None = Form(default=None),
    actor: str | None = Form(default=None),
    photo: UploadFile | None = File(default=None),
    conn: sqlite3.Connection = Depends(get_conn),
) -> dict:
    if conn.execute("SELECT 1 FROM farm WHERE id = ?", (farm_id,)).fetchone() is None:
        raise NotFound(f"农场不存在: {farm_id}")
    if log_type not in LOG_TYPES:
        raise ValidationFailed(f"未知农事类型: {log_type}，可选 {list(LOG_TYPES)}")

    when = occurred_at or date.today().isoformat()
    try:
        date.fromisoformat(when)
    except ValueError:
        raise ValidationFailed(f"日期格式应为 YYYY-MM-DD: {when}")

    photo_path = _save_photo(farm_id, photo) if photo is not None else None
    log_id = "fl_" + uuid.uuid4().hex[:10]
    conn.execute(
        """
        INSERT INTO farm_log (id, farm_id, batch_id, log_type, note, photo_path, occurred_at, actor, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            log_id,
            farm_id,
            batch_id,
            log_type,
            note.strip() or None,
            photo_path,
            when,
            actor,
            datetime.now(timezone.utc).isoformat(),
        ),
    )
    row = conn.execute("SELECT * FROM farm_log WHERE id = ?", (log_id,)).fetchone()
    return _row_to_dict(row)


@router.get("/{farm_id}/logs/summary")
def logs_summary(farm_id: str, conn: sqlite3.Connection = Depends(get_conn)) -> dict:
    """一本"能查的账"：按类型计数 + 最近一次时间。"""
    rows = conn.execute(
        "SELECT log_type, COUNT(*) AS n, MAX(occurred_at) AS last_at FROM farm_log WHERE farm_id = ? GROUP BY log_type",
        (farm_id,),
    ).fetchall()
    counts = {row["log_type"]: row["n"] for row in rows}
    return {
        "farm_id": farm_id,
        "total": sum(counts.values()),
        "by_type": {key: counts.get(key, 0) for key in LOG_TYPES},
        "labels": LOG_TYPES,
        "last_at": max((row["last_at"] for row in rows if row["last_at"]), default=None),
    }


def recent_logs_for_batch(conn: sqlite3.Connection, batch_id: str, limit: int = 5) -> list[dict]:
    """溯源用：这个批次对应的农场最近几条农事。"""
    rows = conn.execute(
        """
        SELECT l.* FROM farm_log l
        JOIN batch b ON b.id = ?
        JOIN plot p ON p.id = b.plot_id
        WHERE l.farm_id = p.farm_id
        ORDER BY l.occurred_at DESC, l.created_at DESC
        LIMIT ?
        """,
        (batch_id, limit),
    ).fetchall()
    return [_row_to_dict(row) for row in rows]
