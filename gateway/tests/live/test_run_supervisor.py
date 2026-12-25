from __future__ import annotations

import json

import pytest

from adapters.mcp_server import call_tool, prepare_unbound_gateway
from adapters.mcp_tools import dispatch
from gateway import types as gateway_types
from gateway.supervisor import RunSupervisor
from gateway.types import _parse_connection_token_env

from .test_live_endorse import ENDORSE_EXAMPLE, action, build_load_args, create_setup, setup_env, sign_plan, sign_t2


@pytest.fixture
def supervised_flow(monkeypatch, tmp_path):
    # The gateways below load the judge token table into gateway.types; undo that after the test.
    monkeypatch.setattr(gateway_types, "_connection_tokens", gateway_types._connection_tokens)
    monkeypatch.setattr(gateway_types, "_token_to_owner", gateway_types._token_to_owner)
    directory = create_setup(tmp_path / "judge")
    for name, value in setup_env(directory).items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("GATEWAY_BROWSER", raising=False)
    tokens = _parse_connection_token_env(str(directory / "tokens.json"))
    ir = json.loads(ENDORSE_EXAMPLE.read_text("utf-8"))

    def supervisor():
        return RunSupervisor(gateway_factory=lambda: prepare_unbound_gateway("LIVE", demo_mode=False))

    def call(sup, name, args, *, actor="orchestrator"):
        return dispatch(sup.gateway_for(name), tokens[actor], name, args)

    def prepare(sup):
        prepared = call(sup, "gw.plan.prepare", {"ir": ir})
        assert prepared["reason_code"] == "ok"
        signed = [sign_plan(prepared, ir, directory / "keys" / f"owner-{lane}.json")
                  for lane in prepared["owner_lanes"]]
        return build_load_args(ir, signed)

    def invoke(sup, request, *, actor="owner-B", **extras):
        args = {name: value for name, value in request.items() if name != "tool"}
        return call(sup, request["tool"], {**args, **extras}, actor=actor)

    def load_and_quote(sup, load_args):
        assert call(sup, "gw.plan.load", load_args)["reason_code"] == "ok"
        gw = sup.current
        monkeypatch.setattr(gw.browser, "act", lambda action, url: {"amount": 30000, "currency": "KRW"})
        quote_node = next(node for node in ir["nodes"] if node["id"] == "01_QUOTE")
        quote = invoke(sup, action(ir, "01_QUOTE"), actor=f"owner-{quote_node['role']}")
        assert quote["reason_code"] == "ok"
        pay = action(ir, "02_PAY")
        pay["args"] = {**pay["args"], "amount": quote["data"]["amount"]}
        return pay

    def pending_approval(sup, pay):
        result = invoke(sup, pay)
        assert result["reason_code"] == "pending_owner_approval"
        pending = result["pending"]
        return pending, sign_t2(pending, ir, directory / "keys/owner-B.json", call=pay)

    return supervisor, call, prepare, load_and_quote, invoke, pending_approval, tokens, ir


def test_live_p70_new_plan_gets_isolated_gateway(supervised_flow):
    supervisor, call, prepare, load_and_quote, invoke, pending_approval, _, _ = supervised_flow
    sup = supervisor()
    old_load_args = prepare(sup)
    pay = load_and_quote(sup, old_load_args)
    first = sup.current
    pending, approval = pending_approval(sup, pay)
    assert first.variables

    new_load_args = prepare(sup)
    second = sup.current
    assert second is not first and second.run_id != first.run_id
    assert second.ir is None and second.machine is None
    assert not second.approvals.pending and not second.approvals.capabilities.all()
    assert not second.variables and not second.taints
    assert call(sup, "gw.plan.load", old_load_args)["reason_code"] == "plan_envelope_invalid"
    pay = load_and_quote(sup, new_load_args)
    denied = invoke(sup, pay, approval=approval)
    assert (denied["decision"], denied["reason_code"]) == ("deny", "approval_action_hash_mismatch")
    assert first.connectors.payment.count == second.connectors.payment.count == 0

    journal = second.approvals.idempotency
    assert journal.run_state(first.run_id) == "closed"
    assert journal.journal_entries(first.run_id) == [{
        "run_id": first.run_id, "kind": "pending", "entry_id": pending["action_hash"],
        "transition_id": "02_PAY", "state": "closed",
    }]
    sup.close()
    assert journal.run_state(second.run_id) == "closed"


def test_live_p71_restart_revokes_pending_without_execution(supervised_flow):
    supervisor, _, prepare, load_and_quote, invoke, pending_approval, tokens, _ = supervised_flow
    before = supervisor()
    pay = load_and_quote(before, prepare(before))
    first = before.current
    granted, approval_to_grant = pending_approval(before, pay)
    assert first.grant(tokens["owner-B"], approval_to_grant).reason.value == "ok"
    assert first.approvals.capabilities.find("02_PAY") is not None
    pay = {**pay, "idempotency_key": "restart-pending-payment"}
    pending, stale_approval = pending_approval(before, pay)

    after = supervisor()
    second = after.current
    assert second.run_id != first.run_id
    assert not second.approvals.pending and not second.approvals.capabilities.all()
    assert after.restart_denials == [
        {"run_id": first.run_id, "kind": "capability", "entry_id": "02_PAY", "transition_id": "02_PAY"},
        {"run_id": first.run_id, "kind": "pending", "entry_id": pending["action_hash"],
         "transition_id": "02_PAY"},
    ]
    journal = second.approvals.idempotency
    assert journal.run_state(first.run_id) == "interrupted"
    states = {(entry["kind"], entry["entry_id"]): entry["state"]
              for entry in journal.journal_entries(first.run_id)}
    assert states == {
        ("capability", "02_PAY"): "revoked_on_restart",
        ("pending", pending["action_hash"]): "revoked_on_restart",
        ("pending", granted["action_hash"]): "resolved",
    }

    pay = {**load_and_quote(after, prepare(after)), "idempotency_key": pay["idempotency_key"]}
    denied = invoke(after, pay, approval=stale_approval)
    assert (denied["decision"], denied["reason_code"]) == ("deny", "approval_action_hash_mismatch")
    assert first.connectors.payment.count == second.connectors.payment.count == 0
    assert second.audit.records[-1]["decision"] == "deny"
    after.close()


def test_live_p70_mcp_prepare_opens_new_run(supervised_flow):
    supervisor, _, prepare, load_and_quote, _, _, tokens, ir = supervised_flow
    sup = supervisor()
    load_and_quote(sup, prepare(sup))
    old_run_id = sup.current.run_id

    result = call_tool(sup, None, "gw.plan.prepare", {"ir": ir})
    assert result.is_error and sup.current.run_id == old_run_id
    result = call_tool(sup, tokens["orchestrator"], "gw.plan.prepare", {"ir": ir})
    assert not result.is_error
    assert result.structured_content["reason_code"] == "ok"
    assert result.structured_content["envelope_template"]["run_id"] == sup.current.run_id != old_run_id
    sup.close()
