"""LIVE-P695 확인 카드의 안내 배너와 LIVE-P708 확인 단추 위치를 확인한다."""

import json
from pathlib import Path

from web.harness.api import RunStore, handle
from web.harness.tests.test_ui import (
    _ERRORS,
    _REASON_TEXT,
    _attached_three,
    _model,
    _state,
    render_markup,
    sample_models,
)


_JS = Path(__file__).resolve().parents[1] / "static" / "harness.js"
_PLAZA = Path(__file__).resolve().parents[1] / "static" / "plaza_game.js"
_BADGES = ("✓ 허용", "⏳ 확인 대기", "✕ 거부", "ℹ 준비", "ℹ 막힘")
_IDS = ("confirm-card-title", "confirms", "confirms-title")
_OWNERS = ("owner-A", "owner-B", "owner-C")
_ADAPTERS = ("openai", "anthropic", "mcp")


def test_live_p695_banner_with_card():
    """확인 대기 화면에서 안내 배너는 확인 카드 안에 있고 확인 단추는 그 카드에 있다."""
    cause, action = _ERRORS["not_your_confirmation"]
    notices = {
        "page": None,
        "owners": None,
        "steps": None,
        "confirms": {"cause": cause, "action": action},
        "audit": None,
    }
    model = _model(_state(2, True, _attached_three(), "owner-A"), notices=notices)
    model["cardNotice"] = {
        "code": "not_your_confirmation",
        "text": _REASON_TEXT["not_your_confirmation"],
    }
    markup = render_markup(model)
    again = render_markup(json.loads(json.dumps(model, sort_keys=True, ensure_ascii=False)))
    assert markup == again
    card_at = markup.index('<article class="confirm-card"')
    card_end = markup.index("</article>", card_at)
    card = markup[card_at:card_end]
    assert cause in card and action in card
    assert 'role="alert"' in card
    assert markup.index(cause) < markup.index('id="plaza-game"')
    assert card.count('data-action="confirm"') == 3
    bottom = markup[markup.index('<section id="confirms"'):markup.index('<section id="audit"')]
    assert 'data-action="confirm"' not in bottom
    for name in _IDS:
        assert f'id="{name}"' in markup
    source = _JS.read_text(encoding="utf-8")
    for word in _BADGES:
        assert word in source
    for status in ("done", "ready", "waiting_confirm", "blocked"):
        assert f'data-status="{status}"' in markup


def _call(store, method, path, body=None):
    data = b"" if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    status, _, raw = handle(method, path, data, store)
    return status, raw


def _run(directory: Path) -> tuple[bytes, dict]:
    store = RunStore(directory)
    denied = None
    try:
        for owner, adapter in zip(_OWNERS, _ADAPTERS, strict=True):
            status, _raw = _call(store, "POST", "/plaza/api/attach", {"owner": owner, "adapter": adapter})
            assert status == 200
        for _ in range(60):
            status, raw = _call(store, "GET", "/plaza/api/state")
            assert status == 200
            state = json.loads(raw)
            if state["done"] or state["next"] is None:
                break
            step = next(item for item in state["steps"] if item["n"] == state["next"])
            if step["status"] == "waiting_confirm":
                if denied is None:
                    other = next(owner for owner in _OWNERS if owner != step["confirm_by"])
                    status, denied_raw = _call(store, "POST", "/plaza/api/confirm", {"owner": other})
                    assert status == 200
                    denied = json.loads(denied_raw)
                    status, after = _call(store, "GET", "/plaza/api/state")
                    assert status == 200 and after == raw
                status, _raw = _call(store, "POST", "/plaza/api/confirm", {"owner": step["confirm_by"]})
                assert status == 200
            else:
                status, _raw = _call(store, "POST", "/plaza/api/advance")
                assert status == 200
        status, state_raw = _call(store, "GET", "/plaza/api/state")
        assert status == 200 and json.loads(state_raw)["done"] is True
        status, audit_raw = _call(store, "GET", "/plaza/api/audit")
        assert status == 200
        return audit_raw, denied
    finally:
        store.close()


def _bottom(markup: str) -> str:
    return markup[markup.index('<section id="confirms"'):markup.index('<section id="audit"')]


def test_live_p708_idle_buttons():
    """확인 대기가 아닌 화면에는 확인 단추가 없고, 확인 대기 화면의 확인 단추는 카드에 3개 있다."""
    models = dict(sample_models())
    source = _JS.read_text(encoding="utf-8")
    for word in ("✓ 허용", "⏳ 확인 대기", "✕ 거부"):
        assert word in source
    assert "window.PlazaGame" in _PLAZA.read_text(encoding="utf-8")
    for name in ("before_attach", "attached", "complete"):
        model = models[name]
        markup = render_markup(model)
        again = render_markup(json.loads(json.dumps(model, sort_keys=True, ensure_ascii=False)))
        assert markup == again
        assert 'data-action="confirm"' not in _bottom(markup)
        assert 'data-action="confirm"' not in markup
        assert '<article class="confirm-card"' not in markup
        assert 'id="confirms"' in markup and 'id="confirms-title"' in markup
        for letter in ("A", "B", "C"):
            assert f"주인 {letter}" in _bottom(markup)
    for name in ("waiting_confirm", "rejected"):
        markup = render_markup(models[name])
        card_at = markup.index('<article class="confirm-card"')
        card = markup[card_at:markup.index("</article>", card_at)]
        assert card.count('data-action="confirm"') == 3
        assert markup.count('data-action="confirm"') == 3
        assert 'data-action="confirm"' not in _bottom(markup)
        assert 'id="confirm-card-title"' in card
    cause, action = _ERRORS["not_your_confirmation"]
    notices = {
        "page": None,
        "owners": None,
        "steps": None,
        "confirms": {"cause": cause, "action": action},
        "audit": None,
    }
    idle_notice = _model(_state(0, False, _attached_three(), None), notices=notices)
    noticed = render_markup(idle_notice)
    assert cause in noticed and action in noticed
    assert noticed.index('id="steps"') < noticed.index(cause) < noticed.index('id="plaza-game"')
    assert noticed.index(cause) < noticed.index('id="confirms"')
    assert 'data-action="confirm"' not in noticed
    assert '<article class="confirm-card"' not in noticed
    assert 'id="plaza-game"' in noticed


def test_live_p695_same_seed_audit_root(tmp_path):
    """시드 42로 같은 입력을 두 번 실행하면 노드별 감사 루트가 같다."""
    first_raw, first_denied = _run(tmp_path / "first")
    second_raw, second_denied = _run(tmp_path / "second")
    assert first_raw == second_raw
    first = json.loads(first_raw)
    second = json.loads(second_raw)
    assert first["summary"]["nodes"] == second["summary"]["nodes"]
    assert first["summary"]["ok"] is True
    assert first_denied == second_denied == {"ok": False, "reason": "not_your_confirmation"}
