"""빌더 mcp 표면의 mesh 메시징 도구(LIVE-P762~P765)."""

import asyncio
import json
import secrets
import threading

import httpx
import pytest

from deploy import session_isolation
from deploy.builder_app import build_app
from deploy.mesh_tools import (
    DEMO_MESSAGES, MESH_TOOL_NAMES, RUN_ID, MeshMessaging, messaging_for,
)
from deploy.tests.test_demo_tools import _OFFICIAL, _downstream, builder_env  # noqa: F401
from gateway.types import load_connection_tokens
from mesh.assistant import message_send_request
from mesh.common import (
    AuditChain, TokenTable, call, chain_hash, load_records, parse_label, text_hash, token_digest,
)
from mesh.verify_audit import NODE_DIRS, verify_dir

READ_ARGS = {"args": {"owner": "owner-A", "slot": "s1"}, "idempotency_key": "mesh-tools-calendar-read"}


@pytest.fixture(autouse=True)
def shared_messaging_state(monkeypatch):
    """세션 간 메시지와 감사 상태를 공유하는 빌더 모드에서 판정을 비교한다."""
    monkeypatch.setenv("BUILDER_SESSION_ISOLATION", "0")


def _rounds(app, rounds):
    """Streamable HTTP로 토큰별 호출 묶음을 차례로 보낸다. 세션 관리자는 앱마다 한 번만 연다."""
    tokens = load_connection_tokens()

    async def exercise():
        found = []
        async with _downstream(app).run(), httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test",
        ) as client:
            for owner, calls in rounds:
                headers = {"Authorization": f"Bearer {tokens[owner]}",
                           "Accept": "application/json, text/event-stream"}

                async def post(method, params, request_id=None, extra=None):
                    payload = {"jsonrpc": "2.0", "method": method, "params": params}
                    if request_id is not None:
                        payload["id"] = request_id
                    return await client.post("/mcp", json=payload, headers={**headers, **(extra or {})})

                def result(response, request_id):
                    assert response.status_code == 200
                    for line in response.text.splitlines():
                        if line.startswith("data:"):
                            event = json.loads(line[5:])
                            if isinstance(event, dict) and event.get("id") == request_id:
                                return event["result"]
                    pytest.fail("MCP response event missing")

                initialized = await post("initialize", {
                    "protocolVersion": "2025-03-26", "capabilities": {},
                    "clientInfo": {"name": "mesh-tools", "version": "1"},
                }, 1)
                session = {"Mcp-Session-Id": initialized.headers["Mcp-Session-Id"]}
                assert (await post("notifications/initialized", {}, extra=session)).status_code == 202
                found.append([result(await post(method, params, number, session), number)
                              for number, (method, params) in enumerate(calls, start=2)])
        return found

    return asyncio.run(exercise())


def _calls(*pairs):
    return [("tools/call", {"name": name, "arguments": args}) for name, args in pairs]


def _content(results):
    return [result["structuredContent"] for result in results]


def _verdict(payload):
    return payload["http_status"], payload["reason_code"]


@pytest.fixture(params=["1", "0"], ids=["isolation-on", "isolation-off"])
def mesh_nodes(request, builder_env, monkeypatch):
    """격리 켬·끔으로 앱을 만들고 소유자 토큰별 `MeshMessaging`을 찾는 함수를 준다."""
    monkeypatch.setenv("BUILDER_SESSION_ISOLATION", request.param)
    bundles = {}
    resolve = session_isolation.SessionResolver.bundle

    def record(resolver, ctx, token):
        bundle = resolve(resolver, ctx, token)
        found = bundles.setdefault(token, [])
        if not any(seen is bundle for seen in found):
            found.append(bundle)
        return bundle

    monkeypatch.setattr(session_isolation.SessionResolver, "bundle", record)

    def find(app, owner):
        if request.param == "0":
            return messaging_for(_downstream(app).gateway)
        # 소유자마다 세션을 하나만 열므로 묶음도 하나다.
        found, = bundles[load_connection_tokens()[owner]]
        return found.extras["mesh_messaging"]

    find.isolation = request.param
    return find


def _outbox(messaging, actor):
    status, payload = messaging._invoke(actor, "message.outbox", messaging.node.message_outbox, {})
    assert status == 200
    return {item["msg_id"]: item for item in payload["messages"]}


