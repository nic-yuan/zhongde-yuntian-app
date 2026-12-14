"""一键启动：建库 + 起后端。

用法：
    python scripts/run_all.py            # 默认 127.0.0.1:8000
    python scripts/run_all.py --port 8080
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.core.config import get_settings  # noqa: E402
from app.repos.db import init_db  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="众得云田 · 新农人智营台 启动器")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--reload", action="store_true")
    args = parser.parse_args()

    settings = get_settings()
    init_db(settings.db_path)
    print(f"[init] db   = {settings.db_path}")
    print(f"[init] env  = {settings.env}")
    print(f"[init] llm  = {'configured' if settings.llm_api_key else 'not configured (strict mode)'}")
    print(f"[run ] http://{args.host}:{args.port}/api/health")
    print(f"[docs] http://{args.host}:{args.port}/docs")

    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        app_dir=str(ROOT),
    )


if __name__ == "__main__":
    main()