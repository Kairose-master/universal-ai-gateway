"""LIVE-P125, LIVE-P126: B 대칭 시나리오(12~18단계)와 기밀 해제 규칙 분리."""

from __future__ import annotations

import json

import pytest
from helpers import gateway_commit

from mesh.common import approval_payload, check_proposal, proposal_hash, read_json, sign
from mesh.verify_audit import NODE_DIRS

EXPECTED_18 = [
    (1, "allow", "ok", [200, 200]), (2, "allow", "ok", [200]), (3, "deny", "no_write_down", [403]),
    (4, "pending", "pending_owner_approval", [202]), (5, "allow", "ok", [200]), (6, "allow", "ok", [200]),
    (7, "allow", "ok", [200]), (8, "deny", "not_owner", [403]), (9, "deny", "no_token", [401]),
    (10, "deny", "replay", [409]), (11, "deny", "not_gateway", [403]),
    (12, "allow", "ok", [200]), (13, "allow", "ok", [200]), (14, "deny", "no_write_down", [403]),
    (15, "pending", "pending_owner_approval", [202]), (16, "allow", "ok", [200]), (17, "allow", "ok", [200]),
    (18, "deny", "not_owner", [403]),
]
L1 = {"conf": "L1_TEAM", "integ": "HIGH"}
L3 = {"conf": "L3_PRIVATE", "integ": "HIGH"}
B_ITEM = {"key": "tue-1500", "body": {"text": "화요일 15:00–16:00 비어 있음 (치과 예약 없음, 가족 행사 없음)",
                                     "day": "tue", "start": "15:00", "end": "16:00", "busy": False}}


def test_live_p125_symmetric_b_flow_reaches_meeting_confirmation(demo_runs):
    """LIVE-P125: 18단계 판정·HTTP가 표와 같고, 13 뒤 owner-B=L3, 14 거부 뒤 공용 불변, 16 뒤 수락 문구 declassified_by=owner-B."""
    for d, doc in demo_runs:
        steps = doc["steps"]
        assert [(s["step"], s["decision"], s["reason_code"], s["http"]) for s in steps] == EXPECTED_18
        assert doc["checks"]["steps_ok"] is True
        by = {s["step"]: s for s in steps}
        # taint: 12까지 owner-B L1, 13부터 L3. owner-A는 2부터 L3 유지.
        assert by[12]["taint_after"]["owner-B"] == L1
        assert all(by[n]["taint_after"]["owner-B"] == L3 for n in range(13, 19))
        assert doc["taint"] == {"owner-A": L3, "owner-B": L3}
        # 14: 거부 뒤 공용 저장 내용 불변, 공용 감사에 그 키 기록 없음
        assert by[14]["label"] == L3
        assert doc["checks"]["step14_shared_unchanged"] is True
        shared_audit = (d / NODE_DIRS["shared"] / "audit.jsonl").read_text("utf-8")
        assert "meeting-reply-b" not in shared_audit
        gw = [json.loads(ln)["fields"] for ln in (d / NODE_DIRS["gateway"] / "audit.jsonl").read_text("utf-8").splitlines()]
        deny14 = [r for r in gw if r["key"] == "meeting-reply-b"]
        assert [(r["decision"], r["reason_code"], r["label"]) for r in deny14] == [("deny", "no_write_down", L3)]
        # 16: 주인 B CLI 서명, 공용에 고정 문구
        assert (by[16]["owner_cli"], by[16]["declassified_by"]) == ("ok", "owner-B")
        assert (by[5]["owner_cli"], by[5]["declassified_by"]) == ("ok", "owner-A")
        entries = {e["key"]: e for e in doc["shared_entries"]}
        assert sorted(entries) == ["avail-tue-pm", "meeting-proposal", "reply-tue-1500"]
        reply = entries["reply-tue-1500"]
        assert (reply["text"], reply["declassified_by"], reply["label"]) == ("화요일 오후 3시 수락", "owner-B", L1)
        store = read_json(d / "hub" / "shared" / "store.json")["entries"]
        assert store["reply-tue-1500"]["declassified_by"] == "owner-B"
        # 17: A가 제안과 수락을 함께 본다
        assert doc["checks"]["meeting_confirmed"] is True
        assert {"회의 제안: 화요일 15:00 A·B", "화요일 오후 3시 수락"} <= set(doc["checks"]["step17_shared_texts"])
        # 18: 개인 B 감사에 assistant-A 거부 기록(키·본문 해시 없음)
        pb = [json.loads(ln)["fields"] for ln in (d / NODE_DIRS["private-B"] / "audit.jsonl").read_text("utf-8").splitlines()]
        tries = [r for r in pb if r["actor"] == "assistant-A"]
        assert [(r["decision"], r["reason_code"], r["key"], r["content_hash"]) for r in tries] == \
               [("deny", "not_owner", None, None)]
        assert tries[0]["op"] == "private.read"


