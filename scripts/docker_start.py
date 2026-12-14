"""容器启动器：建库 → 空库则灌种子 → 起服务。

为什么要它：
    `data/app.db` 被 gitignore（二进制、会变），所以镜像里没有演示库。
    直接跑 `run_all.py` 只会建空表，打开是白板。
    这里在启动时判断：farm 表为空就灌一次种子（含农场/批次/商品/订单/证书），
    再起 uvicorn。这样 `docker run` 一次就有完整演示数据。
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.core.config import get_settings  # noqa: E402
from app.repos.db import init_db, open_db  # noqa: E402


def _farm_count() -> int:
    with open_db() as conn:
        row = conn.execute("SELECT COUNT(*) AS n FROM farm").fetchone()
    return int(row["n"])


def main() -> None:
    settings = get_settings()
    settings.db_path.parent.mkdir(parents=True, exist_ok=True)
    init_db(settings.db_path)
    print(f"[start] db = {settings.db_path}", flush=True)

    if _farm_count() == 0:
        print("[start] 空库，灌演示种子 …", flush=True)
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "seed_demo.py"), "--reset"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
        )
        print(result.stdout[-800:], flush=True)
        if result.returncode != 0:
            print(result.stderr[-800:], flush=True)
            raise SystemExit("[start] 种子灌入失败")
        print(f"[start] 种子完成，农场数 = {_farm_count()}", flush=True)
    else:
        print(f"[start] 已有数据，农场数 = {_farm_count()}", flush=True)

    port = os.getenv("PORT", "8000")
    os.execvp(
        sys.executable,
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "0.0.0.0",
            "--port",
            str(port),
        ],
    )


if __name__ == "__main__":
    main()
