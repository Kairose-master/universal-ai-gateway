"""LIVE-P585 하네스 광장 화면의 토큰, 상태 표시줄, 확인 규칙, 외부 주소를 확인한다."""

import json
import re
import shutil
import subprocess
from pathlib import Path

from web.harness.tests.test_ui import (
    _OWNERS,
    _attached_three,
    _confirm_enabled,
    _confirm_flags,
    _model,
    _state,
    render_markup,
    sample_models,
)


_STATIC = Path(__file__).resolve().parents[1] / "static"
_CHAT = Path(__file__).resolve().parents[2] / "chat" / "static"
_JS = _STATIC / "harness.js"
_FILES = (
    _STATIC / "index.html",
    _JS,
    _STATIC / "harness.css",
    _STATIC / "harness-tokens.css",
)
_NODE = r"""
const api = require(process.argv[1]);
const model = JSON.parse(require("fs").readFileSync(0, "utf8"));
if (model.check === "confirm") {
  const out = {};
  for (const owner of api.OWNERS) out[owner] = api.confirmEnabled(model.state, owner);
  process.stdout.write(JSON.stringify(out));
} else process.stdout.write(api.renderStatusBar(model.state, model.audit));
"""


def _root_blocks(text: str) -> list[str]:
    blocks = []
    index = 0
    while True:
        found = text.find(":root", index)
        if found < 0:
            break
        brace = text.find("{", found)
        selector = text[found:brace].strip() if brace >= 0 else ""
        if selector not in {":root", ':root[data-theme="dark"]'}:
            index = found + 5
            continue
        depth = 0
        closed = False
        for end in range(brace, len(text)):
            if text[end] == "{":
                depth += 1
            elif text[end] == "}":
                depth -= 1
                if depth == 0:
                    blocks.append(text[found:end + 1])
                    index = end + 1
                    closed = True
                    break
        if not closed:
            break
    return blocks


def _node_text(model: dict) -> str:
    node = shutil.which("node")
    if node is None:
        raise RuntimeError("node가 없다")
    return subprocess.check_output(
        [node, "-e", _NODE, str(_JS)],
        input=json.dumps(model, ensure_ascii=False).encode(),
    ).decode()


def _status(model: dict) -> str:
    state = model.get("state") if isinstance(model.get("state"), dict) else {}
    audit = model.get("audit") if isinstance(model.get("audit"), dict) else {}
    return _node_text({"state": state, "audit": audit})


def test_live_p585_tokens_match_chat():
    """토큰 블록은 대화 셸 harness-shell.css의 :root 블록과 같다."""
    shell = (_CHAT / "harness-shell.css").read_text(encoding="utf-8")
    tokens = (_STATIC / "harness-tokens.css").read_text(encoding="utf-8")
    shell_blocks = _root_blocks(shell)
    token_blocks = _root_blocks(tokens)
    assert token_blocks
    assert token_blocks == shell_blocks


def test_live_p585_statusbar_reproducible():
    """다섯 상태 샘플의 상태 표시줄 마크업은 두 번 실행해도 같다."""
    samples = sample_models()
    assert [name for name, _model_value in samples] == [
        "before_attach", "attached", "waiting_confirm", "complete", "rejected",
    ]
    rendered = {}
    for name, model in samples:
        first = _status(model)
        second = _status(json.loads(json.dumps(model, sort_keys=True, ensure_ascii=False)))
        assert first == second, name
        assert first.encode() == second.encode()
        rendered[name] = first
        assert 'id="statusbar"' in first
        assert "하네스" in first
        assert "seed 42" in first

    assert "주인 0/3 꽂힘" in rendered["before_attach"]
    assert "단계 1/19" in rendered["before_attach"]
    assert "감사 체인 fail" in rendered["before_attach"]
    assert "✓" not in rendered["before_attach"]
    assert "주인 3/3 꽂힘" in rendered["attached"]
    assert "단계 3/19" in rendered["waiting_confirm"]
    assert "단계 19/19" in rendered["complete"]
    assert "감사 체인 ✓ 11111111" in rendered["complete"]
    assert "1111111111111111" not in rendered["complete"]
    prefixed = _status({
        "state": {"seed": 42, "owners": ["owner-A", "owner-B", "owner-C"], "attached": {}, "steps": []},
        "audit": {"summary": {"ok": True, "nodes": {"gateway": "sha256:000000000", "sign_key": "q741sign"}}},
    })
    assert "감사 체인 ✓" in prefixed
    assert "00000000" not in prefixed
    assert "sha256:" not in prefixed
    assert "q741sign" not in prefixed
    assert "sign_key" not in prefixed

    hidden = _status({"state": {}, "audit": {}})
    assert hidden == _status({"state": {}, "audit": {}})
    for label in ("주인", "단계", "감사", "seed"):
        assert label not in hidden
    assert "하네스" in hidden

    poisoned = json.loads(json.dumps(dict(samples)["complete"]))
    poisoned["state"]["token"] = "q741tokn"
    poisoned["state"]["sign_key"] = "q741sign"
    poisoned["audit"]["summary"]["nodes"]["sign_key"] = "q741sign"
    markup = _status(poisoned)
    assert "q741tokn" not in markup
    assert "q741sign" not in markup
    assert "sign_key" not in markup


