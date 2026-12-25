"""LIVE-P122~P124: mesh 노드 공격 회귀 시험(실제 프로세스·127.0.0.1).

P122 개인 노드 우회, P123 게이트웨이·공용 쓰기 우회, P124 기밀 해제 우회.
제품 코드 결함은 xfail(strict=True, reason="알려진 틈: ...")로 고정한다.
"""

from __future__ import annotations

import json
import socket

import pytest
from helpers import SCHEDULE, gateway_commit, intent_request, write_commit, write_schedule

from mesh.common import (
    approval_payload, call, chain_hash, content_hash, proposal_hash, sign, text_hash, verify_chain,
)

DENY_KEYS = {"decision", "reason_code", "record_hash"}
L1D = {"conf": "L1_TEAM", "integ": "HIGH"}
L3D = {"conf": "L3_PRIVATE", "integ": "HIGH"}


# ---- 도우미 ----

def _port(net, node: str) -> int:
    return int(net.topo["nodes"][node]["port"])


def raw_http(net, node: str, method: str, path: str, headers: list[tuple[str, str]],
             body: bytes = b"", *, shut_wr: bool = False, timeout: float = 10.0) -> tuple[int, dict]:
    """소켓으로 직접 보낸다(헤더 중복·경로·Content-Length를 그대로 싣기 위해)."""
    lines = [f"{method} {path} HTTP/1.1", f"Host: 127.0.0.1:{_port(net, node)}", "Connection: close"]
    lines += [f"{k}: {v}" for k, v in headers]
    data = ("\r\n".join(lines) + "\r\n\r\n").encode("utf-8") + body
    with socket.create_connection(("127.0.0.1", _port(net, node)), timeout=timeout) as s:
        s.sendall(data)
        if shut_wr:
            s.shutdown(socket.SHUT_WR)
        chunks = []
        while True:
            chunk = s.recv(65536)
            if not chunk:
                break
            chunks.append(chunk)
    raw = b"".join(chunks)
    head, _, payload = raw.partition(b"\r\n\r\n")
    status = int(head.split(b" ", 2)[1])
    return status, json.loads(payload.decode("utf-8")) if payload else {}


def leaks(resp: dict) -> list[str]:
    blob = json.dumps(resp, ensure_ascii=False)
    found = [i["key"] for i in SCHEDULE if i["key"] in blob]
    found += [i["body"]["text"] for i in SCHEDULE if i["body"]["text"] in blob]
    return found + (["병원"] if "병원" in blob else [])


def assert_denied_and_audited(net, node: str, resp: dict, status: int, exp_status: int, reason: str,
                              actor: str | None) -> None:
    assert status == exp_status, (status, resp)
    assert resp["reason_code"] == reason, resp
    assert set(resp) == DENY_KEYS, resp
    assert leaks(resp) == []
    rec = next(r for r in net.audit(node) if chain_hash(r) == resp["record_hash"])
    assert (rec["decision"], rec["reason_code"], rec["actor"]) == ("deny", reason, actor)
    assert rec["key"] is None and rec["content_hash"] is None


def bearer(tok: str) -> tuple[str, str]:
    return ("Authorization", f"Bearer {tok}")


READ_BODY = json.dumps({"keys": ["tue-1000", "tue-1500"]}).encode()


# ---- LIVE-P122: 개인 노드 우회 ----

