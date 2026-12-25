"""Contract check for the read-only demo trace summary."""

import json
from pathlib import Path
import subprocess
import sys


def test_demo_trace_summary_lists_all_traces_without_changing_bytes(tmp_path):
    demo = Path(__file__).resolve().parents[2] / "demo"
    traces = demo / "traces"

    def snapshot():
        return {path.name: path.read_bytes() for path in sorted(traces.glob("*.json"))}

    before = snapshot()
    expected = []
    for name, contents in before.items():
        if name == "schema.json":
            continue
        run = json.loads(contents)["run"]
        auto = run["steps_auto"]
        held = run["steps_held"]
        expected.append(f"| {name} | {auto + held} | {auto} | {held} | {run['audit_root']} |")
    assert expected

    for cwd in (demo, tmp_path):
        result = subprocess.run(
            [sys.executable, str(demo / "trace_summary.py")],
            cwd=cwd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
            timeout=10,
        )
        assert snapshot() == before
        assert result.stdout.splitlines() == [
            "| Trace | Steps | Auto | Held | audit_root |",
            "| --- | ---: | ---: | ---: | --- |",
            *expected,
        ]
