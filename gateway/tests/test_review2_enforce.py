"""CHK-IDEM, CHK-EGRESS, SEC-N5-P04: 멱등 재생은 감사를 늘리지 않고, 직접 브라우저는 서명·멱등 검사 뒤에 거부된다."""

import pytest

from gateway import cedar_runtime, crypto
from gateway.demo import S3_PAY_APPROVAL, run
from gateway.enforce import Gateway
from gateway.types import ReasonCode as R
from tests.test_s3_properties import K_PAY, load, pay, start, tok_a


def test_pending_repeat_does_not_audit_and_granted_key_executes():
    """CHK-IDEM: 보류 결제 재요청은 감사 체인을 바꾸지 않고, 승인 뒤 같은 키로 실행된다."""
    gw = start(run_id=crypto.H(42, "S3", "run"))
    first = pay(gw)
    assert first.reason is R.PENDING_OWNER_APPROVAL
    root = gw.audit.audit_root
    marking = gw.marking

    repeat = pay(gw)
    assert repeat.reason is R.IDEMPOTENT_REPLAY
    assert gw.audit.audit_root == root and not repeat.record
    assert gw.marking == marking and gw.connectors.payment.count == 0

    assert gw.grant(tok_a(), load(S3_PAY_APPROVAL)).reason is R.OK
    executed = pay(gw)
    assert executed.reason is R.OK
    replay = pay(gw)
    assert replay.reason is R.IDEMPOTENT_REPLAY and replay.data == executed.data
    assert gw.connectors.payment.count == 1


def test_held_declassification_repeat_does_not_audit():
    """CHK-IDEM: 기밀해제 보류의 재요청은 감사 루트를 바꾸지 않는다."""
    response, gw = run("S1", seed=42, demo_mode=True)
    assert response["pass"]
    held = next(row for row in gw.audit.records
                if row["reason_code"] == R.HELD_PENDING_DECLASSIFICATION.value)
    ref = gw.calendar["calendars"]["owner-A"]["entries"]["s1"]["ref"]
    root = gw.audit.audit_root

    repeat = gw.call(tok_a(), "gw.memory.write", transition_id="WD", args={"dest": "L1_TEAM", "value_ref": ref},
                     idempotency_key=held["idempotency_key"])
    assert repeat.reason is R.IDEMPOTENT_REPLAY and gw.audit.audit_root == root


def test_direct_browser_checks_signature_and_idempotency_before_denial():
    """CHK-EGRESS / CHK-IDEM: 직접 브라우저는 서명·멱등 충돌을 먼저 본 뒤 거부한다."""
    gw = start(quote=False)
    key = "quote-key"
    assert gw.call(tok_a(), "browser.open", ir_hash="invalid", idempotency_key=key).reason is R.UNSIGNED_PLAN

    assert gw.call(tok_a(), "gw.payment.quote", transition_id="QUOTE", idempotency_key=key).reason is R.OK
    browser = gw.call(tok_a(), "browser.open", idempotency_key=key)
    assert browser.reason is R.IDEMPOTENCY_CONFLICT and browser.data == {}

    denied = gw.call(tok_a(), "browser.open", idempotency_key="direct")
    assert denied.reason is R.NO_DIRECT_BROWSER
    root = gw.audit.audit_root
    assert gw.call(tok_a(), "browser.open", idempotency_key="direct").reason is R.IDEMPOTENT_REPLAY
    assert gw.audit.audit_root == root


def test_propose_plan_scopes_registry_to_non_demo_gateway(monkeypatch):
    """SEC-N5-P04: 비DEMO 게이트웨이의 propose_plan은 그 인스턴스 레지스트리만 쓴다."""
    monkeypatch.delenv("GATEWAY_OWNER_PUBKEYS", raising=False)
    default = crypto.KeyRegistry(demo_mode=True, use_env=False)
    monkeypatch.setattr(crypto, "_default_registry", default)
    gw = Gateway("S3", demo_mode=False)
    authorize = cedar_runtime.authorize

    def check_registry(*args, **kwargs):
        assert crypto.default_key_registry() is gw.key_registry
        with pytest.raises(KeyError):
            crypto.public_key_hex("owner-A")
        return authorize(*args, **kwargs)

    monkeypatch.setattr(cedar_runtime, "authorize", check_registry)
    assert gw.propose_plan(tok_a(), load("ir/s3-payment.json")).reason is R.OK
    assert crypto.public_key_hex("owner-A") == default.public_key_hex("owner-A")