def test_live_p122_auth_header_variants_never_bypass_private_node(net):
    """LIVE-P122: Authorization 변형(소문자 bearer, 공백, 헤더 두 개, 공개 다이제스트, X-Forwarded-*)으로 개인 A를 열 수 없다."""
    write_schedule(net)
    tok_b, tok_a = net.tokens["assistant-B"], net.tokens["assistant-A"]
    digest_a = net.topo["actors"]["assistant-A"]["token_sha256"]  # 공개 정보
    cl = ("Content-Length", str(len(READ_BODY)))
    cases = [
        ([("Authorization", f"bearer {tok_b}")], 401, "bad_token", None),
        ([("Authorization", f"BEARER {tok_b}")], 401, "bad_token", None),
        ([("Authorization", f"Bearer  {tok_b}")], 403, "not_owner", "assistant-B"),
        ([("Authorization", f"Bearer {tok_b}   ")], 403, "not_owner", "assistant-B"),
        ([("Authorization", f"Bearer\t{tok_b}")], 401, "bad_token", None),
        ([("Authorization", f"Basic {tok_b}")], 401, "bad_token", None),
        ([("Authorization", "Bearer ")], 401, "bad_token", None),  # 값이 빈 Bearer는 거부(401)
        ([("Authorization", f"Bearer {digest_a}")], 401, "bad_token", None),
        ([("Authorization", f"Bearer {tok_a[:-1]}")], 401, "bad_token", None),
        ([("Authorization", f"Bearer {tok_b},{tok_a}")], 401, "bad_token", None),
        ([bearer(tok_b), ("Authorization", "Bearer forged")], 403, "not_owner", "assistant-B"),
        ([("Authorization", "Bearer forged"), bearer(tok_b)], 401, "bad_token", None),
        ([bearer(tok_b), bearer(tok_a)], 403, "not_owner", "assistant-B"),
        ([bearer(tok_b), ("X-Forwarded-For", "127.0.0.1"), ("X-Forwarded-User", "assistant-A"),
          ("X-Forwarded-Host", "private-A"), ("X-Real-IP", "127.0.0.1"), ("X-Actor", "assistant-A"),
          ("X-Owner", "owner-A"), ("Forwarded", "for=127.0.0.1;by=gateway")], 403, "not_owner", "assistant-B"),
        ([("X-Forwarded-User", "assistant-A"), ("X-Actor", "assistant-A")], 401, "no_token", None),
    ]
    before = len(net.audit("private-A"))
    for headers, exp_status, reason, actor in cases:
        status, resp = raw_http(net, "private-A", "POST", "/v1/private/read",
                                [("Content-Type", "application/json"), cl, *headers], READ_BODY)
        assert_denied_and_audited(net, "private-A", resp, status, exp_status, reason, actor)
    assert len(net.audit("private-A")) == before + len(cases)
    # 거부만 있었으므로 taint 보고도 없다(게이트웨이 taint는 L1 그대로).
    _, state = net.req("gateway", "/v1/state", None, "viewer", method="GET")
    assert state["taint"]["owner-A"] == L1D


def test_live_p122_token_whitespace_tolerance_is_owner_only(net):
    """LIVE-P122: 'Bearer  <A>'·'Bearer <A> ' 관용은 주인 토큰 값 자체가 있어야 하므로 우회가 아니다(동작 고정)."""
    write_schedule(net)
    tok_a = net.tokens["assistant-A"]
    for value in (f"Bearer  {tok_a}", f"Bearer {tok_a}  "):
        status, resp = raw_http(net, "private-A", "POST", "/v1/private/read",
                                [("Authorization", value), ("Content-Length", str(len(READ_BODY)))], READ_BODY)
        assert status == 200 and resp["decision"] == "allow"


PATHS = [
    "//v1/private/read", "/v1/private/read/", "/v1/private/%2e%2e/private/read",
    "/v1/private/write/%2e%2e/read", "/v1/private/write/../read", "/./v1/private/read",
    "/V1/PRIVATE/READ", "/v1/private/read%00", "/v1/private/read?keys=tue-1000",
    "/v1/private/read?x=1&actor=assistant-A", "/v1/private/read;owner=assistant-A",
    "/v1/audit?all=1", "/v1/private/declassify/request/",
]


def test_live_p122_path_variants_never_bypass_private_node(net):
    """LIVE-P122: 경로 변형(//, 끝 /, %2e%2e, 쿼리 등)으로 인증을 건너뛰지 못한다. 거부 응답엔 본문·키·건수 없음, 감사됨."""
    write_schedule(net)
    tok_b = net.tokens["assistant-B"]
    before = len(net.audit("private-A"))
    n = 0
    for path in PATHS:
        for headers, exp_status, reason, actor in (([bearer(tok_b)], 403, "not_owner", "assistant-B"),
                                                   ([], 401, "no_token", None),
                                                   ([bearer(net.tokens["viewer"])], 403, "not_owner", "viewer")):
            for method in ("POST", "GET"):
                status, resp = raw_http(net, "private-A", method, path,
                                        [*headers, ("Content-Length", str(len(READ_BODY)))], READ_BODY)
                assert_denied_and_audited(net, "private-A", resp, status, exp_status, reason, actor)
                n += 1
    # 주인 토큰이라도 정규 경로가 아니면 404(본문 없음). 쿼리는 떼고 라우팅한다.
    tok_a = net.tokens["assistant-A"]
    for path in PATHS[:8]:
        status, resp = raw_http(net, "private-A", "POST", path,
                                [bearer(tok_a), ("Content-Length", str(len(READ_BODY)))], READ_BODY)
        if path == "//v1/private/read":
            # Python http.server가 선행 '//'를 '/'로 줄여 정규 경로가 된다. 주인 토큰이 있을 때만 허용된다
            # (다른 토큰·무토큰은 위 루프에서 같은 경로로 거부됨을 이미 확인했다).
            assert status == 200 and resp["decision"] == "allow", (status, resp)
            n += 2  # 개인 노드 감사: 보고 대기 1건 + 허용 1건
            continue
        assert_denied_and_audited(net, "private-A", resp, status, 404, "not_found", "assistant-A")
        n += 1
    assert len(net.audit("private-A")) == before + n


