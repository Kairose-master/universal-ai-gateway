"""C16 재제출과 기밀 장부 등록의 가용성을 검증한다.

고정 키·고정 시각·봉투마다 다른 고정 nonce를 쓴다. DEMO_MODE=0이고 시험마다 새 SQLite 파일을 쓴다.
"""

from __future__ import annotations

import json
from copy import deepcopy

import pytest

from gateway.orchestrator import PROPOSER, AssistantRequest, InputItem
from gateway.types import DEMO_TOKENS, ReasonCode as R

from .test_c16_orchestrator import (
    OTOK, REQ_A, REQ_B, ROTATED_B, _c16_env, _confirm, _connector_calls, _propose,
    _rotate_plan_key_b, spies, start,
)

FILLER = "proposer-ledger-filler-secret"
OWNED = "lane-b-owned-secret-value"
CROSS = "owner-a-forwarded-owner-b-secret"
PAY = {"amount": 30000, "currency": "KRW", "payee": "mock-merchant-01"}


@pytest.fixture(autouse=True)
def _availability_env(_c16_env):
    """C16 오케스트레이터 시험과 같은 고정 시각·키·SQLite 환경을 쓴다."""
    return _c16_env


def _ledger(gw) -> list:
    return list(gw._confidential)  # noqa: SLF001


def _request(owner_id: str, conf, value: str) -> AssistantRequest:
    lane = owner_id.removeprefix("owner-") if owner_id.startswith("owner-") else "A"
    return AssistantRequest(
        assistant_id="assistant-" + lane, intent="비공개 값을 전달한다",
        tasks=({"id": "MSG", "lane": lane, "tool": "gw.message.send",
                "args": {"recipient": "mock-room-B"}},),
        items=(InputItem("private/value", owner_id, conf, value),),
    )


def _quiet(gw, spies) -> None:
    assert spies == {"dispatch": 0, "fire": 0, "commit": 0}
    assert _connector_calls(gw) == {"payment": 0, "message": 0, "calendar": 0, "form": 0}


def test_live_p95_resubmit_keeps_matching_confirmations(start, spies):
    """LIVE-P95: 같은 ir_hash 재제출은 계획 키가 맞는 확인을 유지하고 레인 주인의 release는 ok다.

    제안자의 release와 결제 호출은 orchestrator_no_exec다. LOW 표시가 붙은 뒤의 재제출도 확인을 유지한다.
    실행 디스패치·전이 발화·효과 커밋·커넥터 호출은 0이다.
    """
    gw = start("p95-resubmit")
    proposal = _propose(gw)
    review = gw.submit(OTOK, proposal)
    assert review.reason is R.OK
    review = review.data
    ir_hash = review["ir_hash"]

    assert gw.submit(DEMO_TOKENS["owner-A"], proposal).reason is R.LANE_MISMATCH
    assert _confirm(gw, review, "A", "c16-p98-keep-A-nonce").reason is R.OK
    again = gw.submit(OTOK, proposal)
    assert again.reason is R.OK
    assert again.data["ir_hash"] == ir_hash
    assert again.data["summary_hash"] == review["summary_hash"]
    assert again.data["integ"] == "HIGH"
    assert set(gw._proposals[ir_hash].confirmations) == {"A"}  # noqa: SLF001
    assert gw.release(DEMO_TOKENS["owner-A"], ir_hash).reason is R.UNSIGNED_PLAN
    assert _confirm(gw, review, "A", "c16-p98-keep-A-again-nonce").reason is R.PLAN_NONCE_REUSED
    assert _confirm(gw, again.data, "B", "c16-p98-keep-B-nonce").reason is R.OK

    gw._proposals[ir_hash].integ = "LOW"  # noqa: SLF001
    low = gw.submit(OTOK, proposal)
    assert low.reason is R.OK
    assert low.data["integ"] == "LOW"
    assert set(gw._proposals[ir_hash].confirmations) == {"A", "B"}  # noqa: SLF001
    stuck = gw.submit(OTOK, proposal)
    assert stuck.reason is R.OK and stuck.data["integ"] == "LOW"
    assert set(gw._proposals[ir_hash].confirmations) == {"A", "B"}  # noqa: SLF001

    assert gw.release(OTOK, ir_hash).reason is R.ORCHESTRATOR_NO_EXEC
    assert gw.call(OTOK, "gw.payment.create", transition_id="PAY", args=PAY,
                   idempotency_key="c16-p98-keep-pay").reason is R.ORCHESTRATOR_NO_EXEC
    assert gw.release(DEMO_TOKENS["owner-B"], ir_hash).reason is R.OK
    assert gw.ir_hash == ir_hash
    _quiet(gw, spies)


