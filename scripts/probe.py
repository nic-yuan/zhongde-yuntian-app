"""产品级探针：不测「正常路径」，专测边界、幂等、越界与性能。

用法：python scripts/probe.py
注意：会写入测试数据，跑完请执行 `python scripts/seed_demo.py --reset` 复原。
"""

from __future__ import annotations

import sqlite3
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.main import create_app  # noqa: E402

FINDINGS: list[tuple[str, str]] = []


def note(severity: str, text: str) -> None:
    FINDINGS.append((severity, text))
    print(f"  [{severity}] {text}")


def count(table: str) -> int:
    conn = sqlite3.connect(str(get_settings().db_path))
    try:
        return int(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
    finally:
        conn.close()


def seed_probe_sku() -> None:
    conn = sqlite3.connect(str(get_settings().db_path))
    try:
        conn.execute(
            """
            INSERT OR REPLACE INTO supply_sku
                (id, name, category, spec, unit, origin_region, base_price_cent, grade_std, shelf_life_days, cold_chain, reality)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            ("sku_probe_leaf", "探针叶菜", "叶菜", "1斤装", "箱", "测试区", 300, "A/B/C", 7, 0, "simulated"),
        )
        conn.commit()
    finally:
        conn.close()


def main() -> None:
    with TestClient(create_app()) as client:
        print("== 1 错误语义 ==")
        r = client.get("/api/farms/not-exist")
        print("  farm 404 ->", r.status_code, r.json().get("detail", {}).get("code"))
        r = client.post("/api/farms", json={})
        print("  farms 缺字段 ->", r.status_code)
        r = client.get("/api/trace/NOPE")
        print("  trace 404 ->", r.status_code, r.json().get("detail", {}).get("code"))
        r = client.get("/api/logs/not-exist")
        print("  logs 不存在 ->", r.status_code, r.json())
        if r.status_code == 200:
            note("低", "/api/logs/{trace_id} 查不到时返回 200 + count=0，语义上应为 404")

        print("== 2 AI 严格模式 ==")
        r = client.post(
            "/api/listings/batch",
            json={"farm_id": "farm_li", "supply_sku_ids": ["sku_001"], "mode": "ai"},
        ).json()
        print("  ai 模式 ->", r["generated"], r["skipped"], r["items"][0].get("reason"))
        if r["skipped"] != 1:
            note("高", "未配置凭证时 AI 模式没有按预期跳过")

        print("== 3 批量上架幂等性 ==")
        before = count("listing")
        payload = {"farm_id": "farm_li", "supply_sku_ids": ["sku_001"], "mode": "rule"}
        client.post("/api/listings/batch", json=payload)
        client.post("/api/listings/batch", json=payload)
        after = count("listing")
        print(f"  listing {before} -> {after}（连续两次同请求）")
        if after - before == 2:
            note("中", "批量上架没有幂等键，重复点击会重复生成商品（演示时容易点出重复商品）")

        print("== 4 品控重复与溯源重复 ==")
        qc_before = count("qc_event")
        for _ in range(2):
            client.post(
                "/api/ops/qc/inspect",
                json={
                    "category": "柑橘",
                    "batch_id": "batch_farm_li",
                    "measurements": {"sugar_brix": 12.6, "fruit_diameter_mm": 72, "defect_ratio": 0.02},
                },
            )
        qc_after = count("qc_event")
        trace = client.get("/api/trace/TR-DEMO0001").json()
        print(f"  qc_event {qc_before} -> {qc_after}；溯源检测项 {len(trace.get('qc_items', []))} 条")
        if len(trace.get("qc_items", [])) > 3:
            note("中", "同一批次重复品控后，溯源页检测项会重复展示（缺少按检测项去重/版本）")

        print("== 5 多农场任务越界 ==")
        farm_payload = {
            "farmer_name": "王小明",
            "farm_name": "王小明的柑橘园",
            "total_mu": 3,
            "season_start": "2025-03-01",
        }
        created = client.post("/api/farms", json=farm_payload).json()
        farm_id = created.get("farm_id")
        again = client.post("/api/farms", json=farm_payload).json()
        stable = again.get("farm_id") == farm_id
        print(f"  同名重复创建 farm_id 稳定 -> {stable}（{farm_id}）")
        if not stable:
            note("中", "同名农场重复创建得到不同 ID，会产生重复主体")
        tasks = client.get("/api/tasks/daily", params={"farmer_id": "farmer_王小明"}).json()
        others = [task for task in tasks["tasks"] if "ord_seed_002" in str(task["reason"])]
        print(f"  新农场 {farm_id} 的任务数 {len(tasks['tasks'])}，其中包含他人售后 {len(others)} 条")
        if others:
            note("高", "每日任务里的售后/延误候选未按 farmer 过滤，多农场时会把别人的售后排进来")

        print("== 6 稳定 ID 路由 ==")
        r = client.get(f"/api/farms/{farm_id}")
        print(f"  GET /api/farms/{farm_id} -> {r.status_code}")
        if r.status_code != 200:
            note("中", "农场 ID 直接用中文姓名生成，URL 传递与日志检索都容易出问题")

        print("== 7 性能 ==")
        start = time.perf_counter()
        for _ in range(30):
            client.get("/api/health")
        avg = (time.perf_counter() - start) / 30 * 1000
        print(f"  /api/health 平均 {avg:.1f} ms")
        if avg > 20:
            note("低", f"/api/health 平均 {avg:.1f} ms，每次请求都查 sqlite_master，偏慢")

        start = time.perf_counter()
        for _ in range(10):
            client.get("/api/tasks/daily", params={"farmer_id": "farmer_li"})
        avg_tasks = (time.perf_counter() - start) / 10 * 1000
        print(f"  /api/tasks/daily 平均 {avg_tasks:.1f} ms（含逐条写入）")

        print("== 8 CORS 与 trace 头 ==")
        r = client.options(
            "/api/health",
            headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "GET"},
        )
        allow = r.headers.get("access-control-allow-origin")
        print("  CORS allow-origin ->", allow)
        if allow == "*":
            note("低", "CORS 放开为 *，演示无碍，但对外部署应收敛到白名单")

        print("== 9 品类匹配 ==")
        seed_probe_sku()
        cross = client.post(
            "/api/listings/batch",
            json={"farm_id": "farm_li", "supply_sku_ids": ["sku_probe_leaf"], "mode": "rule"},
        ).json()
        reason = cross["items"][0].get("reason") if cross["items"] else None
        print("  跨品类上架 ->", cross["generated"], cross["skipped"], reason)
        if "品类不匹配" not in str(reason):
            note("高", "跨品类 SKU 未被拦截，会挂到不匹配的农场上")

        print("== 10 入参上限 ==")
        r = client.post(
            "/api/listings/batch",
            json={"farm_id": "farm_li", "supply_sku_ids": [f"sku_{i:03d}" for i in range(1, 52)]},
        )
        print("  51 个 SKU ->", r.status_code)
        if r.status_code == 422:
            print("    （符合契约 max_length=50）")

    print("\n== 结论 ==")
    high = [item for item in FINDINGS if item[0] == "高"]
    mid = [item for item in FINDINGS if item[0] == "中"]
    low = [item for item in FINDINGS if item[0] == "低"]
    print(f"  高 {len(high)} / 中 {len(mid)} / 低 {len(low)}")
    print("  跑完请执行：python scripts/seed_demo.py --reset")


if __name__ == "__main__":
    main()