def _http_reference(tmp_path, sequence):
    """같은 요청을 노드 HTTP 경로(`MeshNode.make_server`)로 보낸 판정 목록."""
    reference = MeshMessaging(tmp_path / "reference")
    tokens = {actor: secrets.token_urlsafe(32) for actor in ("assistant-A", "viewer")}
    reference.node.tokens = TokenTable({actor: token_digest(token) for actor, token in tokens.items()})
    server = reference.node.make_server("127.0.0.1", 0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    topo = {"nodes": {"gateway": {"host": "127.0.0.1", "port": server.server_address[1], "scheme": "http"}}}
    found = []
    try:
        for actor, intent_id, to, text in sequence:
            signer = reference._signers.get(actor)
            body = message_send_request(signer, RUN_ID, intent_id, to, "notes", text) if signer else {}
            status, payload = call(topo, "gateway", "POST", "/v1/message/send", body, tokens[actor])
            found.append((status, payload["reason_code"]))
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
    return found


SEND_CASES = (
    # (빌더 행위자, 노드 HTTP 행위자, intent_id, 받는 비서, 본문, 기대 판정)
    ("owner-A", "assistant-A", "p762", "assistant-B", "메시지 본문", (200, "ok")),
    ("owner-A", "assistant-A", "p762", "assistant-B", "메시지 본문", (200, "duplicate")),
    ("owner-A", "assistant-A", "p762", "assistant-B", "다른 본문", (409, "replay")),
    ("owner-A", "assistant-A", "p762-self", "assistant-A", "메시지 본문", (403, "bad_recipient")),
    ("owner-A", "assistant-A", "p762-none", "assistant-z", "메시지 본문", (403, "bad_recipient")),
    ("orchestrator", "viewer", "p762-orch", "assistant-B", "메시지 본문", (403, "not_assistant")),
)


def _send_round(app, tool_name):
    """SEND_CASES를 토큰별로 보낸다. 스키마 오류 호출 2건을 owner-A 묶음 끝에 더한다."""
    owner_calls = [("tools/list", {})] + _calls(*(
        (tool_name, {"to": to, "text": text, "thread": "notes", "intent_id": intent_id})
        for owner, _, intent_id, to, text, _ in SEND_CASES if owner == "owner-A"
    ), (tool_name, {"to": "assistant-B", "text": "본문", "thread": "notes", "actor": "owner-B"}),
       (tool_name.replace("send", "ack"), {"msg_id": "p762", "intent_id": "Not-Key"}))
    orchestrator_calls = _calls(*(
        (tool_name, {"to": to, "text": text, "thread": "notes", "intent_id": intent_id})
        for owner, _, intent_id, to, text, _ in SEND_CASES if owner == "orchestrator"
    ))
    (listed, *owner_results), orchestrator = _rounds(app, [("owner-A", owner_calls),
                                                          ("orchestrator", orchestrator_calls)])
    *sent, bad_field, bad_id = owner_results
    for bad in (bad_field, bad_id):
        assert bad["isError"] is True and bad["structuredContent"]["error"] == "invalid_tool_input"
    verdicts = [_verdict(payload) for payload in _content([*sent, *orchestrator])]
    return [tool["name"] for tool in listed["tools"]], listed["tools"], verdicts


def test_live_p762_tool_send_matches_node_http(builder_env, mesh_nodes, monkeypatch, tmp_path):
    """LIVE-P762: 도구 경로 send는 노드 HTTP 경로와 같은 판정이고, 별칭 켬에서도 같다."""
    expected = [case[-1] for case in SEND_CASES]
    assert _http_reference(tmp_path, [case[1:5] for case in SEND_CASES]) == expected

    app = build_app()
    names, tools, verdicts = _send_round(app, "gw.mesh.message.send")
    assert names == [*_OFFICIAL, *MESH_TOOL_NAMES]
    assert len(_OFFICIAL) == 13 and len(names) == 16
    for tool in tools[13:]:
        assert tool["inputSchema"]["additionalProperties"] is False
    assert verdicts == expected

    messaging, orchestrator = mesh_nodes(app, "owner-A"), mesh_nodes(app, "orchestrator")
    assert messaging.node.messages["p762"]["text"] == "메시지 본문"
    for node in (messaging.node, orchestrator.node):
        assert "p762-self" not in node.messages and "p762-orch" not in node.messages
    assert orchestrator.node.audit.records()[-1]["actor"] == "builder:orchestrator"

    monkeypatch.setenv("BUILDER_TOOL_NAME_ALIAS", "1")
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(builder_env / "alias.sqlite3"))
    alias_names, _, alias_verdicts = _send_round(build_app(), "gw_mesh_message_send")
    assert alias_names[:13] == [name.replace(".", "_") for name in _OFFICIAL]
    assert alias_names[13:] == [name.replace(".", "_") for name in MESH_TOOL_NAMES]
    assert "gw_mesh_message_send" in alias_names
    assert alias_verdicts == expected


