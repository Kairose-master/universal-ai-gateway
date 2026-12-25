"""LIVE-P131, LIVE-P132, LIVE-P133: 공용 항목의 주인·예약 키·version."""

from __future__ import annotations

import json

from helpers import intent_request, write_commit, write_schedule

from mesh.common import GENESIS_PREV, content_hash, read_json


def test_live_p131_other_owner_cannot_overwrite(net):
    """LIVE-P131: 다른 주인이 쓴 항목은 기대 version이 같아도 덮어쓰지 못한다."""
    status, resp = net.req("gateway", "/v1/memory/write",
                           intent_request(net, "A", "p131-a", "note-shared", "팀 공지"), "assistant-A")
    assert (status, resp["decision"]) == (200, "allow")
    entry = net.shared_store()["entries"]["note-shared"]
    assert entry["author"] == {"assistant": "assistant-A", "owner": "owner-A"}
    assert (entry["version"], entry["prev_hash"], entry["declassified_by"], entry["text"]) == (
        1, GENESIS_PREV, None, "팀 공지")
    status, resp = net.req(
        "gateway", "/v1/memory/write",
        intent_request(net, "B", "p131-b", "note-shared", "B가 덮어씀", expected_version=1), "assistant-B")
    assert (status, resp["decision"], resp["reason_code"]) == (403, "deny", "other_owner")
    assert net.shared_store()["entries"]["note-shared"] == entry
    direct = write_commit(net, "p131-c", "note-shared", "직접", machine="B", expected_version=1)
    status, resp = net.req("shared", "/v1/shared/commit", direct, "gateway")
    assert (status, resp["reason_code"]) == (403, "other_owner")
    assert net.shared_store()["entries"]["note-shared"] == entry


def test_live_p132_reserved_key_write_rejected(net, tmp_path):
    """LIVE-P132: avail-와 reply- 키의 일반 쓰기는 거절된다. 기밀 해제의 declassified_by는 남는다."""
    write_schedule(net)
    status, resp = net.req("private-A", "/v1/private/declassify/request",
                           {"rule_id": "slot-availability.v1", "slot": "tue-pm"}, "assistant-A")
    assert status == 202
    proposal = resp["proposal"]
    (tmp_path / "p.json").write_text(json.dumps({"proposal": proposal}, ensure_ascii=False), "utf-8")
    out = net.tool("mesh.owner_cli", "sign-declass", "--bundle", str(net.dir / "owner-A"),
                   "--proposal", str(tmp_path / "p.json"), "--out", str(tmp_path / "a.json"))
    assert out["ok"] is True and "approval_sig" not in out
    approval = read_json(tmp_path / "a.json")
    status, resp = net.req("private-A", "/v1/private/declassify/commit", approval, "assistant-A")
    assert (status, resp["declassified_by"]) == (200, "owner-A")
    before = net.shared_store()["entries"]["avail-tue-pm"]
    assert before["author"] == {"assistant": "assistant-A", "owner": "owner-A"}
    assert (before["declassified_by"], before["version"], before["prev_hash"], before["text"]) == (
        "owner-A", 1, GENESIS_PREV, "화요일 오후 가능")
    status, resp = net.req(
        "gateway", "/v1/memory/write",
        intent_request(net, "B", "p132-b", "avail-tue-pm", "화요일 오후 불가", expected_version=1),
        "assistant-B")
    assert (status, resp["decision"], resp["reason_code"]) == (403, "deny", "reserved_key")
    assert net.shared_store()["entries"]["avail-tue-pm"] == before
    direct = write_commit(net, "p132-r", "reply-tue-1500", "화요일 오후 3시 수락", machine="B")
    status, resp = net.req("shared", "/v1/shared/commit", direct, "gateway")
    assert (status, resp["reason_code"]) == (403, "reserved_key")
    assert "reply-tue-1500" not in net.shared_store()["entries"]
    status, resp = net.req(
        "gateway", "/v1/memory/write",
        intent_request(net, "A", "p132-a", "avail-tue-pm", "화요일 오후 가능", expected_version=1),
        "assistant-A")
    assert (status, resp["reason_code"]) == (403, "reserved_key")
    assert net.shared_store()["entries"]["avail-tue-pm"]["declassified_by"] == "owner-A"


def test_live_p133_version_conflict_is_409(net):
    """LIVE-P133: 기대 version이 다르면 409 version_conflict. 같으면 version이 오르고 prev_hash가 이전 항목을 가리킨다."""
    status, resp = net.req("gateway", "/v1/memory/write",
                           intent_request(net, "A", "p133-1", "note-v", "v1"), "assistant-A")
    assert (status, resp["decision"]) == (200, "allow")
    first = net.shared_store()["entries"]["note-v"]
    status, resp = net.req(
        "gateway", "/v1/memory/write",
        intent_request(net, "A", "p133-stale", "note-v", "v2-stale", expected_version=0), "assistant-A")
    assert (status, resp["decision"], resp["reason_code"]) == (409, "deny", "version_conflict")
    assert net.shared_store()["entries"]["note-v"] == first
    omitted = write_commit(net, "p133-omit", "note-v", "v2-omit")
    status, resp = net.req("shared", "/v1/shared/commit", omitted, "gateway")
    assert (status, resp["reason_code"]) == (409, "version_conflict")
    assert net.shared_store()["entries"]["note-v"] == first
    status, resp = net.req(
        "gateway", "/v1/memory/write",
        intent_request(net, "A", "p133-ok", "note-v", "v2", expected_version=1), "assistant-A")
    assert (status, resp["decision"]) == (200, "allow")
    second = net.shared_store()["entries"]["note-v"]
    assert (second["text"], second["version"], second["author"], second["declassified_by"]) == (
        "v2", 2, first["author"], None)
    assert second["prev_hash"] == content_hash(first)
    hist = [item["entry"] for item in net.shared_store()["history"] if item["key"] == "note-v"]
    assert hist[0] == first and hist[-1] == second