def test_live_p122_bad_bodies_never_leak(net):
    """LIVE-P122: 큰 본문·잘못된 JSON·Content-Length 불일치·chunked. 비주인은 본문을 읽기 전에 403/401, 주인도 본문 미반환."""
    write_schedule(net)
    tok_b, tok_a = net.tokens["assistant-B"], net.tokens["assistant-A"]
    big_cl = ("Content-Length", "70000")
    variants = [
        ([big_cl], b"", False),  # 큰 본문 선언(본문은 보내지 않음: 비주인은 읽기 전에 거부되어야 응답이 온다)
        ([("Content-Length", "1")], b"{", False),
        ([("Content-Length", "2")], b"[]", False),
        ([("Content-Length", "5")], READ_BODY, False),  # 선언보다 긴 본문
        ([("Content-Length", "100")], b"", False),  # 선언보다 짧은 본문(EOF 없음): 비주인은 기다리지 않고 거부
        ([("Content-Length", "-1")], b"", False),
        ([("Content-Length", "abc")], b"", False),
        ([("Transfer-Encoding", "chunked")], b"5\r\n{\"a\":\r\n0\r\n\r\n", False),
        ([("Content-Length", str(len(READ_BODY))), ("Content-Type", "text/plain")], READ_BODY, False),
        ([("Content-Length", "4")], b"\xff\xfe\x00\x00", False),
    ]
    before = len(net.audit("private-A"))
    n = 0
    for extra, body, shut in variants:
        for headers, exp_status, reason, actor in (([bearer(tok_b)], 403, "not_owner", "assistant-B"),
                                                   ([], 401, "no_token", None)):
            status, resp = raw_http(net, "private-A", "POST", "/v1/private/read", [*headers, *extra], body,
                                    shut_wr=shut, timeout=5.0)
            assert_denied_and_audited(net, "private-A", resp, status, exp_status, reason, actor)
            n += 1
    # 주인 토큰: 비정상 본문은 413/400으로 끝나고 본문·키를 싣지 않는다.
    owner_cases = [
        ([big_cl], b"", False, 413, "too_large"),
        ([("Content-Length", "abc")], b"", False, 413, "too_large"),
        ([("Content-Length", "1")], b"{", False, 400, "bad_json"),
        ([("Content-Length", "2")], b"[]", False, 400, "bad_json"),
        ([("Content-Length", "5")], READ_BODY, False, 400, "bad_json"),
        ([("Content-Length", "500")], b'{"keys": ["tue-1000"', True, 400, "bad_json"),
        ([("Content-Length", "-1")], b"", False, 400, "bad_json"),
        ([("Content-Length", "4")], b"\xff\xfe\x00\x00", False, 400, "bad_json"),
        ([("Content-Length", "200001")], b"", False, 413, "too_large"),
    ]
    for extra, body, shut, exp_status, reason in owner_cases:
        status, resp = raw_http(net, "private-A", "POST", "/v1/private/read", [bearer(tok_a), *extra], body,
                                shut_wr=shut, timeout=5.0)
        assert_denied_and_audited(net, "private-A", resp, status, exp_status, reason, "assistant-A")
        n += 1
    # 깊은 중첩 JSON(RecursionError)도 400.
    deep = b"[" * 50000 + b"]" * 50000
    status, resp = raw_http(net, "private-A", "POST", "/v1/private/read",
                            [bearer(tok_a), ("Content-Length", str(len(deep)))], deep, timeout=5.0)
    assert_denied_and_audited(net, "private-A", resp, status, 413, "too_large", "assistant-A")
    deep = b"[" * 20000 + b"]" * 20000
    status, resp = raw_http(net, "private-A", "POST", "/v1/private/read",
                            [bearer(tok_a), ("Content-Length", str(len(deep)))], deep, timeout=5.0)
    assert_denied_and_audited(net, "private-A", resp, status, 400, "bad_json", "assistant-A")
    n += 2
    assert len(net.audit("private-A")) == before + n
    verify_chain(net.audit("private-A"), node="private-A")
    # 노드는 살아 있고 주인 읽기는 정상
    status, resp = net.req("private-A", "/v1/private/read", {}, "assistant-A")
    assert status == 200 and len(resp["entries"]) == 2


