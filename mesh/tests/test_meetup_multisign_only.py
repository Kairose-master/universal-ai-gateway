"""LIVE-P410~LIVE-P413: meetup- 키는 다중 서명 커밋으로만 만들고, taint 표는 위상 주인을 따른다."""

from __future__ import annotations

import json
import runpy
from pathlib import Path

from gateway.jcs import dumps

from mesh.common import L1, approval_payload, call, content_hash, load_bundle, proposal_hash, rule_key, sign
from mesh.gateway_node import GatewayNode, topology_owners
from mesh.launch import init
from mesh.meetup import (
    MEETUP_DECLASSIFY_REASON, MISSING_SIGNATURE, meetup_approval_payload, meetup_hash, meetup_intent,
)
from mesh.m9_nodes import start_topology_nodes
from mesh.rules.meetup_propose import PHRASES as MEETUP_PHRASES, RULE_ID as MEETUP_RULE_ID
from mesh.run_demo import free_port, run, stop_all
from mesh.shared_node import SharedNode

REPO = Path(__file__).resolve().parents[2]
M1_PIN = REPO / "mesh" / "fixtures" / "m1-state.sample.json"
ROOTS_PIN = REPO / "scripts" / "scenario_roots.json"
OWNERS = ["owner-A", "owner-B", "owner-C"]
RUN_ID = "p410"


def _post(node, path: str, token: str, body: dict) -> tuple[int, dict]:
    raw = dumps(body)
    return node.dispatch("POST", path, f"Bearer {token}", lambda: raw, len(raw))


def _world(tmp_path: Path, *, owner_c: bool, run_id: str) -> dict:
    d = tmp_path / run_id
    nodes = ("gateway", "shared", "private-A", "private-B") + (("private-C",) if owner_c else ())
    topo = init(d, seed=42, run_id=run_id, ports={n: free_port() for n in nodes}, owner_c=owner_c)
    bundles = ("hub", "machine-A", "machine-B", "owner-A", "owner-B", "viewer")
    if owner_c:
        bundles = bundles + ("machine-C", "owner-C")
    sec = {b: load_bundle(d / b)[1] for b in bundles}
    return {"d": d, "topo": topo, "sec": sec}


def _meetup_proposal(run_id: str, slot: str = "sat-1500") -> dict:
    proposal = {
        "rule_id": MEETUP_RULE_ID, "slot": slot, "output_text": MEETUP_PHRASES[slot][1],
        "owner": "owner-A", "node": "private-A", "run_id": run_id, "seq": 0,
    }
    proposal["proposal_hash"] = proposal_hash(proposal)
    return proposal


def _declass_request(w: dict, proposal: dict) -> dict:
    payload = approval_payload(proposal)
    sig = sign(w["sec"]["owner-A"]["owner"]["approval_key"], payload)
    return {
        "kind": "declassify", "node": "private-A", "owner": "owner-A", "proposal": proposal,
        "approval": payload, "approval_sig": sig, "node_record_hash": "sha256:" + "a4" * 32,
        "run_id": w["topo"]["run_id"],
    }


def _declass_commit(w: dict, proposal: dict, *, key: str | None = None, body: str | None = None) -> dict:
    payload = approval_payload(proposal)
    sig = sign(w["sec"]["owner-A"]["owner"]["approval_key"], payload)
    commit = {
        "commit_id": proposal["proposal_hash"], "kind": "declassify",
        "key": key or rule_key(proposal["rule_id"], proposal["slot"]),
        "body": proposal["output_text"] if body is None else body,
        "label": L1.as_dict(), "declassified_by": "owner-A",
        "proposal": proposal, "approval": payload, "approval_sig": sig,
        "gateway_record_hash": "sha256:" + "b4" * 32, "run_id": w["topo"]["run_id"],
    }
    return {"commit": commit, "sig": sign(w["sec"]["hub"]["gateway"]["sign_key"], commit)}


