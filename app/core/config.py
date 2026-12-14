"""全局配置。密钥只从环境变量读取，不落代码、不落日志。"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.core.env import load_dotenv

load_dotenv()

ROOT_DIR = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    app_name: str = "众得云田 · 新农人智营台"
    version: str = "0.1.0"
    env: str = "dev"

    db_path: Path = ROOT_DIR / "data" / "app.db"

    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = ""
    llm_timeout_s: int = 15
    llm_max_retry: int = 1

    seed: int = 20261212

    ai_strict_mode: bool = True


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    db_path = Path(os.getenv("ZY_DB_PATH", str(ROOT_DIR / "data" / "app.db")))
    return Settings(
        env=os.getenv("ZY_ENV", "dev"),
        db_path=db_path,
        llm_base_url=os.getenv("ZY_LLM_BASE_URL", ""),
        llm_api_key=os.getenv("ZY_LLM_API_KEY", ""),
        llm_model=os.getenv("ZY_LLM_MODEL", ""),
        llm_timeout_s=int(os.getenv("ZY_LLM_TIMEOUT_S", "15")),
        llm_max_retry=int(os.getenv("ZY_LLM_MAX_RETRY", "1")),
        seed=int(os.getenv("ZY_SEED", "20261212")),
    )


def llm_configured(settings: Settings | None = None) -> bool:
    s = settings or get_settings()
    return bool(s.llm_base_url and s.llm_api_key and s.llm_model)