"""LIVE-P493 ci_gate의 단계 목록을 확인한다."""

import os
import re
import subprocess
from pathlib import Path


_SCRIPT = Path(__file__).resolve().parents[2] / "scripts/ci_gate.sh"


def test_live_p493_ci_gate_lists_stages(tmp_path):
    definitions = re.findall(
        r"^run_([a-z0-9]+)\(\)\s*\{",
        _SCRIPT.read_text(encoding="utf-8"),
        re.MULTILINE,
    )
    assert definitions, "ci_gate에서 단계 함수를 찾을 수 없다."

    output_dir = tmp_path / "gate"
    result = subprocess.run(
        [_SCRIPT, "--list"],
        env={**os.environ, "GATE_OUT": str(output_dir)},
        capture_output=True,
        text=True,
        timeout=5,
    )
    assert result.returncode == 0, result.stderr
    assert sorted(result.stdout.splitlines()) == sorted(definitions)
    assert not output_dir.exists()
