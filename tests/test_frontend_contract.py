"""前端契约测试：页面调用的每个接口，后端必须真的注册了。

存在理由（真实事故）：
    `app/api/content.py` 写好了、在 main.py 里也 import 了，但 include_router 漏了一行。
    结果「内容工坊」整页 404，而 64 条后端测试全绿——因为测试只覆盖了已注册的路由，
    没有任何断言在检查"前端要的那些路径到底存不存在"。

本测试从 web/src/shared/api.ts 里抽出所有接口路径，与 openapi 路径集合比对。
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
API_TS = ROOT / "web" / "src" / "shared" / "api.ts"

# 抓取形如 "/farms"、`/farms/${id}`、`/tasks/daily?farmer_id=...` 的字面量
PATH_RE = re.compile(r"""["'`](/[A-Za-z0-9\-_/{}.$?=&]*)["'`]""")


def _normalize(path: str) -> str:
    """把前端路径与 openapi 路径都归一到 /api/xxx/* 形式。"""
    p = re.sub(r"\$\{[^}]*\}", "*", path)   # 模板变量 ${id}
    p = re.sub(r"\{[^}]*\}", "*", p)        # openapi 参数 {farm_id}
    p = p.split("?")[0]                     # 去查询串
    p = p.rstrip("*") if p.endswith("*") and not p.endswith("/*") else p
    if not p.startswith("/api"):
        p = "/api" + p
    return p.rstrip("/") or "/api"


@pytest.fixture(scope="module")
def frontend_paths() -> set[str]:
    if not API_TS.exists():
        pytest.skip("前端源码不存在，跳过契约扫描")
    text = API_TS.read_text(encoding="utf-8")
    return {_normalize(raw) for raw in PATH_RE.findall(text)} - {"/api"}


def _covered(front: str, server: set[str]) -> bool:
    """前端路径是否被某个已注册路由覆盖。

    带 * 的（参数化/拼接）按前缀覆盖判断；不带 * 的必须精确存在。
    """
    if front.endswith("*"):
        prefix = front[:-1]
        return any(s == prefix.rstrip("/") or s.startswith(prefix) for s in server)
    return front in server


def test_every_frontend_path_is_registered(client, frontend_paths) -> None:
    spec = client.get("/openapi.json").json()
    server_paths = {_normalize(p) for p in spec["paths"]}

    missing = sorted(p for p in frontend_paths if not _covered(p, server_paths))
    assert not missing, (
        "前端调用了后端未注册的接口（检查 app/main.py 的 include_router）：\n  "
        + "\n  ".join(missing)
    )


def test_content_plan_works(client) -> None:
    """内容工坊：真实事故（router 漏注册 → 整页 404）的回归用例。"""
    farms = client.get("/api/farms").json()
    if not farms:
        created = client.post(
            "/api/farms",
            json={
                "farmer_name": "测试农户",
                "farm_name": "测试农场",
                "total_mu": 12.5,
                "season_start": "2024-03-01",
            },
        )
        assert created.status_code == 200, created.text
        farm_id = created.json()["farm_id"]
    else:
        farm_id = farms[0]["id"]

    response = client.get("/api/content/plan", params={"farm_id": farm_id})
    assert response.status_code == 200, response.text
    body = response.json()
    assert len(body["items"]) == 7
    assert all({"day", "topic", "channel", "script", "source"} <= set(i) for i in body["items"])
    assert body["notice"]  # 必须显式标注「规则模板生成」

    unknown = client.get("/api/content/plan", params={"farm_id": "farm_does_not_exist"})
    assert unknown.status_code == 404


def test_static_assets_are_served(client) -> None:
    """前端产物里除 /assets 之外的文件也必须能取到。

    真实事故：main.py 只挂了 /assets，导致 /favicon.svg 404——
    每开一次页面浏览器就报一条错，且以后加 robots.txt 同样取不到。
    """
    dist = ROOT / "web" / "dist"
    if not (dist / "index.html").exists():
        pytest.skip("未构建前端（web/dist 不存在），跳过")

    assert client.get("/").status_code == 200
    if (dist / "favicon.svg").exists():
        assert client.get("/favicon.svg").status_code == 200
