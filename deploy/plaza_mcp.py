"""하네스 광장 실행을 빌더의 MCP 도구로 제공한다."""

import json
import os
import re
from contextlib import AsyncExitStack
from hmac import compare_digest
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock

import anyio
import mcp_types as types
from jsonschema import Draft202012Validator
from mcp.server import Server
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from starlette.responses import JSONResponse

from adapters.mcp_server import _result, bearer_token
from mesh.scenarios.m9_plaza import NODE_ORDER, OWNERS, verify_nodes
from sdk.assistant_adapters.plaza_attach import ATTACHABLE
from web.harness.api import RunStore

TOKEN_ENV = "BUILDER_PLAZA_TOKENS"
_BEARER = re.compile(r"[A-Za-z0-9._~+/-]+=*")


def _unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def _load_tokens() -> dict[str, str]:
    source = os.environ.get(TOKEN_ENV, "").strip()
    try:
        if source and not source.startswith("{"):
            source = Path(source).read_text(encoding="utf-8")
        table = json.loads(source, object_pairs_hook=_unique_object)
        if (
            isinstance(table, dict)
            and table.keys() == set(OWNERS)
            and all(isinstance(token, str) and _BEARER.fullmatch(token) for token in table.values())
            and len(set(table.values())) == len(OWNERS)
        ):
            return table
    except (OSError, ValueError, RecursionError):
        pass
    raise SystemExit(f"{TOKEN_ENV}에 주인 A·B·C의 서로 다른 Bearer 토큰을 설정해야 한다.")


_OWNER = {
    "type": "string", "enum": list(OWNERS),
    "description": "요청에 사용한 Bearer 토큰에 해당하는 주인 식별자다.",
}
_ADAPTER = {
    "type": "string", "enum": list(ATTACHABLE),
    "description": "실행을 시작하기 전에 자신의 비서에 꽂을 어댑터 이름이다.",
}


def _tool(name, description, **properties):
    return types.Tool(name=name, description=description, input_schema={
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    })


_TOOLS = [
    _tool("plaza_state", "현재 광장 상태와 다음 단계 및 확인 대기 주인을 먼저 조회한다."),
    _tool("plaza_attach", "광장을 진행하기 전에 자기 주인의 비서 어댑터를 꽂는다.",
          owner=_OWNER, adapter=_ADAPTER),
    _tool("plaza_advance", "세 주인이 어댑터를 꽂은 뒤 다음 주인 확인 지점이나 실행 완료까지 진행한다."),
    _tool("plaza_confirm", "현재 단계에서 자신의 주인 확인이 대기 중일 때 확인한다.", owner=_OWNER),
    _tool("plaza_audit", "진행 중 또는 완료 후 감사 행과 노드별 체인 검증 결과를 조회한다."),
    _tool("plaza_reset", "세 주인이 공유하는 실행을 초기화하고 시드 42로 처음부터 시작한다."),
]
_VALIDATORS = {tool.name: Draft202012Validator(tool.input_schema) for tool in _TOOLS}


class PlazaMCP:
    def __init__(self, *, stateless: bool = False) -> None:
        self._tokens = _load_tokens()
        self._lock = Lock()
        self._store: RunStore
        self._managers = {
            owner: StreamableHTTPSessionManager(
                self._build_server(owner), stateless=stateless, json_response=stateless,
            )
            for owner in OWNERS
        }

    def _build_server(self, owner: str) -> Server:
        async def list_tools(_ctx, _params):
            return types.ListToolsResult(tools=_TOOLS)

        async def call_tool(_ctx, params):
            validator = _VALIDATORS.get(params.name)
            arguments = params.arguments if params.arguments is not None else {}
            if validator is None or not validator.is_valid(arguments):
                return _result({"error": "invalid_tool_input"}, error=True)
            result = await anyio.to_thread.run_sync(self._call, owner, params.name, arguments)
            return _result(result, error=result.get("ok") is False or "error" in result)

        return Server("harness-plaza", on_list_tools=list_tools, on_call_tool=call_tool)

    def _call(self, owner: str, name: str, arguments: dict) -> dict:
        if "owner" in arguments and arguments["owner"] != owner:
            reason = "not_your_confirmation" if name == "plaza_confirm" else "not_your_attachment"
            return {"ok": False, "reason": reason}
        with self._lock:
            if name == "plaza_attach":
                try:
                    return self._store.attach(owner, arguments["adapter"])
                except ValueError:
                    return {"error": "invalid_input"}
            if name == "plaza_confirm":
                return self._store.confirm(owner)
            if name == "plaza_audit":
                return {
                    "rows": self._store.audit_rows(),
                    "summary": self._store.audit_summary(),
                    "verification": verify_nodes(self._store._run.audit_dir(), NODE_ORDER),
                }
            operation = {
                "plaza_state": self._store.state,
                "plaza_advance": self._store.advance,
                "plaza_reset": self._store.reset,
            }[name]
            return operation()

    async def _lifespan(self, receive, send):
        await receive()
        with TemporaryDirectory(prefix="builder-plaza-mcp-") as workdir:
            self._store = RunStore(Path(workdir))
            try:
                async with AsyncExitStack() as stack:
                    for manager in self._managers.values():
                        await stack.enter_async_context(manager.run())
                    await send({"type": "lifespan.startup.complete"})
                    await receive()
            finally:
                await anyio.to_thread.run_sync(self._store._run.close)
        await send({"type": "lifespan.shutdown.complete"})

    async def __call__(self, scope, receive, send):
        if scope["type"] == "lifespan":
            await self._lifespan(receive, send)
            return
        if scope["path"] == "/health" and scope["method"] == "GET":
            await JSONResponse({"ok": True})(scope, receive, send)
            return
        if scope["path"] != "/mcp":
            await JSONResponse({"error": "not_found"}, status_code=404)(scope, receive, send)
            return

        authorization = [header for header in scope["headers"] if header[0].lower() == b"authorization"]
        token = bearer_token(scope) if len(authorization) == 1 else None
        owner = None
        if token is not None and token.isascii():
            for candidate, expected in self._tokens.items():
                if compare_digest(token, expected):
                    owner = candidate
        if owner is None:
            await JSONResponse(
                {"jsonrpc": "2.0", "id": None,
                 "error": {"code": -32001, "message": "authentication_failed"}},
                status_code=401, headers={"WWW-Authenticate": "Bearer"},
            )(scope, receive, send)
            return

        headers = [(key, value) for key, value in scope["headers"] if key.lower() != b"authorization"]
        await self._managers[owner].handle_request({**scope, "headers": headers}, receive, send)


if __name__ == "__main__":
    from argparse import ArgumentParser

    parser = ArgumentParser(
        usage="BUILDER_SURFACE=plaza python -m deploy.builder_app",
        description="광장 MCP는 빌더 진입점에서 기동한다. 환경 변수는 deploy/BUILDER.md에 있다.",
    )
    parser.parse_args()
    parser.print_help()
