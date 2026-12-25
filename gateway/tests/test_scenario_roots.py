"""LIVE-P204와 LIVE-P420의 감사 루트 핀 범위와 재현성을 확인한다."""

import json
import runpy
from importlib import import_module
from inspect import signature
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_live_p204_scenario_root_pins_cover_run_list(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT))
    gate = runpy.run_path(str(ROOT / "scripts/ci_scenario_roots.py"))
    mesh_runs = {}
    for path in (ROOT / "mesh/scenarios").glob("*.py"):
        if path.name.startswith("_"):
            continue
        module = import_module(f"mesh.scenarios.{path.stem}")
        run_id = signature(module.run).parameters["run_id"].default
        mesh_runs[run_id.upper()] = path.stem

    pins = json.loads(gate["PINS"].read_text(encoding="utf-8"))
    assert mesh_runs == gate["MESH_RUNS"]
    assert pins.keys() == mesh_runs.keys() | {
        "B3", "B3-x402", "B3-x402-v1", "B3-x402-sepolia", "M8-kakao", "M9-2owner",
    }
    assert pins.keys() == set(gate["RUN_NAMES"])


def test_live_p420_scenario_variant_roots_match_twice():
    gate = runpy.run_path(str(ROOT / "scripts/ci_scenario_roots.py"))
    assert gate["main"](["B3-x402-v1", "B3-x402-sepolia", "M8-kakao"]) == 0
