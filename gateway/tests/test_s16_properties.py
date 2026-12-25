"""SEC-S16-P01 — T0 reads and T1 actions within standing/signed-plan rules
proceed without approval. Holds cover unapproved T2, low-integrity T2,
and declassification boundaries.
"""

from gateway.step_counts import count_steps
from gateway.types import ReasonCode as R
from tests import test_s1_properties as s1
from tests import test_s3_properties as s3


def test_sec_s16_p01_reads_and_signed_plan_t1_pass_until_declassification():
    gw = s1.signed(s1.OFFICIAL)
    s1.queries(gw)
    created = s1.create(gw)
    for lane in "BC":
        s1.create(gw, lane)
    read = s1.read_private(gw)
    for result, tier in ((read, "T0"), (created, "T1")):
        assert result.verdict == {"decision": "allow", "reason_code": "ok"}
        assert result.record["risk_tier"] == tier
        assert result.record["approval_action_hash"] is None
        assert result.record["approver_id"] is None
    assert count_steps([read.record, created.record]) == (2, 0)
    assert len(gw.approvals.pending) == 0

    held = s1.hold(gw, {"dest": "L1_TEAM", "value_ref": read.data["entry_ref"]})
    assert count_steps([held.record]) == (0, 1)
    assert len(gw.approvals.pending) == 1


def test_sec_s16_p01_t2_without_owner_approval_is_held():
    gw = s3.start()
    assert len(gw.approvals.pending) == 0
    marking = gw.marking
    held = s3.pay(gw)
    assert held.reason is R.PENDING_OWNER_APPROVAL and held.decision.value == "pending"
    assert held.record["risk_tier"] == "T2"
    assert count_steps([held.record]) == (0, 1)
    assert len(gw.approvals.pending) == 1
    assert gw.marking == marking and gw.connectors.payment.count == 0


def test_sec_s16_p01_low_integrity_t2_is_held_even_with_approval():
    gw = s3.start("s3-payment-ext")
    quote = gw.call(s3.tok_a(), "gw.browser.act", transition_id="QUOTE",
                    args={"url": "mock://merchant/quote"})
    assert quote.reason is R.OK and quote.data["integ"] == "LOW"
    approval = s3.approval_for(gw, "gw.payment.create", "PAY", s3.PAY, "k-ext",
                               stem="s3-payment-ext")
    marking = gw.marking
    blocked = s3.pay(gw, key="k-ext", approval=approval)
    assert blocked.reason is R.LOW_INTEGRITY_T2 and blocked.decision.value == "deny"
    assert blocked.record["risk_tier"] == "T2"
    assert count_steps([blocked.record]) == (0, 1)
    assert len(gw.approvals.pending) == 0
    assert gw.marking == marking and gw.connectors.payment.count == 0
