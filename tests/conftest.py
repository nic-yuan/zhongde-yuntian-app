"""共享测试夹具。

注意：环境变量必须在导入 app 之前设置，因为 Settings 走 lru_cache。
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

_TMP_DIR = Path(tempfile.mkdtemp(prefix="zy-test-"))
os.environ.setdefault("ZY_ENV", "test")
os.environ["ZY_DB_PATH"] = str(_TMP_DIR / "test.db")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import create_app  # noqa: E402
from app.repos.db import init_db  # noqa: E402


@pytest.fixture(scope="session")
def db_path() -> Path:
    path = Path(os.environ["ZY_DB_PATH"])
    init_db(path)
    return path


@pytest.fixture()
def client(db_path: Path):
    with TestClient(create_app()) as test_client:
        yield test_client