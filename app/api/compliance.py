"""合规预检接口（需求底线 2、3）。

- `POST /api/compliance/check`：给任意一段文案做预检，返回是否通过、命中什么、缺哪张证书。
  前端在输入框旁实时调用，不依赖 LLM。
- `GET  /api/certificates`：查某农场的证书（含是否在有效期内）。
- `POST /api/certificates`：录入证书。没有证书时，相关资质说法一律被拦住。
"""

from __future__ import annotations

import sqlite3
import uuid
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_conn
from app.api.schemas import CertificateCreateRequest, ComplianceCheckRequest, ComplianceCheckResponse
from app.core.errors import NotFound, ValidationFailed
from app.domain.compliance import CERT_TYPE_LABELS, check_text

router = APIRouter(tags=["compliance"])


def _cert_rows(conn: sqlite3.Connection, farm_id: str) -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM certificate WHERE farm_id = ? ORDER BY valid_to DESC", (farm_id,)
    ).fetchall()
    return [dict(row) for row in rows]


@router.post("/compliance/check", response_model=ComplianceCheckResponse)
def compliance_check(
    payload: ComplianceCheckRequest,
    conn: sqlite3.Connection = Depends(get_conn),
) -> ComplianceCheckResponse:
    certificates: list[dict] = []
    if payload.farm_id:
        if conn.execute("SELECT 1 FROM farm WHERE id = ?", (payload.farm_id,)).fetchone() is None:
            raise NotFound(f"农场不存在: {payload.farm_id}")
        certificates = _cert_rows(conn, payload.farm_id)

    result = check_text(payload.text, certificates)
    return ComplianceCheckResponse(
        passed=result.passed,
        violations=[v.as_dict() for v in result.violations],
        matched_certificates=result.matched_certificates,
        farm_id=payload.farm_id,
        checked_at=datetime.now(timezone.utc),
    )


@router.get("/certificates")
def list_certificates(
    farm_id: str | None = Query(default=None),
    conn: sqlite3.Connection = Depends(get_conn),
) -> list[dict]:
    today = date.today()
    if farm_id:
        rows = _cert_rows(conn, farm_id)
    else:
        rows = [
            dict(row)
            for row in conn.execute("SELECT * FROM certificate ORDER BY valid_to DESC").fetchall()
        ]
    for row in rows:
        try:
            valid = date.fromisoformat(str(row["valid_from"] or "1970-01-01")) <= today <= date.fromisoformat(
                str(row["valid_to"])
            )
        except ValueError:
            valid = False
        row["is_valid_now"] = valid
        row["cert_label"] = CERT_TYPE_LABELS.get(str(row["cert_type"]), str(row["cert_type"]))
    return rows


@router.post("/certificates")
def create_certificate(
    payload: CertificateCreateRequest,
    conn: sqlite3.Connection = Depends(get_conn),
) -> dict:
    if conn.execute("SELECT 1 FROM farm WHERE id = ?", (payload.farm_id,)).fetchone() is None:
        raise NotFound(f"农场不存在: {payload.farm_id}")
    if payload.valid_from and payload.valid_from > payload.valid_to:
        raise ValidationFailed("证书生效日期不能晚于到期日期")

    cert_id = "cert_" + uuid.uuid4().hex[:8]
    conn.execute(
        """
        INSERT INTO certificate
            (id, farm_id, cert_type, cert_no, issuer, valid_from, valid_to, status, evidence_note)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'valid', ?)
        """,
        (
            cert_id,
            payload.farm_id,
            payload.cert_type,
            payload.cert_no,
            payload.issuer,
            payload.valid_from.isoformat() if payload.valid_from else None,
            payload.valid_to.isoformat(),
            payload.evidence_note,
        ),
    )
    row = conn.execute("SELECT * FROM certificate WHERE id = ?", (cert_id,)).fetchone()
    return dict(row)
