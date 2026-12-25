"""(속성 ID 없음) LIVE-P606에 연결된 운영자 안내서 명령 점검 시험이다."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHECK = ROOT / "scripts" / "harness_plaza_guide_check.py"
GUIDE = ROOT / "handoff" / "harness-plaza-operator-guide.md"


def _run(*args):
    return subprocess.run(
        [sys.executable, str(CHECK), *map(str, args)], cwd=ROOT, stdin=subprocess.DEVNULL,
        capture_output=True, text=True, timeout=120,
    )


def test_live_p606_guide_commands_pass():
    result = _run(GUIDE)
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.startswith("harness-plaza guide OK ")
    assert _run().stdout == result.stdout


def test_live_p606_missing_script_exits_1(tmp_path):
    doc = tmp_path / "guide.md"
    doc.write_text(
        "# 임시 안내서\n\n`python scripts/q758_no_such_script.py`\n`bash scripts/harness_plaza_repro.sh`\n",
        encoding="utf-8",
    )
    result = _run(doc)
    assert result.returncode == 1
    assert result.stdout == "3: python scripts/q758_no_such_script.py: 파일이 없다\n"
