"""(속성 ID 없음) LIVE-P610에 연결된 빌더 오픈 안내문 점검 시험이다."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/builder_open_guide_check.py"
GUIDE = ROOT / "handoff/builder-open-guide.md"


def _check(*args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *map(str, args)], cwd=ROOT,
        capture_output=True, text=True, timeout=120,
    )


def test_live_p610_guide_passes():
    first = _check()
    assert first.returncode == 0, first.stdout + first.stderr
    assert first.stdout.startswith("builder-open-guide OK commands=")
    assert first.stdout == _check(GUIDE).stdout


def test_live_p610_missing_script_exits_one(tmp_path):
    doc = tmp_path / "guide.md"
    doc.write_text(
        "# 안내\n\n`python scripts/builder_open_guide_check.py --help`\n"
        "`python scripts/no_such_script.py --x`\n",
        encoding="utf-8",
    )
    result = _check(doc)
    assert result.returncode == 1
    assert result.stdout == (
        f"{doc}:4: python scripts/no_such_script.py: scripts 아래의 파일이 없다\n"
    )


def test_live_p610_http_link_exits_one(tmp_path):
    doc = tmp_path / "guide.md"
    doc.write_text(
        "# 안내\n\n`<빌더 주소>/plaza/`를 연다.\n그 밖의 주소 http://127.0.0.1:8765/plaza/\n",
        encoding="utf-8",
    )
    result = _check(doc)
    assert result.returncode == 1
    assert result.stdout == f"{doc}:4: <빌더 주소> 밖의 http 주소: http://127.0.0.1:8765/plaza/\n"
