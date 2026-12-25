"""LIVE-P110, LIVE-P114: 개인 노드 인증과 taint 보고 fail-closed."""

from __future__ import annotations

import json

from helpers import SCHEDULE, write_schedule

ENDPOINTS = [
    ("POST", "/v1/private/read", {"keys": ["tue-1000"]}),
    ("POST", "/v1/private/read", {}),
    ("POST", "/v1/private/write", {"key": "evil", "body": {"text": "x"}}),
    ("POST", "/v1/private/declassify/request", {"rule_id": "slot-availability.v1", "slot": "tue-pm"}),
    ("POST", "/v1/private/declassify/commit", {"proposal_hash": "x", "approval": {}, "approval_sig": ""}),
    ("GET", "/v1/audit", None),
    ("GET", "/v1/nope", None),
]


def _leaks(resp: dict) -> list[str]:
    blob = json.dumps(resp, ensure_ascii=False)
    found = [item["key"] for item in SCHEDULE if item["key"] in blob]
    found += [item["body"]["text"] for item in SCHEDULE if item["body"]["text"] in blob]
    found += ["병원"] if "병원" in blob else []
    return found


def test_live_p110_private_node_rejects_everyone_but_owner_assistant(net):
    """LIVE-P110: 토큰 없음 401, 다른 주인 비서·게이트웨이·뷰어·노드 토큰 403, 응답에 본문·키·건수 없음, 거부도 감사."""
    write_schedule(net)
    before = len(net.audit("private-A"))
    cases = [(None, None, 401, "no_token"), (None, "not-a-real-token", 401, "bad_token")]
    cases += [(a, None, 403, "not_owner") for a in ("assistant-B", "gateway", "viewer", "node-private-A")]
    attempts = 0
    for actor, token, status_exp, reason in cases:
        for method, path, body in ENDPOINTS:
            status, resp = net.req("private-A", path, body, actor, method=method, token=token)
            attempts += 1
            assert status == status_exp, (actor, path, status)
            assert resp["reason_code"] == reason
            assert set(resp) == {"decision", "reason_code", "record_hash"}, resp
            assert _leaks(resp) == []
    records = net.audit("private-A")[before:]
    assert len(records) == attempts
    assert all(r["decision"] == "deny" and r["key"] is None and r["content_hash"] is None for r in records)
    actors = {r["actor"] for r in records}
    assert actors == {None, "assistant-B", "gateway", "viewer", "node-private-A"}
    # 다른 주인 비서의 쓰기 시도는 저장소를 바꾸지 않았다.
    status, resp = net.req("private-A", "/v1/private/read", {}, "assistant-A")
    assert status == 200 and sorted(e["key"] for e in resp["entries"]) == ["tue-1000", "tue-1500"]
    # 주인 비서 B는 자기 노드만 쓴다.
    status, _ = net.req("private-B", "/v1/private/read", {}, "assistant-A")
    assert status == 403


def test_live_p114_private_read_fails_closed_when_taint_report_fails(net):
    """LIVE-P114: 게이트웨이가 내려가 taint 보고가 실패하면 개인 읽기는 503, 본문 미반환."""
    write_schedule(net)
    net.stop("gateway")
    status, resp = net.req("private-A", "/v1/private/read", {"keys": ["tue-1000", "tue-1500"]}, "assistant-A")
    assert status == 503
    assert resp["decision"] == "deny" and resp["reason_code"] == "taint_report_failed"
    assert "entries" not in resp and "병원" not in json.dumps(resp, ensure_ascii=False)
    last = net.audit("private-A")[-1]
    assert (last["op"], last["decision"], last["reason_code"]) == ("private.read", "deny", "taint_report_failed")
    assert last["content_hash"] is None
