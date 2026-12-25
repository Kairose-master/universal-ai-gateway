"""(속성 ID 없음) LIVE-P722 확인 카드 사유의 한글 우선과 시드 42 노드 감사 루트를 확인한다."""

import json
from pathlib import Path

from web.harness.api import RunStore, handle
from web.harness.tests.test_ui import _REASON_TEXT, _attached_three, _model, _state, render_markup


_STATIC = Path(__file__).resolve().parents[1] / "static"
_OWNERS = ("owner-A", "owner-B", "owner-C")
_ADAPTERS = ("openai", "anthropic", "mcp")
_BADGES = ("✓ 허용", "⏳ 확인 대기", "✕ 거부")
_KO_FIRST = (
    '<span class="reason-line"><span class="reason-ko">${esc(ko)}</span> '
    '<span class="reason-code">${esc(clean)}</span></span>'
)
_CODE_ONLY = '<span class="reason-line"><span class="reason-code">${esc(clean)}</span></span>'
_STEP_LINE = '<span class="reason-line"><span class="reason-code">${esc(clean)}</span>${koHtml}</span>'


def _card(markup: str) -> str:
    start = markup.index('<article class="confirm-card"')
    return markup[start:markup.index("</article>", start)]


def _full_run(workdir: Path) -> dict:
    store = RunStore(workdir)

    def call(method, path, body=None):
        data = b"" if body is None else json.dumps(body).encode("utf-8")
        status, _, raw = handle(method, path, data, store)
        return status, json.loads(raw)

    try:
        for owner, adapter in zip(_OWNERS, _ADAPTERS, strict=True):
            assert call("POST", "/plaza/api/attach", {"owner": owner, "adapter": adapter})[0] == 200
        for _ in range(60):
            state = call("GET", "/plaza/api/state")[1]
            if state["done"] or state["next"] is None:
                break
            step = next(item for item in state["steps"] if item["n"] == state["next"])
            if step["status"] == "waiting_confirm":
                call("POST", "/plaza/api/confirm", {"owner": step["confirm_by"]})
            else:
                call("POST", "/plaza/api/advance")
        state = call("GET", "/plaza/api/state")[1]
        assert state["done"] is True and state["seed"] == 42
        status, _, raw = handle("GET", "/plaza/api/audit", b"", store)
        assert status == 200
        return json.loads(raw)["summary"]["nodes"]
    finally:
        close = getattr(store._run, "close", None)
        if close:
            close()


def test_live_p722_seed42_node_roots(tmp_path):
    """시드 42 세 주인 재현을 두 번 실행하면 노드별 감사 루트가 같다."""
    harness = (_STATIC / "harness.js").read_text(encoding="utf-8")
    reasons = (_STATIC / "reasons.js").read_text(encoding="utf-8")
    guide = (_STATIC / "guide.js").read_text(encoding="utf-8")
    html = (_STATIC / "index.html").read_text(encoding="utf-8")
    plaza = (_STATIC / "plaza_game.js").read_text(encoding="utf-8")
    assert _KO_FIRST in harness
    assert _CODE_ONLY in harness
    assert _STEP_LINE in harness
    for badge in _BADGES:
        assert badge in harness
    for element_id in ("confirm-card-title", "confirm-other"):
        assert f'id="{element_id}"' in harness
    assert 'id="plaza-game"' in html
    assert "window.PlazaGame" in plaza
    for selector in (".confirm-card .reason-ko", ".confirm-card .reason-code", "#confirm-other"):
        assert selector in guide
    for code, text in _REASON_TEXT.items():
        assert f'{code}: "{text}"' in reasons

    waiting = _model(_state(2, True, _attached_three(), "owner-A"))
    waiting["cardNotice"] = {
        "code": "not_your_confirmation",
        "text": _REASON_TEXT["not_your_confirmation"],
    }
    card = _card(render_markup(waiting))
    assert card.index('class="reason-ko"') < card.index('class="reason-code"')
    assert "다른 주인의 확인 차례라 거부" in card
    assert "not_your_confirmation" in card
    plain = _model(_state(2, True, _attached_three(), "owner-A"))
    plain["cardNotice"] = {"code": "custom_only_code", "text": ""}
    plain_card = _card(render_markup(plain))
    assert '<span class="reason-line"><span class="reason-code">custom_only_code</span></span>' in plain_card
    assert "reason-ko" not in plain_card

    first = _full_run(tmp_path / "one")
    second = _full_run(tmp_path / "two")
    assert first == second
    assert set(first) == {"gateway", "shared", "private-A", "private-B", "private-C"}
