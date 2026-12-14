"""AI 商品文案生成（受限）。

流程：槽位 → 规则筛句 → LLM 组织语言 → 数字白名单校验 → 不通过则重试一次 → 仍不通过就报错。
报错后由批量接口计入 skipped，绝不用规则句冒充 AI 文案。
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.ai.gateway import LLMClient
from app.ai.prompts import LISTING_RETRY_SUFFIX, LISTING_SYSTEM, LISTING_USER
from app.ai.validators import find_violations
from app.core.errors import AIGuardRejected, ValidationFailed
from app.domain.rules import AI_MAX_TOKENS
from app.services.listing_engine import render_selling_points


@dataclass
class ListingCopy:
    trace_id: str
    text: str
    facts: list[str] = field(default_factory=list)
    attempts: int = 1
    violations: list[str] = field(default_factory=list)


def compose_listing_copy(
    slots: dict[str, str],
    client: LLMClient,
    trace_id: str,
) -> ListingCopy:
    facts = render_selling_points(slots)
    if not facts:
        raise ValidationFailed("槽位不足，无法生成任何卖点")

    fact_block = "\n".join(f"- {fact}" for fact in facts)
    user = LISTING_USER.format(facts=fact_block)

    last_violations: list[str] = []
    attempts = 0

    for attempt in range(2):
        attempts = attempt + 1
        text = client.complete(LISTING_SYSTEM, user, max_tokens=AI_MAX_TOKENS)
        violations = find_violations(text, slots)
        if not violations:
            return ListingCopy(
                trace_id=trace_id,
                text=text,
                facts=facts,
                attempts=attempts,
            )
        last_violations = violations
        user = user + LISTING_RETRY_SUFFIX.format(violations="、".join(violations))

    raise AIGuardRejected(
        "文案未通过数字白名单校验",
        {"violations": last_violations, "facts": facts},
    )