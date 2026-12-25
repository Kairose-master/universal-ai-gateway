"""LIVE-P660 채팅 넓은 스레드, 하단 고정 입력창, 사이드바 접기."""

import re
from pathlib import Path

STATIC = Path(__file__).resolve().parents[1] / "static"


def _text(name: str) -> str:
    return (STATIC / name).read_text(encoding="utf-8")


def _media(css: str, header: str) -> str:
    chunk = css.split(header, 1)[1]
    return chunk.split("@media", 1)[0]


def test_live_p660_wide_thread_and_docked_composer() -> None:
    """LIVE-P660 스레드 최대 폭, 입력창 고정, 접기 키, 맨 아래로 버튼, 같은 파일의 두 읽기."""
    app = _text("app.css")
    cards = _text("cards.css")
    composer = _text("harness-composer.css")
    shell_js = _text("shell.js")
    page = _text("index.html")
    app_js = _text("app.js")

    widths = [int(item) for item in re.findall(r"--thread-max:\s*(\d+)px", app)]
    assert widths
    assert max(widths) >= 1040
    assert 1120 in widths
    narrow = _media(app, "@media (max-width: 768px)")
    assert "--thread-max: 768px" in narrow

    wide = _media(app, "@media (min-width: 769px)")
    assert "max-width: 100%" in wide
    for selector in (".stream-tool", ".verdict-card", ".approval-card", ".message .tool-call"):
        assert selector in wide
    assert "width: min(100%, var(--thread-max))" in app
    assert "1120px" in cards
    assert "width: min(768px, 100%)" in cards

    dock = _media(app, "@media (min-width: 861px)")
    assert "position: sticky" in dock
    assert "bottom: 0" in dock
    assert "position: fixed" in composer
    assert "linear-gradient(to top, var(--bg), transparent)" in app
    assert "#jump-latest" in app

    assert 'id="jump-latest"' in page
    assert "맨 아래로" in page
    assert 'hidden' in page.split('id="jump-latest"', 1)[1].split(">", 1)[0]
    assert "kg-sidebar" in shell_js
    assert 'localStorage.getItem(sidebarKey) === "collapsed"' in shell_js
    assert 'localStorage.setItem(sidebarKey, collapsed ? "collapsed" : "open")' in shell_js
    assert 'event.code === "Backslash"' in shell_js
    assert "syncJumpLatest" in app_js
    assert "if (!followLatest)" in app_js
    assert "scrollTop = node.scrollHeight" in app_js

    again = (_text("app.css"), _text("shell.js"), _text("index.html"))
    assert again == (app, shell_js, page)
    assert [int(item) for item in re.findall(r"--thread-max:\s*(\d+)px", again[0])] == widths
