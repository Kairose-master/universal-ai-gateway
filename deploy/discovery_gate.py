"""빌더 MCP 표면의 무인증 탐색 경계.

`initialize`·`notifications/initialized`·`ping`·`tools/list`는 인증 없이 응답한다. 이 응답은 세션과
게이트웨이 상태를 만들지 않는다. 그 밖의 모든 요청은 지금처럼 `Authorization: Bearer <토큰>`이 필요하고,
토큰이 없거나 틀리면 MCP 메시지를 해석하기 전에 401로 거부한다.

토큰 표가 없는 상태(`token_table_absent=True`)에서는 인증된 경로 자체가 닫혀 있어 탐색 요청 말고는
모두 401이다.
"""

from __future__ import annotations

import argparse
import json
from typing import Any

import mcp_types as types
from adapters.mcp_server import HTTP_PATH, StreamableHTTPGateway, bearer_token
from adapters.mcp_tools import AUTH_FAILED
from mcp_types.version import HANDSHAKE_PROTOCOL_VERSIONS
from gateway.enforce import AuthenticationError
from starlette.responses import JSONResponse, Response
from starlette.types import Message, Receive, Scope, Send

DISCOVERY_METHODS = frozenset({"initialize", "notifications/initialized", "ping", "tools/list"})
MAX_DISCOVERY_BODY = 16384


def _unauthorized() -> Response:
    return JSONResponse({"jsonrpc": "2.0", "id": None, "error": {"code": -32001, "message": AUTH_FAILED}},
                        status_code=401, headers={"WWW-Authenticate": "Bearer"})


class DiscoveryGateway(StreamableHTTPGateway):
    """`StreamableHTTPGateway`에 무인증 탐색 응답을 더한 ASGI 앱."""

    def __init__(self, gateway: Any, *, token_table_absent: bool = False, **kwargs: Any) -> None:
        super().__init__(gateway, **kwargs)
        self.token_table_absent = token_table_absent

    def _authenticated(self, scope: Scope) -> bool:
        if self.token_table_absent:
            return False
        try:
            self.gateway.authenticate(bearer_token(scope))
        except AuthenticationError:
            return False
        return True

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        is_mcp = (scope["type"] == "http" and scope.get("path", "").rstrip("/") == HTTP_PATH)
        if not is_mcp or self._authenticated(scope):
            await super().__call__(scope, receive, send)
            return
        if scope["method"] != "POST":
            await _unauthorized()(scope, receive, send)
            return

        chunks: list[Message] = []
        body = b""
        more = True
        while more and len(body) <= MAX_DISCOVERY_BODY:
            message = await receive()
            chunks.append(message)
            if message["type"] != "http.request":
                break
            body += message.get("body", b"")
            more = message.get("more_body", False)
        request = self._discovery_request(body) if not more else None
        if request is None:
            await _unauthorized()(scope, receive, send)
            return
        await self._answer(request, scope, receive, send)

    @staticmethod
    def _discovery_request(body: bytes) -> dict[str, Any] | None:
        try:
            payload = json.loads(body)
        except (ValueError, RecursionError):
            return None
        if not isinstance(payload, dict) or payload.get("jsonrpc") != "2.0":
            return None
        if payload.get("method") not in DISCOVERY_METHODS:
            return None
        params = payload.get("params")
        if params is not None and not isinstance(params, dict):
            return None
        return payload

    async def _answer(self, request: dict[str, Any], scope: Scope, receive: Receive, send: Send) -> None:
        method, request_id = request["method"], request.get("id")
        if request_id is None or isinstance(request_id, bool) or not isinstance(request_id, (int, str)):
            await Response(status_code=202)(scope, receive, send)
            return
        server = next(iter(self.managers.values())).app
        if method == "initialize":
            options = server.create_initialization_options()
            asked = (request.get("params") or {}).get("protocolVersion")
            version = asked if isinstance(asked, str) and asked in HANDSHAKE_PROTOCOL_VERSIONS else HANDSHAKE_PROTOCOL_VERSIONS[-1]
            result = types.InitializeResult(
                protocol_version=version, capabilities=options.capabilities,
                server_info=types.Implementation(name=options.server_name, version=options.server_version or "1"),
                instructions=options.instructions,
            ).model_dump(by_alias=True, mode="json", exclude_none=True)
        elif method == "tools/list":
            handler = server.get_request_handler("tools/list").handler
            listed = await handler(None, types.PaginatedRequestParams())
            result = listed.model_dump(by_alias=True, mode="json", exclude_none=True)
        else:
            result = {}
        await JSONResponse({"jsonrpc": "2.0", "id": request_id, "result": result})(scope, receive, send)


def main(argv: list[str] | None = None) -> int:
    """모듈 도움말을 출력한다."""
    argparse.ArgumentParser(
        prog="python -m deploy.discovery_gate",
        description="빌더 mcp 표면에서 initialize와 tools/list를 인증 없이 응답하는 모듈이다. tools/call은 토큰이 필요하다.",
    ).parse_args(argv)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