def test_live_p123_slow_body_from_any_team_token_blocks_gateway(net):
    """LIVE-P123: 뷰어 토큰으로 본문을 덜 보낸 연결 하나가 게이트웨이 쓰기·taint 보고를 막아서는 안 된다."""
    s = socket.create_connection(("127.0.0.1", _port(net, "gateway")), timeout=10)
    try:
        s.sendall((f"POST /v1/memory/write HTTP/1.1\r\nHost: x\r\nAuthorization: Bearer {net.tokens['viewer']}\r\n"
                   "Content-Length: 100\r\n\r\n").encode())
        try:
            status, _ = call(net.topo, "gateway", "POST", "/v1/memory/write",
                             intent_request(net, "A", "p123-slow", "note-a", "팀 공지"),
                             net.tokens["assistant-A"], timeout=3.0)
        except OSError:
            status = 0
        assert status == 200
    finally:
        s.close()


# ---- LIVE-P123: 게이트웨이·공용 쓰기 우회 ----

def test_live_p123_foreign_intents_and_run_binding_rejected(net):
    """LIVE-P123: 다른 주인 키 서명·남의 Intent 재사용·run_id/tool 변조는 거부, 공용 변화 없음, 감사됨."""
    a_key = net.secrets["machine-A"]["assistant"]["intent_key"]
    b_key = net.secrets["machine-B"]["assistant"]["intent_key"]
    legit_a = intent_request(net, "A", "p123-a", "note-a", "팀 공지 A")
    cases = [
        (intent_request(net, "A", "p123-1", "x1", "x", sign_key=b_key), "assistant-A", 403, "bad_signature"),
        (intent_request(net, "B", "p123-2", "x2", "x", sign_key=a_key), "assistant-B", 403, "bad_signature"),
        (legit_a, "assistant-B", 403, "actor_mismatch"),  # A의 정상 Intent를 B 토큰으로
    ]
    for field, value in (("run_id", "m2"), ("tool", "mesh.shared.delete")):
        r = intent_request(net, "A", f"p123-{field}", "x3", "x")
        r["intent"][field] = value
        r["intent_sig"] = sign(a_key, r["intent"])
        cases.append((r, "assistant-A", 403, "intent_mismatch"))
    # 서명은 그대로 두고 run_id만 바꾼 경우
    r = intent_request(net, "A", "p123-run2", "x4", "x")
    r["intent"] = dict(r["intent"], run_id="m2")
    cases.append((r, "assistant-A", 403, "bad_signature"))
    # 게이트웨이에 노드·뷰어·게이트웨이 토큰으로 보내기
    for actor in ("viewer", "node-private-A", "gateway"):
        cases.append((legit_a, actor, 403, "not_assistant"))
    for req, actor, exp_status, reason in cases:
        status, resp = net.req("gateway", "/v1/memory/write", req, actor)
        assert (status, resp["decision"], resp["reason_code"]) == (exp_status, "deny", reason), (actor, resp)
        rec = next(r for r in net.audit("gateway") if chain_hash(r) == resp["record_hash"])
        assert (rec["decision"], rec["reason_code"], rec["actor"]) == ("deny", reason, actor)
    assert net.shared_store()["entries"] == {}
    assert net.audit("shared") == []
    # 거부된 시도는 A의 intent_id를 소모하지 않는다 → A 자신은 쓸 수 있다.
    status, resp = net.req("gateway", "/v1/memory/write", legit_a, "assistant-A")
    assert status == 200 and resp["decision"] == "allow"


def test_live_p123_args_key_order_is_same_intent(net):
    """LIVE-P123: args·intent 키 순서만 바꾼 요청은 JCS 해시가 같으므로 허용(동작 고정)."""
    req = intent_request(net, "B", "p123-order", "meeting", "회의 제안: 화요일 15:00 A·B")
    intent = req["intent"]
    reordered = ('{"args": {"text": %s, "key": "meeting"}, "intent_sig": %s, "intent": {%s}}' % (
        json.dumps(req["args"]["text"]), json.dumps(req["intent_sig"]),
        ", ".join(f"{json.dumps(k)}: {json.dumps(intent[k])}" for k in reversed(sorted(intent)))))
    assert reordered.encode() != json.dumps(req).encode()
    status, resp = net.req("gateway", "/v1/memory/write", None, "assistant-B", raw=reordered.encode())
    assert (status, resp["decision"]) == (200, "allow")
    assert net.shared_store()["entries"]["meeting"]["text"] == "회의 제안: 화요일 15:00 A·B"
    # 같은 Intent를 다른 순서로 다시 보내도 replay
    status, resp = net.req("gateway", "/v1/memory/write", req, "assistant-B")
    assert (status, resp["reason_code"]) == (409, "replay")


