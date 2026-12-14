"""生成演示数据：农场 + 供给库 + 品控 + 商品 + 订单履约。

用法：
    python scripts/seed_demo.py --reset

数据真实性：
- 天气来自真实第三方观测（real）
- 积温、采收期、产量为推算（derived）
- 供给库、订单、履约、农户身份为演示数据（simulated）
"""

from __future__ import annotations

import argparse
import csv
import shutil
import sys
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.core.config import get_settings  # noqa: E402
from app.ingestion.weather_to_db import load_weather_csv  # noqa: E402
from app.repos.base import dumps, get  # noqa: E402
from app.repos.db import init_db, transaction  # noqa: E402
from app.services.farm_builder import FarmDraft, build_farm  # noqa: E402

SKU_SEEDS = [
    ("赣南脐橙", "5斤装", 450),
    ("赣南脐橙", "10斤装", 880),
    ("赣南脐橙", "精品礼盒8斤", 980),
    ("赣南脐橙", "大果5斤装", 520),
    ("赣南脐橙", "中果5斤装", 420),
    ("赣南脐橙", "小果5斤装", 350),
    ("南丰蜜桔", "3斤装", 290),
    ("南丰蜜桔", "5斤装", 450),
    ("南丰蜜桔", "8斤装", 690),
    ("南丰蜜桔", "精品礼盒5斤", 620),
    ("沙田柚", "2个装", 560),
    ("沙田柚", "4个装", 1050),
    ("沙田柚", "礼盒4个装", 1180),
    ("寻乌蜜桔", "5斤装", 430),
    ("寻乌蜜桔", "10斤装", 820),
    ("信丰脐橙", "5斤装", 470),
    ("信丰脐橙", "10斤装", 900),
    ("会昌桔柚", "5斤装", 390),
    ("会昌桔柚", "8斤装", 600),
    ("赣南脐橙", "企业团购20斤", 1680),
]


def seed_supply_skus(conn) -> None:
    now_source = "演示供给库（simulated）"
    for index, (name, spec, price) in enumerate(SKU_SEEDS, start=1):
        conn.execute(
            """
            INSERT OR REPLACE INTO supply_sku
                (id, name, category, spec, unit, origin_region, base_price_cent, grade_std, shelf_life_days, cold_chain, reality)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                f"sku_{index:03d}",
                name,
                "柑橘",
                spec,
                "箱",
                "江西省赣州市",
                price,
                "A/B/C 三级",
                30,
                0,
                "simulated",
            ),
        )


def seed_qc(conn, batch_id: str) -> None:
    now = datetime.now().isoformat(timespec="seconds")
    items = [
        ("sugar_brix", 12.6, "≥9.0", "A"),
        ("fruit_diameter_mm", 72.0, "≥50", "A"),
        ("defect_ratio", 0.02, "≤10.0%", "A"),
    ]
    for item, value, std, grade in items:
        conn.execute(
            """
            INSERT INTO qc_event (id, batch_id, order_id, type, item, value, std, grade, conclusion, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (f"qc_seed_{item}", batch_id, None, "outgoing", item, value, std, grade, None, now),
        )
    conn.execute("UPDATE batch SET grade = 'A' WHERE id = ?", (batch_id,))


def seed_listing_and_orders(conn, farm_id: str, batch_id: str) -> None:
    now = datetime.now()
    listing_id = "lst_seed_001"
    conn.execute(
        """
        INSERT OR REPLACE INTO listing
            (id, farm_id, batch_id, supply_sku_id, title, price_cent, stock, status, idem_key, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            listing_id,
            farm_id,
            batch_id,
            "sku_020",
            "赣南脐橙 企业团购20斤",
            1680,
            120,
            "published",
            f"{farm_id}:{batch_id}:sku_020",
            now.isoformat(),
        ),
    )
    conn.execute(
        """
        INSERT OR REPLACE INTO content_asset
            (id, farm_id, listing_id, type, body_json, slot_refs_json, ai_trace_id, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "cnt_seed_001",
            farm_id,
            listing_id,
            "detail",
            dumps(
                {
                    "text": "生长期积温 4119.5℃，批次 B-FARM_LI 于 2025-10-29 采收，糖度 12.6°Bx。",
                    "points": [],
                    "source": "rule",
                }
            ),
            dumps({}),
            None,
            "generated",
            now.isoformat(),
        ),
    )

    created = now - timedelta(days=2)
    conn.execute(
        'INSERT OR REPLACE INTO "order" (id, listing_id, buyer_masked, qty, amount_cent, status, promised_at, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
        (
            "ord_seed_001",
            listing_id,
            "138****1234",
            1,
            1680,
            "delivered",
            (created + timedelta(days=3)).isoformat(),
            created.isoformat(),
        ),
    )
    conn.execute(
        "INSERT OR REPLACE INTO fulfillment (id, order_id, warehouse, carrier, pick_at, ship_at, arrive_at, delay_reason, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            "ful_seed_001",
            "ord_seed_001",
            "赣州集货仓",
            "cold_chain_standard",
            (created + timedelta(hours=6)).isoformat(),
            (created + timedelta(days=1)).isoformat(),
            (created + timedelta(days=2)).isoformat(),
            "none",
            "arrived",
        ),
    )

    created2 = now - timedelta(days=6)
    conn.execute(
        'INSERT OR REPLACE INTO "order" (id, listing_id, buyer_masked, qty, amount_cent, status, promised_at, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
        (
            "ord_seed_002",
            listing_id,
            "139****5678",
            2,
            3360,
            "after_sale",
            (created2 + timedelta(days=3)).isoformat(),
            created2.isoformat(),
        ),
    )
    conn.execute(
        "INSERT OR REPLACE INTO fulfillment (id, order_id, warehouse, carrier, pick_at, ship_at, arrive_at, delay_reason, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            "ful_seed_002",
            "ord_seed_002",
            "赣州集货仓",
            "cold_chain_standard",
            (created2 + timedelta(days=2)).isoformat(),
            (created2 + timedelta(days=3)).isoformat(),
            (created2 + timedelta(days=6)).isoformat(),
            "capacity",
            "delayed",
        ),
    )

    conn.execute(
        "INSERT OR REPLACE INTO trace_code (code, batch_id, qc_ids_json, fulfillment_id, verify_count, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        ("TR-DEMO0001", batch_id, dumps([]), "ful_seed_001", 3, now.isoformat()),
    )

    # 底线 3：演示用证书。只给「有机」一张，故意不给「绿色食品 / 地理标志」，
    # 这样演示时能同时看到「有证书放行」和「没证书被拦」两种结果。
    conn.execute(
        """
        INSERT OR REPLACE INTO certificate
            (id, farm_id, cert_type, cert_no, issuer, valid_from, valid_to, status, evidence_note, reality)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'valid', ?, 'simulated')
        """,
        (
            "cert_seed_organic",
            farm_id,
            "organic",
            "ORG-DEMO-2026-0001",
            "演示认证机构（非真实）",
            "2024-01-01",
            "2028-12-31",
            "演示数据：用于验证「有证书即可放行」的链路，不作为真实资质",
        ),
    )

    seed_farm_logs(conn, farm_id)


