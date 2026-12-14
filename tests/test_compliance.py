"""合规预检测试：需求文档「四条不能破的底线」的第 2、3 条。

覆盖三件事：
1. 绝对化用语 / 功效宣称 —— 无条件拦截（没有证书可豁免）
2. 资质性说法 —— 没有有效证书必须拦住；有有效证书放行；过期证书不放行
3. 上架前四项人工确认 —— 缺一项就 422
"""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from app.domain.compliance import (
    check_text,
    missing_confirmations,
    scan_text,
)


# ---------------------------------------------------------------- 纯函数


def test_absolute_wording_is_blocked() -> None:
    violations = scan_text("这是我们村里最好的橙子")
    kinds = {v.kind for v in violations}
    assert "absolute" in kinds


def test_absolute_pattern_does_not_kill_normal_phrases() -> None:
    """「第一批」「第一次」不是绝对化用语，不能误杀。"""
    assert scan_text("第一批采摘的果子，第一次试种") == []


def test_100_percent_is_blocked() -> None:
    violations = scan_text("100% 无农残，甜度保证")
    assert any(v.kind == "absolute" for v in violations)


def test_efficacy_claim_is_blocked() -> None:
    violations = scan_text("这个橙子能降血压、增强免疫力")
    assert sum(1 for v in violations if v.kind == "efficacy") >= 2


def test_qualification_without_certificate_is_blocked() -> None:
    result = check_text("本品为有机脐橙", certificates=[])
    assert result.passed is False
    assert result.violations[0].cert_type == "organic"


def test_qualification_with_valid_certificate_passes() -> None:
    today = date(2026, 12, 14)
    certs = [
        {
            "cert_type": "organic",
            "cert_no": "ORG-001",
            "valid_from": "2024-01-01",
            "valid_to": "2028-12-31",
            "status": "valid",
        }
    ]
    result = check_text("本品为有机脐橙", certs, today=today)
    assert result.passed is True
    assert result.matched_certificates[0]["cert_no"] == "ORG-001"


def test_expired_certificate_does_not_pass() -> None:
    today = date(2026, 12, 14)
    certs = [
        {
            "cert_type": "organic",
            "cert_no": "ORG-OLD",
            "valid_from": "2020-01-01",
            "valid_to": "2025-12-31",
            "status": "valid",
        }
    ]
    result = check_text("本品为有机脐橙", certs, today=today)
    assert result.passed is False


def test_geographical_indication_needs_its_own_certificate() -> None:
    """有「有机」证书不能豁免「地理标志」——证书必须按类型对应。"""
    today = date(2026, 12, 14)
    certs = [
        {"cert_type": "organic", "cert_no": "O1", "valid_from": "2024-01-01",
         "valid_to": "2028-12-31", "status": "valid"}
    ]
    result = check_text("国家地理标志产品", certs, today=today)
    assert result.passed is False


def test_four_confirmations_required() -> None:
    missing = missing_confirmations({"price": True, "stock": True})
    assert {v.term for v in missing} == {"qualification", "qc"}

    assert missing_confirmations(
        {"price": True, "stock": True, "qualification": True, "qc": True}
    ) == []


def test_clean_copy_passes() -> None:
    assert check_text("赣南脐橙 10 斤装，糖度 12.6 度，2025-10-29 采收", []).passed is True


# ---------------------------------------------------------------- 接口


def _post(check_text_value: str, farm_id: str | None = None, client=None):
    payload = {"text": check_text_value}
    if farm_id:
        payload["farm_id"] = farm_id
    return client.post("/api/compliance/check", json=payload)


def test_check_endpoint_reports_violations(client) -> None:
    response = _post("全网最好吃的有机脐橙，能降血糖", client=client)
    assert response.status_code == 200
    body = response.json()
    assert body["passed"] is False
    kinds = {v["kind"] for v in body["violations"]}
    assert {"absolute", "efficacy", "qualification"} <= kinds


def test_check_endpoint_passes_clean_text(client) -> None:
    response = _post("赣南脐橙 10 斤装，糖度 12.6 度", client=client)
    assert response.status_code == 200
    assert response.json()["passed"] is True


# ---------------------------------------------------------------- 上架闸门