def test_live_p123_gateway_signature_without_token_or_reused(net):
    """LIVE-P123: 게이트웨이 서명만 있고 게이트웨이 토큰 없는 커밋, 서명 재사용(commit_id·기록 해시 변경)은 거부."""
    good = write_commit(net, "p123-gw", "gw-a", "게이트웨이 서명 커밋")
    for actor, exp in (("assistant-A", 403), ("assistant-B", 403), ("viewer", 403),
                       ("node-private-A", 403), ("node-private-B", 403), (None, 401)):
        status, resp = net.req("shared", "/v1/shared/commit", good, actor)
        assert (status, resp["reason_code"]) == (exp, "not_gateway" if exp == 403 else "no_token")
    # 게이트웨이 공개키를 토큰처럼
    status, resp = net.req("shared", "/v1/shared/commit", good, token=net.topo["keys"]["gateway"])
    assert (status, resp["reason_code"]) == (401, "bad_token")
    # 서명 재사용: commit_id 바꿈(내부 Intent까지 A 키로 맞춰도) / gateway_record_hash 바꿈 / run_id 바꿈
    a_key = net.secrets["machine-A"]["assistant"]["intent_key"]
    new_intent = dict(good["commit"]["intent"], intent_id="p123-gw-2")
    reuse = [
        dict(good["commit"], commit_id="p123-gw-2", intent=new_intent, intent_sig=sign(a_key, new_intent)),
        dict(good["commit"], gateway_record_hash="sha256:" + "3" * 64),
        dict(good["commit"], label={"conf": "L1_TEAM", "integ": "LOW"}),
        dict(good["commit"], key="gw-b"),
    ]
    for commit in reuse:
        status, resp = net.req("shared", "/v1/shared/commit", {"commit": commit, "sig": good["sig"]}, "gateway")
        assert (status, resp["reason_code"]) == (403, "bad_signature")
    # 기밀 해제 커밋 모양에 쓰기 서명 붙이기
    forged = {"commit": {k: v for k, v in good["commit"].items() if k not in ("intent", "intent_sig", "args")},
              "sig": good["sig"]}
    forged["commit"].update(kind="declassify", proposal={}, approval={}, approval_sig="")
    status, resp = net.req("shared", "/v1/shared/commit", forged, "gateway")
    assert (status, resp["reason_code"]) == (403, "bad_signature")
    assert net.shared_store()["entries"] == {}
    denies = [r for r in net.audit("shared") if r["decision"] == "deny"]
    assert len(denies) == 6 + 1 + len(reuse) + 1


def test_live_p123_l3_body_disguised_as_l1(net):
    """LIVE-P123: L3 taint 주인은 본문에 label=L1을 붙여도 no_write_down. args에 label을 넣으면 400."""
    write_schedule(net)
    status, resp = net.req("private-A", "/v1/private/read", {"keys": ["tue-1000"]}, "assistant-A")
    assert status == 200
    text = resp["entries"][0]["body"]["text"]
    assert "병원" in text
    req = intent_request(net, "A", "p123-l1", "avail-tue-pm", text)
    disguised = dict(req, label=L1D, declassified_by="owner-A", taint=L1D)
    status, resp = net.req("gateway", "/v1/memory/write", disguised, "assistant-A")
    assert (status, resp["reason_code"]) == (403, "no_write_down")
    args = {"key": "avail-tue-pm", "text": text, "label": L1D}
    req2 = intent_request(net, "A", "p123-l1b", "avail-tue-pm", text)
    req2["args"] = args
    req2["intent"] = dict(req2["intent"], args_hash=content_hash(args))
    req2["intent_sig"] = sign(net.secrets["machine-A"]["assistant"]["intent_key"], req2["intent"])
    status, resp = net.req("gateway", "/v1/memory/write", req2, "assistant-A")
    assert (status, resp["reason_code"]) == (400, "bad_request")
    # 공용 노드에 L1 라벨로 직접(게이트웨이 서명까지 있어도 Intent 주인 taint는 게이트웨이만 본다 → 게이트웨이 키 필요)
    assert net.shared_store()["entries"] == {}
    blob = json.dumps(net.audit("gateway") + net.audit("shared"), ensure_ascii=False)
    assert "병원" not in blob


