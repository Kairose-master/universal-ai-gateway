"""ASGI entry point for the fixed demo and MCP Streamable HTTP."""

import asyncio
import json
from ipaddress import ip_address
import logging
import os
import sys
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from types import FrameType

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

MCP_PATHS = {"/health", "/mcp"}
DEMO_METHODS = {
    "/demo/run": "POST",
    "/demo/health": "GET",
    "/demo/state": "GET",
    "/demo/approval": "GET",
}
DEMO_PATHS = set(DEMO_METHODS)
PLAZA_MAX_BODY_BYTES = 4096
BODY_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
HEALTHZ_BODY = json.dumps({"ok": True, "mode": "demo-fixed"}, separators=(",", ":")).encode("ascii")

LOG_PATHS = MCP_PATHS | DEMO_PATHS | {"/healthz"}
LOG_METHODS = BODY_METHODS | {"GET", "HEAD", "OPTIONS", "CONNECT", "TRACE"}


def _link_match(link_app: object, path: str) -> bool:
    matches = getattr(link_app, "matches", None)
    return bool(callable(matches) and matches(path))


class RequestLog:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        method, path = scope["method"], scope["path"]
        status = None
        response_bytes = 0

        async def count_response(message: Message) -> None:
            nonlocal status, response_bytes
            await send(message)
            if message["type"] == "http.response.start":
                status = message["status"]
            elif message["type"] == "http.response.body" and method != "HEAD":
                response_bytes += len(message.get("body", b""))

        try:
            await self.app(scope, receive, count_response)
        finally:
            print(json.dumps({
                "method": method if method in LOG_METHODS else "<unknown>",
                "path": path if path in LOG_PATHS else "<unknown>",
                "status": status,
                "response_bytes": response_bytes,
            }, separators=(",", ":")), flush=True)


def _int_env(name: str, default: int, maximum: int) -> int:
    raw = os.environ.get(name, str(default))
    if raw.isascii() and raw.isdecimal():
        digits = raw.lstrip("0")
        if digits and len(digits) <= len(str(maximum)):
            value = int(digits)
            if value <= maximum:
                return value
    raise SystemExit(f"{name} must be an integer between 1 and {maximum}")