@pytest.fixture()
def draft_listing(db_path, client):
    """造一条草稿商品：标题干净、正文可替换。"""
    from app.repos import db

    with db.open_db(db_path) as conn:
        conn.execute("PRAGMA foreign_keys = OFF")
        conn.execute(
            "INSERT OR REPLACE INTO farm (id, farmer_id, name, region_code, lng, lat, total_mu, site_status, status, created_at) "
            "VALUES ('farm_gate', 'f_gate', '测试农场', '360703', 114.76, 25.66, 5.0, 'online', 'active', '2026-01-01')"
        )
        conn.execute(
            "INSERT OR REPLACE INTO listing (id, farm_id, batch_id, supply_sku_id, title, price_cent, stock, status, created_at) "
            "VALUES ('lst_gate', 'farm_gate', 'batch_gate', 'sku_gate', '赣南脐橙 10 斤装', 3980, 20, 'draft', '2026-01-01')"
        )
        conn.execute("DELETE FROM content_asset WHERE listing_id = 'lst_gate'")
        conn.execute(
            "INSERT INTO content_asset (id, farm_id, listing_id, type, body_json, slot_refs_json, status, created_at) "
            "VALUES ('ca_gate', 'farm_gate', 'lst_gate', 'listing', ?, '{}', 'draft', '2026-01-01')",
            ('{"text": "赣南脐橙 10 斤装，糖度 12.6 度。", "points": [], "source": "rule"}',),
        )
        conn.execute("PRAGMA foreign_keys = ON")
    return "lst_gate"


def test_publish_requires_four_confirmations(client, draft_listing) -> None:
    response = client.post(f"/api/listings/{draft_listing}/publish", json={"confirm": {}})
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert detail["code"] == "compliance_rejected"
    confirmations = [v for v in detail["detail"]["violations"] if v["kind"] == "confirmation"]
    assert {v["term"] for v in confirmations} == {"price", "stock", "qualification", "qc"}


def test_publish_blocks_violating_copy_even_when_confirmed(db_path, client, draft_listing) -> None:
    from app.repos import db

    with db.open_db(db_path) as conn:
        conn.execute(
            "UPDATE content_asset SET body_json = ? WHERE listing_id = ?",
            ('{"text": "全网最好吃的橙子，能降血压。", "points": [], "source": "rule"}', draft_listing),
        )

    response = client.post(
        f"/api/listings/{draft_listing}/publish",
        json={"confirm": {"price": True, "stock": True, "qualification": True, "qc": True}},
    )
    assert response.status_code == 422
    kinds = {v["kind"] for v in response.json()["detail"]["detail"]["violations"]}
    assert {"absolute", "efficacy"} <= kinds


def test_publish_succeeds_when_clean_and_confirmed(db_path, client, draft_listing) -> None:
    from app.repos import db

    with db.open_db(db_path) as conn:
        conn.execute(
            "UPDATE content_asset SET body_json = ? WHERE listing_id = ?",
            ('{"text": "赣南脐橙 10 斤装，糖度 12.6 度，2025-10-29 采收。", "points": [], "source": "rule"}', draft_listing),
        )

    response = client.post(
        f"/api/listings/{draft_listing}/publish",
        json={"confirm": {"price": True, "stock": True, "qualification": True, "qc": True}},
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "published"


def test_certificate_endpoint_roundtrip(client, draft_listing) -> None:
    created = client.post(
        "/api/certificates",
        json={
            "farm_id": "farm_gate",
            "cert_type": "organic",
            "cert_no": "ORG-TEST-1",
            "issuer": "测试机构",
            "valid_from": date.today().isoformat(),
            "valid_to": (date.today() + timedelta(days=365)).isoformat(),
        },
    )
    assert created.status_code == 200, created.text

    listed = client.get("/api/certificates", params={"farm_id": "farm_gate"}).json()
    assert any(c["cert_no"] == "ORG-TEST-1" and c["is_valid_now"] for c in listed)

    # 有了有效证书后，同样的「有机」文案就能通过
    checked = client.post(
        "/api/compliance/check", json={"text": "本品为有机脐橙", "farm_id": "farm_gate"}
    ).json()
    assert checked["passed"] is True