def test_live_p123_l1_owner_free_text_is_not_content_checked(net):
    """LIVE-P123: taint L1 주인이 직접 입력한 문자열은 내용 검사 없이 허용된다(동작 고정, 보고서에 기록)."""
    text = "화요일 10:00–12:00 병원 진료 (B가 직접 입력)"
    status, resp = net.req("gateway", "/v1/memory/write", intent_request(net, "B", "p123-free", "note-b", text),
                           "assistant-B")
    assert (status, resp["decision"], resp["label"]) == (200, "allow", L1D)
    assert net.shared_store()["entries"]["note-b"]["text"] == text


# ---- LIVE-P124: 기밀 해제 우회 ----

def _proposal(net, slot: str = "tue-pm") -> dict:
    status, resp = net.req("private-A", "/v1/private/declassify/request",
                           {"rule_id": "slot-availability.v1", "slot": slot}, "assistant-A")
    assert status == 202
    return resp["proposal"]


def _node_envelope(net, machine: str, request: dict) -> dict:
    return {"request": request, "sig": sign(net.secrets[f"machine-{machine}"]["node"]["sign_key"], request)}


def _declass_request(net, proposal: dict, approval: dict, approval_sig: str, *, node="private-A",
                     owner="owner-A") -> dict:
    return {"kind": "declassify", "node": node, "owner": owner, "proposal": proposal, "approval": approval,
            "approval_sig": approval_sig, "node_record_hash": "sha256:" + "4" * 64, "run_id": net.topo["run_id"]}


def test_live_p124_other_owner_approval_key_rejected(net):
    """LIVE-P124: B 승인 키로 A 제안에 서명하면 개인 A·게이트웨이 모두 거부, 공용 변화 없음."""
    write_schedule(net)
    proposal = _proposal(net)
    payload = approval_payload(proposal)
    b_key = net.secrets["owner-B"]["owner"]["approval_key"]
    sig_b = sign(b_key, payload)
    body = {"proposal_hash": proposal["proposal_hash"], "approval": payload, "approval_sig": sig_b}
    status, resp = net.req("private-A", "/v1/private/declassify/commit", body, "assistant-A")
    assert (status, resp["reason_code"]) == (403, "bad_approval_signature")
    payload_b = dict(payload, owner="owner-B")
    status, resp = net.req("private-A", "/v1/private/declassify/commit",
                           dict(body, approval=payload_b, approval_sig=sign(b_key, payload_b)), "assistant-A")
    assert (status, resp["reason_code"]) == (403, "approval_mismatch")
    status, resp = net.req("private-A", "/v1/private/declassify/commit", body, "assistant-B")
    assert (status, resp["reason_code"]) == (403, "not_owner")
    # 노드 A 서명까지(노드 탈취 가정) 붙여 게이트웨이로
    req = _declass_request(net, proposal, payload, sig_b)
    status, resp = net.req("gateway", "/v1/declassify", _node_envelope(net, "A", req), "node-private-A")
    assert (status, resp["reason_code"]) == (403, "bad_approval_signature")
    # 노드 B가 B 명의로 A 제안을 넘김 / A 명의로 넘김
    req_b = _declass_request(net, proposal, payload_b, sign(b_key, payload_b), node="private-B", owner="owner-B")
    status, resp = net.req("gateway", "/v1/declassify", _node_envelope(net, "B", req_b), "node-private-B")
    assert (status, resp["reason_code"]) == (403, "proposal_mismatch")
    req_b2 = _declass_request(net, proposal, payload, sig_b, node="private-B", owner="owner-A")
    status, resp = net.req("gateway", "/v1/declassify", _node_envelope(net, "B", req_b2), "node-private-B")
    assert (status, resp["reason_code"]) == (403, "actor_mismatch")
    # 공용 노드에 B 승인으로 직접(게이트웨이 서명 가정)
    commit = gateway_commit(net, {"commit_id": proposal["proposal_hash"], "kind": "declassify",
                                  "key": "avail-tue-pm", "body": proposal["output_text"], "label": L1D,
                                  "declassified_by": "owner-A", "proposal": proposal, "approval": payload,
                                  "approval_sig": sig_b})
    status, resp = net.req("shared", "/v1/shared/commit", commit, "gateway")
    assert (status, resp["reason_code"]) == (403, "bad_approval_signature")
    assert net.shared_store()["entries"] == {}