class BuilderApp:
    def __init__(
        self,
        app: ASGIApp,
        paths: set[str],
        *,
        max_body_bytes: int = 65536,
        timeout_seconds: int = 30,
        plaza_enabled: bool = False,
        link_app: object | None = None,
    ) -> None:
        self.app = app
        self.paths = paths
        self.max_body_bytes = max_body_bytes
        self.timeout_seconds = timeout_seconds
        self.plaza_enabled = plaza_enabled
        self.link_app = link_app
        self._plaza_lock = asyncio.Lock()
        self._plaza_directory: TemporaryDirectory | None = None
        self._plaza_store = None

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "lifespan":
            await self.app(scope, receive, send)
            return
        if scope["type"] == "websocket":
            await send({"type": "websocket.close", "code": 1008})
            return

        path, method = scope["path"], scope["method"]
        # Separate literal guards: gateway/scripts/builder_preflight.py matches the GET one.
        if path == "/healthz" and method == "GET":
            await self._healthz(HEALTHZ_BODY, send)
            return
        if path == "/healthz" and method == "HEAD":
            await self._healthz(b"", send)
            return
        plaza_api = None
        if self.plaza_enabled and path.startswith("/plaza/"):
            try:
                plaza_api = import_module("web.harness.api")
            except ModuleNotFoundError as exc:
                if exc.name not in {"web", "web.harness", "web.harness.api"}:
                    raise

        if path not in self.paths and plaza_api is None and not _link_match(self.link_app, path):
            await JSONResponse({"error": "not_found"}, status_code=404)(scope, receive, send)
            return

        if method == "HEAD" and (path == "/health" or DEMO_METHODS.get(path) == "GET"):
            async def send_headers(message: Message) -> None:
                if message["type"] == "http.response.body":
                    message = {**message, "body": b""}
                await send(message)

            await self._forward({**scope, "method": "GET"}, receive, send_headers)
            return

        if method != "POST":
            await self._forward(scope, receive, send, plaza_api)
            return

        started = False

        async def track_start(message: Message) -> None:
            nonlocal started
            await send(message)
            if message["type"] == "http.response.start":
                started = True

        deadline = asyncio.timeout(self.timeout_seconds)
        try:
            async with deadline:
                await self._forward(scope, receive, track_start, plaza_api)
        except TimeoutError:
            if not deadline.expired() or started:
                raise
            await JSONResponse({"error": "request_timeout"}, status_code=504)(scope, receive, send)

    @staticmethod
    async def _healthz(body: bytes, send: Send) -> None:
        # Liveness only. build_app() loads the plan, token table and demo cache before
        # uvicorn binds, and the lifespan opens the MCP session managers before the
        # listener accepts, so an answering socket already implies a ready process.
        # This path never reaches the downstream app, a tool or SQLite.
        await send({"type": "http.response.start", "status": 200, "headers": [
            (b"content-type", b"application/json"),
            (b"content-length", str(len(HEALTHZ_BODY)).encode("ascii")),
        ]})
        await send({"type": "http.response.body", "body": body})

    async def _forward(self, scope: Scope, receive: Receive, send: Send, plaza_api=None) -> None:
        if plaza_api is None and (scope["method"] not in BODY_METHODS or scope["path"] == "/demo/run"):
            await self._dispatch(scope, receive, send)
            return

        too_large = JSONResponse({"error": "body_too_large"}, status_code=413)
        max_body_bytes = self.max_body_bytes
        if plaza_api is not None:
            max_body_bytes = min(max_body_bytes, PLAZA_MAX_BODY_BYTES)
        limit = str(max_body_bytes).encode("ascii")
        for name, value in scope["headers"]:
            if name.lower() == b"content-length":
                length = value.strip().lstrip(b"0")
                if length.isdigit() and (len(length), length) > (len(limit), limit):
                    await too_large(scope, receive, send)
                    return

        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            if len(chunk) > max_body_bytes - len(body):
                await too_large(scope, receive, send)
                return
            body.extend(chunk)
            if not message.get("more_body", False):
                break

        if plaza_api is not None:
            await self._plaza(plaza_api, scope, bytes(body), send)
            return

        buffered: Message | None = {"type": "http.request", "body": bytes(body), "more_body": False}
        body.clear()

        async def replay() -> Message:
            nonlocal buffered
            if buffered is not None:
                message, buffered = buffered, None
                return message
            return await receive()

        await self._dispatch(scope, replay, send)

    async def _plaza(self, api, scope: Scope, body: bytes, send: Send) -> None:
        # 하네스 라우터가 URL 인코딩을 해석한다.
        raw_path = scope.get("raw_path")
        path = raw_path.decode("ascii") if raw_path and raw_path.isascii() else scope["path"]
        if path == "/plaza/api/state" and scope.get("query_string") == b"mode=details":
            path += "?mode=details"

        def handle():
            if self._plaza_store is None:
                directory = TemporaryDirectory(prefix="builder-plaza-")
                self._plaza_store = api.RunStore(Path(directory.name))
                self._plaza_directory = directory
            return api.handle(scope["method"], path, body, self._plaza_store)

        await self._plaza_lock.acquire()
        task = asyncio.create_task(asyncio.to_thread(handle))

        def release(completed: asyncio.Task) -> None:
            self._plaza_lock.release()
            if not completed.cancelled():
                completed.exception()

        # 시간 초과 응답을 보낸 뒤에도 동기 호출이 끝날 때까지 저장소를 잠근다.
        task.add_done_callback(release)
        status, headers, data = await asyncio.shield(task)
        await send({"type": "http.response.start", "status": status, "headers": [
            (name.lower().encode("latin-1"), value.encode("latin-1"))
            for name, value in headers.items()
        ]})
        await send({"type": "http.response.body", "body": data})

    async def _dispatch(self, scope: Scope, receive: Receive, send: Send) -> None:
        if _link_match(self.link_app, scope["path"]):
            await self.link_app(scope, receive, send)
            return
        allowed = DEMO_METHODS.get(scope["path"])
        if allowed is not None and scope["method"] != allowed:
            allow = "GET, HEAD" if allowed == "GET" else allowed
            response = JSONResponse(
                {"error": "method_not_allowed"}, status_code=405, headers={"Allow": allow}
            )
            await response(scope, receive, send)
            return
        if scope["path"] == "/demo/run":
            await self._demo_run(scope, receive, send)
            return
        await self.app(scope, receive, send)

    async def _demo_run(self, scope: Scope, receive: Receive, send: Send) -> None:
        start: Message | None = None

        async def add_summary(message: Message) -> None:
            nonlocal start
            if message["type"] == "http.response.start" and message["status"] == 200:
                start = message
                return
            if start is None:
                await send(message)
                return

            # 고정 데모는 완료된 실행의 JSON을 단일 본문 메시지로 반환한다.
            body = json.loads(message["body"])
            body["summary"] = {
                "scenario": body["scenario"],
                "step_count": len(body["verdicts"]),
                "audit_root_prefix": body["audit_root"][:16],
                "completed": True,
            }
            rendered = JSONResponse(body).body
            headers = [
                (name, value)
                for name, value in start["headers"]
                if name.lower() != b"content-length"
            ]
            headers.append((b"content-length", str(len(rendered)).encode("ascii")))
            await send({**start, "headers": headers})
            await send({**message, "body": rendered})

        await self.app(scope, receive, add_summary)


