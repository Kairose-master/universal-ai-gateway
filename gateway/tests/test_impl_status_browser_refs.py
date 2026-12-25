"""(속성 ID 없음) 구현 현황 Chromium 행의 기동 근거 경로를 확인한다."""

import re
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_STATUS = _ROOT / "proposal/02_impl_status.md"
_ROW_PREFIX = "| 브라우저 경로 — Chromium |"
_SCRIPT = re.compile(r"`(scripts/[\w./-]+\.py)`")
_SHOT = re.compile(r"`(handoff/ux-refs/after/q900-[\w.-]+\.png)`")
_REPORT = "handoff/q900-report.md"


def _row():
    rows = [
        line
        for line in _STATUS.read_text(encoding="utf-8").splitlines()
        if line.startswith(_ROW_PREFIX)
    ]
    assert len(rows) == 1
    return rows[0]


def test_live_p745_browser_row_refs_exist():
    """LIVE-P745 행이 적은 스크립트, 보고서, 스크린샷이 저장소에 있는지 확인한다."""
    row = _row()
    scripts = _SCRIPT.findall(row)
    assert scripts
    for path in scripts:
        assert (_ROOT / path).is_file(), path
    assert f"`{_REPORT}`" in row
    assert (_ROOT / _REPORT).is_file()
    shots = _SHOT.findall(row)
    assert shots
    for path in shots:
        file = _ROOT / path
        assert file.is_file(), path
        assert file.stat().st_size > 0
