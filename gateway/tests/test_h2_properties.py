"""SEC-H2 / S1-P09: 기밀해제는 승인한 오너 본인의 비공개 저장소만 찾는다."""

from tests.test_s1_properties import official_run
from gateway.types import DEMO_TOKENS, ReasonCode as R


def tok_a() -> str:
    return DEMO_TOKENS["owner-A"]


def test_sec_h2_p01_declassify_does_not_search_other_owner_private_store():
    """SEC-H2-P01 / S1-P09"""
    gateway = official_run()
    assert gateway.machine.enabled("WD")
    secret = gateway.memory.put_private("owner-B", "b-secret", "B의 진단서 내용")
    assert gateway.memory.private_chunk("owner-B", "b-secret") is secret
    assert gateway.memory.private_chunk("owner-A", "b-secret") is None
    assert not hasattr(gateway.memory, "find_private")

    held = gateway.call(
        tok_a(), "gw.memory.write", transition_id="WD",
        args={"dest": "L1_TEAM", "value_ref": "b-secret"},
        idempotency_key="wd-other-owner",
    )
    assert held.reason is R.ARGS_NOT_IN_PLAN
    bodies = [chunk._body for chunk in gateway.memory.shared.values()]
    assert "B의 진단서 내용" not in bodies
    assert all(chunk.declassified_by != "owner-A" or chunk._body != "B의 진단서 내용"
               for chunk in gateway.memory.shared.values())
