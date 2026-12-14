"""AI 输出护栏。

核心：数字白名单。
规则：
1. 文案中的每个数字都必须能在槽位表（或槽位字符串内的数字）中找到出处。
2. 日期必须精确等于槽位中的日期。
3. 校验不通过就不许出文案——重试一次后仍失败则该 SKU 跳过。

这是「AI 写的每句卖点背后都有数据」的硬实现，不是口头承诺。
"""

from __future__ import annotations

import re

DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}|\d{4}年\d{1,2}月\d{1,2}日")
NUM_RE = re.compile(r"\d+(?:\.\d+)?")


def _normalize(number_text: str) -> str:
    """把 12.60 / 12.6 / 012.6 统一成 12.6，避免格式差异造成误判。"""
    value = float(number_text)
    if value == int(value):
        return str(int(value))
    return f"{value:.6f}".rstrip("0").rstrip(".")


def allowed_numbers(slots: dict[str, object]) -> set[str]:
    allowed: set[str] = set()
    for value in slots.values():
        text = value if isinstance(value, str) else str(value)
        for match in NUM_RE.finditer(text):
            allowed.add(_normalize(match.group()))
    return allowed


def allowed_dates(slots: dict[str, object]) -> set[str]:
    dates: set[str] = set()
    for value in slots.values():
        if isinstance(value, str):
            dates.update(DATE_RE.findall(value))
    return dates


def find_violations(text: str, slots: dict[str, object]) -> list[str]:
    """返回违规 token 列表；空列表表示通过。"""
    violations: list[str] = []

    for found in DATE_RE.findall(text):
        if found not in allowed_dates(slots):
            violations.append(found)

    stripped = DATE_RE.sub(" ", text)
    allowed = allowed_numbers(slots)
    for match in NUM_RE.finditer(stripped):
        token = match.group()
        if _normalize(token) not in allowed:
            violations.append(token)

    return violations


def passes(text: str, slots: dict[str, object]) -> bool:
    return not find_violations(text, slots)