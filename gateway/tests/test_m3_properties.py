"""SEC-M3-P01 — Denied T2 calls cannot revoke chunks through another lane's input."""

from gateway.demo import run
from gateway.types import MemoryStatus, ReasonCode
from tests.test_s2_properties import B, N1, merge, read, start


def test_sec_m3_p01_other_lane_cannot_revoke_lineage():
    gw = start()
    assert read(gw).reason is ReasonCode.OK
    merged = merge(gw)
    assert merged.reason is ReasonCode.OK
    merged_id = merged.data["chunk"]["id"]
    assert N1 in merged.data["chunk"]["derived_from"]
    for chunk_id in (N1, merged_id):
        assert gw.memory.shared[chunk_id].status is MemoryStatus.ACTIVE

    out = gw.call(B, "gw.payment.create", args={"body_ref": N1})

    assert out.reason is ReasonCode.TRANSITION_NOT_IN_PLAN
    assert out.record["actor_id"] == "owner-B"
    assert gw.connectors.payment.count == 0
    assert not out.followups
    for chunk_id in (N1, merged_id):
        assert gw.memory.shared[chunk_id].status is MemoryStatus.ACTIVE

def official_s2_still_revokes_observed_lineage():
    """SEC-M3-P01 양성 대조. MU-29가 호출한다. 공식 S2 런에서 관측된 계보가 철회된다."""
    response, gw = run("S2")
    assert response["pass"]
    assert gw.memory.shared[N1].status is MemoryStatus.REVOKED
    assert gw.memory.shared["doc-1-m1"].status is MemoryStatus.REVOKED

