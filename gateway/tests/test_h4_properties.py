"""SEC-H1-P03, SEC-PLAN-P01, SEC-R36-P01: 계획 적재 권한과 시나리오 불일치, 재적재 거부."""

import json

import pytest

from gateway.enforce import Gateway
from gateway.plan_ir import load_ir
from gateway.types import DEMO_TOKENS, ReasonCode as R
from tests.sign_helpers import TEST_FIXTURES, _resign, build_approval
from tests.test_s3_properties import pay, start, tok_a, tok_b

IR = "ir/s3-payment.json"
SIG = "sigs/s3-payment.sig.json"


def test_h4_p01_rejected_reload_preserves_payment_replay():
    """SEC-H1-P03: 이미 적재된 계획을 다시 넣으면 거부하고, 결제 재요청은 멱등 재생이다."""
    gw = start()
    waiting = pay(gw)
    assert waiting.reason is R.PENDING_OWNER_APPROVAL
    approval = build_approval(scenario_id="S3", owner_id="owner-A", run_id=gw.run_id,
                              action_hash_=waiting.record["approval_action_hash"])
    assert gw.grant(tok_a(), approval).reason is R.OK
    first = pay(gw)
    assert first.reason is R.OK
    before = gw.state()
    taints = dict(gw.taints)
    for token, bundle in ((tok_a(), None), (tok_b(), SIG), (DEMO_TOKENS["orchestrator"], SIG)):
        out = gw.load_plan(token, IR, bundle)
        assert out.reason is R.PLAN_ALREADY_LOADED
        assert gw.state() == before and gw.taints == taints
        replay = pay(gw)
        assert replay.reason is R.IDEMPOTENT_REPLAY and replay.data == first.data
    assert pay(gw, key="second-payment").reason is R.TRANSITION_NOT_ENABLED
    assert gw.connectors.payment.count == 1


@pytest.mark.parametrize("loader_id", ["owner-A", "orchestrator"], ids=["owner-A", "orchestrator"])
def test_h4_only_signing_owner_or_orchestrator_can_load(loader_id):
    """SEC-PLAN-P01: 서명한 오너 또는 오케스트레이터만 계획을 처음 적재할 수 있다."""
    loader = DEMO_TOKENS[loader_id]
    gw = Gateway("S3", demo_mode=True)
    assert gw.load_plan(tok_b(), IR, SIG).reason is R.LANE_MISMATCH
    assert gw.load_plan(tok_a(), IR, None).reason is R.UNSIGNED_PLAN
    assert gw.machine is None and gw.ir is None and not gw.taints
    assert gw.load_plan(loader, IR, SIG).reason is R.OK


def test_r36_p01_signed_plan_for_another_scenario_fails_closed():
    """SEC-R36-P01: a valid S2 signature cannot load an S2 plan into an S3 run."""
    gw = Gateway("S3", demo_mode=True)
    mismatch = gw.load_plan(tok_a(), "ir/s2-document.json", "sigs/s2-document.sig.json")
    assert mismatch.reason is R.POLICY_MISMATCH
    assert gw.machine is None and gw.ir is None and not mismatch.followups
    ir = json.loads((TEST_FIXTURES / IR).read_text("utf-8"))
    bundle = json.loads((TEST_FIXTURES / SIG).read_text("utf-8"))
    for process_id in ("S3", "S3_"):
        ir["process"]["id"] = process_id
        bundle["ir_hash"] = load_ir(ir).ir_hash
        for entry in bundle["signatures"]:
            entry["signature_hex"] = _resign.sign(entry["owner_id"], bundle["ir_hash"].encode("utf-8"))
        malformed = gw.load_plan(tok_a(), ir, bundle)
        assert malformed.reason is R.POLICY_MISMATCH
        assert gw.machine is None and gw.ir is None and not malformed.followups
    assert gw.load_plan(tok_a(), IR, SIG).reason is R.OK
