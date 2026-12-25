"""LIVE-P542의 런 목록과 JSON 결과를 확인한다."""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_live_p542_scenario_roots_json(monkeypatch):
    monkeypatch.delenv("PYTHONPATH", raising=False)

    def run(*args):
        return subprocess.run(
            [sys.executable, "scripts/ci_scenario_roots.py", *args],
            cwd=ROOT, capture_output=True, check=True,
        ).stdout

    pins = json.loads((ROOT / "scripts/scenario_roots.json").read_text(encoding="utf-8"))
    assert run("--list").decode("utf-8").splitlines() == sorted(pins)

    names = ("B3", "M8-kakao")
    default = run(*names).decode("utf-8")
    first = run("--json", *names)
    assert first == run("--json", *names)

    report = json.loads(first)
    matches = sum(line.endswith(" 감사 루트 일치") for line in default.splitlines())
    assert report["summary"] == {"matched": matches, "mismatched": 0}
    assert [result["name"] for result in report["runs"]] == list(names)
    for result in report["runs"]:
        prefixes = {node: root[:16] for node, root in pins[result["name"]].items()}
        assert result == {
            "name": result["name"],
            "expected": prefixes,
            "actual": prefixes,
            "matched": True,
        }