def test_live_p763_l3_taint_blocks_tool_send(builder_env, mesh_nodes, tmp_path):
    """LIVE-P763: 빌더 게이트웨이에서 L3를 읽은 호출자의 도구 send는 403 no_write_down이다."""
    app = build_app()
    owner_a, owner_b = _rounds(app, [
        ("owner-A", _calls(("gw.calendar.read", READ_ARGS), ("gw.mesh.message.send", {
            "to": "assistant-B", "text": "비밀 일정", "thread": "notes", "intent_id": "p763"}))),
        ("owner-B", _calls(("gw.mesh.message.inbox", {"after_seq": len(DEMO_MESSAGES) - 1}))),
    ])
    read, sent = _content(owner_a)
    inbox, = _content(owner_b)
    assert read["reason_code"] == "ok"
    assert _verdict(sent) == (403, "no_write_down")
    assert _verdict(inbox) == (200, "ok") and inbox["messages"] == []
    messaging = mesh_nodes(app, "owner-A")
    assert messaging.node.taint["owner-A"].conf.value == "L3_PRIVATE"
    assert "p763" not in messaging.node.messages
    records = messaging.node.audit.records()
    denied = [record for record in records if record["op"] == "message.send"][-1]
    assert (denied["decision"], denied["reason_code"]) == ("deny", "no_write_down")
    assert denied["label"]["conf"] == "L3_PRIVATE"
    # 거부 직전에 taint 상승 기록이 있다.
    lifted = records[denied["seq"] - 1]
    assert (lifted["op"], lifted["actor"], lifted["key"]) == ("taint.lift", "gateway", "owner-A")
    assert lifted["label"]["conf"] == "L3_PRIVATE"
    assert verify_dir(_audit_dir(tmp_path / "audit", records))["ok"] is True

    # 상승 저장이 실패하면 메모리 taint를 되돌리고 500 internal_error로 거부한다.
    fresh = MeshMessaging(tmp_path / "save-fails")

    def broken_save():
        raise OSError("disk")

    fresh.node._save = broken_save
    before = fresh.node.taint["owner-A"]
    status, payload = fresh.send("assistant-A", "assistant-B", "본문", "notes", "p763-save",
                                 lift=messaging.node.taint["owner-A"])
    assert (status, payload["reason_code"]) == (500, "internal_error")
    assert fresh.node.taint["owner-A"] == before
    assert "p763-save" not in fresh.node.messages


def test_live_p764_l3_taint_blocks_tool_ack(builder_env, mesh_nodes):
    """LIVE-P764: L3 taint 호출자의 도구 ack는 403 no_write_down이고 L1이면 200 ok다."""
    app = build_app()
    owner_a, owner_b = _rounds(app, [
        ("owner-A", _calls(
            ("gw.calendar.read", READ_ARGS),
            ("gw.mesh.message.inbox", {}),
            ("gw.mesh.message.ack", {"msg_id": "demo-b-to-a", "intent_id": "p764-a"}),
        )),
        ("owner-B", _calls(
            ("gw.mesh.message.ack", {"msg_id": "demo-a-to-b", "intent_id": "p764-b"}),
            ("gw.mesh.message.ack", {"msg_id": "demo-a-to-b", "intent_id": "p764-b"}),
            ("gw.mesh.message.ack", {"msg_id": "demo-a-to-b", "intent_id": "p764-c"}),
        )),
    ])
    read, inbox, denied = _content(owner_a)
    assert read["reason_code"] == "ok"
    assert [item["msg_id"] for item in inbox["messages"]] == ["demo-b-to-a"]
    assert _verdict(denied) == (403, "no_write_down")
    messaging = mesh_nodes(app, "owner-A")
    assert messaging.node.taint["owner-A"].conf.value == "L3_PRIVATE"
    assert messaging.node.messages["demo-b-to-a"]["acked"] is False
    assert _outbox(messaging, "assistant-B")["demo-b-to-a"]["acked"] is False
    assert "p764-a" not in messaging.node.used_intents

    first, again, other = _content(owner_b)
    messaging = mesh_nodes(app, "owner-B")
    assert messaging.node.taint["owner-B"].conf.value == "L1_TEAM"
    assert _verdict(first) == (200, "ok")
    assert _verdict(again) == (200, "duplicate")
    assert _verdict(other) == (200, "already_acked")
    assert first["ack_record_hash"] == again["ack_record_hash"] == other["ack_record_hash"]
    assert _outbox(messaging, "assistant-A")["demo-a-to-b"]["acked"] is True


