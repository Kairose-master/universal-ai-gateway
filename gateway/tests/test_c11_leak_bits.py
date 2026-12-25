"""Check the P76 opt-in, output reproducibility, and per-owner counts."""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts/metrics_leak_bits.py"


def test_p76_leak_bits():
    env = os.environ.copy()
    env.pop("C11_METRICS", None)

    def run():
        return subprocess.run(
            [sys.executable, str(SCRIPT)], env=env, capture_output=True,
            check=True, timeout=60,
        ).stdout

    assert run() == b""
    env["C11_METRICS"] = "1"
    first = run()
    assert first == run()
    payload, digest = first.splitlines(keepends=True)
    assert payload.endswith(b"\n")
    assert digest == f"sha256:{hashlib.sha256(payload).hexdigest()}\n".encode()

    report = json.loads(payload)
    assert report["property"] == "P76"
    assert report["metric"] == "leak_bits_per_owner"
    assert report["seed"] == 42
    assert report["max_undeclassified_bits"] == 0
    owners = report["owners"]
    assert set(owners) == {"owner-A", "owner-B", "owner-C"}
    for counts in owners.values():
        assert counts["declassified_bits"] == counts["one_bit_queries"] == 4
        assert counts["queries"] == 1
        assert counts["undeclassified_bits"] == counts["repeat_allowed"] == 0
        assert counts["probes"] > 0
