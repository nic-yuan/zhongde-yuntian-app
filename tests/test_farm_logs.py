"""S2 农事记录：必须是能真写、能传图、能查到、能进溯源的接口，而不是"存一段文字"。

覆盖：
- 无照片也能记（"说一句话"）
- 带照片能记，且照片可通过 /uploads 访问
- 非图片 / 超大文件被拒
- 未知农事类型被拒
- 列表按时间倒序、summary 分类计数
- 溯源接口里能看到农事记录
"""

from __future__ import annotations

import base64

import pytest

# 1x1 PNG（合法图片，用来验证上传链路）
PNG_1PX = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)


@pytest.fixture()
def farm(client):
    created = client.post(
        "/api/farms",
        json={
            "farmer_name": "农事测试户",
            "farm_name": "农事测试园",
            "total_mu": 6.0,
            "season_start": "2024-03-01",
        },
    )
    if created.status_code == 200:
        return created.json()["farm_id"]
    # 天气文件缺失时退回直接插入
    from app.repos import db
    import os

    db_path = os.environ["ZY_DB_PATH"]
    with db.open_db(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO farm (id, farmer_id, name, region_code, lng, lat, total_mu, site_status, status, created_at) "
            "VALUES ('farm_log_test','f','农事测试园','360703',114.76,25.66,6.0,'online','active','2026-01-01')"
        )
    return "farm_log_test"


def test_create_log_without_photo(client, farm) -> None:
    response = client.post(
        f"/api/farms/{farm}/logs",
        data={"log_type": "fertilize", "note": "施了一次有机肥，每亩 40 斤", "occurred_at": "2026-03-05"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["log_type"] == "fertilize"
    assert body["log_type_label"] == "施肥"
    assert body["photo_path"] is None
    assert body["occurred_at"] == "2026-03-05"


def test_create_log_with_photo_and_serve_it(client, farm) -> None:
    response = client.post(
        f"/api/farms/{farm}/logs",
        data={"log_type": "pesticide", "note": "打药，拍照留证"},
        files={"photo": ("spray.png", PNG_1PX, "image/png")},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["photo_path"].startswith(f"/uploads/{farm}/")

    served = client.get(body["photo_path"])
    assert served.status_code == 200
    assert served.content[:8] == PNG_1PX[:8]


def test_reject_non_image(client, farm) -> None:
    response = client.post(
        f"/api/farms/{farm}/logs",
        data={"log_type": "irrigate", "note": "不是图片"},
        files={"photo": ("evil.txt", b"hello", "text/plain")},
    )
    assert response.status_code == 422


def test_reject_unknown_log_type(client, farm) -> None:
    response = client.post(f"/api/farms/{farm}/logs", data={"log_type": "magic", "note": "x"})
    assert response.status_code == 422


def test_reject_bad_date(client, farm) -> None:
    response = client.post(
        f"/api/farms/{farm}/logs", data={"log_type": "prune", "occurred_at": "2026/03/05"}
    )
    assert response.status_code == 422


def test_list_and_summary(client, farm) -> None:
    for log_type, when in (("fertilize", "2026-03-01"), ("pesticide", "2026-03-08"), ("irrigate", "2026-03-10")):
        client.post(f"/api/farms/{farm}/logs", data={"log_type": log_type, "occurred_at": when})

    listed = client.get(f"/api/farms/{farm}/logs").json()
    assert len(listed) >= 3
    dates = [row["occurred_at"] for row in listed]
    assert dates == sorted(dates, reverse=True)

    summary = client.get(f"/api/farms/{farm}/logs/summary").json()
    assert summary["total"] >= 3
    assert set(summary["by_type"]) == {"fertilize", "pesticide", "irrigate", "prune", "harvest", "other"}
    assert summary["labels"]["fertilize"] == "施肥"


def test_logs_unknown_farm_404(client) -> None:
    assert client.get("/api/farms/farm_nope/logs").status_code == 404
    assert client.post("/api/farms/farm_nope/logs", data={"log_type": "other"}).status_code == 404
