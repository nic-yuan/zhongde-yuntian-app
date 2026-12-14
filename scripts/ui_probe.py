"""前端运行时探针：真实浏览器打开各页，收集控制台错误、截图并做关键断言。

用法：python scripts/ui_probe.py
输出：ppt/screens/*.png + 控制台错误 + check_* 断言结果
"""

from __future__ import annotations

import sys
import threading
import time
from pathlib import Path

import uvicorn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from playwright.sync_api import sync_playwright  # noqa: E402

from app.main import app  # noqa: E402

PORT = 8013
SHOTS = ROOT / "ppt" / "screens"


def serve() -> None:
    uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=PORT, log_level="error")).run()


def main() -> None:
    SHOTS.mkdir(parents=True, exist_ok=True)
    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    time.sleep(4)

    errors: list[str] = []
    console_errors: list[str] = []
    texts: dict[str, str] = {}

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.on(
            "console",
            lambda message: console_errors.append(message.text) if message.type == "error" else None,
        )
        page.on("pageerror", lambda error: errors.append(str(error)))

        page.goto(f"http://127.0.0.1:{PORT}/", wait_until="networkidle")
        page.wait_for_timeout(2500)
        print("title:", page.title())
        dash_text = page.inner_text("body")
        page.screenshot(path=str(SHOTS / "01-dashboard.png"), full_page=True)

        steps = [
            ("我的农场", "02-farm"),
            ("商品上架", "03-listings"),
            ("履约看板", "04-fulfillment"),
            ("溯源查询", "05-trace"),
        ]
        for label, name in steps:
            page.get_by_role("button", name=label).first.click()
            page.wait_for_timeout(1500)
            texts[label] = page.inner_text("body")
            page.screenshot(path=str(SHOTS / f"{name}.png"), full_page=True)
            print(f"  captured {name}")

        page.get_by_role("button", name="平台运营").first.click()
        page.wait_for_timeout(800)
        page.get_by_role("button", name="供给库").first.click()
        page.wait_for_timeout(1500)
        page.screenshot(path=str(SHOTS / "06-supply.png"), full_page=True)
        print("  captured 06-supply")

        page.get_by_role("button", name="品控台").first.click()
        page.wait_for_timeout(1200)
        page.get_by_role("button", name="出等级").first.click()
        page.wait_for_timeout(1500)
        qc_text = page.inner_text("body")
        page.screenshot(path=str(SHOTS / "07-qc.png"), full_page=True)
        print("  captured 07-qc")

        browser.close()

    print(f"page_errors={len(errors)} console_errors={len(console_errors)}")
    for item in errors + console_errors:
        print("  ERR:", item[:200])

    normalized = dash_text.replace("\n", "").replace(" ", "")
    checks = {
        "check_no_seed_id": "ord_seed" not in dash_text and "ful_seed" not in dash_text,
        "check_trace_empty_hint": "输入溯源码后点击查询" in texts.get("溯源查询", ""),
        "check_trace_sample_button": "用示例码试试" in texts.get("溯源查询", ""),
        "check_qc_chinese": "糖度" in qc_text and "sugar_brix" not in qc_text,
        "check_task_filter": "处理售后：赣南脐橙企业团购20斤" in normalized,
    }
    for name, passed in checks.items():
        print(f"  {name}={'PASS' if passed else 'FAIL'}")
    if not all(checks.values()):
        print("DASH:", dash_text[:400].replace("\n", " | "))
        raise SystemExit(1)


if __name__ == "__main__":
    main()