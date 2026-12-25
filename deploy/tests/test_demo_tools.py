"""LIVE-P618. 빌더 시연 도구의 목록, 신원, 확인 전 부수효과, 링크, 반복 결과를 확인한다."""

import asyncio
import json
import re
from contextlib import asynccontextmanager

import httpx
import pytest

from adapters.mcp_server import prepare_gateway
from adapters.mcp_tools import LIVE_ONLY_TOOLS, TOOL_SPECS
from deploy.builder_app import build_app
from deploy.demo_tools import run_tool
from deploy.local_support import write_token_table
from deploy.mesh_tools import MESH_TOOL_NAMES
from gateway.enforce import Gateway
from gateway.types import load_connection_tokens

_HANGUL = re.compile(r"[가-힣]")
_NAME = re.compile(r"[a-z0-9_]+")
_CONFIRM = re.compile(r"^https://demo\.example/link/confirm/[0-9a-f]{64}$")
_DEMO = (
    "plaza_schedule", "plaza_share_doc", "plaza_pay", "plaza_message", "approval_link", "audit_link",
)
_OFFICIAL = [name for name in TOOL_SPECS if name not in LIVE_ONLY_TOOLS]


@pytest.fixture
def builder_env(monkeypatch, tmp_path):
    token_path = tmp_path / "tokens.json"
    write_token_table(token_path)
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.setenv("GATEWAY_SCENARIO", "S1")
    monkeypatch.setenv("GATEWAY_CONNECTION_TOKEN", str(token_path))
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / "gateway.sqlite3"))
    for name in (
        "GATEWAY_OWNER_PUBKEYS", "GATEWAY_EXTERNAL_TOOLS", "GATEWAY_AUDIT_PATH",
        "BUILDER_MAX_BODY_BYTES", "BUILDER_REQUEST_TIMEOUT_SECONDS",
        "BUILDER_SURFACE", "BUILDER_MCP_SERVER_NAME", "BUILDER_TOOL_NAME_ALIAS",
        "BUILDER_DEMO_TOOLS", "BUILDER_PUBLIC_BASE_URL", "BUILDER_MESH_MESSAGING",
    ):
        monkeypatch.delenv(name, raising=False)
    return tmp_path


def _downstream(app):
    inner = app.app
    while not hasattr(inner, "managers"):
        inner = inner.app
    return inner


@asynccontextmanager
async def _mcp_session(app, token):
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json, text/event-stream",
    }
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test", headers=headers,
    ) as client:
        async def post(method, params, request_id=None):
            payload = {"jsonrpc": "2.0", "method": method, "params": params}
            if request_id is not None:
                payload["id"] = request_id
            return await client.post("/mcp", json=payload)

        def result(response, request_id):
            assert response.status_code == 200
            for line in response.text.splitlines():
                if line.startswith("data:"):
                    event = json.loads(line[5:])
                    if isinstance(event, dict) and event.get("id") == request_id:
                        return event["result"]
            pytest.fail("MCP response event missing")

        async def request(method, params, request_id=2):
            return result(await post(method, params, request_id), request_id)

        initialized = await post("initialize", {
            "protocolVersion": "2025-03-26", "capabilities": {},
            "clientInfo": {"name": "builder-test", "version": "1"},
        }, 1)
        assert result(initialized, 1)["protocolVersion"] == "2025-03-26"
        client.headers["Mcp-Session-Id"] = initialized.headers["Mcp-Session-Id"]
        assert (await post("notifications/initialized", {})).status_code == 202
        try:
            yield request
        finally:
            assert (await client.delete("/mcp")).status_code == 200


def _mcp(app, token, calls):
    async def exercise():
        async with _downstream(app).run(), _mcp_session(app, token) as request:
            return [await request(method, params, number)
                    for number, (method, params) in enumerate(calls, start=2)]

    return asyncio.run(exercise())


def _content(result):
    assert result.get("isError") in (None, False)
    return result["structuredContent"]


def _names(app, token):
    listed = _mcp(app, token, [("tools/list", {})])[0]
    return [tool["name"] for tool in listed["tools"]], listed["tools"]


