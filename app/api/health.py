"""系统级接口：健康检查与口径元信息。"""

from __future__ import annotations

from fastapi import APIRouter

from app import APP_NAME, __version__
from app.core.config import get_settings, llm_configured
from app.domain import rules
from app.domain.enums import DataReality
from app.repos.db import table_names

router = APIRouter(tags=["system"])


@router.get("/health")
def health() -> dict:
    settings = get_settings()
    try:
        tables = table_names()
        db_ready = True
    except Exception:  # noqa: BLE001 - 健康检查不因库异常而抛错
        tables = set()
        db_ready = False
    return {
        "status": "ok" if db_ready else "degraded",
        "app": APP_NAME,
        "version": __version__,
        "env": settings.env,
        "db_ready": db_ready,
        "table_count": len(tables),
        "llm_configured": llm_configured(settings),
        "ai_strict_mode": settings.ai_strict_mode,
    }


@router.get("/meta")
def meta() -> dict:
    return {
        "app": APP_NAME,
        "version": __version__,
        "money_unit": rules.MONEY_UNIT,
        "weight_unit": rules.WEIGHT_UNIT,
        "grade_coef": rules.GRADE_COEF,
        "channel_coef": rules.CHANNEL_COEF,
        "promise_days_by_carrier": rules.PROMISE_DAYS_BY_CARRIER,
        "data_reality": [item.value for item in DataReality],
        "ai_strict_mode": rules.AI_STRICT_MODE_NOTE,
        "ai_number_whitelist_enabled": rules.AI_NUMBER_WHITELIST_ENABLED,
        "placeholder_status": {
            "grade_rules": rules.GRADE_RULES_META,
            "fulfillment_rules": rules.FULFILLMENT_RULES_META,
        },
        "selling_point_keys": rules.selling_point_keys(),
    }