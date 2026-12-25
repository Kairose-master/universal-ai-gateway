"""거부·대기 판정은 커넥터 실행으로 이어지지 않는다."""

from __future__ import annotations

import json
import secrets
from copy import deepcopy
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from assistant_adapters import (
    AnthropicAdapter,
    AssistantSession,
    LiveGatewayPort,
    McpAdapter,
    OpenAIAdapter,
    ToolCall,
)
from gateway.crypto import KeyRegistry
from gateway.enforce import Gateway
from gateway.jcs import dumps
from gateway.types import ConfLevel, ReasonCode

PAY = {"amount": 30000, "currency": "KRW", "payee": "mock-merchant-01"}
OWNERS = ("owner-A", "owner-B", "owner-C", "orchestrator")


class _Signer:
    def __init__(self, private: Ed25519PrivateKey) -> None:
        self.private = private

    def sign_intent(self, intent) -> str:
        return self.private.sign(dumps(intent.payload())).hex()


@pytest.fixture
def gateway(monkeypatch, tmp_path: Path):
    table = {owner: "tok_sdk_" + secrets.token_hex(16) for owner in OWNERS}
    path = tmp_path / "tokens.json"
    path.write_text(json.dumps(table), encoding="utf-8")
    monkeypatch.setenv("GATEWAY_CONNECTION_TOKEN", str(path))
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.delenv("GATEWAY_AUDIT_PATH", raising=False)
    import gateway.types as types

    types._connection_tokens = None
    types._token_to_owner = None
    types.load_connection_tokens()
    private = Ed25519PrivateKey.generate()
    public = private.public_key().public_bytes_raw().hex()
    gw = Gateway(
        "S3",
        demo_mode=True,
        sqlite_path=tmp_path / "gateway.sqlite3",
        run_id="sdk-adapter-run",
    )
    loaded = gw.load_plan(table["owner-A"], "ir/s3-payment.json", "sigs/s3-payment.sig.json")
    assert loaded.reason is ReasonCode.OK
    gw.key_registry = KeyRegistry(
        demo_mode=True,
        extra_pubkeys={"owner-A": public},
        use_env=False,
        fixture_keys=gw.fixtures / "keys",
    )
    return gw, table["owner-A"], _Signer(private)


def _frozen(gw: Gateway):
    state = gw.state()
    return (
        state["marking"],
        state["counters"],
        deepcopy(state["memory"]),
        gw.connectors.payment.count,
        gw.connectors.message.count,
    )


def _messages(session: AssistantSession, turn) -> list[str]:
    encoded = []
    for adapter in (OpenAIAdapter(session), AnthropicAdapter(session), McpAdapter(session)):
        encoded.append(json.dumps(adapter.render(turn), ensure_ascii=False))
    return encoded


def test_deny_and_pending_do_not_execute(gateway) -> None:
    gw, token, signer = gateway
    calls = {"n": 0}
    real_call = gw._execute

    def spy(*args, **kwargs):
        calls["n"] += 1
        return real_call(*args, **kwargs)

    gw._execute = spy
    unsigned = AssistantSession(LiveGatewayPort(gw, token), clearance=ConfLevel.L3_PRIVATE)
    missed = unsigned.submit_call(ToolCall("u", "gw.payment.create", {"transition_id": "PAY", "args": PAY}))
    assert missed.decision == "deny"
    assert missed.reason_code == ReasonCode.BAD_SIGNATURE.value
    assert calls["n"] == 0
    assert gw.connectors.payment.count == 0

    session = AssistantSession(LiveGatewayPort(gw, token, signer), clearance=ConfLevel.L3_PRIVATE)
    quote = session.submit_call(ToolCall("q", "gw.payment.quote", {"transition_id": "QUOTE", "args": {}}))
    assert quote.decision == "allow"
    assert calls["n"] == 1
    before = _frozen(gw)

    pending = session.submit_call(ToolCall("p", "gw.payment.create", {"transition_id": "PAY", "args": PAY}))
    assert pending.body == {
        "decision": "pending",
        "reason_code": ReasonCode.PENDING_OWNER_APPROVAL.value,
    }
    assert calls["n"] == 2
    assert _frozen(gw) == before
    for message in _messages(session, pending):
        assert "executed" not in message
        assert "pending_owner_approval" in message

    denied = session.submit_call(
        ToolCall("d", "gw.payment.create", {"transition_id": "PAY", "args": {**PAY, "amount": 1}})
    )
    assert denied.body == {"decision": "deny", "reason_code": ReasonCode.ARGS_NOT_IN_PLAN.value}
    assert _frozen(gw) == before
    for message in _messages(session, denied):
        assert "executed" not in message

    seen = calls["n"]
    direct = session.submit_call(ToolCall("b", "browser.open", {"args": {"url": "https://pay.example"}}))
    assert direct.decision == "deny"
    assert direct.reason_code == ReasonCode.NO_DIRECT_BROWSER.value
    assert calls["n"] == seen
    assert _frozen(gw) == before
    for message in _messages(session, direct):
        assert "executed" not in message


def test_malformed_tool_call_does_not_submit(gateway) -> None:
    gw, token, signer = gateway
    session = AssistantSession(LiveGatewayPort(gw, token, signer), clearance=ConfLevel.L1_TEAM)
    port = session.port
    message = {
        "tool_calls": [
            {"id": "bad", "type": "function", "function": {"name": "gw_payment_create", "arguments": "{"}}
        ]
    }
    rendered = OpenAIAdapter(session).handle(message)
    body = json.loads(rendered[0]["content"])
    assert body == {"decision": "deny", "reason_code": "schema_violation"}
    assert port.call_count == 0
    assert gw.connectors.payment.count == 0
