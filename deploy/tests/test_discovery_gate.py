"""LIVE-P777~P779. 무인증 탐색(initialize·tools/list)과 인증 필수 도구 호출의 경계를 고정한다."""

import asyncio
import contextlib
import json
import os

import httpx

from deploy.builder_app import build_app
from deploy.discovery_gate import DiscoveryGateway
from deploy.tests.test_demo_tools import _downstream as _builder_downstream, builder_env  # noqa: F401
from gateway.types import load_connection_tokens

ACCEPT = "application/json, text/event-stream"
INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}}
INITIALIZED = {"jsonrpc": "2.0", "method": "notifications/initialized"}
LIST = {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}
CALL = {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
        "params": {"name": "gw.calendar.read", "arguments": {"owner": "owner-A", "slot": "s1"}}}


def _downstream(app):
    return app if hasattr(app, "managers") else _builder_downstream(app)


class _Client:
    """앱 하나에 요청을 여러 번 보낸다. 세션 관리자는 앱마다 한 번만 연다."""

    def __init__(self, http):
        self.http = http

    async def send(self, messages, *, headers=None, method="POST", raw=None):
        """(상태 코드, 헤더, 본문 JSON 또는 None) 목록을 돌려준다."""
        out = []
        for message in messages:
            sent = {"Accept": ACCEPT, "Content-Type": "application/json", **(headers or {})}
            response = await self.http.request(
                method, "/mcp", headers=sent, content=raw if raw is not None else json.dumps(message))
            try:
                body = response.json()
            except ValueError:
                events = [json.loads(line[5:]) for line in response.text.splitlines() if line.startswith("data:")]
                body = events[-1] if events else None
            out.append((response.status_code, response.headers, body))
        return out


def _run(app, scenario):
    async def main():
        async with _downstream(app).run(), httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test",
        ) as http:
            return await scenario(_Client(http))
    return asyncio.run(main())


def _refused(item):
    status, headers, body = item
    return (status == 401 and headers.get("www-authenticate") == "Bearer"
            and body == {"jsonrpc": "2.0", "id": None,
                         "error": {"code": -32001, "message": "authentication_failed"}})


def _names(item):
    return [tool["name"] for tool in item[2]["result"]["tools"]]


def test_live_p777_token_table_absent_starts_and_fails_closed(builder_env, monkeypatch):
    """토큰 표가 없으면 종료하지 않고 뜬다. 탐색은 응답하고 모든 도구 호출은 401이다."""
    monkeypatch.delenv("GATEWAY_CONNECTION_TOKEN")
    app = build_app()
    assert "GATEWAY_CONNECTION_TOKEN" not in os.environ

    async def scenario(c):
        found = await c.send([INIT, INITIALIZED, LIST])
        # 토큰 없음, 틀린 토큰, 빈 토큰, 배치, 깨진 본문, 다른 메서드는 모두 같은 401이다.
        refused = await c.send([CALL])
        refused += await c.send([CALL], headers={"Authorization": "Bearer " + "x" * 48})
        refused += await c.send([CALL], headers={"Authorization": "Bearer "})
        refused += await c.send([[LIST, CALL]])
        refused += await c.send([None], raw=b"{")
        refused += await c.send([{"jsonrpc": "2.0", "id": 4, "method": "resources/list"}])
        refused += await c.send([None], method="GET")
        refused += await c.send([None], method="DELETE")
        return found, refused

    (init, initialized, listed), refused = _run(app, scenario)
    assert init[0] == 200 and init[2]["result"]["protocolVersion"] == "2025-06-18"
    assert init[2]["result"]["capabilities"]["tools"] is not None
    assert "mcp-session-id" not in init[1]
    assert initialized[0] == 202
    assert listed[0] == 200 and len(_names(listed)) == 16
    assert all(_refused(item) for item in refused), refused


def test_live_p778_discovery_without_header_when_tokens_exist(builder_env):
    """토큰 표가 있을 때도 initialize·tools/list는 무인증이고 tools/call은 토큰이 필수다."""
    app = build_app()
    tokens = load_connection_tokens()
    bearer = {"Authorization": f"Bearer {tokens['owner-A']}"}
    wrong = {"Authorization": "Bearer " + "y" * 48}

    async def scenario(c):
        anonymous = await c.send([INIT, INITIALIZED, LIST])
        authed = (await c.send([INIT], headers=bearer))[0]
        session = {**bearer, "mcp-session-id": authed[1].get("mcp-session-id", "")}
        return {
            "anonymous": anonymous, "authed": authed,
            "same_list": (await c.send([LIST], headers=session))[0],
            "no_header": (await c.send([CALL]))[0],
            "wrong": (await c.send([CALL], headers=wrong))[0],
            "get": (await c.send([None], method="GET"))[0],
            "wrong_list": (await c.send([LIST], headers=wrong))[0],
            "called": (await c.send([CALL], headers=session))[0],
        }

    got = _run(app, scenario)
    assert [item[0] for item in got["anonymous"]] == [200, 202, 200]
    assert "mcp-session-id" not in got["anonymous"][0][1]
    assert got["authed"][0] == 200 and got["authed"][1].get("mcp-session-id")
    assert _names(got["anonymous"][2]) == _names(got["same_list"])
    assert all(_refused(got[key]) for key in ("no_header", "wrong", "get"))
    # 틀린 토큰이 붙어도 탐색 응답은 같다. 유효한 토큰의 호출은 그대로 처리된다.
    assert got["wrong_list"][0] == 200
    assert got["called"][0] == 200 and "authentication_failed" not in json.dumps(got["called"][2])


def test_live_p779_absent_flag_closes_authenticated_path(builder_env):
    """토큰 표 없음 표시가 켜져 있으면 유효한 토큰도 통과하지 못한다."""
    from adapters.mcp_server import gateway_from_env

    tokens = load_connection_tokens()
    app = DiscoveryGateway(gateway_from_env(), token_table_absent=True)
    bearer = {"Authorization": f"Bearer {tokens['owner-A']}"}

    async def scenario(c):
        return await c.send([INIT, LIST, CALL], headers=bearer)

    results = _run(app, scenario)
    assert [item[0] for item in results] == [200, 200, 401]
    assert _refused(results[2])