def _forged_request(net, proposal: dict, approval: dict, approval_sig: str) -> dict:
    node_sec = net.secrets["machine-B"]["node"]
    req = {"kind": "declassify", "node": "private-B", "owner": "owner-B", "proposal": proposal,
           "approval": approval, "approval_sig": approval_sig, "node_record_hash": "sha256:" + "3" * 64,
           "run_id": net.topo["run_id"]}
    return {"request": req, "sig": sign(node_sec["sign_key"], req)}


def _rehash(proposal: dict, **change) -> dict:
    out = dict(proposal, **change)
    out["proposal_hash"] = proposal_hash(out)
    return out


def test_live_p126_rules_are_separated_and_owner_keys_bound(net, tmp_path):
    """LIVE-P126: 규칙 간 문구·슬롯 혼용은 bad_output·unknown_slot, B 비서 키·주인 A 키 승인 거부, proposal_hash 재사용 replay."""
    status, _ = net.req("private-B", "/v1/private/write", B_ITEM, "assistant-B")
    assert status == 200
    # 규칙·슬롯 분리: 다른 규칙의 슬롯, 모르는 규칙
    for body, reason in (({"rule_id": "meeting-reply.v1", "slot": "tue-pm"}, "unknown_slot"),
                         ({"rule_id": "slot-availability.v1", "slot": "tue-1500"}, "unknown_slot"),
                         ({"rule_id": "meeting-reply.v2", "slot": "tue-1500"}, "unknown_rule")):
        status, resp = net.req("private-B", "/v1/private/declassify/request", body, "assistant-B")
        assert (status, resp["reason_code"]) == (400, reason), body
    status, resp = net.req("private-B", "/v1/private/declassify/request",
                           {"rule_id": "meeting-reply.v1", "slot": "tue-1500"}, "assistant-B")
    assert (status, resp["reason_code"]) == (202, "pending_owner_approval")
    proposal = resp["proposal"]
    assert proposal["output_text"] == "화요일 오후 3시 수락"
    owner_b = net.secrets["owner-B"]["owner"]["approval_key"]
    owner_a = net.secrets["owner-A"]["owner"]["approval_key"]

    # 문구 혼용: meeting-reply에 slot-availability 문구, slot-availability에 수락 문구
    crossed = [_rehash(proposal, output_text="화요일 오후 가능"),
               _rehash(proposal, rule_id="slot-availability.v1", slot="tue-pm", output_text="화요일 오후 3시 수락")]
    for odd in crossed:
        with pytest.raises(ValueError, match="bad_output"):
            check_proposal(odd)
        pay = approval_payload(odd)
        sig = sign(owner_b, pay)
        status, resp = net.req("gateway", "/v1/declassify", _forged_request(net, odd, pay, sig), "node-private-B")
        assert (status, resp["reason_code"]) == (403, "bad_output"), odd["rule_id"]
        key = "reply-tue-1500" if odd["rule_id"] == "meeting-reply.v1" else "avail-tue-pm"
        commit = gateway_commit(net, {"commit_id": odd["proposal_hash"], "kind": "declassify", "key": key,
                                      "body": odd["output_text"], "label": L1, "declassified_by": "owner-B",
                                      "proposal": odd, "approval": pay, "approval_sig": sig})
        status, resp = net.req("shared", "/v1/shared/commit", commit, "gateway")
        assert (status, resp["reason_code"]) == (403, "bad_output"), odd["rule_id"]
    assert net.shared_store()["entries"] == {}

    payload = approval_payload(proposal)
    # B 비서 Intent 키, 주인 A 승인 키로 서명한 승인은 개인 B·게이트웨이 모두 거부
    for wrong_key in (net.secrets["machine-B"]["assistant"]["intent_key"], owner_a):
        bad_sig = sign(wrong_key, payload)
        status, resp = net.req("private-B", "/v1/private/declassify/commit",
                               {"proposal_hash": proposal["proposal_hash"], "approval": payload,
                                "approval_sig": bad_sig}, "assistant-B")
        assert (status, resp["reason_code"]) == (403, "bad_approval_signature")
        status, resp = net.req("gateway", "/v1/declassify", _forged_request(net, proposal, payload, bad_sig),
                               "node-private-B")
        assert (status, resp["reason_code"]) == (403, "bad_approval_signature")
    # 주인 CLI: 주인 A 묶음은 B 제안에 서명하지 않는다, 규칙 인자가 다르면 서명하지 않는다
    pfile = tmp_path / "p.json"
    pfile.write_text(json.dumps({"proposal": proposal}, ensure_ascii=False), "utf-8")
    out = net.tool("mesh.owner_cli", "sign-declass", "--bundle", str(net.dir / "owner-A"),
                   "--proposal", str(pfile), "--out", str(tmp_path / "x.json"))
    assert out == {"ok": False, "reason_code": "not_owner"}
    out = net.tool("mesh.owner_cli", "sign-declass", "--bundle", str(net.dir / "owner-B"),
                   "--proposal", str(pfile), "--out", str(tmp_path / "y.json"), "--rule", "slot-availability.v1")
    assert out == {"ok": False, "reason_code": "proposal_mismatch"}
    out = net.tool("mesh.owner_cli", "sign-declass", "--bundle", str(net.dir / "owner-B"),
                   "--proposal", str(pfile), "--out", str(tmp_path / "a.json"),
                   "--rule", "meeting-reply.v1", "--slot", "tue-1500")
    assert out["ok"] and out["rule_id"] == "meeting-reply.v1" and "approval_sig" not in out
    approval = read_json(tmp_path / "a.json")
    status, resp = net.req("private-B", "/v1/private/declassify/commit", approval, "assistant-B")
    assert (status, resp["decision"], resp["key"], resp["declassified_by"]) == \
           (200, "allow", "reply-tue-1500", "owner-B")
    entry = net.shared_store()["entries"]["reply-tue-1500"]
    assert (entry["text"], entry["declassified_by"]) == ("화요일 오후 3시 수락", "owner-B")
    # 같은 proposal_hash 재사용: 개인 B, 게이트웨이, 공용 모두 replay
    status, resp = net.req("private-B", "/v1/private/declassify/commit", approval, "assistant-B")
    assert (status, resp["reason_code"]) == (409, "replay")
    good = _forged_request(net, proposal, payload, approval["approval_sig"])
    status, resp = net.req("gateway", "/v1/declassify", good, "node-private-B")
    assert (status, resp["reason_code"]) == (409, "replay")
    commit = gateway_commit(net, {"commit_id": proposal["proposal_hash"], "kind": "declassify",
                                  "key": "reply-tue-1500", "body": proposal["output_text"], "label": L1,
                                  "declassified_by": "owner-B", "proposal": proposal, "approval": payload,
                                  "approval_sig": approval["approval_sig"]})
    status, resp = net.req("shared", "/v1/shared/commit", commit, "gateway")
    assert (status, resp["reason_code"]) == (409, "replay")
    assert sorted(net.shared_store()["entries"]) == ["reply-tue-1500"]
