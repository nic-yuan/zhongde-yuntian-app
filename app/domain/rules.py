"""口径常量与规则表骨架。

纪律：
1. 金额一律整数分（cent），禁止 float。
2. 重量一律整数克（g）。
3. 标 PLACEHOLDER 的参数必须在 W2 用实测数据回填，回填前不得对外宣称是真实基准。
4. 规则表是「可复制性」的载体：换县只换参数，不改代码。
"""

from __future__ import annotations

from typing import Any

MONEY_UNIT = "cent"
WEIGHT_UNIT = "g"

# ---------------------------------------------------------------------------
# 价格口径：listing.price_cent = supply_sku.base_price_cent × 等级系数 × 渠道系数
# ---------------------------------------------------------------------------
GRADE_COEF: dict[str, float] = {"A": 1.0, "B": 0.85, "C": 0.70}

CHANNEL_COEF: dict[str, float] = {
    "community": 1.00,
    "ecommerce": 1.12,
    "wholesale": 0.82,
}

# ---------------------------------------------------------------------------
# 品控分级规则骨架（PLACEHOLDER：阈值待按品类等级标准回填）
# 结构：品类 -> 检测项 -> {A/B/C 阈值}，低于 C 判 reject
# ---------------------------------------------------------------------------
GRADE_RULES: dict[str, dict[str, dict[str, float]]] = {
    "柑橘": {
        "sugar_brix": {"A": 12.0, "B": 10.5, "C": 9.0},
        "fruit_diameter_mm": {"A": 70.0, "B": 60.0, "C": 50.0},
        "defect_ratio": {"A": 0.02, "B": 0.05, "C": 0.10},
    },
    "叶菜": {
        "leaf_width_mm": {"A": 25.0, "B": 18.0, "C": 12.0},
        "defect_ratio": {"A": 0.02, "B": 0.05, "C": 0.10},
        "yellow_leaf_ratio": {"A": 0.01, "B": 0.03, "C": 0.06},
    },
    "禽蛋": {
        "egg_weight_g": {"A": 60.0, "B": 55.0, "C": 48.0},
        "crack_ratio": {"A": 0.005, "B": 0.02, "C": 0.05},
    },
}

# 检测项方向：higher = 越大越好，lower = 越小越好
GRADE_DIRECTION: dict[str, dict[str, str]] = {
    "柑橘": {
        "sugar_brix": "higher",
        "fruit_diameter_mm": "higher",
        "defect_ratio": "lower",
    },
    "叶菜": {
        "leaf_width_mm": "higher",
        "defect_ratio": "lower",
        "yellow_leaf_ratio": "lower",
    },
    "禽蛋": {
        "egg_weight_g": "higher",
        "crack_ratio": "lower",
    },
}

GRADE_RULES_META: dict[str, Any] = {
    "status": "provisional",
    "source": "行业通行分级要素（果径/糖度/缺陷率等）",
    "note": "阈值属暂行值，待按品类等级标准复核；复核后只改本表，不改判定代码",
    "categories": ["柑橘", "叶菜", "禽蛋"],
    "reviewed_at": None,
}

# ---------------------------------------------------------------------------
# 品种参数（provisional：生育期与积温需求待按当地农技资料复核）
# 这是「可复制性」的核心：换品种只换本表，不改算法
# ---------------------------------------------------------------------------
CROP_VARIETIES: dict[str, dict[str, Any]] = {
    "柑橘": {
        "id": "cv-citrus-gannan",
        "name": "赣南脐橙",
        "category": "柑橘",
        "cycle_days": 275,
        "gdd_required": 3900.0,
        "base_temp_c": 10.0,
    },
}

# 亩产参数（provisional：待按基地实测产量回填）
YIELD_PER_MU_KG: dict[str, float] = {"柑橘": 1000.0}

CROP_RULES_META: dict[str, Any] = {
    "status": "provisional",
    "note": "生育期、积温需求、亩产均为暂行参数，待被基地实测数据替换",
    "reviewed_at": None,
}

# ---------------------------------------------------------------------------
# 卖点规则（v0.3 定稿：品控驱动，不依赖外部土壤/营养库）
# 槽位齐全才允许生成该句；槽位缺失则该句不出现。
# ---------------------------------------------------------------------------
SELLING_POINT_RULES: list[dict[str, Any]] = [
    {
        "key": "gdd",
        "requires": ["gdd"],
        "template": "生长期积温 {gdd}℃，果实成熟更充分",
    },
    {
        "key": "brix",
        "requires": ["sugar_brix"],
        "template": "采摘批次实测糖度 {sugar_brix}°Bx",
    },
    {
        "key": "size",
        "requires": ["fruit_diameter_mm"],
        "template": "果径 {fruit_diameter_mm}mm，按等级标准人工分选",
    },
    {
        "key": "defect",
        "requires": ["defect_ratio_text"],
        "template": "外观缺陷率 {defect_ratio_text}，出库前逐批抽检",
    },
    {
        "key": "trace",
        "requires": ["batch_no", "harvest_date"],
        "template": "批次 {batch_no}，{harvest_date} 采收，可扫码溯源",
    },
]


def format_slot(key: str, value: Any) -> tuple[str, Any]:
    """把原始检测值转成文案可用槽位（避免把 0.02 直接写成 2%）。"""
    if key == "defect_ratio" and isinstance(value, (int, float)):
        return "defect_ratio_text", f"{value * 100:.1f}%"
    return key, value

# ---------------------------------------------------------------------------
# 履约承诺时效（PLACEHOLDER：W2 用真实履约分布回填）
# ---------------------------------------------------------------------------
PROMISE_DAYS_BY_CARRIER: dict[str, int] = {
    "cold_chain_next_day": 1,
    "cold_chain_standard": 3,
    "express_standard": 4,
}

FULFILLMENT_RULES_META: dict[str, Any] = {
    "status": "frozen",
    "decision": "C 只做规则时效（按运输方式定承诺天数）",
    "note": "不做时效分布与延误概率；延误事实仍按规则判定并留痕",
    "frozen_at": "2026-11-19",
}

# ---------------------------------------------------------------------------
# 每日任务优先级权重（确定性排序，AI 只负责解释）
# ---------------------------------------------------------------------------
TASK_WEIGHT: dict[str, float] = {
    "after_sale": 100.0,
    "harvest": 80.0,
    "fulfillment": 60.0,
    "listing": 40.0,
    "content": 20.0,
}

# ---------------------------------------------------------------------------
# 溯源下钻允许展示的字段白名单（防止地理信息过度暴露）
# ---------------------------------------------------------------------------
TRACE_VISIBLE_FIELDS: tuple[str, ...] = (
    "batch_no",
    "harvest_date",
    "grade",
    "qc_items",
    "origin_region_name",
    "logistics_status",
)

# ---------------------------------------------------------------------------
# AI 输出护栏配置
# ---------------------------------------------------------------------------
AI_NUMBER_WHITELIST_ENABLED = True
AI_MAX_RETRY = 1
AI_MAX_TOKENS = 800

AI_STRICT_MODE_NOTE = "LLM 不可用时显式报错，不回退模板冒充 AI"


def selling_point_keys() -> list[str]:
    return [rule["key"] for rule in SELLING_POINT_RULES]


def required_slots() -> set[str]:
    slots: set[str] = set()
    for rule in SELLING_POINT_RULES:
        slots.update(rule["requires"])
    return slots