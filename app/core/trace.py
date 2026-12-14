"""trace_id：一次操作从规则到 AI 再到落库的唯一线索。"""

from __future__ import annotations

import uuid


def new_trace_id() -> str:
    return "tr_" + uuid.uuid4().hex[:16]