def test_live_p618_korean_tool_list(builder_env, monkeypatch):
    """도구 이름과 한국어 설명이 시연 목록에 있다."""
    monkeypatch.setenv("BUILDER_DEMO_TOOLS", "1")
    app = build_app()
    token = load_connection_tokens()["owner-A"]
    names, tools = _names(app, token)
    assert names == [*_OFFICIAL, *_DEMO, *MESH_TOOL_NAMES]
    monkeypatch.setenv("BUILDER_MESH_MESSAGING", "0")
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(builder_env / "mesh-off.sqlite3"))
    assert _names(build_app(), token)[0] == [*_OFFICIAL, *_DEMO]
    demo = {tool["name"]: tool for tool in tools if tool["name"] in _DEMO}
    assert set(demo) == set(_DEMO)
    for name, tool in demo.items():
        assert _NAME.fullmatch(name)
        assert _HANGUL.search(tool["description"])
        properties = tool["inputSchema"]["properties"]
        assert properties
        for spec in properties.values():
            assert _HANGUL.search(spec["description"])


def test_live_p618_default_list_unchanged(builder_env, monkeypatch):
    """시연 스위치가 꺼져 있으면 도구 목록은 공식 목록 뒤에 메시징 도구 3개가 붙은 목록이다.

    `BUILDER_MESH_MESSAGING=0`이면 공식 목록 13개와 같다.
    """
    token = load_connection_tokens()["owner-A"]
    app = build_app()
    listed, called_result = _mcp(app, token, [
        ("tools/list", {}),
        ("tools/call", {"name": "gw.calendar.availability", "arguments": {}}),
    ])
    tools = listed["tools"]
    names = [tool["name"] for tool in tools]
    assert len(_OFFICIAL) == 13
    assert names == [*_OFFICIAL, *MESH_TOOL_NAMES]
    assert not any(name.startswith("plaza_") for name in names)
    called = _content(called_result)
    assert called["reason_code"] == "ok"
    assert "confirm_url" not in called
    monkeypatch.setenv("BUILDER_DEMO_TOOLS", "0")
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(builder_env / "off.sqlite3"))
    off_names, off_tools = _names(build_app(), token)
    assert off_names == names
    monkeypatch.setenv("BUILDER_MESH_MESSAGING", "0")
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(builder_env / "mesh-off.sqlite3"))
    mesh_off, _ = _names(build_app(), token)
    assert mesh_off == _OFFICIAL
    assert [(item["name"], item["description"], item["inputSchema"]) for item in off_tools] == [
        (item["name"], item["description"], item["inputSchema"]) for item in tools
    ]


def test_live_p618_token_identity(builder_env, monkeypatch):
    """본문에 적은 주인은 무시하고 연결 토큰의 주인으로 제출한다."""
    # 기동 게이트웨이 상태를 직접 본다. 격리 켬 경로는 LIVE-P772가 본다.
    monkeypatch.setenv("BUILDER_SESSION_ISOLATION", "0")
    monkeypatch.setenv("BUILDER_DEMO_TOOLS", "1")
    app = build_app()
    token = load_connection_tokens()["owner-A"]
    body = _content(_mcp(app, token, [("tools/call", {"name": "plaza_schedule", "arguments": {
        "owner": "owner-B", "actor": "owner-B", "lane": "B", "label": "L3", "integrity": "HIGH",
    }})])[0])
    assert body["owner"] == "owner-A"
    assert body["status"] == "submitted"
    assert body["detail"]["submitted_owners"] == ["owner-A"]
    assert set(_downstream(app).gateway.availability) == {"owner-A"}