def build_app() -> BuilderApp:
    surface = os.environ.get("BUILDER_SURFACE", "mcp")
    if surface not in {"mcp", "demo", "plaza"}:
        raise SystemExit("BUILDER_SURFACE must be mcp or demo")
    if os.environ.get("DEMO_MODE") != "1":
        raise SystemExit("fixed demo mode requires DEMO_MODE=1")
    if os.environ.get("GATEWAY_SCENARIO", "").strip().upper() == "LIVE":
        raise SystemExit("fixed demo mode disallows GATEWAY_SCENARIO=LIVE")

    max_body_bytes = _int_env("BUILDER_MAX_BODY_BYTES", 65536, sys.maxsize - 1)
    timeout_seconds = _int_env("BUILDER_REQUEST_TIMEOUT_SECONDS", 30, 300)

    links_enabled = os.environ.get("BUILDER_LINK_ROUTES") == "1"
    if links_enabled:
        from gateway.host_check import host_name

        host = os.environ.get("GATEWAY_MCP_HTTP_HOST") or "127.0.0.1"
        if host_name(host) != host.lower() or host.lower() != "localhost":
            try:
                loopback = ip_address(host).is_loopback
            except ValueError:
                loopback = False
            if not loopback:
                raise SystemExit("BUILDER_LINK_ROUTES는 루프백 주소에서만 사용할 수 있다.")

    if surface == "demo":
        # The module creates and warms its default app at import time.
        from gateway.api import app

        paths = DEMO_PATHS
    elif surface == "plaza":
        from deploy.plaza_mcp import PlazaMCP

        app = PlazaMCP(stateless=os.environ.get("BUILDER_MCP_STATELESS") == "1")
        paths = MCP_PATHS
    else:
        from adapters.mcp_server import StreamableHTTPGateway, _tools, gateway_from_env

        from deploy.token_policy import check_tokens
        from gateway.types import connection_tokens
        isolation = os.environ.get("BUILDER_SESSION_ISOLATION", "1")
        if isolation not in {"0", "1"}:
            raise SystemExit("BUILDER_SESSION_ISOLATION 값은 0 또는 1이어야 한다.")
        if links_enabled and isolation != "0":
            # 링크 화면은 기동 시 게이트웨이만 읽으므로 세션 상태를 보여 주지 못한다.
            raise SystemExit("BUILDER_LINK_ROUTES는 세션 격리를 끈 상태에서만 사용할 수 있다.")
        if isolation == "1":
            from deploy import session_isolation

            session_isolation.check_audit_path()

        # 토큰 표(GATEWAY_CONNECTION_TOKEN)가 없으면 종료하지 않고 "토큰 표 없음" 상태로 뜬다.
        # 게이트웨이 객체는 프로세스 안에서만 만든 무작위 토큰으로 구성하며 그 값은 어디에도 내보내지 않는다.
        # 이 상태의 DiscoveryGateway는 인증된 경로를 닫아 두므로 initialize·tools/list 말고는 401이다.
        token_table_absent = not os.environ.get("GATEWAY_CONNECTION_TOKEN", "").strip()
        if token_table_absent:
            import secrets

            from gateway.types import REQUIRED_TOKEN_ACTORS

            os.environ["GATEWAY_CONNECTION_TOKEN"] = json.dumps(
                {actor: secrets.token_urlsafe(48) for actor in REQUIRED_TOKEN_ACTORS})
        try:
            gateway = gateway_from_env()
            check_tokens(connection_tokens())
        finally:
            if token_table_absent:
                os.environ.pop("GATEWAY_CONNECTION_TOKEN", None)
        from deploy.discovery_gate import DiscoveryGateway

        app = DiscoveryGateway(gateway, token_table_absent=token_table_absent)
        if token_table_absent:
            print("builder-token-table absent: initialize and tools/list answer, tools/call refused", flush=True)
        paths = MCP_PATHS
        resolver = None
        mesh_messaging = os.environ.get("BUILDER_MESH_MESSAGING", "1")
        if mesh_messaging not in {"0", "1"}:
            raise SystemExit("BUILDER_MESH_MESSAGING must be 0 or 1")
        server_name = os.environ.get("BUILDER_MCP_SERVER_NAME", "")
        alias_enabled = os.environ.get("BUILDER_TOOL_NAME_ALIAS") == "1"
        if server_name or alias_enabled:
            from deploy.mcp_alias import MCPAlias

            names = [tool.name for tool in _tools(gateway)] if alias_enabled else []
            if alias_enabled and mesh_messaging == "1":
                from deploy.mesh_tools import MESH_TOOL_NAMES

                names += MESH_TOOL_NAMES
            app = MCPAlias(app, server_name, names)
        session_resolver = session_isolation.attach(app, gateway) if isolation == "1" else None
        if session_resolver is not None:
            resolver = session_resolver.bundle
        if os.environ.get("BUILDER_DEMO_TOOLS") == "1":
            from deploy.demo_tools import attach

            app = attach(app, gateway, resolver)
        if mesh_messaging == "1":
            from deploy.mesh_tools import attach as attach_mesh

            app = attach_mesh(app, gateway, resolver)

        from deploy import result_guard

        try:
            from deploy.tool_text import rewrite_tools
        except ImportError:
            rewrite_tools = None
        app = result_guard.install(app, rewrite_tools)

    link_app = None
    if links_enabled:
        from deploy.link_routes import LinkApp, gateway_reader, official_reader

        reader = official_reader() if surface == "demo" else gateway_reader(gateway)
        link_app = LinkApp(reader)

    return BuilderApp(
        app,
        paths,
        max_body_bytes=max_body_bytes,
        timeout_seconds=timeout_seconds,
        plaza_enabled=surface == "demo",
        link_app=link_app,
    )


