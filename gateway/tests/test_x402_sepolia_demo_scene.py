"""(속성 ID 없음) LIVE-P746. 시연 대본의 Sepolia 재생 행 루트 접두를 시드 42 두 실행과 대조한다."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "gateway/scripts/scenario_b3_copurchase.py"
DEMO = ROOT / "handoff/memory-split/x402-demo-script.md"
VERSION = re.compile(r"--x402-version ([12])\b")
PREFIX = re.compile(r"`([0-9a-f]{8})`")


def replay_rows():
    found = []
    for line in DEMO.read_text(encoding="utf-8").splitlines():
        if "web/x402view/server.py" not in line or "--x402-network eip155:84532" not in line:
            continue
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.split("|")[1:-1]]
        version = VERSION.search(cells[2])
        prefix = PREFIX.fullmatch(cells[-1])
        assert version is not None and prefix is not None
        found.append((version.group(1), prefix.group(1)))
    return found


def run(version):
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--seed",
            "42",
            "--payment",
            "x402",
            "--json",
            "--x402-version",
            version,
            "--x402-network",
            "eip155:84532",
        ],
        cwd=ROOT,
        env={**os.environ, "PYTHONPATH": os.pathsep.join((str(ROOT / "gateway"), str(ROOT)))},
        capture_output=True,
        timeout=60,
        start_new_session=True,
    )
    assert result.returncode == 0
    return json.loads(result.stdout)


def test_live_p746_same_seed_audit_root():
    """LIVE-P746."""
    rows = replay_rows()
    assert [version for version, _prefix in rows] == ["2", "1"]
    for version, prefix in rows:
        first = run(version)
        second = run(version)
        assert first["pass"] is second["pass"] is True
        assert first["x402"]["network"] == second["x402"]["network"] == "eip155:84532"
        assert first["audit_root"].startswith("sha256:")
        assert first["audit_root"] == second["audit_root"]
        assert first["audit_root"].removeprefix("sha256:")[:8] == prefix