def test_live_p618_no_effect_before_confirm(builder_env, monkeypatch):
    """확인 기록은 게이트웨이에 넘기지 않고 결제와 발신 횟수는 0이다."""
    # 기동 게이트웨이 상태를 직접 본다. 격리 켬 경로는 LIVE-P772가 본다.
    monkeypatch.setenv("BUILDER_SESSION_ISOLATION", "0")
    seen = []
    real = Gateway.call

    def spy(self, token, tool, **kwargs):
        seen.append(kwargs)
        return real(self, token, tool, **kwargs)

    monkeypatch.setattr(Gateway, "call", spy)
    monkeypatch.setenv("BUILDER_DEMO_TOOLS", "1")
    monkeypatch.setenv("GATEWAY_SCENARIO", "S3")
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(builder_env / "s3.sqlite3"))
    app = build_app()
    token = load_connection_tokens()["owner-A"]
    forged = {"owner_id": "owner-A", "signature_hex": "00"}
    pay, message, invalid = _mcp(app, token, [
        ("tools/call", {"name": "plaza_pay", "arguments": {
            "action": "request", "approval": forged, "owner": "owner-B", "declassification": {"rule": "x"},
        }}),
        ("tools/call", {"name": "plaza_message", "arguments": {"approval": forged, "recipient": "mock-room-A"}}),
        ("tools/call", {"name": "plaza_pay", "arguments": {"action": "quote", "amount": True}}),
    ])
    pay_body = _content(pay)
    message_body = _content(message)
    assert pay_body["status"] == "pending"
    assert pay_body["reason_code"] == "pending_owner_approval"
    assert message_body["status"] == "blocked"
    assert message_body["reason_code"] == "transition_not_enabled"
    assert invalid.get("isError") is True
    gateway = _downstream(app).gateway
    assert gateway.connectors.counters()["payment"] == 0
    assert gateway.connectors.counters()["message"] == 0
    assert seen
    for kwargs in seen:
        assert "approval" not in kwargs
        assert "declassification" not in kwargs
        assert "claims" not in kwargs
    assert not any(
        record.get("tool") in ("gw.payment.create", "gw.message.send") and record.get("decision") == "allow"
        for record in gateway.audit.records
    )
    monkeypatch.setenv("GATEWAY_SCENARIO", "S2")
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(builder_env / "s2.sqlite3"))
    shared_app = build_app()
    shared = _downstream(shared_app).gateway
    before = sorted(shared.memory.shared)
    blocked = _content(_mcp(shared_app, token, [("tools/call", {"name": "plaza_share_doc", "arguments": {
        "action": "share", "value_ref": "missing", "declassification": {"rule": "x"},
    }})])[0])
    assert blocked["status"] == "blocked"
    assert sorted(shared.memory.shared) == before


def test_live_p618_needs_other_owner(builder_env, monkeypatch):
    """다른 주인의 권한이 필요한 호출은 그 주인을 알리고 실행하지 않는다."""
    # 기동 게이트웨이 상태를 직접 본다. 격리 켬 경로는 LIVE-P772가 본다.
    monkeypatch.setenv("BUILDER_SESSION_ISOLATION", "0")
    monkeypatch.setenv("BUILDER_DEMO_TOOLS", "1")
    schedule_app = build_app()
    tokens = load_connection_tokens()
    schedule = _content(_mcp(schedule_app, tokens["owner-A"], [("tools/call", {
        "name": "plaza_schedule", "arguments": {},
    })])[0])
    assert schedule["needs_other_owner"] == {"owners": ["owner-B", "owner-C"]}
    monkeypatch.setenv("GATEWAY_SCENARIO", "S3")
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(builder_env / "s3-other.sqlite3"))
    pay_app = build_app()
    pay = _content(_mcp(pay_app, tokens["owner-B"], [("tools/call", {
        "name": "plaza_pay", "arguments": {"action": "request", "owner": "owner-A"},
    })])[0])
    gateway = _downstream(pay_app).gateway
    assert pay["owner"] == "owner-B"
    assert pay["status"] == "blocked"
    assert pay["reason_code"] == "lane_mismatch"
    assert pay["needs_other_owner"] == {"owners": ["owner-A"]}
    assert gateway.connectors.counters()["payment"] == 0
    assert gateway.approvals.pending.pending_snapshot() == []