def test_live_p95_resubmit_drops_confirmation_when_plan_key_rotates(start, spies):
    """LIVE-P95: 계획 키가 바뀐 레인의 확인은 재제출 때 빠지고, 키가 그대로인 레인 확인은 남는다.

    빠진 레인을 현재 키로 다시 확인하면 release는 ok다. 실행 횟수는 0이다.
    """
    gw = start("p95-rotate")
    proposal = _propose(gw)
    submitted = gw.submit(OTOK, proposal)
    assert submitted.reason is R.OK
    review = submitted.data
    ir_hash = review["ir_hash"]
    assert _confirm(gw, review, "A", "c16-p98-rot-A-nonce").reason is R.OK
    assert _confirm(gw, review, "B", "c16-p98-rot-B-nonce").reason is R.OK

    _rotate_plan_key_b(gw)
    again = gw.submit(OTOK, proposal)
    assert again.reason is R.OK
    assert set(gw._proposals[ir_hash].confirmations) == {"A"}  # noqa: SLF001
    assert gw.ir is None and gw.machine is None
    assert gw.release(DEMO_TOKENS["owner-A"], ir_hash).reason is R.UNSIGNED_PLAN
    assert _confirm(gw, review, "A", "c16-p98-rot-A2-nonce").reason is R.PLAN_NONCE_REUSED
    assert _confirm(gw, again.data, "B", "c16-p98-rot-old-B-nonce").reason is R.BAD_SIGNATURE
    assert _confirm(gw, again.data, "B", "c16-p98-rot-new-B-nonce", key=ROTATED_B).reason is R.OK
    assert gw.release(DEMO_TOKENS["owner-B"], ir_hash).reason is R.OK
    assert gw.ir_hash == ir_hash
    _quiet(gw, spies)


def test_live_p97_proposer_forward_leaves_ledger_unchanged(start, spies):
    """LIVE-P97: 제안자의 L2·L3·미확인 forward는 lane_mismatch이고 장부는 그대로다.

    그 값을 담은 제안의 제출 이유는 ok다. 레인 주인의 기밀 forward는 no_read_up이고 장부에 올라
    이후 제안은 no_write_down이다. 제안자의 L1 forward는 ok다. 실행 횟수는 0이다.
    """
    gw = start("p97-forward")
    for conf in ("L2_ACQUAINTANCE", "L3_PRIVATE", None):
        before = _ledger(gw)
        audits = len(gw.audit.records)
        marking = gw.marking
        out = gw.forward(OTOK, [_request("owner-B", conf, FILLER)])
        assert out.reason is R.LANE_MISMATCH, conf
        assert FILLER not in json.dumps(out.data, ensure_ascii=False)
        assert _ledger(gw) == before
        assert gw.marking == marking
        assert [(row["actor_id"], row["tool"], row["reason_code"]) for row in gw.audit.records[audits:]] == [
            (PROPOSER, "gw.orchestrator.forward", R.LANE_MISMATCH.value)]

    before = _ledger(gw)
    labeled = gw.forward(OTOK, [_request(PROPOSER, "L3_PRIVATE", FILLER)])
    assert labeled.reason is R.LANE_MISMATCH
    assert _ledger(gw) == before

    proposal = _propose(gw)
    leaked = deepcopy(proposal)
    next(node for node in leaked["ir"]["nodes"] if node["id"] == "PAY")["args"]["payee"] = FILLER
    assert gw.submit(OTOK, leaked).reason is R.OK
    assert len(gw._proposals) == 1  # noqa: SLF001

    l1 = gw.forward(OTOK, [REQ_A, REQ_B])
    assert l1.reason is R.OK and l1.data["requests"]
    assert _ledger(gw) == []

    owned = gw.forward(DEMO_TOKENS["owner-B"], [_request("owner-B", "L3_PRIVATE", OWNED)])
    assert owned.reason is R.NO_READ_UP
    assert OWNED not in json.dumps(owned.data, ensure_ascii=False)
    assert [value for _, _, value in _ledger(gw)] == [OWNED]
    owned_ir = deepcopy(proposal)
    next(node for node in owned_ir["ir"]["nodes"] if node["id"] == "PAY")["args"]["payee"] = OWNED
    assert gw.submit(OTOK, owned_ir).reason is R.NO_WRITE_DOWN

    cross = gw.forward(DEMO_TOKENS["owner-A"], [_request("owner-B", "L2_ACQUAINTANCE", CROSS)])
    assert cross.reason is R.NO_READ_UP
    assert CROSS in [value for _, _, value in _ledger(gw)]

    assert gw.call(OTOK, "gw.payment.create", transition_id="PAY", args=PAY,
                   idempotency_key="c16-pay").reason is R.ORCHESTRATOR_NO_EXEC
    assert gw.ir is None and gw.machine is None
    _quiet(gw, spies)
