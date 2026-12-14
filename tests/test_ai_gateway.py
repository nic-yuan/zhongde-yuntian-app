"""AI 限流与校验测试（注入 FakeClient，不依赖网络与凭证）。"""

from __future__ import annotations

import pytest

from app.ai.gateway import HttpLLMClient
from app.ai.listing_writer import compose_listing_copy
from app.core.config import Settings
from app.core.errors import AIGuardRejected, AINotAvailable, ValidationFailed
from app.services.listing_engine import build_slots

SLOTS = build_slots(
    batch_no="B-FARM_LI",
    harvest_date="2025-10-29",
    grade="A",
    gdd=4119.5,
    measurements={"sugar_brix": 12.6, "fruit_diameter_mm": 72.0, "defect_ratio": 0.02},
)


class FakeClient:
    def __init__(self, responses: list[str]) -> None:
        self.responses = responses
        self.calls = 0
        self.last_user = ""

    def complete(self, system: str, user: str, max_tokens: int = 800) -> str:
        self.last_user = user
        index = min(self.calls, len(self.responses) - 1)
        self.calls += 1
        return self.responses[index]


def test_compliant_copy_passes() -> None:
    client = FakeClient(["生长期积温 4119.5℃，批次 B-FARM_LI 于 2025-10-29 采收。"])
    result = compose_listing_copy(SLOTS, client, trace_id="tr_test")
    assert result.attempts == 1
    assert "4119.5" in result.text


def test_invented_number_rejected_after_retry() -> None:
    client = FakeClient(["甜度比普通果高 30%，生长期积温 4119.5℃。"])
    with pytest.raises(AIGuardRejected):
        compose_listing_copy(SLOTS, client, trace_id="tr_test")
    assert client.calls == 2


def test_retry_recovers_when_second_attempt_is_clean() -> None:
    client = FakeClient(
        [
            "甜度比普通果高 30%。",
            "生长期积温 4119.5℃，糖度 12.6°Bx。",
        ]
    )
    result = compose_listing_copy(SLOTS, client, trace_id="tr_test")
    assert result.attempts == 2
    assert "30" not in result.text


def test_retry_prompt_mentions_violation() -> None:
    client = FakeClient(["甜度比普通果高 30%。", "生长期积温 4119.5℃。"])
    compose_listing_copy(SLOTS, client, trace_id="tr_test")
    assert "30" in client.last_user


def test_empty_slots_rejected_before_llm() -> None:
    client = FakeClient(["any"])
    with pytest.raises(ValidationFailed):
        compose_listing_copy({"batch_no": "B-1"}, client, trace_id="tr_test")
    assert client.calls == 0


def test_unconfigured_gateway_raises_not_available() -> None:
    settings = Settings(llm_base_url="", llm_api_key="", llm_model="")
    client = HttpLLMClient(settings)
    with pytest.raises(AINotAvailable):
        client.complete("sys", "user")


def test_gateway_does_not_leak_key_in_error() -> None:
    settings = Settings(
        llm_base_url="http://127.0.0.1:9",
        llm_api_key="secret-key-value",
        llm_model="demo",
        llm_timeout_s=2,
        llm_max_retry=0,
    )
    client = HttpLLMClient(settings)
    with pytest.raises(AINotAvailable) as excinfo:
        client.complete("sys", "user")
    assert "secret-key-value" not in str(excinfo.value)