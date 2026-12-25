"""SEC-COMMIT-P01: 효과 커밋이 예외로 끝나면 marking과 capability를 호출 전으로 되돌린다."""

from copy import deepcopy

import pytest

from gateway.types import ReasonCode as R
from tests.test_s3_properties import tok_a, grant_pending, pay, start


def test_commit_exception_rolls_back_marking_and_capability():
    """SEC-COMMIT-P01"""
    gw = start()
    assert pay(gw).reason is R.PENDING_OWNER_APPROVAL
    assert gw.grant(tok_a(), grant_pending(gw)).reason is R.OK
    cap = gw.approvals.capabilities.find("PAY")
    assert cap is not None and cap.uses == 1
    before_marking = gw.marking
    before_ended = gw.machine.ended
    before_uses = cap.uses
    before_count = gw.connectors.payment.count
    before_idem = deepcopy(gw.approvals.idempotency._entries)

    def boom(*_args, **_kwargs):
        raise TypeError("amount must be an integer KRW")

    gw.connectors.payment.execute = boom
    with pytest.raises(TypeError, match="amount must be an integer KRW"):
        pay(gw)

    assert gw.marking == before_marking
    assert gw.machine.ended is before_ended
    assert cap.uses == before_uses
    assert gw.connectors.payment.count == before_count
    assert gw.approvals.idempotency._entries == before_idem
