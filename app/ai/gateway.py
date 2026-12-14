"""LLM 网关。

严格版：
- 未配置凭证 → 直接抛 `AINotAvailable`，不回退模板、不假装有 AI。
- 超时 / 重试由配置控制；重试后仍失败同样抛错。
- 密钥只在请求头中出现，不写日志、不回传前端。
"""

from __future__ import annotations

from typing import Protocol

import httpx

from app.core.config import Settings, get_settings, llm_configured
from app.core.errors import AINotAvailable


class LLMClient(Protocol):
    def complete(self, system: str, user: str, max_tokens: int = 800) -> str: ...


class HttpLLMClient:
    """OpenAI 兼容接口（华为云 ModelArts Studio 等）。"""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def _endpoint(self) -> str:
        base = self.settings.llm_base_url.rstrip("/")
        if not base.endswith("/v1"):
            base += "/v1"
        return base + "/chat/completions"

    def complete(self, system: str, user: str, max_tokens: int = 800) -> str:
        if not llm_configured(self.settings):
            raise AINotAvailable("LLM 未配置：缺少 base_url / api_key / model")

        payload = {
            "model": self.settings.llm_model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0.3,
            "max_tokens": max_tokens,
        }
        headers = {"Authorization": f"Bearer {self.settings.llm_api_key}"}

        last_error: Exception | None = None
        for _ in range(self.settings.llm_max_retry + 1):
            try:
                response = httpx.post(
                    self._endpoint(),
                    json=payload,
                    headers=headers,
                    timeout=self.settings.llm_timeout_s,
                )
                response.raise_for_status()
                data = response.json()
                return str(data["choices"][0]["message"]["content"]).strip()
            except Exception as exc:  # noqa: BLE001 - 统一转换为 AI 不可用
                last_error = exc

        raise AINotAvailable(f"LLM 调用失败：{type(last_error).__name__}")


def get_client() -> LLMClient:
    return HttpLLMClient()