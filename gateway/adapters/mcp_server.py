"""gw.* MCP 서버 진입점. 공식 Python MCP SDK(`mcp`) 저수준 `Server`를 쓴다.

    GATEWAY_CONNECTION_TOKEN=/path/to/tokens.json GATEWAY_STDIO_TOKEN=<owner-A token> \
        GATEWAY_SCENARIO=S3 python -m adapters.mcp_server
    GATEWAY_SCENARIO=S3 GATEWAY_MCP_HTTP_PORT=8765 python -m adapters.mcp_server --http
    GATEWAY_SCENARIO=LIVE ... python -m adapters.mcp_server   # 범용 경로: 계획 없이 기동

- `GATEWAY_SCENARIO`가 비었거나 없거나 정규화(양끝 공백 제거, ASCII 대소문자 접기) 결과가 S1~S3이면
  항상 공식 시나리오 경로(`prepare_gateway`)다. 명시한 비공식 id(예: `LIVE`)일 때만
  `prepare_unbound_gateway`로 계획·픽스처 없이 `LiveGateway`를 연다. 클라이언트는 `gw.plan.prepare`로
  run_id·core_commit·summary_hash를 받고, 오너가 서명한 봉투와 함께 `gw.plan.load`로 계획을 적재한다.
  공식 게이트웨이의 도구 목록에는 `gw.plan.prepare`·`gw.plan.load`가 없다.

- 전송: stdio(기본), 같은 프로세스 테스트 헬퍼(`connect`, `call_tool`), Streamable HTTP(`--http`).
  HTTP는 루프백(`127.0.0.1`)에만 바인드하고 포트는 `GATEWAY_MCP_HTTP_PORT`(기본 8765)를 쓴다.
- 별도 `GET /health`는 도구 호출 없이 프로세스 상태를 반환한다.
- HTTP 신원은 `Authorization: Bearer <token>` 헤더 하나로 정한다. 헤더 토큰을 요청마다 인증하고,
  인증된 토큰별로 그 토큰에 고정된 서버 인스턴스(`build_server(gateway, token)`)로 보낸다.
  헤더가 없거나 비었거나 모르는 토큰이면 MCP 메시지를 해석하기 전에 401로 거부한다.
  세션 ID는 그 세션을 연 토큰의 세션 관리자 안에서만 유효하다.
- 연결 하나에 서버 인스턴스 하나와 연결 토큰 하나가 대응한다. 토큰은 연결이 열릴 때 한 번 고정한다:
  환경 변수 `GATEWAY_STDIO_TOKEN`(stdio), 또는 initialize 요청의 `_meta.connection_token`(같은 프로세스).
  고정된 토큰은 그 연결 동안 바뀌지 않는다.
- `GATEWAY_CONNECTION_TOKEN`은 토큰 표(JSON 또는 경로)이지 연결 토큰이 아니다(review-2 N-2).
  stdio는 `GATEWAY_STDIO_TOKEN`이 그 표에 있는 토큰일 때만 기동한다. 없거나 표에 없으면 기동을 거부한다.
- 신원은 `Gateway.authenticate(token)`의 결과만 쓴다. 토큰이 없거나 `TOKEN_TO_OWNER`에 없으면
  도구를 집행하기 전에 `authentication_failed` 오류를 반환한다(marking·카운터·공용 메모리·감사 불변).
- 판정의 출처는 `gateway.enforce.Gateway`이다.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import sys
from collections.abc import AsyncIterator, Mapping
from contextlib import AsyncExitStack, asynccontextmanager
from typing import Any

import anyio
import mcp_types as types
from mcp import Client
from mcp.server import Server, ServerRequestContext
from mcp.server.context import CallNext, HandlerResult
from mcp.server.stdio import stdio_server
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from starlette.responses import JSONResponse
from starlette.types import Receive, Scope, Send

from gateway.demo import S1_IR, S1_SIG, S2_IR, S2_SIG, S3_IR, S3_SIG
from gateway.enforce import AuthenticationError, Gateway
from gateway.demo import demo_mode_from_env, require_startup_env
from gateway.live import LiveGateway
from gateway.supervisor import RunSupervisor
from gateway.types import DEMO_TOKENS, OFFICIAL_SCENARIOS, SCENARIOS, SEED_ONLY, TOKEN_TO_OWNER

from .mcp_tools import (
    AUTH_FAILED, CALL_SCHEMA, LIVE_ONLY_TOOLS, PLAN_PREPARE_TOOL, TOOL_SPECS, ToolInputError, dispatch,
)

SERVER_NAME = "kakao-gateway"
TOKEN_ENV = "GATEWAY_CONNECTION_TOKEN"  # 토큰 표(JSON/경로). 연결 토큰으로 쓰지 않는다.
STDIO_TOKEN_ENV = "GATEWAY_STDIO_TOKEN"  # stdio 연결 하나에 고정할 토큰. TOKEN_TO_OWNER에 있어야 한다.
SCENARIO_ENV = "GATEWAY_SCENARIO"
META_TOKEN_KEY = "connection_token"
HTTP_PORT_ENV = "GATEWAY_MCP_HTTP_PORT"
HTTP_HOST_ENV = "GATEWAY_MCP_HTTP_HOST"
HTTP_HOST = "127.0.0.1"
HTTP_DEFAULT_PORT = 8765
HTTP_PATH = "/mcp"

_PLANS = {"S1": (S1_IR, S1_SIG), "S2": (S2_IR, S2_SIG), "S3": (S3_IR, S3_SIG)}
LIVE_SCENARIO = "LIVE"
UNBOUND_SCENARIO_RE = re.compile(r"^[A-Z][A-Z0-9]{1,15}$")
_ASCII_UPPER = str.maketrans("abcdefghijklmnopqrstuvwxyz", "ABCDEFGHIJKLMNOPQRSTUVWXYZ")


def normalize_scenario_id(value: str) -> str:
    """양끝 공백 제거 후 ASCII 글자만 대문자로 접는다. 비ASCII 글자는 그대로 둔다."""
    return value.strip().translate(_ASCII_UPPER)


class ConnectionToken:
    """연결 토큰 고정점. 첫 값만 받고 이후 값은 무시한다."""

    def __init__(self, token: str | None = None) -> None:
        self._token: str | None = None
        self._pinned = False
        if token is not None:
            self.pin(token)

    def pin(self, token: Any) -> None:
        if self._pinned:
            return
        self._pinned = True
        self._token = token if isinstance(token, str) else None

    @property
    def value(self) -> str | None:
        return self._token


def prepare_gateway(scenario: str = "S1", seed: int = SEED_ONLY, *, demo_mode: bool | None = None) -> Gateway:
    """공식 시나리오의 서명된 계획과 픽스처를 적재한 게이트웨이. 적재는 `/demo/run`과 같은 경로다.

    DEMO_MODE, GATEWAY_CONNECTION_TOKEN 기동 규칙은 FastAPI 서버와 같다.
    stdio와 `--http` 모두 `prepare_gateway()`를 거쳐 같은 검사를 통과한다.
    """
    require_startup_env()
    if demo_mode is None:
        demo_mode = demo_mode_from_env()
    if scenario not in SCENARIOS:
        raise ValueError(f"scenario must be one of {list(SCENARIOS)}")
    gw = Gateway(scenario, seed, demo_mode=demo_mode)
    if scenario == "S1":
        gw.load_calendar()
    elif scenario == "S2":
        gw.load_memory()
    ir, sigs = _PLANS[scenario]
    gw.load_plan(DEMO_TOKENS["owner-A"], ir, sigs)
    return gw


def prepare_unbound_gateway(scenario_id: str, seed: int = SEED_ONLY, *,
                            demo_mode: bool | None = None) -> LiveGateway:
    """계획·픽스처를 적재하지 않은 범용 경로 게이트웨이. `DEMO_MODE=0`에서만 기동한다.

    정규화(`normalize_scenario_id`) 결과가 공식 시나리오 ID(S1~S3)이면 ValueError.
    양끝 공백을 뺀 값이 `^[A-Z][A-Z0-9]{1,15}$`에 맞지 않으면(빈 값, 제어 문자, 16자 초과 포함) ValueError.
    계획은 `gw.plan.load`(`LiveGateway.load_live_plan`)로만 적재한다.
    """
    if require_startup_env() != "0" or demo_mode:
        raise ValueError("LIVE requires DEMO_MODE=0 and demo mode disabled")
    if not isinstance(scenario_id, str):
        raise ValueError("scenario_id must be a str")
    stripped = scenario_id.strip()
    if normalize_scenario_id(scenario_id) in OFFICIAL_SCENARIOS or not UNBOUND_SCENARIO_RE.fullmatch(stripped):
        raise ValueError("scenario_id must match ^[A-Z][A-Z0-9]{1,15}$ and not be an official scenario")
    return LiveGateway(stripped, seed, demo_mode=False)


def gateway_from_env() -> Gateway:
    """`GATEWAY_SCENARIO`에 따른 게이트웨이.

    비었거나 없으면 `prepare_gateway("S1")`. 값이 정확히 `LIVE`일 때만 `prepare_unbound_gateway("LIVE")`.
    그 밖의 값은 정규화(공백 제거·대문자)해서 `prepare_gateway`로 넘기고, S1~S3이 아니면 기동을 거부한다.
    """
    raw = os.environ.get(SCENARIO_ENV)
    if raw == LIVE_SCENARIO:
        return prepare_unbound_gateway(LIVE_SCENARIO)
    scenario = normalize_scenario_id(raw) if raw is not None else ""
    return prepare_gateway(scenario or "S1")


def _tools(gateway: Gateway) -> list[types.Tool]:
    """연결에 보일 도구 목록. 공식(비LIVE) 게이트웨이에는 LIVE 전용 도구를 넣지 않는다."""
    live = isinstance(gateway, LiveGateway)
    tools = [types.Tool(name=name, description=desc, input_schema=schema)
             for name, (desc, schema) in TOOL_SPECS.items() if live or name not in LIVE_ONLY_TOOLS]
    tools.extend(types.Tool(name=name, description="Registered external MCP action",
                            input_schema=CALL_SCHEMA,
                            meta={"external_binding": tool.binding, "risk_tier": tool.tier.value})
                 for name, tool in gateway.external_tools.items())
    return tools


def _result(payload: dict[str, Any], *, error: bool = False) -> types.CallToolResult:
    text = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    return types.CallToolResult(content=[types.TextContent(type="text", text=text)],
                                structured_content=payload, is_error=error)


def build_server(gateway: Gateway | RunSupervisor, token: str | None = None) -> Server[Any]:
    """연결 하나를 위한 MCP 서버. `token`이 주어지면 연결 토큰으로 바로 고정한다.

    `RunSupervisor`를 넘기면 호출마다 감독자의 현재 런 게이트웨이로 보낸다(C7 옵트인).
    """
    resolve = gateway.gateway_for if isinstance(gateway, RunSupervisor) else (lambda _name: gateway)
    pinned = ConnectionToken(token)

    async def pin_on_initialize(ctx: ServerRequestContext[Any, Any], call_next: CallNext) -> HandlerResult:
        if ctx.method == "initialize":
            params = ctx.params if isinstance(ctx.params, Mapping) else {}
            meta = params.get("_meta")
            pinned.pin(meta.get(META_TOKEN_KEY) if isinstance(meta, Mapping) else None)
        return await call_next(ctx)

    async def list_tools(_ctx: ServerRequestContext[Any], _params: Any) -> types.ListToolsResult:
        return types.ListToolsResult(tools=_tools(resolve(None)))

    async def call_tool(_ctx: ServerRequestContext[Any], params: types.CallToolRequestParams) -> types.CallToolResult:
        try:
            if isinstance(gateway, RunSupervisor) and params.name == PLAN_PREPARE_TOOL:
                gateway.authenticate(pinned.value)
            gw = resolve(params.name)
            if params.name in gw.external_tools:
                payload = await asyncio.to_thread(dispatch, gw, pinned.value, params.name, params.arguments)
            else:
                payload = dispatch(gw, pinned.value, params.name, params.arguments)
        except AuthenticationError:
            return _result({"error": AUTH_FAILED}, error=True)
        except ToolInputError as exc:
            return _result({"error": "invalid_tool_input", "detail": str(exc)}, error=True)
        return _result(payload)

    server: Server[Any] = Server(SERVER_NAME, on_list_tools=list_tools, on_call_tool=call_tool)
    server.middleware.insert(0, pin_on_initialize)
    return server


# ---- 같은 프로세스 테스트 헬퍼 ----------------------------------------------------------
@asynccontextmanager
async def connect(gateway: Gateway, token: str | None) -> AsyncIterator[Client]:
    """같은 프로세스 MCP 연결. 토큰은 연결이 열릴 때 고정한다."""
    async with Client(build_server(gateway, token), cache=None) as client:
        await client.list_tools()
        yield client


def call_tool(gateway: Gateway, token: str | None, name: str,
              arguments: Mapping[str, Any] | None = None) -> types.CallToolResult:
    """연결 하나를 열어 MCP 도구 하나를 부르고 결과를 반환한다(동기)."""

    async def _run() -> types.CallToolResult:
        async with connect(gateway, token) as client:
            return await client.call_tool(name, dict(arguments or {}))

    return anyio.run(_run)


# ---- stdio ---------------------------------------------------------------------------
def stdio_connection_token() -> str:
    """stdio 연결 토큰. `GATEWAY_STDIO_TOKEN`이 토큰 표에 있는 토큰이어야 한다(N-2).

    토큰 표 자체(`GATEWAY_CONNECTION_TOKEN` 값)나 표에 없는 값이면 RuntimeError로 기동을 거부한다.
    값은 오류 메시지에 넣지 않는다.
    """
    raw = os.environ.get(STDIO_TOKEN_ENV)
    token = raw.strip() if isinstance(raw, str) else ""
    if not token:
        raise RuntimeError(f"{STDIO_TOKEN_ENV} is required for the stdio transport")
    if token not in TOKEN_TO_OWNER:
        raise RuntimeError(f"{STDIO_TOKEN_ENV} is not a token in {TOKEN_ENV}")
    return token


async def serve_stdio(gateway: Gateway, token: str | None) -> None:
    server = build_server(gateway, token)
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


# ---- Streamable HTTP -------------------------------------------------------------------
def bearer_token(scope: Scope) -> str | None:
    """`Authorization: Bearer <token>` 헤더의 토큰. 형식이 맞는 비어 있지 않은 토큰만 반환한다."""
    for key, value in scope.get("headers", ()):
        if key.lower() == b"authorization":
            scheme, _, token = value.decode("latin-1").strip().partition(" ")
            token = token.strip()
            return token if scheme.lower() == "bearer" and token else None
    return None


class StreamableHTTPGateway:
    """Streamable HTTP용 ASGI 앱. 헤더 토큰으로 인증한 뒤 그 토큰에 고정된 MCP 서버로 보낸다.

    토큰마다 `build_server(gateway, token)`과 세션 관리자를 하나씩 둔다. 신원은 서버 생성 시
    고정한 헤더 토큰에서만 나오므로 본문·`_meta`·도구 인자의 주장은 신원에 닿지 않는다.
    """

    def __init__(self, gateway: Gateway, *, json_response: bool = False) -> None:
        self.gateway = gateway
        self.managers = {token: StreamableHTTPSessionManager(build_server(gateway, token),
                                                             json_response=json_response)
                         for token in TOKEN_TO_OWNER}

    @asynccontextmanager
    async def run(self) -> AsyncIterator[StreamableHTTPGateway]:
        """모든 토큰별 세션 관리자를 연다. 앱이 요청을 받는 동안 이 컨텍스트 안에 있어야 한다."""
        async with AsyncExitStack() as stack:
            for manager in self.managers.values():
                await stack.enter_async_context(manager.run())
            yield self

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "lifespan":
            await self._lifespan(receive, send)
            return
        if scope["type"] == "http" and scope.get("path") == "/health" and scope["method"] == "GET":
            await JSONResponse({"ok": True})(scope, receive, send)
            return
        if scope["type"] != "http" or scope.get("path", "").rstrip("/") != HTTP_PATH:
            await JSONResponse({"error": "not_found"}, status_code=404)(scope, receive, send)
            return
        token = bearer_token(scope)
        try:
            self.gateway.authenticate(token)
        except AuthenticationError:
            response = JSONResponse({"jsonrpc": "2.0", "id": None,
                                     "error": {"code": -32001, "message": AUTH_FAILED}},
                                    status_code=401, headers={"WWW-Authenticate": "Bearer"})
            await response(scope, receive, send)
            return
        assert token is not None
        await self.managers[token].handle_request(scope, receive, send)

    async def _lifespan(self, receive: Receive, send: Send) -> None:
        message = await receive()
        assert message["type"] == "lifespan.startup"
        async with self.run():
            await send({"type": "lifespan.startup.complete"})
            message = await receive()
        await send({"type": "lifespan.shutdown.complete"})


def http_port() -> int:
    return int(os.environ.get(HTTP_PORT_ENV) or HTTP_DEFAULT_PORT)


async def serve_http(gateway: Gateway, port: int | None = None) -> None:
    """Streamable HTTP를 연다. 기본 바인드 주소는 루프백이다."""
    import uvicorn

    from gateway.host_check import HostCheck, allowed_hosts

    host = os.environ.get(HTTP_HOST_ENV) or HTTP_HOST
    app = HostCheck(StreamableHTTPGateway(gateway), allowed_hosts(os.environ.get("GATEWAY_ALLOWED_HOSTS")))
    config = uvicorn.Config(app, host=host,
                            port=port if port is not None else http_port(), lifespan="on")
    await uvicorn.Server(config).serve()


def main(argv: list[str] | None = None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    if "--http" in argv:
        anyio.run(serve_http, gateway_from_env())
        return
    require_startup_env()  # 토큰 표를 먼저 적재해야 stdio 토큰을 검사할 수 있다.
    token = stdio_connection_token()
    anyio.run(serve_stdio, gateway_from_env(), token)


if __name__ == "__main__":
    main()
