"""(속성 ID 없음) LIVE-P690의 감사 화면 상태, 키보드, 줄바꿈, 시드 재현을 확인한다."""

import json
from pathlib import Path

from web.harness.tests.test_audit_view import _full_run


_STATIC = Path(__file__).resolve().parents[1] / "static"
_JS = _STATIC / "audit_view.js"
_CSS = _STATIC / "audit_view.css"


def test_live_p690_audit_state_copy():
    """(속성 ID 없음) LIVE-P690의 감사 빈·로딩·오류 문구와 다시 시도를 확인한다."""
    js = _JS.read_text(encoding="utf-8")
    assert "감사 기록을 불러오는 중이다." in js
    assert "감사 기록을 불러오지 못했다." in js
    assert "다시 시도" in js
    assert "av-retry" in js
    assert js.count("fetch(") == 1
    assert js.count("innerHTML") == 1
    assert 'colspan="11" class="av-empty"' in js
    assert "감사 기록이 없다." in js
    assert "고른 필터에 맞는 행이 없다." in js
    assert "✓ 허용" in js and "⏳ 확인 대기" in js and "✕ 거부" in js
    assert "id=\"audit-view\"" in js or 'node.id = "audit-view"' in js


def test_live_p690_audit_keyboard_and_wrap():
    """(속성 ID 없음) LIVE-P690의 감사 포커스 링, Esc, 줄바꿈을 확인한다."""
    js = _JS.read_text(encoding="utf-8")
    css = _CSS.read_text(encoding="utf-8")
    assert 'closest("#audit")' in js
    assert "Escape" in js
    assert 'closest("select, summary")' in js
    assert ":focus-visible" in css
    assert "overflow-wrap: anywhere" in css
    assert "min-height: 44px" in css
    assert "#audit.av-on > .empty" in css
    assert ".av-retry" in css
    assert "grid-column: 1 / -1" in css
    assert "white-space: normal" in css


def test_live_p690_same_seed_audit_root(tmp_path):
    """(속성 ID 없음) LIVE-P690의 시드 42 감사 루트 재현을 확인한다."""
    first_dir = tmp_path / "first"
    second_dir = tmp_path / "second"
    first_dir.mkdir()
    second_dir.mkdir()
    first = json.loads(_full_run(first_dir))
    second = json.loads(_full_run(second_dir))
    assert first["summary"]["nodes"] == second["summary"]["nodes"]
    assert first["summary"]["nodes"]
