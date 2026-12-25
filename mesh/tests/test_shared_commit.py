"""LIVE-P111, LIVE-P118: 공용 노드 커밋 검증과 Intent 재전송·args 변조 거부."""

from __future__ import annotations

from helpers import intent_request, write_commit



def test_live_p111_shared_commit_requires_gateway_and_owner_signatures(net):
    """LIVE-P111: 게이트웨이 토큰+게이트웨이 서명+주인 Intent 서명일 때만 커밋. 직접 커밋·변조·L1 아닌 라벨 거부."""
    # 정상 경로: 비서 → 게이트웨이 → 공용
    status, resp = net.req("gateway", "/v1/memory/write",
                           intent_request(net, "A", "p111-ok", "note-a", "팀 공지"), "assistant-A")
    assert status == 200 and resp["decision"] == "allow"
    assert net.shared_store()["entries"]["note-a"]["text"] == "팀 공지"

    good = write_commit(net, "p111-direct", "direct-a", "직접 커밋")
    # 비서 토큰으로 직접 커밋 → not_gateway
    for actor in ("assistant-A", "assistant-B", "viewer", "node-private-A"):
        status, resp = net.req("shared", "/v1/shared/commit", good, actor)
        assert (status, resp["reason_code"]) == (403, "not_gateway")
    status, resp = net.req("shared", "/v1/shared/commit", good, None)
    assert (status, resp["reason_code"]) == (401, "no_token")
    # 게이트웨이 서명 뒤 본문 변조
    tampered = {"commit": dict(good["commit"], body="바뀐 본문"), "sig": good["sig"]}
    status, resp = net.req("shared", "/v1/shared/commit", tampered, "gateway")
    assert (status, resp["reason_code"]) == (403, "bad_signature")
    # 게이트웨이 서명은 맞지만 주인 Intent 서명이 다른 키
    wrong_intent = write_commit(net, "p111-wrongkey", "wk-a", "x",
                                intent_key=net.secrets["machine-B"]["assistant"]["intent_key"])
    status, resp = net.req("shared", "/v1/shared/commit", wrong_intent, "gateway")
    assert (status, resp["reason_code"]) == (403, "bad_intent_signature")
    # L1 아닌 라벨
    l3 = write_commit(net, "p111-l3", "l3-a", "x", label={"conf": "L3_PRIVATE", "integ": "HIGH"})
    status, resp = net.req("shared", "/v1/shared/commit", l3, "gateway")
    assert (status, resp["reason_code"]) == (403, "not_team_label")
    # 게이트웨이 앞단: Intent를 다른 주인 키로 서명 → bad_signature
    bad = intent_request(net, "A", "p111-bad", "note-b", "x",
                         sign_key=net.secrets["machine-B"]["assistant"]["intent_key"])
    status, resp = net.req("gateway", "/v1/memory/write", bad, "assistant-A")
    assert (status, resp["reason_code"]) == (403, "bad_signature")
    # 토큰 행위자와 Intent 주인이 다르면 거부
    other = intent_request(net, "B", "p111-mismatch", "note-c", "x")
    status, resp = net.req("gateway", "/v1/memory/write", other, "assistant-A")
    assert (status, resp["reason_code"]) == (403, "actor_mismatch")
    # 게이트웨이 서명 없이 직접 만든 커밋은 공용 저장소를 바꾸지 않는다
    assert sorted(net.shared_store()["entries"]) == ["note-a"]
    # 정상 서명 커밋은 공용 노드가 받아들인다(게이트웨이 키가 있어야만 가능)
    status, resp = net.req("shared", "/v1/shared/commit", good, "gateway")
    assert status == 200
    denies = [r for r in net.audit("shared") if r["decision"] == "deny"]
    assert {r["reason_code"] for r in denies} >= {"not_gateway", "no_token", "bad_signature",
                                                  "bad_intent_signature", "not_team_label"}


def test_live_p118_intent_replay_and_args_change_rejected(net):
    """LIVE-P118: 같은 Intent 재전송은 replay, 재서명 없이 args를 바꾸면 args_hash_mismatch."""
    req = intent_request(net, "B", "p118-1", "meeting", "회의 제안: 화요일 15:00 A·B")
    status, resp = net.req("gateway", "/v1/memory/write", req, "assistant-B")
    assert status == 200
    status, resp = net.req("gateway", "/v1/memory/write", req, "assistant-B")
    assert (status, resp["reason_code"]) == (409, "replay")
    fresh = intent_request(net, "B", "p118-2", "meeting", "회의 제안: 화요일 15:00 A·B")
    changed = dict(fresh, args={"key": "meeting", "text": "회의 제안: 수요일 15:00 A·B"})
    status, resp = net.req("gateway", "/v1/memory/write", changed, "assistant-B")
    assert (status, resp["reason_code"]) == (403, "args_hash_mismatch")
    assert net.shared_store()["entries"]["meeting"]["text"] == "회의 제안: 화요일 15:00 A·B"
    # 공용 노드도 같은 commit_id 재수신을 거부한다
    commit = write_commit(net, "p118-shared", "dup-a", "중복")
    assert net.req("shared", "/v1/shared/commit", commit, "gateway")[0] == 200
    status, resp = net.req("shared", "/v1/shared/commit", commit, "gateway")
    assert (status, resp["reason_code"]) == (409, "replay")
