"""SDK-P01–P04: 제출 잠금, 직접 접속 차단, 결과 허가 범위."""

from concurrent.futures import ThreadPoolExecutor
from threading import Event, get_ident

import pytest

from gateway.audit import verify_chain
from gateway.enforce import Outcome, project_outcome
from gateway.intent import Intent
from gateway.types import ConfLevel, ReasonCode
from tests.sign_helpers import sign_intent
from tests.test_s3_properties import PAY, approval_for, start, tok_a


def test_sdk_p01_approval_replacement_during_signature_check(monkeypatch):
    gw = start()
    tool = "gw.payment.create"
    intent = sign_intent("sdk-pay", "owner-A", gw.ir_hash, "PAY", tool, PAY)
    assert gw.submit_intent(tok_a(), intent, args=PAY).reason is ReasonCode.PENDING_OWNER_APPROVAL
    replacement = approval_for(gw, tool, "PAY", PAY, intent.idempotency_key)
    assert gw.call(tok_a(), tool, transition_id="PAY", args=PAY, idempotency_key="other").reason is (
        ReasonCode.PENDING_OWNER_APPROVAL
    )
    assert gw.grant(tok_a(), approval_for(gw, tool, "PAY", PAY, "other")).reason is ReasonCode.OK

    store = gw.approvals.idempotency
    original_lock = store.lock
    signature_checked, replacement_waiting, replaced = Event(), Event(), Event()
    submitter = get_ident()
    verify = Intent.verify

    class SchedulingLock:
        def __enter__(self):
            original_lock.acquire()

        def __exit__(self, *exc):
            original_lock.release()
            if get_ident() == submitter and signature_checked.is_set():
                assert replaced.wait(5)

    def verify_while_replacing(self, actor):
        result = verify(self, actor)
        signature_checked.set()
        assert replacement_waiting.wait(5)
        return result

    def replace_approval():
        try:
            assert signature_checked.wait(5)
            acquired = original_lock.acquire(blocking=False)
            if acquired:
                original_lock.release()
            replacement_waiting.set()
            assert not acquired
            return gw.grant(tok_a(), replacement)
        finally:
            replaced.set()

    monkeypatch.setattr(store, "lock", SchedulingLock())
    monkeypatch.setattr(Intent, "verify", verify_while_replacing)
    before = len(gw.audit.records)
    with ThreadPoolExecutor(max_workers=1) as executor:
        competing = executor.submit(replace_approval)
        outcome = gw.submit_intent(tok_a(), intent, args=PAY)
        assert competing.result(timeout=5).reason is ReasonCode.OK

    assert project_outcome(outcome, ConfLevel.L3_PRIVATE) == {
        "decision": "deny", "reason_code": "approval_action_hash_mismatch",
    }
    assert gw.connectors.payment.count == 0
    assert [record["reason_code"] for record in gw.audit.records[before:]] == [
        "approval_action_hash_mismatch", "ok",
    ]
    assert verify_chain(gw.audit.records) == gw.audit.audit_root


@pytest.mark.parametrize(("tool", "reason"), [
    pytest.param("browser.open", "no_direct_browser", id="SDK-P02"),
    pytest.param("http.fetch", "no_direct_http", id="SDK-P03"),
])
def test_submit_intent_denies_direct_access(tool, reason):
    gw = start()
    intent = sign_intent("sdk-direct", "owner-A", gw.ir_hash, "", tool, {})
    marking, counters, seq = gw.marking, gw.connectors.counters(), gw.audit.next_seq
    outcome = gw.submit_intent(tok_a(), intent, args={})
    assert project_outcome(outcome, ConfLevel.L3_PRIVATE) == {"decision": "deny", "reason_code": reason}
    assert (gw.marking, gw.connectors.counters(), gw.audit.next_seq) == (marking, counters, seq + 1)


def test_sdk_p04_project_outcome_withholds_result_above_clearance():
    outcome = Outcome(ReasonCode.OK, None, {"value": "private"}, {
        "labels": {"conf": "L1_TEAM"},
        "session_taint": {"conf": "L3_PRIVATE"},
    })
    assert project_outcome(outcome, ConfLevel.L1_TEAM) == {
        "decision": "allow", "reason_code": "ok",
        "result": {"withheld": True, "reason_code": "no_read_up"},
    }