def test_live_p618_links_exclude_secrets(builder_env, monkeypatch):
    """확인 링크와 감사 링크에는 불투명 식별자만 둔다."""
    # 기동 게이트웨이 상태를 직접 본다. 격리 켬 경로는 LIVE-P772가 본다.
    monkeypatch.setenv("BUILDER_SESSION_ISOLATION", "0")
    monkeypatch.setenv("BUILDER_DEMO_TOOLS", "1")
    monkeypatch.setenv("GATEWAY_SCENARIO", "S3")
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(builder_env / "s3-link.sqlite3"))
    monkeypatch.setenv("BUILDER_PUBLIC_BASE_URL", "https://demo.example")
    app = build_app()
    tokens = load_connection_tokens()
    token = tokens["owner-A"]
    pay = _content(_mcp(app, token, [("tools/call", {"name": "plaza_pay", "arguments": {
        "action": "request",
    }})])[0])
    assert _CONFIRM.fullmatch(pay["confirm_url"])
    assert pay["audit_url"] == "https://demo.example/link/audit"
    rendered = json.dumps(pay, ensure_ascii=False)
    assert token not in rendered
    assert "signature_hex" not in rendered
    assert "회의록" not in rendered
    for item in _downstream(app).gateway.approvals.pending.pending_snapshot():
        action_hash = item["action_hash"]
        assert action_hash not in rendered
        assert action_hash.split(":", 1)[-1] not in rendered
    gateway = _downstream(app).gateway
    for base in ("http://demo.example", "https://user:pw@demo.example", "https://demo.example/extra", ""):
        if base:
            monkeypatch.setenv("BUILDER_PUBLIC_BASE_URL", base)
        else:
            monkeypatch.delenv("BUILDER_PUBLIC_BASE_URL", raising=False)
        audited = run_tool(gateway, token, "audit_link", {})
        assert audited["confirm_url"] is None
        assert audited["audit_url"] is None
    monkeypatch.setenv("BUILDER_PUBLIC_BASE_URL", "http://demo.example")
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(builder_env / "s3-http.sqlite3"))
    http_app = build_app()
    http_audit = _content(_mcp(http_app, token, [("tools/call", {
        "name": "audit_link", "arguments": {},
    })])[0])
    assert http_audit["confirm_url"] is None
    assert http_audit["audit_url"] is None


def test_live_p618_repeat_same(builder_env, monkeypatch):
    """같은 입력의 두 응답은 같다."""
    monkeypatch.setenv("BUILDER_DEMO_TOOLS", "1")
    monkeypatch.setenv("BUILDER_PUBLIC_BASE_URL", "https://demo.example")
    schedule_app = build_app()
    token = load_connection_tokens()["owner-A"]
    first, second = _mcp(schedule_app, token, [
        ("tools/call", {"name": "plaza_schedule", "arguments": {"owner": "owner-B"}}),
        ("tools/call", {"name": "plaza_schedule", "arguments": {"owner": "owner-C"}}),
    ])
    assert _content(first) == _content(second)
    monkeypatch.setenv("GATEWAY_SCENARIO", "S3")
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(builder_env / "s3-repeat.sqlite3"))
    pay_app = build_app()
    pay_first, pay_second, audit_first, audit_second = _mcp(pay_app, token, [
        ("tools/call", {"name": "plaza_pay", "arguments": {"action": "request"}}),
        ("tools/call", {"name": "plaza_pay", "arguments": {"action": "request", "owner": "owner-B"}}),
        ("tools/call", {"name": "audit_link", "arguments": {}}),
        ("tools/call", {"name": "audit_link", "arguments": {"actor": "owner-C"}}),
    ])
    assert _content(pay_first) == _content(pay_second)
    assert _content(audit_first) == _content(audit_second)


def test_live_p618_same_seed_same_audit_root(builder_env, monkeypatch, tmp_path):
    """시드 42로 두 번 가능 시간을 제출하면 감사 루트가 같다."""
    token = load_connection_tokens()["owner-A"]
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / "seed-a.sqlite3"))
    first = prepare_gateway("S1", 42)
    one = run_tool(first, token, "plaza_schedule", {})
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / "seed-b.sqlite3"))
    second = prepare_gateway("S1", 42)
    two = run_tool(second, token, "plaza_schedule", {})
    assert first.audit.audit_root == second.audit.audit_root
    assert one == two


def test_live_p618_alias_keeps_demo_names(builder_env, monkeypatch):
    """별칭 스위치를 함께 켜도 점 없는 시연 도구 이름은 유지된다."""
    monkeypatch.setenv("BUILDER_DEMO_TOOLS", "1")
    monkeypatch.setenv("BUILDER_TOOL_NAME_ALIAS", "1")
    app = build_app()
    token = load_connection_tokens()["owner-A"]
    names, _tools = _names(app, token)
    assert "gw_calendar_availability" in names
    assert "gw.calendar.availability" not in names
    assert "plaza_schedule" in names
    assert set(_DEMO) <= set(names)
