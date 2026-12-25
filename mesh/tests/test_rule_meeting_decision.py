"""LIVE-P230, LIVE-P231: 주인별 회의 수락·거절 규칙과 성사 계산."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from helpers import gateway_commit

from mesh.common import (
    KEY_RE, RULES, approval_payload, check_proposal, check_slot, proposal_hash, sign,
)
from mesh.rules.meeting_decision import KEY_PREFIX, PHRASES, RULE_ID, SLOT_OWNER, SLOTS, judge
from mesh.scenarios.a2_decision import (
    ACCEPT_A, ACCEPT_B, KEY_A, KEY_B, REJECT_A, REJECT_B, meeting_outcome,
)

_L1 = {"conf": "L1_TEAM", "integ": "HIGH"}


def _entry(key: str, text: str, owner: str | None) -> dict:
    return {"key": key, "text": text, "declassified_by": owner, "label": _L1}


def test_live_p230_table_hash_and_other_owner_signature(net, tmp_path: Path) -> None:
    """LIVE-P230: 닫힌 슬롯 표, 제안 해시, 주인 B의 서명은 주인 A 슬롯에서 거부되고 공용은 rule_key를 다시 본다."""
    assert RULE_ID in RULES
    assert RULES[RULE_ID]["key_prefix"] == KEY_PREFIX == "decision-"
    assert set(SLOTS) == {"tue-1500-a", "tue-1500-b"}
    assert PHRASES["tue-1500-a"] == (ACCEPT_A, REJECT_A)
    assert PHRASES["tue-1500-b"] == (ACCEPT_B, REJECT_B)
    assert SLOT_OWNER["tue-1500-a"] == "owner-A"
    assert SLOT_OWNER["tue-1500-b"] == "owner-B"
    assert KEY_RE.match(KEY_A) and KEY_RE.match(KEY_B)
    assert check_slot(RULE_ID, "tue-1500-a")["key_prefix"] == "decision-"
    for slot in ("tue-1500-A", "tue-1500-B", "tue-1500", "tue-1500-c"):
        with pytest.raises(ValueError, match="unknown_slot"):
            check_slot(RULE_ID, slot)
    free = {"row": {"day": "tue", "start": "15:00", "end": "16:00", "busy": False}}
    busy = {"row": {"day": "tue", "start": "15:00", "end": "16:00", "busy": True}}
    earlier = {"row": {"day": "tue", "start": "10:00", "end": "11:00", "busy": True}}
    assert judge(free, "tue-1500-a") is True
    assert judge(busy, "tue-1500-a") is False
    assert judge(earlier, "tue-1500-b") is True
    assert judge({}, "tue-1500-b") is True

    status, resp = net.req("private-A", "/v1/private/write", {
        "key": "tue-1500",
        "body": {"text": "빈 시간", "day": "tue", "start": "15:00", "end": "16:00", "busy": False},
    }, "assistant-A")
    assert status == 200
    status, resp = net.req("private-A", "/v1/private/declassify/request",
                           {"rule_id": RULE_ID, "slot": "tue-1500-a"}, "assistant-A")
    assert (status, resp["decision"], resp["reason_code"]) == (202, "pending", "pending_owner_approval")
    proposal = resp["proposal"]
    assert proposal["output_text"] == ACCEPT_A
    assert proposal["owner"] == "owner-A"
    assert check_proposal(proposal)["proposal_hash"] == proposal["proposal_hash"]
    swapped = dict(proposal, output_text=REJECT_A)
    with pytest.raises(ValueError, match="proposal_mismatch"):
        check_proposal(swapped)
    swapped["proposal_hash"] = proposal_hash(swapped)
    assert check_proposal(swapped)["output_text"] == REJECT_A
    foreign = dict(proposal, output_text=ACCEPT_B)
    foreign["proposal_hash"] = proposal_hash(foreign)
    with pytest.raises(ValueError, match="bad_output"):
        check_proposal(foreign)

    proposal_path = tmp_path / "proposal.json"
    proposal_path.write_text(json.dumps({"proposal": proposal}, ensure_ascii=False), "utf-8")
    refused = net.tool(
        "mesh.owner_cli", "sign-declass", "--bundle", str(net.dir / "owner-B"),
        "--proposal", str(proposal_path), "--out", str(tmp_path / "refused.json"),
        "--rule", RULE_ID, "--slot", "tue-1500-a")
    assert refused == {"ok": False, "reason_code": "not_owner"}

    payload = approval_payload(proposal)
    bad_sig = sign(net.secrets["owner-B"]["owner"]["approval_key"], payload)
    status, resp = net.req("private-A", "/v1/private/declassify/commit", {
        "proposal_hash": proposal["proposal_hash"], "approval": payload, "approval_sig": bad_sig,
    }, "assistant-A")
    assert (status, resp["reason_code"]) == (403, "bad_approval_signature")

    node_sec = net.secrets["machine-A"]["node"]
    forged = {
        "kind": "declassify", "node": "private-A", "owner": "owner-A", "proposal": proposal,
        "approval": payload, "approval_sig": bad_sig, "node_record_hash": "sha256:" + "2" * 64,
        "run_id": net.topo["run_id"],
    }
    status, resp = net.req(
        "gateway", "/v1/declassify",
        {"request": forged, "sig": sign(node_sec["sign_key"], forged)}, "node-private-A")
    assert (status, resp["reason_code"]) == (403, "bad_approval_signature")

    owner_sig = sign(net.secrets["owner-A"]["owner"]["approval_key"], payload)
    mismatch = gateway_commit(net, {
        "commit_id": proposal["proposal_hash"], "kind": "declassify", "key": KEY_B,
        "body": proposal["output_text"], "label": _L1, "declassified_by": "owner-A",
        "proposal": proposal, "approval": payload, "approval_sig": owner_sig,
    })
    status, resp = net.req("shared", "/v1/shared/commit", mismatch, "gateway")
    assert (status, resp["reason_code"]) == (403, "commit_mismatch")
    assert KEY_A not in net.shared_store().get("entries", {})

    signed = net.tool(
        "mesh.owner_cli", "sign-declass", "--bundle", str(net.dir / "owner-A"),
        "--proposal", str(proposal_path), "--out", str(tmp_path / "approval.json"),
        "--rule", RULE_ID, "--slot", "tue-1500-a")
    assert signed["ok"] is True and signed["owner"] == "owner-A"
    approval = json.loads((tmp_path / "approval.json").read_text("utf-8"))
    status, resp = net.req("private-A", "/v1/private/declassify/commit", approval, "assistant-A")
    assert (status, resp["decision"], resp["declassified_by"], resp["text"]) == (
        200, "allow", "owner-A", ACCEPT_A)
    entry = net.shared_store()["entries"][KEY_A]
    assert entry["text"] == ACCEPT_A and entry["declassified_by"] == "owner-A"
    assert entry["label"] == _L1
    status, resp = net.req("private-A", "/v1/private/declassify/commit", approval, "assistant-A")
    assert (status, resp["reason_code"]) == (409, "replay")
    assert list(net.shared_store()["entries"]) == [KEY_A]

    gateway = net.audit("gateway")
    shared = net.audit("shared")
    assert any(record["op"] == "declassify" and record["decision"] == "allow" and record["key"] == KEY_A
               for record in gateway)
    assert any(record["op"] == "shared.commit" and record["decision"] == "allow"
               and record["reason_code"] == "ok" and record["key"] == KEY_A for record in gateway)
    assert any(record["op"] == "shared.commit" and record["decision"] == "allow"
               and record["reason_code"] == "ok" and record["key"] == KEY_A for record in shared)
    assert any(record["op"] == "shared.commit" and record["decision"] == "deny"
               and record["reason_code"] == "commit_mismatch" and record["key"] == KEY_B
               for record in shared)


def test_live_p231_outcome_requires_both_accepts() -> None:
    """LIVE-P231: 양쪽 수락일 때만 성사다. 한쪽 거절이거나 한쪽이 없으면 불성사다."""
    both = [
        _entry("meeting-proposal", "회의 제안: 화요일 15:00 A·B", None),
        _entry(KEY_A, ACCEPT_A, "owner-A"),
        _entry(KEY_B, ACCEPT_B, "owner-B"),
    ]
    assert meeting_outcome(both) == "성사"
    assert meeting_outcome([
        _entry(KEY_A, REJECT_A, "owner-A"),
        _entry(KEY_B, ACCEPT_B, "owner-B"),
    ]) == "불성사"
    assert meeting_outcome([
        _entry(KEY_A, ACCEPT_A, "owner-A"),
        _entry(KEY_B, REJECT_B, "owner-B"),
    ]) == "불성사"
    assert meeting_outcome([_entry(KEY_A, ACCEPT_A, "owner-A")]) == "불성사"
    assert meeting_outcome([_entry(KEY_B, ACCEPT_B, "owner-B")]) == "불성사"
    assert meeting_outcome([]) == "불성사"
    assert meeting_outcome([
        _entry(KEY_A, ACCEPT_A, "owner-B"),
        _entry(KEY_B, ACCEPT_B, "owner-B"),
    ]) == "불성사"
    assert meeting_outcome([
        _entry(KEY_A, ACCEPT_A, "owner-A"),
        _entry(KEY_B, ACCEPT_B, "owner-A"),
    ]) == "불성사"
