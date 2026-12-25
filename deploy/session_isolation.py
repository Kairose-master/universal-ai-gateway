"""빌더 MCP 세션마다 게이트웨이와 임시 저장소를 둔다."""

import argparse
import asyncio
import os
import weakref
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

import mcp_types as types
from mcp.server import ServerRequestContext

from adapters import mcp_tools
from adapters.mcp_server import _PLANS, _result, StreamableHTTPGateway
from deploy.mcp_alias import MCPAlias
from gateway.enforce import AuthenticationError, Gateway
from gateway.types import DEMO_TOKENS, SEED_ONLY


def check_audit_path() -> None:
    if "GATEWAY_AUDIT_PATH" in os.environ:
        raise SystemExit("세션 격리를 켜려면 GATEWAY_AUDIT_PATH 설정을 해제해야 한다.")


def _bounded_env(name: str, default: int, minimum: int, maximum: int) -> int:
    digits = os.environ.get(name, str(default))
    if digits.isascii() and digits.isdecimal():
        digits = digits.lstrip("0")
        if 0 < len(digits) <= len(str(maximum)) and minimum <= int(digits) <= maximum:
            return int(digits)
    raise SystemExit(f"{name} 값은 {minimum}~{maximum} 정수여야 한다.")


@dataclass
class SessionBundle:
    gateway: Gateway
    directory: TemporaryDirectory
    last_used: float
    extras: dict = field(default_factory=dict)
    _external_calls: int = field(default=0, init=False)
    _retired: bool = field(default=False, init=False)

    def retire(self) -> None:
        self._retired = True
        if not self._external_calls:
            self.gateway.approvals.idempotency.close()
            self.directory.cleanup()
            # 메시징 노드처럼 임시 디렉터리를 가진 부속 상태도 함께 지운다.
            for extra in self.extras.values():
                directory = getattr(extra, "_directory", None)
                if directory is not None:
                    directory.cleanup()

    async def dispatch_external(self, token, name, arguments):
        self._external_calls += 1
        task = asyncio.create_task(asyncio.to_thread(
            mcp_tools.dispatch, self.gateway, token, name, arguments
        ))

        def finish(completed: asyncio.Task) -> None:
            if not completed.cancelled():
                completed.exception()
            self._external_calls -= 1
            if self._retired and not self._external_calls:
                self.retire()

        task.add_done_callback(finish)
        # 요청이 취소돼도 동기 호출이 끝날 때까지 저장소를 유지한다.
        return await asyncio.shield(task)


class SessionResolver:
    def __init__(self, base_gateway: Gateway, clock: Callable[[], float]) -> None:
        check_audit_path()
        self._base = base_gateway
        self._clock = clock
        self._maximum = _bounded_env("BUILDER_SESSION_MAX", 32, 1, 256)
        self._idle = _bounded_env("BUILDER_SESSION_IDLE_SECONDS", 1800, 60, 86400)
        self._bundles: OrderedDict[tuple[str, weakref.ReferenceType], SessionBundle] = OrderedDict()
        self._timer: asyncio.TimerHandle | None = None

    def __call__(self, ctx: ServerRequestContext, token: str) -> Gateway:
        return self.bundle(ctx, token).gateway

    def bundle(self, ctx: ServerRequestContext, token: str) -> SessionBundle:
        self._base.authenticate(token)
        now = self._clock()
        self._expire(now)
        # MCP 2.3의 요청별 프록시는 연결 객체를 공유한다.
        session = getattr(ctx.session, "_connection", ctx.session)
        key = (token, weakref.ref(session))
        bundle = self._bundles.get(key)
        if bundle is None:
            if len(self._bundles) == self._maximum:
                self._discard(next(iter(self._bundles)))
            key = (token, weakref.ref(session, lambda ref: self._discard((token, ref))))
            bundle = self._create(now)
            self._bundles[key] = bundle
        bundle.last_used = now
        self._bundles.move_to_end(key)
        self._schedule(now)
        return bundle

    def _create(self, now: float) -> SessionBundle:
        check_audit_path()
        directory = TemporaryDirectory(prefix="builder-session-")
        gateway = None
        try:
            # 기동 시 정규화한 시나리오와 인증 설정을 사용한다.
            scenario = self._base.scenario_id
            gateway = Gateway(scenario, SEED_ONLY, demo_mode=self._base.demo_mode,
                              sqlite_path=Path(directory.name) / "gateway.sqlite3")
            if scenario == "S1":
                gateway.load_calendar()
            elif scenario == "S2":
                gateway.load_memory()
            ir, sigs = _PLANS[scenario]
            gateway.load_plan(DEMO_TOKENS["owner-A"], ir, sigs)
            if self._base.external_tools:
                gateway.external_tools = self._base.external_tools
        except BaseException:
            if gateway is not None:
                gateway.approvals.idempotency.close()
            directory.cleanup()
            raise
        return SessionBundle(gateway, directory, now)

    def _discard(self, key: tuple[str, weakref.ReferenceType]) -> None:
        bundle = self._bundles.pop(key, None)
        if bundle is not None:
            bundle.retire()
        if not self._bundles and self._timer is not None:
            self._timer.cancel()
            self._timer = None

    def _expire(self, now: float) -> None:
        while self._bundles:
            key, oldest = next(iter(self._bundles.items()))
            if now - oldest.last_used < self._idle:
                break
            self._discard(key)

    def _schedule(self, now: float) -> None:
        if self._timer is not None or not self._bundles:
            return
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return
        oldest = next(iter(self._bundles.values()))
        self._timer = loop.call_later(oldest.last_used + self._idle - now, self._on_idle)

    def _on_idle(self) -> None:
        self._timer = None
        now = self._clock()
        self._expire(now)
        self._schedule(now)


def attach(app, base_gateway: Gateway, *, clock: Callable[[], float] = monotonic) -> SessionResolver:
    """토큰별 도구 호출을 세션 게이트웨이로 연결한다."""
    while isinstance(app, MCPAlias):
        app = app.app
    if not isinstance(app, StreamableHTTPGateway):
        raise TypeError("StreamableHTTPGateway가 필요하다.")
    resolver = SessionResolver(base_gateway, clock)
    for token, manager in app.managers.items():
        _install(manager.app, resolver, token)
    return resolver


def _install(server, resolver: SessionResolver, token: str) -> None:
    async def call_tool(ctx: ServerRequestContext, params: types.CallToolRequestParams) -> types.CallToolResult:
        try:
            bundle = resolver.bundle(ctx, token)
            if params.name in bundle.gateway.external_tools:
                payload = await bundle.dispatch_external(token, params.name, params.arguments)
            else:
                payload = mcp_tools.dispatch(bundle.gateway, token, params.name, params.arguments)
        except AuthenticationError:
            return _result({"error": mcp_tools.AUTH_FAILED}, error=True)
        except mcp_tools.ToolInputError as exc:
            return _result({"error": "invalid_tool_input", "detail": str(exc)}, error=True)
        return _result(payload)

    server.add_request_handler("tools/call", types.CallToolRequestParams, call_tool)


def main(argv: list[str] | None = None) -> int:
    """모듈 도움말을 출력한다."""
    argparse.ArgumentParser(
        prog="python -m deploy.session_isolation",
        description=("빌더 mcp 표면의 MCP 세션마다 게이트웨이와 임시 저장소를 두는 모듈이다. "
                     "BUILDER_SESSION_ISOLATION=0이면 붙이지 않는다."),
    ).parse_args(argv)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
