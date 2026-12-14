"""极简 .env 加载器（零依赖）。

约束：只填充尚未存在的环境变量，不覆盖外部注入；不打印、不记录任何值。
"""

from __future__ import annotations

import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_ENV_FILE = ROOT_DIR / ".env"


def parse_env_text(text: str) -> dict[str, str]:
    result: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            result[key] = value
    return result


def load_dotenv(path: Path | None = None, override: bool = False) -> dict[str, str]:
    env_file = path or DEFAULT_ENV_FILE
    if not env_file.exists():
        return {}
    parsed = parse_env_text(env_file.read_text(encoding="utf-8"))
    for key, value in parsed.items():
        if override or key not in os.environ:
            os.environ[key] = value
    return parsed