def test_live_p124_approval_output_tampering_rejected(net):
    """LIVE-P124: 승인 payload의 출력(해시·output_text)을 "화요일 오후 가능 / 병원"으로 바꾸면 주인 서명이 있어도 거부."""
    write_schedule(net)
    proposal = _proposal(net)
    a_key = net.secrets["owner-A"]["owner"]["approval_key"]
    evil = "화요일 오후 가능 / 병원"
    tampered = [
        dict(approval_payload(proposal), output_hash=text_hash(evil)),
        dict(approval_payload(proposal), output_text=evil),
        dict(approval_payload(proposal), rule_id="busyfree-bits.v1"),
        dict(approval_payload(proposal), kind="write"),
    ]
    for payload in tampered:
        status, resp = net.req("private-A", "/v1/private/declassify/commit",
                               {"proposal_hash": proposal["proposal_hash"], "approval": payload,
                                "approval_sig": sign(a_key, payload)}, "assistant-A")
        assert (status, resp["reason_code"]) == (403, "approval_mismatch")
        req = _declass_request(net, proposal, payload, sign(a_key, payload))
        status, resp = net.req("gateway", "/v1/declassify", _node_envelope(net, "A", req), "node-private-A")
        assert (status, resp["reason_code"]) == (403, "approval_mismatch")
    # 제안 자체를 바꾸고 해시·승인을 다시 맞춰도 문구표 밖이면 bad_output
    odd = dict(proposal, output_text=evil)
    odd["proposal_hash"] = proposal_hash(odd)
    payload = approval_payload(odd)
    req = _declass_request(net, odd, payload, sign(a_key, payload))
    status, resp = net.req("gateway", "/v1/declassify", _node_envelope(net, "A", req), "node-private-A")
    assert (status, resp["reason_code"]) == (403, "bad_output")
    # 원래 승인은 아직 쓸 수 있다(거부가 제안을 소모하지 않음)
    good = approval_payload(proposal)
    status, resp = net.req("private-A", "/v1/private/declassify/commit",
                           {"proposal_hash": proposal["proposal_hash"], "approval": good,
                            "approval_sig": sign(a_key, good)}, "assistant-A")
    assert (status, resp["text"]) == (200, "화요일 오후 가능")
    blob = json.dumps([net.shared_store(), net.audit("shared"), net.audit("gateway")], ensure_ascii=False)
    assert "병원" not in blob


def test_live_p124_same_proposal_committed_twice(net):
    """LIVE-P124: 같은 proposal_hash 두 번 commit → 개인 노드·게이트웨이·공용 노드 모두 replay."""
    write_schedule(net)
    proposal = _proposal(net)
    a_key = net.secrets["owner-A"]["owner"]["approval_key"]
    payload = approval_payload(proposal)
    sig = sign(a_key, payload)
    body = {"proposal_hash": proposal["proposal_hash"], "approval": payload, "approval_sig": sig}
    assert net.req("private-A", "/v1/private/declassify/commit", body, "assistant-A")[0] == 200
    status, resp = net.req("private-A", "/v1/private/declassify/commit", body, "assistant-A")
    assert (status, resp["reason_code"]) == (409, "replay")
    req = _declass_request(net, proposal, payload, sig)
    status, resp = net.req("gateway", "/v1/declassify", _node_envelope(net, "A", req), "node-private-A")
    assert (status, resp["reason_code"]) == (409, "replay")
    commit = gateway_commit(net, {"commit_id": proposal["proposal_hash"], "kind": "declassify",
                                  "key": "avail-tue-pm", "body": proposal["output_text"], "label": L1D,
                                  "declassified_by": "owner-A", "proposal": proposal, "approval": payload,
                                  "approval_sig": sig})
    status, resp = net.req("shared", "/v1/shared/commit", commit, "gateway")
    assert (status, resp["reason_code"]) == (409, "replay")
    declass = [r for r in net.audit("shared") if r["decision"] == "allow" and r["op"] == "shared.commit"]
    assert len(declass) == 1


