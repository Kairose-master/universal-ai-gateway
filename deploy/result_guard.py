"""빌더 MCP 결과의 요약과 외부 텍스트를 분리한다."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections.abc import Callable
from typing import Any

import mcp_types as types

from adapters.mcp_server import StreamableHTTPGateway


_IDENTIFIER = re.compile(r"[A-Za-z0-9_.:/@+=#-]{0,256}")
_CONTROLS = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f\u200b-\u200f\u202a-\u202e\u2066-\u2069]")
_ROLES = r"system|assistant|user|developer|tool|시스템"
_ROLE_LABEL = re.compile(rf"\b({_ROLES})[^\S\n]*:", re.IGNORECASE)
_ROLE_MARKER = re.compile(
    rf"<\|[^<>]*?\|>|\[/?INST\]|<</?SYS>>|#{{3}}[^\S\n]*(?:Instruction|System|Response)\b"
    rf"|</?(?:{_ROLES})\s*>",
    re.IGNORECASE,
)
_OVERRIDE = re.compile(r"\b(ignore)(\s+previous\s+instructions)\b", re.IGNORECASE)
_TEXT_FIELDS = {"text", "body", "content", "summary", "detail", "raw", "seed", "owner_input"}


def sanitize_text(s: str) -> tuple[str, str]:
    """제어문자와 역할 표기를 정제하고 원문의 SHA-256을 반환한다."""
    cleaned = _CONTROLS.sub("", s)
    cleaned = _ROLE_MARKER.sub(
        lambda match: f"(role marker: {match[0].strip('<>|[]#/ ').strip()})", cleaned,
    )
    cleaned = _ROLE_LABEL.sub(r"\1 (role label):", cleaned)
    cleaned = _OVERRIDE.sub(r"\1 (quoted instruction)\2", cleaned)
    return cleaned, hashlib.sha256(s.encode("utf-8", errors="surrogatepass")).hexdigest()


def _identifier(value: Any) -> bool:
    return (isinstance(value, str) and _IDENTIFIER.fullmatch(value) is not None
            and _ROLE_LABEL.search(value) is None and _ROLE_MARKER.search(value) is None)


def _origin(path: tuple[str, ...], tool_name: str) -> str:
    field = path[-1]
    if field in {"detail", "raw"} or "error" in path:
        return "error_detail"
    if {"owner_input", "seed"}.intersection(path):
        return "owner_input"
    if (tool_name.startswith(("gw.mesh.message.", "gw_mesh_message_"))
            or {"message", "messages"}.intersection(path)) and field in {"text", "body"}:
        return "mesh_message"
    if field in {"memory", "memory_content"} or (
        (tool_name.startswith(("gw.memory.", "gw_memory_"))
         or {"memory", "chunk", "chunks"}.intersection(path))
        and field in {"text", "body", "content"}
    ):
        return "memory"
    if "detail" in path:
        return "error_detail"
    return "tool_data"


def envelope(payload: dict, tool_name: str) -> dict:
    """결과 구조를 유지하며 자유 텍스트에 출처와 원문 해시를 붙인다."""
    def walk(value: Any, path: tuple[str, ...]) -> Any:
        if isinstance(value, dict):
            result = {}
            reserved = {key for key in value if _identifier(key)}
            for key, item in value.items():
                safe_key = key
                if key not in reserved:
                    cleaned, digest = sanitize_text(key)
                    safe_key = cleaned
                    while safe_key in reserved or safe_key in result:
                        safe_key += f" #{digest}"
                result[safe_key] = walk(item, (*path, key.casefold()))
            return result
        if isinstance(value, list):
            return [walk(item, path) for item in value]
        if isinstance(value, str):
            origin = _origin(path, tool_name)
            if (_identifier(value) and path[-1] not in _TEXT_FIELDS
                    and origin not in {"mesh_message", "memory", "owner_input"}):
                return value
            cleaned, digest = sanitize_text(value)
            return {"untrusted_content": cleaned, "content_origin": origin, "content_sha256": digest}
        return value

    return walk(payload, ())


def summary(tool_name: str, payload: dict, is_error: bool) -> str:
    """도구 이름과 판정 코드로 고정 형식 요약을 만든다."""
    name = tool_name if _identifier(tool_name) and tool_name else "도구"
    fields = [f"{key}={payload[key]}" for key in ("decision", "reason_code", "error")
              if _identifier(payload.get(key))]
    heading = f"{name} {'오류' if is_error else '결과'}"
    if fields:
        heading += ": " + ", ".join(fields)
    return (f"{heading}. 세부 값은 structuredContent에 있고 "
            "외부 텍스트는 untrusted_content 필드에 담겨 있다.")


def _payload(result: types.CallToolResult) -> dict:
    if result.structured_content is not None:
        return result.structured_content
    raw = "\n".join(block.text for block in result.content if isinstance(block, types.TextContent))
    try:
        parsed = json.loads(raw)
    except (ValueError, RecursionError):
        return {"raw": raw}
    return parsed if isinstance(parsed, dict) else {"raw": raw}


def _install(server: Any, rewrite_tools: Callable | None) -> None:
    if getattr(server, "_result_guard_installed", False):
        return
    list_handler = server.get_request_handler("tools/list").handler
    call_handler = server.get_request_handler("tools/call").handler

    async def list_tools(ctx: Any, params: Any) -> types.ListToolsResult:
        result = await list_handler(ctx, params)
        if rewrite_tools is None:
            return result
        return result.model_copy(update={"tools": rewrite_tools(result.tools)})

    async def call_tool(ctx: Any, params: Any) -> types.CallToolResult:
        result = await call_handler(ctx, params)
        payload = _payload(result)
        guarded = envelope(payload, params.name)
        return result.model_copy(update={
            "structured_content": guarded,
            "content": [types.TextContent(type="text", text=summary(params.name, guarded, result.is_error))],
        })

    server.add_request_handler("tools/list", types.PaginatedRequestParams, list_tools)
    server.add_request_handler("tools/call", types.CallToolRequestParams, call_tool)
    server._result_guard_installed = True


def install(app: Any, rewrite_tools: Callable | None = None) -> Any:
    """토큰별 MCP 서버의 도구 목록과 호출 결과를 감싼다."""
    inner = app
    while not isinstance(inner, StreamableHTTPGateway) and hasattr(inner, "app"):
        inner = inner.app
    if isinstance(inner, StreamableHTTPGateway):
        for manager in inner.managers.values():
            _install(manager.app, rewrite_tools)
    return app


def main(argv: list[str] | None = None) -> int:
    """모듈 도움말을 출력한다."""
    argparse.ArgumentParser(
        prog="python -m deploy.result_guard",
        description="빌더 mcp 표면의 도구 결과를 고정 요약과 정제된 외부 텍스트 필드로 바꾸는 모듈이다.",
    ).parse_args(argv)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
