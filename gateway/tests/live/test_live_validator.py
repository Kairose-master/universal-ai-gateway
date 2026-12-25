from copy import deepcopy
from pathlib import Path

import pytest

from gateway.jcs import dumps
from gateway.live_plan import validate_live_ir
from gateway.plan_ir import load_ir
from gateway.plan_summary import summarize, summary_hash
from gateway.types import ReasonCode as R

FIXTURES = Path(__file__).parent / "fixtures" / "ir"


def test_result_cannot_declare_labels():
    """LIVE-P05: Result declarations cannot set integrity, provenance, or labels."""
    raw = load_ir(FIXTURES / "live-pay-ext-selflabel.json").raw
    quote = next(node for node in raw["nodes"] if node["id"] == "QUOTE")
    variable = quote["result"]["variable"]
    for key in ("integ", "provenance", "label"):
        quote["result"] = {"variable": variable, key: "claimed"}
        assert validate_live_ir(raw) is R.LABEL_IN_IR


def test_browser_requires_only_a_mock_url_constant():
    """LIVE-P08: A browser task must pin a URL from the exact allowlist."""
    for args in [
        {},
        {"url": {"var": "target"}},
        {"url": "mock://merchant/quote", "extra": True},
        {"url": "https://example.com/quote"},
        {"url": "mock://other/quote"},
        {"url": "mock://merchant/quote?extra=1"},
    ]:
        raw = {"nodes": [{"id": "QUOTE", "kind": "userTask", "tool": "gw.browser.act", "args": args}]}
        assert validate_live_ir(raw) is R.ARGS_NOT_IN_PLAN, args


@pytest.mark.parametrize(("tool", "key"), [
    ("gw.message.send", "recipient"),
    ("gw.payment.create", "payee"),
])
def test_write_destination_cannot_be_variable(tool, key):
    """LIVE-P09: Message recipients and payment payees must be constants."""
    raw = {"nodes": [{"id": "WRITE", "kind": "userTask", "tool": tool,
                      "args": {key: {"var": "target"}}}]}
    assert validate_live_ir(raw) is R.ARGS_NOT_IN_PLAN


def test_xor_cannot_read_low_variable():
    """LIVE-P17: An external-read result cannot control an XOR branch."""
    raw = load_ir(FIXTURES / "live-xor-low.json").raw
    assert validate_live_ir(raw) is R.LOW_INTEGRITY_CONTROL


def test_summary_uses_semantics_instead_of_names():
    """LIVE-P02: The summary binds semantic fields and omits display names."""
    raw = {
        "process": {"id": "LIVE_payment", "name": "Payment flow"},
        "roles": [{"key": "A", "label": "Owner"}],
        "variables": [],
        "nodes": [{"id": "PAY", "taskId": 2, "kind": "userTask", "role": "A",
                   "tool": "gw.payment.create", "risk_tier": "T2",
                   "args": {"amount": 30000, "currency": "KRW", "payee": "mock-merchant-01"}}],
        "flows": [],
    }
    renamed = deepcopy(raw)
    hostile = "팀 회의 확인"
    renamed["process"]["name"] = hostile
    renamed["nodes"][0].update(name=hostile, label=hostile)
    assert summary_hash(raw) == summary_hash(renamed)
    summary = summarize(renamed)
    assert hostile not in dumps(summary).decode("utf-8")
    assert summary["lines"] == [
        "T2 gw.payment.create 레인 A: amount=30000, currency=KRW, payee=mock-merchant-01"
    ]

    changed_arg = deepcopy(raw)
    changed_arg["nodes"][0]["args"]["amount"] = 31000
    assert summary_hash(raw) != summary_hash(changed_arg)
    changed_tool = deepcopy(raw)
    changed_tool["nodes"][0]["tool"] = "gw.message.send"
    assert summary_hash(raw) != summary_hash(changed_tool)


@pytest.mark.parametrize("payee", ["mock-\u202emerchant", "mock-café"])
def test_pinned_constants_require_printable_ascii(payee):
    """LIVE-P04-lite: Pinned constants cannot contain bidi controls or non-ASCII characters."""
    raw = {"nodes": [{"id": "PAY", "kind": "userTask", "tool": "gw.payment.create",
                      "args": {"payee": payee}}]}
    assert validate_live_ir(raw) is R.SCHEMA_VIOLATION