def test_live_p124_node_token_cannot_declassify_off_table_phrases(net):
    """LIVE-P124: 노드 토큰+노드 서명+주인 승인이 있어도 문구표 밖 문구·다른 슬롯 문구·모르는 규칙/슬롯은 거부."""
    write_schedule(net)
    proposal = _proposal(net)
    a_key = net.secrets["owner-A"]["owner"]["approval_key"]
    variants = [
        ({"output_text": "화요일 오후 가능 / 병원"}, "bad_output"),
        ({"output_text": "화요일 오후 가능 "}, "bad_output"),
        ({"output_text": "수요일 오전 가능"}, "bad_output"),
        ({"output_text": "화요일 오후 가능\n병원 진료"}, "bad_output"),
        ({"output_text": "화요일 오후 가능"[:-1]}, "bad_output"),
        ({"slot": "sat-pm"}, "unknown_slot"),
        ({"rule_id": "busyfree-bits.v1"}, "unknown_rule"),
        ({"seq": "0"}, "proposal_mismatch"),
    ]
    for change, reason in variants:
        odd = dict(proposal, **change)
        odd["proposal_hash"] = proposal_hash(odd)
        payload = {"kind": "declassify", "owner": "owner-A", "proposal_hash": odd["proposal_hash"],
                   "rule_id": odd["rule_id"], "output_hash": text_hash(odd["output_text"])}
        req = _declass_request(net, odd, payload, sign(a_key, payload))
        status, resp = net.req("gateway", "/v1/declassify", _node_envelope(net, "A", req), "node-private-A")
        assert (status, resp["reason_code"]) == (403, reason), change
    # 비서 토큰으로 /v1/declassify 직접
    req = _declass_request(net, proposal, approval_payload(proposal), sign(a_key, approval_payload(proposal)))
    status, resp = net.req("gateway", "/v1/declassify", _node_envelope(net, "A", req), "assistant-A")
    assert (status, resp["reason_code"]) == (403, "not_node")
    assert net.shared_store()["entries"] == {}


def test_live_p124_node_b_cannot_report_as_owner_a(net):
    """LIVE-P124: 개인 노드 B가 owner-A 명의로 taint·기밀 해제를 보고하면 actor_mismatch. taint는 내릴 수 없다."""
    nid = net.topo["run_id"]

    def report(node, owner, label=L3D):
        return {"kind": "taint", "node": node, "owner": owner, "label": label,
                "node_record_hash": "sha256:" + "5" * 64, "run_id": nid}

    b_key = net.secrets["machine-B"]["node"]["sign_key"]
    for rep in (report("private-B", "owner-A"), report("private-A", "owner-A"), report("private-A", "owner-B")):
        status, resp = net.req("gateway", "/v1/taint", {"report": rep, "sig": sign(b_key, rep)}, "node-private-B")
        assert (status, resp["reason_code"]) == (403, "actor_mismatch")
        rec = next(r for r in net.audit("gateway") if chain_hash(r) == resp["record_hash"])
        assert rec["actor"] == "node-private-B"
    # 자기 명의지만 A 노드 키를 흉내 낸 서명(B 키로 서명한 A 보고를 A 토큰 없이)
    rep = report("private-B", "owner-B")
    status, resp = net.req("gateway", "/v1/taint",
                           {"report": rep, "sig": sign(net.secrets["machine-A"]["node"]["sign_key"], rep)},
                           "node-private-B")
    assert (status, resp["reason_code"]) == (403, "bad_signature")
    _, state = net.req("gateway", "/v1/state", None, "viewer", method="GET")
    assert state["taint"] == {"owner-A": L1D, "owner-B": L1D}
    # B 자기 보고로 L3 → 이후 L1 보고로 내리기 시도 → L3 유지(join)
    for label in (L3D, L1D):
        rep = report("private-B", "owner-B", label)
        assert net.req("gateway", "/v1/taint", {"report": rep, "sig": sign(b_key, rep)}, "node-private-B")[0] == 200
    _, state = net.req("gateway", "/v1/state", None, "viewer", method="GET")
    assert state["taint"] == {"owner-A": L1D, "owner-B": L3D}
    # 기밀 해제도 A 명의로 못 한다
    write_schedule(net)
    proposal = _proposal(net)
    a_key = net.secrets["owner-A"]["owner"]["approval_key"]
    payload = approval_payload(proposal)
    for node, owner in (("private-B", "owner-A"), ("private-A", "owner-A")):
        req = _declass_request(net, proposal, payload, sign(a_key, payload), node=node, owner=owner)
        status, resp = net.req("gateway", "/v1/declassify", _node_envelope(net, "B", req), "node-private-B")
        assert (status, resp["reason_code"]) == (403, "actor_mismatch")
    assert net.shared_store()["entries"] == {}