def test_live_p585_confirm_rule_matches_q735():
    """확인 버튼은 waiting_confirm이고 confirm_by가 그 주인일 때만 활성이다."""
    cases = {
        "before_attach": (_state(0, False, {}, None), {"owner-A": False, "owner-B": False, "owner-C": False}),
        "attached": (_state(0, False, _attached_three(), None), {"owner-A": False, "owner-B": False, "owner-C": False}),
        "waiting_a": (_state(2, True, _attached_three(), "owner-A"), {"owner-A": True, "owner-B": False, "owner-C": False}),
        "waiting_b": (_state(5, True, _attached_three(), "owner-B"), {"owner-A": False, "owner-B": True, "owner-C": False}),
        "waiting_c": (_state(8, True, _attached_three(), "owner-C"), {"owner-A": False, "owner-B": False, "owner-C": True}),
        "complete": (_state(len(_state(0, False, {}, None)["steps"]), False, _attached_three(), None), {"owner-A": False, "owner-B": False, "owner-C": False}),
    }
    ready = _state(0, False, _attached_three(), None)
    ready["steps"][0]["confirm_by"] = "owner-A"
    cases["ready_owner_ignored"] = (ready, {"owner-A": False, "owner-B": False, "owner-C": False})
    for name, (state, expected) in cases.items():
        sent = json.loads(_node_text({"check": "confirm", "state": state, "audit": {}}))
        assert sent == expected, name
        markup = render_markup(_model(state))
        assert _confirm_flags(markup) == expected, name
        for owner in _OWNERS:
            assert _confirm_enabled(state, owner) is expected[owner]
    waiting = render_markup(_model(cases["waiting_b"][0]))
    assert waiting.count("주인 B 차례") == 2
    assert "owner-A 차례예요" not in waiting
    assert "owner-B 차례예요" not in waiting
    assert "owner-C 차례예요" not in waiting
    idle = render_markup(_model(cases["before_attach"][0]))
    assert "차례예요" not in idle
    assert "차례" not in idle


def test_live_p585_no_external_or_inline_script():
    """화면 파일의 외부 주소와 인라인 스크립트는 0건이다."""
    for path in _FILES:
        text = path.read_text(encoding="utf-8")
        assert "http://" not in text
        assert "https://" not in text
        assert "ws://" not in text
        assert "wss://" not in text
        assert "//" not in text
    html = (_STATIC / "index.html").read_text(encoding="utf-8")
    assert "<form" not in html
    assert "onclick" not in html
    anchors = re.findall(r"<a\b[^>]*>", html)
    assert [re.search(r'href="([^"]*)"', tag).group(1) for tag in anchors] == ["/plaza/", "/plaza/#audit"]
    scripts = re.findall(r"<script\b([^>]*)>(.*?)</script>", html, flags=re.DOTALL)
    assert scripts
    for attrs, body in scripts:
        assert "src=" in attrs
        assert body.strip() == ""
        assert "http:" not in attrs
        assert "https:" not in attrs