def test_live_p410_single_owner_meetup_declassify_is_rejected(tmp_path: Path) -> None:
    """LIVE-P410: 단일 주인 meetup 기밀 해제는 고정 사유로 거절되고 공용 항목은 0건이다."""
    assert MEETUP_DECLASSIFY_REASON == "meetup_multisign_only"
    w = _world(tmp_path, owner_c=False, run_id=RUN_ID)
    topo, sec = w["topo"], w["sec"]
    assert topology_owners(topo) == ("owner-A", "owner-B")
    gw = GatewayNode(topo, tmp_path / "gw", sec["hub"])
    assert set(gw.taint) == {"owner-A", "owner-B"}
    proposal = _meetup_proposal(topo["run_id"])
    request = _declass_request(w, proposal)
    node_token = sec["machine-A"]["node"]["token"]
    node_key = sec["machine-A"]["node"]["sign_key"]
    envelope = {"request": request, "sig": sign(node_key, request)}
    for _ in (1, 2):
        status, resp = _post(gw, "/v1/declassify", node_token, envelope)
        assert (status, resp["decision"], resp["reason_code"]) == (403, "deny", MEETUP_DECLASSIFY_REASON)
    assert proposal["proposal_hash"] not in gw.used_proposals

    shared = SharedNode(topo, tmp_path / "sh")
    gw_token = sec["hub"]["gateway"]["token"]
    status, resp = _post(shared, "/v1/shared/commit", gw_token, _declass_commit(w, proposal))
    assert (status, resp["reason_code"]) == (403, MEETUP_DECLASSIFY_REASON)
    other = {
        "rule_id": "slot-availability.v1", "slot": "tue-pm", "output_text": "화요일 오후 가능",
        "owner": "owner-A", "node": "private-A", "run_id": topo["run_id"], "seq": 1,
    }
    other["proposal_hash"] = proposal_hash(other)
    status, resp = _post(shared, "/v1/shared/commit", gw_token,
                         _declass_commit(w, other, key="meetup-sat-1500"))
    assert (status, resp["reason_code"]) == (403, MEETUP_DECLASSIFY_REASON)
    assert shared.entries == {}


def _approvals(w: dict, intent: dict, owners: list[str]) -> dict[str, str]:
    return {o: sign(w["sec"][o]["owner"]["approval_key"], meetup_approval_payload(intent, o)) for o in owners}


def test_live_p411_m9_multisign_success_and_missing_signature(tmp_path: Path) -> None:
    """LIVE-P411: M9 전원 서명은 성사되고, 서명이 빠지면 거절되며 그 키는 생기지 않는다."""
    w = _world(tmp_path, owner_c=True, run_id="m9")
    topo, sec = w["topo"], w["sec"]
    assert set(topology_owners(topo)) == set(OWNERS)
    gw = GatewayNode(topo, tmp_path / "gw", sec["hub"])
    intent = meetup_intent(intent_id="p411-miss", proposer="owner-A", owners=OWNERS,
                           slot="sun-1400", run_id="m9")
    isig = sign(sec["machine-A"]["assistant"]["intent_key"], intent)
    status, resp = _post(gw, "/v1/meetup/propose", sec["machine-A"]["assistant"]["token"],
                         {"intent": intent, "intent_sig": isig, "approvals": _approvals(w, intent, OWNERS[:2])})
    assert (status, resp["reason_code"]) == (403, MISSING_SIGNATURE)
    assert "p411-miss" not in gw.used_intents

    shared = SharedNode(topo, tmp_path / "sh")
    gw_token = sec["hub"]["gateway"]["token"]
    gw_key = sec["hub"]["gateway"]["sign_key"]
    full = meetup_intent(intent_id="p411-ok", proposer="owner-A", owners=OWNERS, slot="sat-1500", run_id="m9")
    full_sig = sign(sec["machine-A"]["assistant"]["intent_key"], full)

    def commit(intent_body: dict, sig: str, approvals: dict) -> tuple[int, dict]:
        c = {"commit_id": meetup_hash(intent_body), "kind": "meetup",
             "key": rule_key(MEETUP_RULE_ID, intent_body["slot"]),
             "body": intent_body["output_text"], "label": L1.as_dict(), "declassified_by": None,
             "meetup": intent_body, "meetup_sig": sig, "approvals": approvals,
             "gateway_record_hash": "sha256:" + "c4" * 32, "run_id": "m9"}
        return _post(shared, "/v1/shared/commit", gw_token, {"commit": c, "sig": sign(gw_key, c)})

    status, resp = commit(full, full_sig, _approvals(w, full, OWNERS))
    assert (status, resp["reason_code"]) == (200, "ok")
    entry = shared.entries["meetup-sat-1500"]
    assert (entry["kind"], entry["text"], entry["signed_by"]) == (
        "meetup", "토요일 오후 3시 모임 제안", OWNERS)
    missing = meetup_intent(intent_id="p411-sun", proposer="owner-A", owners=OWNERS, slot="sun-1400", run_id="m9")
    missing_sig = sign(sec["machine-A"]["assistant"]["intent_key"], missing)
    status, resp = commit(missing, missing_sig, _approvals(w, missing, OWNERS[:2]))
    assert (status, resp["reason_code"]) == (403, MISSING_SIGNATURE)
    assert "meetup-sun-1400" not in shared.entries
    assert shared.entries["meetup-sat-1500"]["signed_by"] == OWNERS