def main() -> None:
    import uvicorn
    from uvicorn.server import STARTUP_FAILURE

    from gateway.host_check import HostCheck, allowed_hosts

    port = _int_env("BUILDER_PORT", 8765, 65535)
    hosts = allowed_hosts(os.environ.get("GATEWAY_ALLOWED_HOSTS"))
    builder = build_app()
    app: ASGIApp = HostCheck(builder, hosts)
    if os.environ.get("BUILDER_REQUEST_LOG") == "1":
        app = RequestLog(app)
    host = os.environ.get("GATEWAY_MCP_HTTP_HOST") or "127.0.0.1"
    config = uvicorn.Config(app, host=host, port=port, lifespan="on", access_log=False)
    if config.workers > 1:
        logging.getLogger("uvicorn.error").warning(
            "You must pass the application as an import string to enable 'reload' or 'workers'."
        )
        sys.exit(STARTUP_FAILURE)
    config.load_app()

    class BuilderServer(uvicorn.Server):
        def handle_exit(self, sig: int, frame: FrameType | None) -> None:
            # 신호를 재전송하지 않도록 종료 플래그만 설정한다.
            self.should_exit = True

        async def startup(self, sockets=None) -> None:
            await super().startup(sockets=sockets)
            if self.started:
                # 두 표면 모두 고정 데모로 기동하며 /healthz를 공통으로 제공한다.
                print(f"builder-ready mode=demo port={port} endpoints={len(builder.paths) + 1}", flush=True)

    server = BuilderServer(config)
    server.run()
    if not server.started and config.workers == 1:
        sys.exit(STARTUP_FAILURE)
    print("builder-stop", flush=True)


if __name__ == "__main__":
    main()
