"""LIVE-P112, LIVE-P113: No Write Down과 기밀 해제."""

from __future__ import annotations

from helpers import intent_request, write_schedule

from mesh.common import PHRASES, approval_payload, check_proposal, proposal_hash, read_json, sign


def test_live_p112_l3_tainted_owner_cannot_write_shared(net):
    """LIVE-P112: 개인 L3 읽기로 taint가 오른 주인의 공용 쓰기는 no_write_down, 공용 변화 없음."""
    write_schedule(net)
    status, resp = net.req("private-A", "/v1/private/read", {"keys": ["tue-1000"]}, "assistant-A")
    assert status == 200 and resp["taint"]["owner-A"]["conf"] == "L3_PRIVATE"
    shared_before = net.audit("shared")
    req = intent_request(net, "A", "p112-1", "copy-a", resp["entries"][0]["body"]["text"])
    status, resp = net.req("gateway", "/v1/memory/write", req, "assistant-A")
    assert (status, resp["decision"], resp["reason_code"]) == (403, "deny", "no_write_down")
    assert net.audit("shared") == shared_before
    assert net.shared_store()["entries"] == {}
    last = net.audit("gateway")[-1]
    assert (last["op"], last["reason_code"], last["label"]["conf"]) == ("memory.write", "no_write_down", "L3_PRIVATE")
    # taint는 주인 단위: B는 영향 없음
    status, _ = net.req("gateway", "/v1/memory/write",
                        intent_request(net, "B", "p112-2", "note-b", "팀 공지"), "assistant-B")
    assert status == 200


def test_live_p113_declassification_needs_owner_approval_key(net, tmp_path):
    """LIVE-P113: 승인 키 서명만 통과, 문구표 고정, proposal_hash 결속, 재사용 거부, L1·declassified_by 커밋."""
    write_schedule(net)
    assert "approval_key" not in (net.dir / "machine-A" / "secrets.json").read_text("utf-8")
    status, resp = net.req("private-A", "/v1/private/declassify/request",
                           {"rule_id": "slot-availability.v1", "slot": "tue-pm"}, "assistant-A")
    assert (status, resp["decision"], resp["reason_code"]) == (202, "pending", "pending_owner_approval")
    proposal = resp["proposal"]
    assert proposal["output_text"] in PHRASES["tue-pm"] and proposal["output_text"] == "화요일 오후 가능"
    payload = approval_payload(proposal)

    # 비서 Intent 키로 서명한 승인은 거부
    intent_sig = sign(net.secrets["machine-A"]["assistant"]["intent_key"], payload)
    status, resp = net.req("private-A", "/v1/private/declassify/commit",
                           {"proposal_hash": proposal["proposal_hash"], "approval": payload,
                            "approval_sig": intent_sig}, "assistant-A")
    assert (status, resp["reason_code"]) == (403, "bad_approval_signature")
    # 노드 서명까지 붙여 게이트웨이에 직접 보내도 거부
    node_sec = net.secrets["machine-A"]["node"]
    forged = {"kind": "declassify", "node": "private-A", "owner": "owner-A", "proposal": proposal,
              "approval": payload, "approval_sig": intent_sig, "node_record_hash": "sha256:" + "2" * 64,
              "run_id": net.topo["run_id"]}
    status, resp = net.req("gateway", "/v1/declassify", {"request": forged, "sig": sign(node_sec["sign_key"], forged)},
                           "node-private-A")
    assert (status, resp["reason_code"]) == (403, "bad_approval_signature")
    # 문구표 밖 출력은 노드 서명·승인 서명이 있어도 거부
    odd = dict(proposal, output_text="화요일 오후 가능 (병원 진료 후)")
    odd["proposal_hash"] = proposal_hash(odd)
    odd_payload = approval_payload(odd)
    owner_key = net.secrets["owner-A"]["owner"]["approval_key"]
    req_odd = dict(forged, proposal=odd, approval=odd_payload, approval_sig=sign(owner_key, odd_payload))
    status, resp = net.req("gateway", "/v1/declassify", {"request": req_odd, "sig": sign(node_sec["sign_key"], req_odd)},
                           "node-private-A")
    assert (status, resp["reason_code"]) == (403, "bad_output")

    # 주인 CLI(별도 프로세스)로 승인
    (tmp_path / "p.json").write_text(__import__("json").dumps({"proposal": proposal}, ensure_ascii=False), "utf-8")
    out = net.tool("mesh.owner_cli", "sign-declass", "--bundle", str(net.dir / "owner-A"),
                   "--proposal", str(tmp_path / "p.json"), "--out", str(tmp_path / "a.json"))
    assert out["ok"] and "approval_sig" not in out
    approval = read_json(tmp_path / "a.json")
    # 비서 묶음으로는 승인할 수 없다
    out_b = net.tool("mesh.owner_cli", "sign-declass", "--bundle", str(net.dir / "machine-A"),
                     "--proposal", str(tmp_path / "p.json"), "--out", str(tmp_path / "b.json"))
    assert out_b == {"ok": False, "reason_code": "no_approval_key"}

    # proposal_hash 결속: 두 번째 제안에 첫 승인을 붙이면 거부
    status, resp2 = net.req("private-A", "/v1/private/declassify/request",
                            {"rule_id": "slot-availability.v1", "slot": "tue-am"}, "assistant-A")
    other = resp2["proposal"]
    assert other["output_text"] == "화요일 오전 불가"
    status, resp = net.req("private-A", "/v1/private/declassify/commit",
                           dict(approval, proposal_hash=other["proposal_hash"]), "assistant-A")
    assert (status, resp["reason_code"]) == (403, "approval_mismatch")

    status, resp = net.req("private-A", "/v1/private/declassify/commit", approval, "assistant-A")
    assert (status, resp["decision"], resp["declassified_by"]) == (200, "allow", "owner-A")
    entry = net.shared_store()["entries"]["avail-tue-pm"]
    assert entry["text"] == "화요일 오후 가능" and entry["declassified_by"] == "owner-A"
    assert entry["label"] == {"conf": "L1_TEAM", "integ": "HIGH"}
    # 재사용 거부(개인 노드, 게이트웨이 둘 다)
    status, resp = net.req("private-A", "/v1/private/declassify/commit", approval, "assistant-A")
    assert (status, resp["reason_code"]) == (409, "replay")
    good = dict(forged, approval_sig=approval["approval_sig"])
    status, resp = net.req("gateway", "/v1/declassify", {"request": good, "sig": sign(node_sec["sign_key"], good)},
                           "node-private-A")
    assert (status, resp["reason_code"]) == (409, "replay")
    # 기밀 해제는 taint를 바꾸지 않는다(여기서는 읽기 전이라 L1)
    status, state = net.req("gateway", "/v1/state", None, "viewer", method="GET")
    assert state["taint"]["owner-A"]["conf"] == "L1_TEAM"
    assert check_proposal(proposal)["proposal_hash"] == proposal["proposal_hash"]
