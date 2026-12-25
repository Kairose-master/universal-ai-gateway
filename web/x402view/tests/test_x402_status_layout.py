"""(속성 ID 없음) LIVE-P667 x402 화면과 녹화 상황판의 여백, 토큰, 기존 DOM이다."""

import json
import re
from pathlib import Path

import pytest

from scripts.ui_spec_check import HEX, THEME, css_declarations
from web.status import server as status
from web.x402view.tests.test_host_network import recording  # noqa: F401
from web.x402view.tests.test_view import server as x402

REPO = Path(__file__).resolve().parents[3]
X402_HTML = REPO / "web/x402view/index.html"
STATUS_HTML = REPO / "web/status/index.html"
DARK = {
    "--bg": "#0d0f12",
    "--surface": "#14171c",
    "--surface-2": "#1b1f26",
    "--border": "#2a3039",
    "--text": "#e7e9ee",
    "--muted": "#8e97a6",
    "--accent": "#7aa2f7",
    "--ok": "#3fb950",
    "--wait": "#d6a21a",
    "--deny": "#f2564b",
    "--info": "#58a6ff",
    "--code-bg": "#0a0c0f",
}
LIGHT = {
    "--bg": "#ffffff",
    "--surface": "#f7f7f8",
    "--surface-2": "#ececf0",
    "--border": "#e3e3e8",
    "--text": "#0d0d0f",
    "--muted": "#5f6673",
    "--accent": "#3b5bdb",
    "--ok": "#1a7f37",
    "--wait": "#9a6700",
    "--deny": "#cf222e",
    "--info": "#0969da",
    "--code-bg": "#f3f4f6",
}
COMMON = {
    "--radius": "12px",
    "--gap": "8px",
    "--font-ui": '"Pretendard", "Noto Sans KR", system-ui, sans-serif',
    "--font-mono": 'ui-monospace, "JetBrains Mono", "D2Coding", Menlo, monospace',
}
X402_MARKS = (
    "모의 결제, 테스트넷 이름만 사용",
    "B3 x402 모의 결제",
    'id="challenge"',
    'id="signature"',
    'id="retry"',
    'id="response"',
    'id="transactions-title"',
    'id="transaction-controls"',
    'id="transaction-filter"',
    'id="transaction-sort"',
    'id="filter-empty"',
    'id="theme-toggle"',
    'href="/plaza/"',
    'href="/plaza/#audit"',
    "402 요구",
    "거래 타임라인",
    "CSV 내보내기",
    "선택한 결과의 거래가 없다.",
)
STATUS_MARKS = (
    "녹화 상황판",
    'href="/"',
    "새로고침",
    'href="/plaza/"',
    'href="/plaza/#audit"',
    'id="theme-toggle"',
    'aria-labelledby="mesh"',
    'aria-labelledby="x402"',
    'aria-labelledby="chat"',
    "메시 노드",
    "x402 거래",
    "채팅 단계",
    "정상",
    "1 / 2개",
    "1,200 KRW",
    "<dd>W2</dd>",
)


def style_of(path):
    html = path.read_text(encoding="utf-8")
    return html, html.split("<style>", 1)[1].split("</style>", 1)[0]


def declarations(css):
    rows = []
    for scopes, name, value, line in css_declarations(css):
        if any(scope.lstrip().startswith("@") for scope in scopes):
            continue
        rows.append((scopes, name, value.strip(), line))
    return rows


def palettes(css):
    dark, light, defaults = {}, {}, {}
    for scopes, name, value, _line in declarations(css):
        if len(scopes) != 1:
            continue
        for selector in scopes[0].split(","):
            theme = THEME.fullmatch(selector.strip())
            if theme and theme[2] == "dark":
                dark[name] = value
            elif theme and theme[2] == "light":
                light[name] = value
            elif selector.strip() == ":root":
                defaults[name] = value
    return defaults, dark, light


def test_live_p667_tokens():
    """LIVE-P667 두 화면의 토큰, 본문 크기, 섹션 간격, 테마 선로딩을 확인한다."""
    for path in (X402_HTML, STATUS_HTML):
        html, css = style_of(path)
        defaults, dark, light = palettes(css)
        assert {key: dark.get(key) for key in DARK} == DARK
        assert {key: light.get(key) for key in LIGHT} == LIGHT
        shared = defaults | dark
        assert {key: shared.get(key) for key in COMMON} == COMMON
        body = {
            name: value
            for scopes, name, value, _line in declarations(css)
            if scopes and scopes[-1].strip() == "body"
        }
        assert body.get("font-size") == "16px"
        assert body.get("line-height") == "1.6"
        assert "--gap-4: 24px" in css or "--gap-4: 24px;" in css
        assert "24px" in css
        stray = [
            f"{path.name}:{line} {name} {value}"
            for scopes, name, value, line in css_declarations(css)
            if not name.startswith("--") and HEX.search(value)
        ]
        assert stray == []
        assert "prefers-reduced-motion" in css
        assert "min-height: 44px" in css
        assert "<form" not in html.lower()
        assert re.search(r"https?://", html) is None
        assert 'src="/theme.js"' in html
        head, _body = html.split("</head>", 1)
        scripts = re.findall(r"<script\b[^>]*>", head)
        assert scripts
        assert re.search(r"""src=["']/theme\.js["']""", scripts[0])
        theme = (path.parent / "static" / "theme.js").read_text(encoding="utf-8")
        assert 'var key = "kg-theme"' in theme
        assert "localStorage" in theme
        assert "data-theme" in theme


def _status_page(paths):
    template = STATUS_HTML.read_text(encoding="utf-8")
    cards = "".join(
        status.render_card(key, card) for key, card in status.read_board(paths).items()
    )
    return template.replace("<!-- board -->", cards).replace("__THEME_HASH__", status.THEME_HASH)


def test_live_p667_dom_repeat(recording, tmp_path):
    """LIVE-P667 기존 문구와 id를 유지하고 같은 입력의 HTML 바이트가 같다."""
    recording["steps"] = [
        {"step_id": "b3.confirm_A", "decision": "allow"},
        {"step_id": "b3.confirm_B", "decision": "allow"},
        {"step_id": "b3.confirm_C", "decision": "allow"},
        {"step_id": "b3.payment"},
    ]
    result = tmp_path / "result.json"
    result.write_text(json.dumps(recording), encoding="utf-8")
    first = x402.render(result)
    second = x402.render(result)
    assert first == second
    page = first.decode("utf-8")
    for mark in X402_MARKS:
        assert mark in page
    assert "sha256-" in page
    assert page.count("<form") == 0

    states = {
        "mesh": {"nodes": [{"id": "gateway"}, {"id": "shared"}], "stale_nodes": [{"node": "shared"}]},
        "x402": {"x402": {"transactions": [
            {"id": "1", "amount": 1200, "unit": "KRW", "stages": {"retry": {"code": 200}}},
        ]}},
        "chat": {"scenario": "W2", "run": {"steps_auto": 1, "steps_held": 2}},
    }
    paths = {}
    for key, state in states.items():
        file = tmp_path / f"{key}.json"
        file.write_text(json.dumps(state), encoding="utf-8")
        paths[key] = file
    left = _status_page(paths)
    right = _status_page(paths)
    assert left == right
    for mark in STATUS_MARKS:
        assert mark in left
    assert "확인 필요" not in left

    paths["mesh"].unlink()
    issue = _status_page(paths)
    assert 'class="issue"' in issue
    assert "메시 노드 상태 파일이 없다." in issue
    assert "x402 거래" in issue
    assert issue == _status_page(paths)
