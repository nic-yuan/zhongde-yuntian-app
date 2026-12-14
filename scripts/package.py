"""打包交付物。

用法：
    python scripts/package.py

产物：
    dist_package/zhongde-yuntian-<日期>/
    dist_package/zhongde-yuntian-<日期>.zip
"""

from __future__ import annotations

import shutil
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache", "node_modules", ".git")


def copy_dir(src: Path, dst: Path) -> None:
    if src.exists():
        shutil.copytree(src, dst, ignore=IGNORE)


def main() -> None:
    stamp = date.today().isoformat()
    target = ROOT / "dist_package" / f"zhongde-yuntian-{stamp}"
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)

    for name in ["app", "scripts", "docs", "data", "web", "ppt"]:
        copy_dir(ROOT / name, target / name)

    for name in ["README.md", "requirements.txt", "Dockerfile", ".env.example", "pytest.ini"]:
        src = ROOT / name
        if src.exists():
            shutil.copy2(src, target / name)

    for junk in [
        target / "web" / "node_modules",

        target / "web" / "package-lock.json",
        target / "data" / "app.db-wal",
        target / "data" / "app.db-shm",
    ]:
        if junk.is_dir():
            shutil.rmtree(junk, ignore_errors=True)
        elif junk.exists():
            junk.unlink()

    archive = shutil.make_archive(str(target), "zip", root_dir=target.parent, base_dir=target.name)

    print(f"[ok] dir  = {target}")
    print(f"[ok] zip  = {archive}")
    print("[check] 打包内容包含：app / web/dist / data/raw/*.csv / data/app.db / docs")


if __name__ == "__main__":
    sys.exit(main())