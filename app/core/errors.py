"""统一错误模型。AI 不可用必须显式报错，不允许静默回退。"""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException


class AppError(HTTPException):
    code: str = "app_error"
    http_status: int = 400

    def __init__(self, message: str, detail: Any | None = None) -> None:
        super().__init__(
            status_code=self.http_status,
            detail={"code": self.code, "message": message, "detail": detail},
        )


class NotFound(AppError):
    code = "not_found"
    http_status = 404


class ValidationFailed(AppError):
    code = "validation_failed"
    http_status = 422


class Conflict(AppError):
    code = "conflict"
    http_status = 409


class AINotAvailable(AppError):
    """严格版：LLM 不可用时显式报错，不返回模板冒充 AI 的结果。"""

    code = "ai_not_available"
    http_status = 503


class AIGuardRejected(AppError):
    """AI 输出未通过校验（如数字白名单不命中）。"""

    code = "ai_guard_rejected"
    http_status = 502


class ComplianceRejected(AppError):
    """合规预检未通过：绝对化用语 / 功效宣称 / 缺证书的资质说法 / 未人工确认。

    detail 里带 violations 列表，前端可直接逐条展示，不需要自己猜原因。
    """

    code = "compliance_rejected"
    http_status = 422