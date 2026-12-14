"""端到端冒烟：在进程内启动应用，按主流程调用全部接口。

用法：
    python scripts/smoke_api.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import create_app  # noqa: E402

FAILURES: list[str] = []


def check(name: str, condition: bool, extra: object = "") -> None:
    print(f"{'PASS' if condition else 'FAIL'}  {name}  {extra}")
    if not condition:
        FAILURES.append(name)


def main() -> None:
    with TestClient(create_app()) as client:
        health = client.get("/api/health").json()
        check("health", health["status"] == "ok", f"tables={health['table_count']}")

        meta = client.get("/api/meta").json()
        check("meta", meta["money_unit"] == "cent", meta["selling_point_keys"])

        skus = client.get("/api/supply-skus", params={"category": "柑橘"}).json()
        check("supply-skus", len(skus) >= 20, len(skus))

        batch = client.post(
            "/api/listings/batch",
            json={
                "farm_id": "farm_li",
                "supply_sku_ids": ["sku_001", "sku_002", "sku_003"],
                "channel": "community",
                "mode": "rule",
            },
        ).json()
        check(
            "listings-batch",
            batch["generated"] + batch["skipped"] == 3,
            (batch["generated"], batch["skipped"]),
        )

        listing_id = batch["items"][0]["listing_id"]
        detail = client.get(f"/api/listings/{listing_id}").json()
        check("listing-detail", detail["content"]["source"] == "rule", detail["content"]["text"][:24])

        publish = client.post(f"/api/listings/{listing_id}/publish").json()
        check("listing-publish", publish["status"] == "published")

        qc = client.post(
            "/api/ops/qc/inspect",
            json={
                "category": "柑橘",
                "batch_id": None,
                "measurements": {"sugar_brix": 11.2, "fruit_diameter_mm": 62, "defect_ratio": 0.04},
            },
        ).json()
        check("qc-inspect", qc["grade"] == "B", qc["grade"])

        tasks = client.get("/api/tasks/daily", params={"farmer_id": "farmer_li"}).json()
        check("tasks-daily", len(tasks["tasks"]) >= 2, [task["type"] for task in tasks["tasks"]])

        board = client.get("/api/ops/board").json()
        check("ops-board", board["orders_total"] >= 2, board)

        diagnosis = client.post("/api/ops/after-sales/ord_seed_002/diagnose").json()
        check("after-sales", diagnosis["conclusion"] == "logistics", diagnosis["conclusion"])

        trace = client.get("/api/trace/TR-DEMO0001").json()
        check("trace", trace["batch_no"] == "B-FARM_LI", trace["grade"])

        logs = client.get(f"/api/logs/{batch['trace_id']}").json()
        check("decision-logs", logs["count"] >= 1, logs["count"])

    if FAILURES:
        print(f"\nFAILED: {FAILURES}")
        raise SystemExit(1)
    print("\nALL PASS")


if __name__ == "__main__":
    main()