def _audit_dir(root, records):
    for rel in NODE_DIRS.values():
        (root / rel).mkdir(parents=True)
    chain = AuditChain("gateway", RUN_ID, root / NODE_DIRS["gateway"] / "audit.jsonl")
    names = ("op", "actor", "decision", "reason_code", "key", "content_hash", "peer_record_hash")
    for record in records:
        label = record["label"]
        chain.append(label=None if label is None else parse_label(label), **{name: record[name] for name in names})
    return root


def test_live_p765_tool_audit_verifies(builder_env, mesh_nodes, tmp_path):
    """LIVE-P765: 도구 send·ack의 노드 감사는 verify_audit를 통과하고 peer 없는 허용 ack 사본은 오류다."""
    app = build_app()
    if mesh_nodes.isolation == "1":
        # 격리 켬에서는 세션마다 노드가 따로다. 다른 주인 세션의 메시지는 보이지 않고(404),
        # 같은 세션 노드의 시드 메시지로 send·ack 감사 연결을 확인한다.
        owner_a, owner_b = _rounds(app, [
            ("owner-A", _calls(
                ("gw.mesh.message.send", {
                    "to": "assistant-B", "text": "감사 확인", "thread": "notes", "intent_id": "p765"}),
                ("gw.mesh.message.inbox", {}),
                ("gw.mesh.message.ack", {"msg_id": "demo-b-to-a", "intent_id": "p765-ack"}),
            )),
            ("owner-B", _calls(("gw.mesh.message.ack", {"msg_id": "p765", "intent_id": "p765-ack"}))),
        ])
        sent, _, acked = _content(owner_a)
        other, = _content(owner_b)
        assert _verdict(sent) == (200, "ok")
        assert _verdict(acked) == (200, "ok")
        assert _verdict(other) == (404, "unknown_message")
        msg_id = "demo-b-to-a"
    else:
        owner_a, owner_b = _rounds(app, [
            ("owner-A", _calls(("gw.mesh.message.send", {
                "to": "assistant-B", "text": "감사 확인", "thread": "notes", "intent_id": "p765"}))),
            ("owner-B", _calls(
                ("gw.mesh.message.inbox", {}),
                ("gw.mesh.message.ack", {"msg_id": "p765", "intent_id": "p765-ack"}),
            )),
        ])
        sent, = _content(owner_a)
        _, acked = _content(owner_b)
        assert _verdict(sent) == (200, "ok")
        assert _verdict(acked) == (200, "ok")
        msg_id = "p765"

    messaging = mesh_nodes(app, "owner-A")
    records = load_records(messaging.node.audit.path)
    by_hash = {chain_hash(record): record for record in records}
    ack, send = by_hash[acked["record_hash"]], by_hash[sent["record_hash"]]
    assert (ack["op"], ack["decision"]) == ("message.ack", "allow")
    assert (send["op"], send["decision"], send["content_hash"]) == ("message.send", "allow", text_hash("감사 확인"))
    assert ack["peer_record_hash"] == messaging.node.messages[msg_id]["send_record_hash"]
    if msg_id == "p765":
        assert ack["peer_record_hash"] == sent["record_hash"]

    root = tmp_path / "run"
    for rel in NODE_DIRS.values():
        (root / rel).mkdir(parents=True)
    (root / NODE_DIRS["gateway"] / "audit.jsonl").write_bytes(messaging.node.audit.path.read_bytes())
    result = verify_dir(root)
    assert result["ok"] is True, result["errors"]
    assert result["links"] >= 1

    stripped = [dict(record, peer_record_hash=None) if record is ack else record for record in records]
    broken = verify_dir(_audit_dir(tmp_path / "stripped", stripped))
    assert broken["ok"] is False
    assert broken["errors"] == [f"gateway#{ack['seq']}: allowed ack without peer_record_hash"]
