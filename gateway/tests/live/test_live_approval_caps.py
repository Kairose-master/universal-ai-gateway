"""LIVE-P64–P66, contract 3.9."""

import pytest

from gateway.audit import verify_chain
from gateway.approval import ApprovalLimits, PendingAction, PendingStore
from scripts.live_e2e import action
from tests.live.test_live_endorse import _pending, flow, sign_t2, _parse_connection_token_env


def _clock(gw, monkeypatch):
    now = [100]
    monkeypatch.setattr(gw, "_approval_clock", lambda: now[0])
    return now


def _denied(gw, outcome, reason):
    assert (outcome["decision"], outcome["reason_code"]) == ("deny", reason)
    assert gw.audit.records[-1]["reason_code"] == reason
    assert verify_chain(gw.audit.records) == gw.audit.audit_root


def test_live_p64_p66_limits_are_per_owner():
    pending = PendingStore(limits=ApprovalLimits(max_pending=1, rate=(10, 1)))
    pending.add(PendingAction("pay-a", "gw.payment.create", "PAY_A", "owner-A", {}, "t2"))
    assert not pending.allow_pending("pay-a-2", "owner-A", 100)
    assert pending.allow_pending("pay-b", "owner-B", 100)
    assert pending.allow_t2("owner-A", 100)
    assert not pending.allow_t2("owner-A", 100)
    assert pending.allow_t2("owner-B", 100)


def test_live_p64_pending_cap(flow, monkeypatch):
    monkeypatch.setenv("GATEWAY_APPROVAL_MAX_PENDING", "1")
    ir, key_path, start = flow
    gw, invoke, pay = start()
    pending = _pending(invoke, pay)
    assert invoke(pay)["reason_code"] == "idempotent_replay"

    denied = invoke(pay, idempotency_key="other")
    _denied(gw, denied, "approval_pending_limit")
    assert len(gw.approvals.pending) == 1
    assert gw.connectors.payment.count == 0
    assert invoke(pay, approval=sign_t2(pending, ir, key_path, call=pay))["reason_code"] == "ok"
    assert len(gw.approvals.pending) == 0
    assert _pending(invoke, action(ir, "03_MSG"))


@pytest.mark.parametrize("grant_before_expiry", [False, True])
def test_live_p65_expired_approval_never_executes(flow, monkeypatch, grant_before_expiry):
    monkeypatch.setenv("GATEWAY_APPROVAL_TTL_SECONDS", "10")
    monkeypatch.setenv("GATEWAY_APPROVAL_MAX_PENDING", "1")
    ir, key_path, start = flow
    gw, invoke, pay = start()
    now = _clock(gw, monkeypatch)
    pending = _pending(invoke, pay)
    approval = sign_t2(pending, ir, key_path, call=pay)
    tokens = _parse_connection_token_env(str(key_path.parents[1] / "tokens.json"))
    before = gw.marking
    now[0] = 109
    assert invoke(pay)["reason_code"] == "idempotent_replay"
    if grant_before_expiry:
        assert gw.grant(tokens["owner-B"], approval).reason.value == "ok"

    now[0] = 110
    _denied(gw, gw.grant(tokens["owner-B"], approval).verdict, "approval_pending_expired")
    _denied(gw, invoke(pay, approval=approval), "approval_pending_expired")
    _denied(gw, invoke(pay), "approval_pending_expired")
    assert gw.connectors.payment.count == 0
    assert gw.marking == before
    assert len(gw.approvals.pending) == 0
    _pending(invoke, {**pay, "idempotency_key": "fresh"})


def test_live_p66_rolling_t2_rate(flow, monkeypatch):
    monkeypatch.setenv("GATEWAY_APPROVAL_RATE", "10,2")
    _, _, start = flow
    gw, invoke, pay = start()
    now = _clock(gw, monkeypatch)
    _pending(invoke, pay)
    now[0] = 105
    assert invoke(pay)["reason_code"] == "idempotent_replay"
    now[0] = 109
    _denied(gw, invoke(pay, idempotency_key="other"), "approval_rate_limit")
    assert len(gw.approvals.pending) == 1
    assert gw.connectors.payment.count == 0

    now[0] = 110
    _pending(invoke, {**pay, "idempotency_key": "other"})
    _denied(gw, invoke(pay, idempotency_key="third"), "approval_rate_limit")
