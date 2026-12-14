"""自进化的三条铁律必须被测试守住，否则它只是"润色"。

铁律：1) 限幅（一轮最多 2 条）2) 门控只看 holdout 3) 不涨就撤回并记入拒绝缓冲
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load_evolver():
    spec = importlib.util.spec_from_file_location(
        "evolve_compliance", ROOT / "scripts" / "evolve_compliance.py"
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def evolver(monkeypatch, tmp_path):
    """把进化器与 compliance 模块的规则文件同时指向临时目录，做到完全隔离。"""
    from app.domain import compliance as C

    mod = _load_evolver()
    rules = tmp_path / "evolved_rules.json"

    monkeypatch.setattr(mod, "DATA", tmp_path)
    monkeypatch.setattr(mod, "DEV", tmp_path / "dev.jsonl")
    monkeypatch.setattr(mod, "HOLDOUT", tmp_path / "holdout.jsonl")
    monkeypatch.setattr(mod, "RULES", rules)
    monkeypatch.setattr(mod, "REJECTED", tmp_path / "rejected.json")
    monkeypatch.setattr(mod, "SNAPSHOTS", tmp_path / "snapshots")
    # 关键：compliance 也要读这个临时规则文件，否则会带着仓库里已学的规则跑
    monkeypatch.setattr(C, "EVOLVED_RULES_PATH", rules)
    C.reload_rules()
    try:
        yield mod
    finally:
        C.reload_rules()   # 还原真实规则，避免污染其他测试


def _write(path: Path, cases: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(json.dumps(case, ensure_ascii=False) for case in cases) + "\n",
        encoding="utf-8",
    )


# ---------------------------------------------------------------- 铁律 1：限幅


def test_cap_is_two_rules() -> None:
    assert _load_evolver().MAX_NEW_RULES == 2


def test_evolve_adds_at_most_two_rules(evolver) -> None:
    """即使有 5 个高支持度候选，一轮也只能加 2 条。"""
    misses = [
        {"id": f"m{i}", "input": f"本品遥遥领先批次{i}号", "expect": "block", "kinds": ["absolute"]}
        for i in range(5)
    ]
    _write(evolver.DEV, misses + [{"id": "p1", "input": "冷链 48 小时到店", "expect": "pass"}])
    _write(evolver.HOLDOUT, [{"id": "h1", "input": "产区领先同行", "expect": "block", "kinds": ["absolute"]}])

    evolver.evolve()
    rules = json.loads(evolver.RULES.read_text(encoding="utf-8"))
    assert len(rules["absolute"]) + len(rules["efficacy"]) <= 2


# ---------------------------------------------------------------- 找共性


def test_single_miss_produces_no_candidate(evolver) -> None:
    """只有 1 条错题时提不出共性，不应硬造规则。"""
    _write(evolver.DEV, [{"id": "m1", "input": "本品遥遥领先", "expect": "block", "kinds": ["absolute"]}])
    cases = evolver.load_cases(evolver.DEV)
    _, wrong = evolver.evaluate(cases)
    assert evolver.mine_candidates(cases, wrong) == []


def test_terms_appearing_in_pass_cases_are_excluded(evolver) -> None:
    """候选词若也在"应通过"的样例里出现，加进去就会造成误判，必须排除。"""
    dev = [
        {"id": "m1", "input": "本品遥遥领先同类", "expect": "block", "kinds": ["absolute"]},
        {"id": "m2", "input": "产区遥遥领先", "expect": "block", "kinds": ["absolute"]},
        {"id": "p1", "input": "遥遥领先的批次记录在案", "expect": "pass"},
    ]
    _write(evolver.DEV, dev)
    cases = evolver.load_cases(evolver.DEV)
    _, wrong = evolver.evaluate(cases)
    terms = {c["term"] for c in evolver.mine_candidates(cases, wrong)}
    assert "遥遥" not in terms
    assert "领先" not in terms


# ---------------------------------------------------------------- 铁律 2、3：门控与撤回


def test_gate_rejects_when_holdout_not_improved(evolver) -> None:
    """候选能修好 dev，但 holdout 完全不涉及 → 必须拒绝并撤回。"""
    dev = [
        {"id": "m1", "input": "本品遥遥领先同类", "expect": "block", "kinds": ["absolute"]},
        {"id": "m2", "input": "行业遥遥领先", "expect": "block", "kinds": ["absolute"]},
    ]
    _write(evolver.DEV, dev)
    # holdout 与"领先"无关，加了也不涨
    _write(evolver.HOLDOUT, [{"id": "h1", "input": "冷链 48 小时到店", "expect": "pass"}])

    evolver.evolve()
    rules = json.loads(evolver.RULES.read_text(encoding="utf-8"))
    assert rules["absolute"] == []          # 已撤回
    rejected = json.loads(evolver.REJECTED.read_text(encoding="utf-8"))
    assert rejected["items"], "拒绝缓冲必须有记录"
    assert all(item["reason"] == "holdout 未提升" for item in rejected["items"])


def test_rejected_terms_are_not_proposed_again(evolver) -> None:
    dev = [
        {"id": "m1", "input": "本品遥遥领先同类", "expect": "block", "kinds": ["absolute"]},
        {"id": "m2", "input": "行业遥遥领先", "expect": "block", "kinds": ["absolute"]},
    ]
    _write(evolver.DEV, dev)
    _write(evolver.HOLDOUT, [{"id": "h1", "input": "冷链 48 小时到店", "expect": "pass"}])

    evolver.evolve()          # 第一轮：被拒
    cases = evolver.load_cases(evolver.DEV)
    _, wrong = evolver.evaluate(cases)
    banned = evolver._rejected_terms()
    again = [c for c in evolver.mine_candidates(cases, wrong)
             if not evolver._is_banned(c["term"], banned)]
    assert again == [], "被拒过的候选及其子串不应再被提出"


def test_rollback_restores_last_snapshot(evolver) -> None:
    evolver.SNAPSHOTS.mkdir(parents=True, exist_ok=True)
    (evolver.SNAPSHOTS / "evolved_rules-20260101-000000.json").write_text(
        json.dumps({"absolute": ["旧规则"], "efficacy": []}, ensure_ascii=False), encoding="utf-8"
    )
    evolver.RULES.write_text(json.dumps({"absolute": ["新规则"], "efficacy": []}), encoding="utf-8")

    assert evolver.rollback() == 0
    restored = json.loads(evolver.RULES.read_text(encoding="utf-8"))
    assert restored["absolute"] == ["旧规则"]


# ---------------------------------------------------------------- 判分口径


def test_evaluate_counts_misjudgement() -> None:
    mod = _load_evolver()
    cases = [
        {"id": "ok", "input": "最高气温 25℃ 那几天采收", "expect": "pass"},
        {"id": "bad", "input": "全网最好吃的橙子", "expect": "block", "kinds": ["absolute"]},
    ]
    acc, wrong = mod.evaluate(cases)
    assert acc == 1.0, wrong
