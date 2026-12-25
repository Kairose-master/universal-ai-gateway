"""(속성 ID 없음) LIVE-P594에 연결된 하네스 광장 핀 시험이다."""

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/harness_plaza_pin_check.py"
PINS = ROOT / "scripts/harness_plaza_pin.json"


def test_live_p594_pin_format():
    pins = json.loads(PINS.read_text(encoding="utf-8"))
    assert pins.keys() == {"owners3", "owners2"}
    assert re.fullmatch(r"sha256:[0-9a-f]{64}", pins["owners3"])
    assert pins["owners2"] is None or re.fullmatch(r"sha256:[0-9a-f]{64}", pins["owners2"])


def test_live_p594_pin_matches_real_run():
    pins = json.loads(PINS.read_text(encoding="utf-8"))
    result = subprocess.run(
        [sys.executable, str(SCRIPT)], cwd=ROOT, capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stderr
    if pins["owners2"] is None:
        assert result.stdout == "harness-plaza pin OK owners3\n"
        assert result.stderr == "harness-plaza pin 건너뜀 owners2\n"
    else:
        assert result.stdout == "harness-plaza pin OK owners3 owners2\n"
        assert result.stderr == ""


def test_live_p594_changed_pin_exits_one(tmp_path):
    pins = json.loads(PINS.read_text(encoding="utf-8"))
    digest = pins["owners3"]
    pins["owners3"] = digest[:-1] + ("1" if digest.endswith("0") else "0")
    changed = tmp_path / PINS.name
    changed.write_text(json.dumps(pins), encoding="utf-8")
    runner = (
        "import sys; from pathlib import Path; "
        "from scripts.harness_plaza_pin_check import main; "
        "raise SystemExit(main([], pin_path=Path(sys.argv[1])))"
    )
    result = subprocess.run(
        [sys.executable, "-c", runner, str(changed)],
        cwd=ROOT, capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 1, result.stdout + result.stderr
    assert result.stdout == ""
    assert "harness-plaza pin 불일치 owners3" in result.stderr.splitlines()
