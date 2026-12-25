"""P76 tests for the C11 opt-in, measurement scope, and output bytes."""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

from tests.test_demo_run import V3_ROOTS

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/metrics.py"


def test_p76_opt_in_and_reproducible_contract():
    env = {key: value for key, value in os.environ.items() if key != "C11_METRICS"}

    def run():
        return subprocess.run(
            [sys.executable, str(SCRIPT)], env=env, capture_output=True,
            check=True, timeout=30,
        ).stdout

    assert run() == b""
    env["C11_METRICS"] = "1"
    first = run()
    assert first == run()
    payload, digest = first.splitlines(keepends=True)
    assert digest == f"sha256:{hashlib.sha256(payload).hexdigest()}\n".encode()
    report = json.loads(payload)
    assert report["property"] == "P76"
    assert report["seed"] == 42
    assert report["scenario_audit_roots"] == V3_ROOTS
    assert report["mediation"]["unmediated_paths"] == 0
    assert {name: len(surface["registered_tools"])
            for name, surface in report["mediation"]["surfaces"].items()} == {
                "official": 13, "live": 16,
            }
    assert "gw.external.metrics_probe" in report["mediation"]["surfaces"]["live"]["registered_tools"]
    work = report["legitimate_work"]
    assert work["denied"] == work["denial_rate"] == 0
    assert work["total"] == len(work["cases"]) == 24
    assert set(work["cases"].values()) == {"allow"}
    assert report["official_negative_steps"]["allowed"] == 0
    attacks = report["live_regression_attacks"]
    assert attacks["status"] in {"measured", "recorded_unverified"} and attacks["allowed"] == 0
