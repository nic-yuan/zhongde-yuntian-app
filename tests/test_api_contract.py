"""接口契约测试。W1 只覆盖系统接口与 OpenAPI 可用性。"""

from __future__ import annotations


def test_health(client) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["db_ready"] is True
    assert body["table_count"] == 17
    assert body["ai_strict_mode"] is True


def test_meta_freezes_units(client) -> None:
    response = client.get("/api/meta")
    assert response.status_code == 200
    body = response.json()
    assert body["money_unit"] == "cent"
    assert body["weight_unit"] == "g"
    assert body["data_reality"] == ["real", "derived", "simulated"]
    assert "gdd" in body["selling_point_keys"]


def test_trace_id_header(client) -> None:
    response = client.get("/api/health")
    assert response.headers["X-Trace-Id"].startswith("tr_")


def test_openapi_exposes_system_routes(client) -> None:
    spec = client.get("/openapi.json").json()
    paths = spec["paths"]
    assert "/api/health" in paths
    assert "/api/meta" in paths