def seed_farm_logs(conn, farm_id: str) -> None:
    """演示用农事记录：让溯源页一打开就有内容（含一张照片）。

    日期与批次对齐（播种 2025-03-01 / 采收 2025-10-29），避免出现「采收后还在施肥」。
    照片从 data/seed 复制到 data/uploads，跟真实上传走同一条读取路径。
    """
    uploads = ROOT / "data" / "uploads" / farm_id
    uploads.mkdir(parents=True, exist_ok=True)
    photo_src = ROOT / "data" / "seed" / "demo_orchard.jpg"
    photo_path = None
    if photo_src.exists():
        name = "seed_orchard.jpg"
        shutil.copyfile(photo_src, uploads / name)
        photo_path = f"/uploads/{farm_id}/{name}"

    rows = [
        (
            "fl_seed_01",
            "fertilize",
            "施了一次腐熟有机肥，每亩 40 斤，雨前撒施",
            "2025-04-10",
            None,
        ),
        (
            "fl_seed_02",
            "pesticide",
            "生物农药两次，重点喷叶背，间隔 7 天；用药后 21 天才采",
            "2025-06-22",
            photo_path,
        ),
        (
            "fl_seed_03",
            "irrigate",
            "伏旱，滴灌补水 3 次，每次 2 小时",
            "2025-08-15",
            None,
        ),
    ]
    for log_id, log_type, note, when, photo in rows:
        conn.execute(
            "INSERT OR REPLACE INTO farm_log (id, farm_id, log_type, note, photo_path, occurred_at, actor, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (log_id, farm_id, log_type, note, photo, when, "农户本人", when + "T08:00:00+00:00"),
        )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="删除现有库后重建")
    args = parser.parse_args()

    settings = get_settings()
    if args.reset and settings.db_path.exists():
        settings.db_path.unlink()
        for suffix in ("-wal", "-shm"):
            side = Path(str(settings.db_path) + suffix)
            if side.exists():
                side.unlink()
        print(f"[reset] removed {settings.db_path}")

    init_db(settings.db_path)
    weather_path = ROOT / "data" / "raw" / "weather_ganzhou.csv"
    if not weather_path.exists():
        raise SystemExit(f"缺天气数据: {weather_path}，先运行 scripts/fetch_weather.py")

    weather = load_weather_csv(weather_path)
    draft = FarmDraft(
        farmer_id="farmer_li",
        farmer_name="李响",
        farm_id="farm_li",
        farm_name="李响的柑橘园",
        region_code="360703",
        lng=114.76,
        lat=25.66,
        total_mu=8.0,
        crop_category="柑橘",
        season_start=date(2025, 3, 1),
    )

    with transaction(settings.db_path) as conn:
        summary = build_farm(conn, draft, weather)
        seed_supply_skus(conn)
        seed_qc(conn, summary["batch_id"])
        seed_listing_and_orders(conn, summary["farm_id"], summary["batch_id"])

    print("[seed] 演示数据已生成")
    for key, value in summary.items():
        print(f"  {key} = {value}")
    print(f"  supply_skus = {len(SKU_SEEDS)}")
    print("  farm_id = farm_li, listing = lst_seed_001, trace = TR-DEMO0001")


if __name__ == "__main__":
    main()