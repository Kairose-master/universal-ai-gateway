"""LIVE-P635 하네스 광장 화면 개편의 단계 패널, 배지, 공용 메모리, 감사 열, 테마, 실제 AI 안내를 확인한다."""

import json
import re
import shutil
import subprocess

from mesh.scenarios.m9_plaza import PRIVATE_TEXTS
from web.harness.tests.test_ui import (
    _HTML,
    _JS,
    _STATIC,
    _attached_three,
    _audit,
    _model,
    _row,
    _state,
    render_markup,
    sample_models,
)


_REASONS = _STATIC / "reasons.js"
_THEME = _STATIC / "theme.js"
_CSS = _STATIC / "harness.css"
_BADGES = ("✓ 허용", "⏳ 확인 대기", "✕ 거부", "ℹ")
_REASON_TEXT = {
    "waiting_confirm": "주인 확인을 기다림",
    "missing_owner_signature": "주인 서명이 없어 거부",
    "not_your_confirmation": "다른 주인의 확인 차례라 거부",
    "no_write_down": "더 낮은 등급에는 쓸 수 없어 거부",
    "not_owner": "주인이 아니라 거부",
}
_NODE = r"""
const api = require(process.argv[1]);
const model = JSON.parse(require("fs").readFileSync(0, "utf8"));
if (model.check === "live") process.stdout.write(JSON.stringify(api.liveNotice(model.status)));
else process.stdout.write(api.renderHarness(model));
"""


def _node(model) -> str:
    node = shutil.which("node")
    assert node
    return subprocess.check_output(
        [node, "-e", _NODE, str(_JS)],
        input=json.dumps(model, ensure_ascii=False).encode(),
    ).decode()


def test_live_p635_step_panel_and_badges():
    """단계 줄은 스크롤 영역에 있고, 거부 완료 단계는 data-status done과 ✕ 거부를 함께 쓴다."""
    css = _CSS.read_text(encoding="utf-8")
    js = _JS.read_text(encoding="utf-8")
    assert ".step-scroll" in css
    assert "max-height: 132px" not in css
    assert "font-family: var(--font-mono)" in css
    assert "scrollIntoView" in js
    assert "prefers-reduced-motion: reduce" in js
    assert 'behavior: reduce ? "auto" : "smooth"' in js
    reasons = _REASONS.read_text(encoding="utf-8")
    for code, text in _REASON_TEXT.items():
        assert f'{code}: "{text}"' in reasons
    state = _state(17, False, _attached_three(), None)
    state["steps"][14]["status"] = "done"
    model = _model(state)
    model["trace"] = {"15": {"decision": "deny", "reason": "missing_owner_signature", "op": "meetup.propose"}}
    markup = render_markup(model)
    assert markup.count('class="step-row') == 19
    assert 'class="step-row is-current"' in markup
    assert 'data-n="15"' in markup
    assert 'data-status="done" data-mark="deny">✕ 거부' in markup
    assert "missing_owner_signature" in markup
    assert _REASON_TEXT["missing_owner_signature"] in markup
    assert '<span class="step-n">07</span> <span class="step-sep">▸</span>' in markup
    current = next(line for line in markup.splitlines() if "is-current" in line)
    assert '<span class="step-n">18</span> <span class="step-sep">▸</span>' in current
    assert "…" in current
    for word in ("✓ 허용", "⏳ 확인 대기", "ℹ 준비", "ℹ 막힘"):
        assert word in markup


def test_live_p635_shared_memory_hides_private():
    """공용 메모리는 요약과 주인, 줄 번호를 보이고 개인 원문은 마크업에 없다."""
    model = dict(sample_models())["complete"]
    state = json.loads(json.dumps(model["state"]))
    for letter, text in PRIVATE_TEXTS.items():
        state[letter] = text
        state["steps"][0][letter] = text
    state["attached"]["owner-A"]["body"] = PRIVATE_TEXTS["A"]
    markup = render_markup(_model(state, model["audit"]))
    assert 'id="shared-memory"' in markup
    assert "하네스 공용 메모리" in markup
    assert "보드게임 관심 있음" in markup
    assert "올린 주인" in markup and "확인한 주인" in markup and "줄 번호" in markup
    assert "주인 A" in markup
    for text in PRIVATE_TEXTS.values():
        assert text not in markup
    assert "q735" not in markup


