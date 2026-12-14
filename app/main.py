"""FastAPI 应用装配。

约束：
- 启动时幂等建库，保证「拷走即可跑」。
- 每个请求都有 trace_id，并回写到响应头 X-Trace-Id。
- 严格版 AI：未配置 LLM 时 /health 明确报 llm_configured=false，业务接口不静默回退。
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app import APP_NAME, __version__
from app.api import (
    compliance,
    content,
    farm_logs,
    farms,
    health,
    listings,
    logs,
    ops,
    supply,
    tasks,
    trace,
)
from app.core.config import ROOT_DIR, get_settings
from app.core.logging import setup_logging
from app.core.trace import new_trace_id
from app.repos.db import init_db


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    settings.db_path.parent.mkdir(parents=True, exist_ok=True)
    init_db(settings.db_path)
    yield


def create_app() -> FastAPI:
    setup_logging()
    settings = get_settings()

    app = FastAPI(
        title=APP_NAME,
        version=__version__,
        description="AI 新农人数字农场与农产品产销智能运营系统",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Trace-Id"],
    )

    @app.middleware("http")
    async def trace_middleware(request: Request, call_next):
        trace_id = request.headers.get("X-Trace-Id") or new_trace_id()
        request.state.trace_id = trace_id
        response = await call_next(request)
        response.headers["X-Trace-Id"] = trace_id
        return response

    app.include_router(health.router, prefix="/api")
    app.include_router(farms.router, prefix="/api")
    app.include_router(farm_logs.router, prefix="/api")
    app.include_router(supply.router, prefix="/api")
    app.include_router(listings.router, prefix="/api")
    app.include_router(content.router, prefix="/api")
    app.include_router(compliance.router, prefix="/api")
    app.include_router(ops.router, prefix="/api")
    app.include_router(tasks.router, prefix="/api")
    app.include_router(trace.router, prefix="/api")
    app.include_router(logs.router, prefix="/api")

    # 农事记录的照片：/uploads/<farm_id>/<uuid>.jpg
    # 必须排在 "/" 静态挂载之前，否则会被 dist 的挂载抢走
    uploads = ROOT_DIR / "data" / "uploads"
    uploads.mkdir(parents=True, exist_ok=True)
    app.mount("/uploads", StaticFiles(directory=str(uploads)), name="uploads")

    # 整个 dist 挂在根路径：favicon / robots / 未来新增的静态文件都能取到。
    # API 路由与中间件先注册，因此不会被这个挂载抢走；未匹配的 /api/* 仍由路由返回 404。
    dist_dir = ROOT_DIR / "web" / "dist"
    if dist_dir.exists():
        app.mount("/", StaticFiles(directory=str(dist_dir), html=True), name="web")

    return app


app = create_app()