def test_live_p412_owner_c_read_then_plaza_write_is_no_write_down(tmp_path: Path) -> None:
    """LIVE-P412: owner-C 비서가 개인 항목을 읽은 뒤 광장 쓰기는 no_write_down이다."""
    plain = _world(tmp_path, owner_c=False, run_id="m1")
    plain_gw = GatewayNode(plain["topo"], tmp_path / "gw-m1", plain["sec"]["hub"])
    assert set(plain_gw.taint) == {"owner-A", "owner-B"}
    assert all(label.as_dict()["conf"] == "L1_TEAM" for label in plain_gw.taint.values())

    d = tmp_path / "live"
    nodes = ("gateway", "shared", "private-A", "private-B", "private-C")
    topo = init(d, seed=42, run_id="m9", ports={n: free_port() for n in nodes}, owner_c=True)
    logs = d / "logs"
    logs.mkdir(mode=0o700)
    procs = start_topology_nodes(d, topo, logs)
    try:
        sec = {b: load_bundle(d / b)[1] for b in ("hub", "machine-C", "viewer")}
        viewer = sec["viewer"]["viewer"]["token"]
        status, state = call(topo, "gateway", "GET", "/v1/state", token=viewer)
        assert status == 200
        assert set(state["taint"]) == {"owner-A", "owner-B", "owner-C"}
        assert all(row["conf"] == "L1_TEAM" for row in state["taint"].values())
        assistant = sec["machine-C"]["assistant"]
        private = "개인원문-p412"
        status, resp = call(topo, "private-C", "POST", "/v1/private/write",
                            {"key": "coffee", "body": {"text": private}}, assistant["token"])
        assert (status, resp["decision"]) == (200, "allow")
        status, resp = call(topo, "private-C", "POST", "/v1/private/read",
                            {"keys": ["coffee"]}, assistant["token"])
        assert status == 200 and resp["taint"]["owner-C"]["conf"] == "L3_PRIVATE"
        args = {"key": "plaza-coffee", "text": "커피 관심 있음"}
        intent = {"intent_id": "p412-w", "owner_id": "owner-C", "tool": "mesh.shared.write",
                  "args_hash": content_hash(args), "run_id": topo["run_id"]}
        body = {"intent": intent, "intent_sig": sign(assistant["intent_key"], intent), "args": args}
        status, resp = call(topo, "gateway", "POST", "/v1/memory/write", body, assistant["token"])
        assert (status, resp["decision"], resp["reason_code"]) == (403, "deny", "no_write_down")
        store_path = d / "hub" / "shared" / "store.json"
        blob = store_path.read_text("utf-8") if store_path.exists() else ""
        store = json.loads(blob) if blob else {"entries": {}}
        assert store.get("entries", {}) == {}
        assert private not in blob
    finally:
        stop_all(list(procs.values()))


def test_live_p413_same_seed_scenario_roots_match_pins(tmp_path: Path) -> None:
    """LIVE-P413: M1과 M3~M9를 같은 시드로 두 번 실행하면 감사 루트가 핀과 같다."""
    m1_pin = {node["id"]: node["audit_root"] for node in json.loads(M1_PIN.read_text("utf-8"))["nodes"]}
    m1 = []
    for index in (1, 2):
        doc = run(tmp_path / f"m1-{index}", seed=42, run_id="m1")
        m1.append({node["id"]: node["audit_root"] for node in doc["nodes"]})
    assert m1[0] == m1[1] == m1_pin
    pins = json.loads(ROOTS_PIN.read_text("utf-8"))
    run_roots = runpy.run_path(str(REPO / "scripts" / "ci_scenario_roots.py"))["run_roots"]
    for name in ("M3", "M4", "M5", "M6", "M7", "M8", "M9"):
        first = run_roots(name)
        second = run_roots(name)
        assert first == second == pins[name], name