def test_live_p635_empty_root_owner_audit():
    """0으로만 된 루트는 기록 없음이고, 감사 표는 전체 순번과 단계, 노드 내 순번을 가진다."""
    rows = [
        _row(9, "shared", 9, "assistant-A", "state.read", "allow", "ok"),
        _row(3, "gateway", 2, "assistant-A", "meetup.propose", "allow", "ok"),
        _row(5, "private-A", 2, "assistant-A", "private.read", "allow", "ok"),
    ]
    audit = _audit(rows, True, 1)
    audit["summary"]["nodes"] = {
        "gateway": "sha256:" + "0" * 64,
        "shared": "abc12345" * 2,
    }
    waiting = _model(_state(5, True, _attached_three(), "owner-B"), audit)
    markup = render_markup(waiting)
    assert "기록 없음" in markup
    assert "00000000" not in markup
    assert "sha256:" not in markup
    assert markup.count("주인 B 차례") == 2
    assert "owner-B 차례예요" not in markup
    assert "주인 A" in markup and "주인 B" in markup and "주인 C" in markup
    assert ">전체 순번<" in markup and ">단계<" in markup and ">노드 내 순번<" in markup
    body = markup.split("<tbody>", 1)[1].split("</tbody>", 1)[0]
    lines = [line for line in body.splitlines() if line.startswith("<tr><td>")]
    assert lines[0].startswith("<tr><td>1</td><td>13</td><td>gateway</td><td>2</td>")
    assert lines[1].startswith("<tr><td>2</td><td>16</td><td>private-A</td><td>2</td>")
    assert lines[2].startswith("<tr><td>3</td><td>기록 없음</td><td>shared</td><td>9</td>")
    assert '<button type="button" id="confirm-other" data-action="confirm-other"' in markup
    assert "다른 주인이 대신 확인 시도" in markup


def test_live_p635_shell_theme_live_confirm():
    """테마 키, 같은 페이지 링크, 실제 AI 409 안내, 게임 자리 연결이 있다."""
    html = _HTML.read_text(encoding="utf-8")
    theme = _THEME.read_text(encoding="utf-8")
    js = _JS.read_text(encoding="utf-8")
    assert 'src="/plaza/static/theme.js"' in html
    assert 'src="/plaza/static/guide.js"' in html
    assert 'src="/plaza/static/audit_view.js"' in html
    assert 'src="/plaza/static/reasons.js"' in html
    assert 'src="/plaza/static/plaza_game.js"' in html
    assert 'href="/plaza/static/plaza_game.css"' in html
    assert 'id="plaza-game"' in html
    assert 'href="/plaza/"' in html and 'href="/plaza/#audit"' in html
    assert "대화 주소가 없다" in html
    assert 'kg-theme' in theme and "data-theme" in theme and "localStorage" in theme
    assert "window.PlazaGame" in js and "data-mounted" in js
    live = render_markup({**_model(_state(0, False, {}, None)), "assistantMode": "live"})
    assert "실제 AI: 재현 보장 없음" in live
    assert 'id="live-banner"' in live and 'role="status"' in live
    assert '<option value="live" selected>' in live
    replay = render_markup(_model(_state(0, False, {}, None)))
    assert "실제 AI: 재현 보장 없음" not in replay
    assert '<option value="replay" selected>' in replay
    notice = json.loads(_node({"check": "live", "status": 409}))
    assert notice["keepMode"] is True
    assert notice["notice"]["cause"] == "키가 없어 실제 AI를 쓸 수 없다."
    assert notice["notice"]["action"] == "재현으로 바꾸지 않았다. 키를 준비한 뒤 다시 시도하라."
    other = json.loads(_node({"check": "live", "status": 200}))
    assert other == {"keepMode": True, "notice": None}
    for name in ("harness.js", "reasons.js", "theme.js", "index.html", "harness.css"):
        text = (_STATIC / name).read_text(encoding="utf-8")
        assert "OMNIROUTE" not in text
        assert "GATEWAY_LLM" not in text
        assert "http://" not in text and "https://" not in text
    assert "guide" not in js
    assert "guide" not in _CSS.read_text(encoding="utf-8")


def test_live_p635_same_input_same_markup():
    """같은 화면 입력을 두 번 그리면 마크업 바이트가 같다."""
    model = dict(sample_models())["waiting_confirm"]
    model = json.loads(json.dumps(model))
    model["trace"] = {"3": {"decision": "allow", "reason": "ok", "op": "declassify.commit"}}
    model["cardNotice"] = {"code": "not_your_confirmation", "text": _REASON_TEXT["not_your_confirmation"]}
    first = render_markup(model)
    second = render_markup(json.loads(json.dumps(model, sort_keys=True, ensure_ascii=False)))
    assert first == second
    assert first.encode() == second.encode()
    assert "not_your_confirmation" in first
    assert _REASON_TEXT["not_your_confirmation"] in first
    assert 'role="status"' in first
