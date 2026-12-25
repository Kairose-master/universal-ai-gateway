"""B33 UI·SDK 계약. 고정 시드와 합성 입력으로 실행한다."""

from __future__ import annotations

import json
import sys
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import Mock

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

ROOT = Path(__file__).resolve().parents[3]
CHAT = ROOT / "web" / "chat"
for path in (ROOT / "gateway", ROOT / "sdk", CHAT):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import server  # noqa: E402
import view  # noqa: E402
from assistant_adapters import (  # noqa: E402
    AnthropicAdapter,
    AssistantSession,
    LiveGatewayPort,
    McpAdapter,
    OpenAIAdapter,
    ScriptedGateway,
    ToolCall,
)
from gateway import types  # noqa: E402
from gateway.crypto import KeyRegistry  # noqa: E402
from gateway.enforce import Gateway, Outcome  # noqa: E402
from gateway.jcs import dumps  # noqa: E402

OWNER = "owner-A"
PRIVATE_BODY = "b33-synthetic-l3-body"


@pytest.fixture(autouse=True)
def demo_inputs(monkeypatch):
    tokens = {owner: f"b33-fixture-{owner}" for owner in types.REQUIRED_TOKEN_ACTORS}
    monkeypatch.setenv("GATEWAY_CONNECTION_TOKEN", json.dumps(tokens))
    monkeypatch.setattr(types, "_connection_tokens", None)
    monkeypatch.setattr(types, "_token_to_owner", None)
    monkeypatch.setattr(view, "_CACHE", {})
    return tokens[OWNER]


def test_b33_1_intent_owner_binding(demo_inputs):
    session = AssistantSession(
        LiveGatewayPort(Gateway("S3", demo_mode=True, _official_demo=True), demo_inputs),
        clearance=types.ConfLevel.L1_TEAM,
    )
    call = ToolCall("b33-owner", "gw.payment.quote", {"transition_id": "QUOTE", "args": {}})
    baseline = session.propose(call)
    conflicting = ToolCall(call.call_id, call.name, {**call.arguments, "owner_id": "owner-B"})
    proposal = session.propose(conflicting)
    assert proposal.intent.owner_id == OWNER
    assert proposal.digest == baseline.digest


@pytest.mark.parametrize("adapter", [OpenAIAdapter, AnthropicAdapter, McpAdapter])
def test_b33_2_model_message_withholds_l3(adapter):
    taint = {"conf": "L1_TEAM", "integ": "HIGH"}
    result = {
        "session_taint": taint,
        "envelope": [
            {"conf": "L1_TEAM", "body": "b33-synthetic-l1-body"},
            {"conf": "L3_PRIVATE", "body": PRIVATE_BODY},
        ],
    }
    outcome = Outcome(types.ReasonCode.OK, "0x0001", result, {"session_taint": taint})
    port = ScriptedGateway(OWNER, "sha256:" + "01" * 32, outcome)
    session = AssistantSession(port, clearance=types.ConfLevel.L1_TEAM)
    turn = session.submit_call(ToolCall("b33-read", "gw.memory.read", {"args": {"doc": "fixture"}}))
    assert turn.body["result"]["envelope"][1] == {"withheld": True, "reason_code": "no_read_up"}
    message = json.dumps(adapter(session).render(turn))
    assert "b33-synthetic-l1-body" in message
    assert "session_taint" not in message
    assert PRIVATE_BODY not in message
    assert "withheld" in message and "no_read_up" in message


def test_b33_3_same_intent_commits_effect_once(demo_inputs, monkeypatch, tmp_path):
    token = demo_inputs
    gw = Gateway("S3", demo_mode=True, _official_demo=True, run_id="b33-replay",
                 sqlite_path=tmp_path / "replay.sqlite3")
    assert gw.load_plan(token, "ir/s3-payment.json", "sigs/s3-payment.sig.json").reason is types.ReasonCode.OK
    private = Ed25519PrivateKey.generate()
    gw.key_registry = KeyRegistry(
        demo_mode=True, use_env=False,
        extra_pubkeys={OWNER: private.public_key().public_bytes_raw().hex()},
    )
    quote = Mock(wraps=gw.connectors.form.quote)
    monkeypatch.setattr(gw.connectors.form, "quote", quote)
    port = LiveGatewayPort(gw, token)
    session = AssistantSession(port, clearance=types.ConfLevel.L1_TEAM)
    proposal = session.propose(ToolCall("b33-quote", "gw.payment.quote", {"transition_id": "QUOTE", "args": {}}))
    signed = proposal.signed(private.sign(dumps(proposal.intent.payload())).hex())

    first = port.submit(signed)
    assert first.reason is types.ReasonCode.OK
    assert quote.call_count == 1
    replay = port.submit(signed)
    assert replay.reason is types.ReasonCode.IDEMPOTENT_REPLAY
    assert replay.marking == first.marking
    assert quote.call_count == 1


class CardControls(HTMLParser):
    def handle_starttag(self, tag, attrs):
        assert tag not in {"form", "button", "input", "select", "textarea"}
        assert all(name not in {"action", "formaction"} and not name.startswith("on")
                   for name, _ in attrs)


def test_b33_4_chat_has_no_signing_controls_or_post_routes():
    raw = view.screen_json("S3").decode("utf-8")
    cards = [card for message in json.loads(raw)["messages"] for card in message["cards"]]
    assert cards
    for card in cards:
        assert card["readonly"] is True
        assert {"action", "formaction", "method", "signature_hex"}.isdisjoint(card)
        CardControls().feed(card["html"])

    page = (CHAT / "static" / "index.html").read_text(encoding="utf-8")
    assert all(label not in page.lower() for label in ("서명", "owner_approve"))
    script = (CHAT / "static" / "app.js").read_text(encoding="utf-8")
    handler = server.Handler.__new__(server.Handler)
    handler.headers = {}
    handler._json = Mock()
    for route in ("/api/sign", "/api/approve", "/api/grant"):
        assert all(route not in source for source in (page, raw, script))
        handler.path = route
        handler._json.reset_mock()
        handler.do_POST()
        handler._json.assert_called_once_with({"error": "not found"}, 404)


def test_b33_5_chat_omits_l3_verdict_body(monkeypatch):
    session_view = view.session_view

    def session_with_labeled_body(*args, **kwargs):
        session = session_view(*args, **kwargs)
        actual = session["run"]["verdicts"][0]["actual"]
        actual["result"] = {"conf": "L3_PRIVATE", "integ": "HIGH", "body": PRIVATE_BODY}
        return session

    monkeypatch.setattr(view, "session_view", session_with_labeled_body)
    raw = view.screen_json("S3").decode("utf-8")
    assert PRIVATE_BODY not in raw
