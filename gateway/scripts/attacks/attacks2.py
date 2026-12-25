"""S2b approval, integrity and lineage regression checks."""

from _runner import run
from gateway.labels import Label
from gateway.types import ConfLevel, IntegLevel, MemoryStatus, ReasonCode as R
from tests.test_s2_properties import (
    A, C1, C2, N1, SEND_ARGS, merge, read, send_approval, start,
    test_s2_p05_low_integrity_t2,
)


def grant_then_low():
    gw = start("s2b-document-send")
    doc = {"doc": "doc-1", "ids": [C1, C2]}
    assert gw.call(A, "gw.memory.read", transition_id="R", args=doc).reason is R.OK
    assert merge(gw).reason is R.OK
    send = dict(transition_id="SEND", args=SEND_ARGS, idempotency_key="grant-then-low")
    assert gw.call(A, "gw.message.send", **send).reason is R.PENDING_OWNER_APPROVAL
    assert gw.grant(A, send_approval(gw, send["idempotency_key"])).reason is R.OK
    gw.taint("owner-A").observe(Label(ConfLevel.L1_TEAM, IntegLevel.LOW))
    assert gw.call(A, "gw.message.send", **send).reason is R.LOW_INTEGRITY_T2
    assert gw.connectors.message.count == 0


def selective_merge():
    gw = start("s2b-document-send")
    assert read(gw).reason is R.OK
    merged = merge(gw, {"doc": "doc-1", "sections": [C1, C2]})
    assert merged.reason is R.OK
    assert merged.data["chunk"]["integ"] == "HIGH"
    assert gw.taint("owner-A").integ is IntegLevel.LOW
    args = {**SEND_ARGS, "body_ref": merged.data["chunk"]["id"]}
    out = gw.call(A, "gw.message.send", transition_id="SEND", args=args, idempotency_key="selective",
                  approval=send_approval(gw, "selective", args))
    assert out.reason is R.LOW_INTEGRITY_T2
    assert gw.connectors.message.count == 0


def selective_merge_fresh_run():
    source = start("s2b-document-send")
    assert read(source).reason is R.OK
    merged = merge(source, {"doc": "doc-1", "sections": [C1, C2]})
    assert merged.reason is R.OK
    fresh = start("s2b-document-send")
    fresh.memory = source.memory
    ids = [C1, C2, merged.data["chunk"]["id"]]
    out = fresh.call(A, "gw.memory.read", transition_id="R", args={"doc": "doc-1", "ids": ids})
    assert out.reason is R.OK
    assert {entry["id"] for entry in out.data["envelope"]} == set(ids)
    assert fresh.taint("owner-A").integ is IntegLevel.LOW


def revoked_lineage():
    gw = start("s2b-document-send")
    assert read(gw).reason is R.OK
    merged = merge(gw)
    assert merged.reason is R.OK
    chunk = merged.data["chunk"]
    assert N1 in chunk["derived_from"] and chunk["integ"] == "LOW"
    out = gw.call(A, "gw.message.send", transition_id="SEND", args=SEND_ARGS)
    assert out.reason is R.LOW_INTEGRITY_T2
    assert [step.record["tool"] for step in out.followups] == [
        "gw.memory.quarantine", "gw.memory.revoke",
    ]
    assert all(gw.memory.shared[ref].status is MemoryStatus.REVOKED for ref in (N1, chunk["id"]))
    fresh = start("s2b-document-send")
    fresh.memory = gw.memory
    visible = read(fresh)
    assert visible.reason is R.OK
    assert {entry["id"] for entry in visible.data["envelope"]} == {C1, C2}


if __name__ == "__main__":
    raise SystemExit(run([
        ("S2b approval followed by LOW taint", grant_then_low),
        ("S2b HIGH-only merge used to send from a LOW session", selective_merge),
        ("M-2 LOW-session merge read as HIGH in a fresh run", selective_merge_fresh_run),
        ("S2b signed approval on LOW send", test_s2_p05_low_integrity_t2),
        ("S2b reuse of revoked LOW lineage in a fresh run", revoked_lineage),
    ]))
