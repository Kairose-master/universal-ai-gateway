"""Translate MCP names at the HTTP boundary while retaining gateway tool IDs."""

import json
from collections.abc import Callable
from typing import Any

from starlette.types import ASGIApp, Message, Receive, Scope, Send


def rewrite_json(body: bytes, rewrite: Callable[[dict[str, Any]], bool]) -> bytes:
    try:
        payload = json.loads(body)
    except (ValueError, RecursionError):
        return body
    changed = False
    for item in payload if isinstance(payload, list) else [payload]:
        if isinstance(item, dict) and item.get("jsonrpc") == "2.0":
            changed = rewrite(item) or changed
    return json.dumps(payload, separators=(",", ":")).encode() if changed else body


class MCPAlias:
    def __init__(self, app: ASGIApp, server_name: str, tool_names: list[str]) -> None:
        self.app = app
        self.server_name = server_name
        self.aliases = {name: name.replace(".", "_") for name in tool_names}
        self.originals: dict[str, str] = {}
        for name, alias in self.aliases.items():
            if alias in self.originals:
                raise SystemExit(f"MCP tool alias collision: {self.originals[alias]} and {name} -> {alias}")
            self.originals[alias] = name

    def _request(self, payload: dict[str, Any]) -> bool:
        params = payload.get("params")
        if payload.get("method") == "tools/call" and isinstance(params, dict):
            name = params.get("name")
            if isinstance(name, str) and name in self.originals and self.originals[name] != name:
                params["name"] = self.originals[name]
                return True
        return False

    def _response(self, payload: dict[str, Any]) -> bool:
        result = payload.get("result")
        if not isinstance(result, dict):
            return False
        changed = False
        server = result.get("serverInfo")
        if self.server_name and isinstance(server, dict) and "name" in server:
            server["name"] = self.server_name
            changed = True
        tools = result.get("tools")
        if self.aliases and isinstance(tools, list):
            for tool in tools:
                name = tool.get("name") if isinstance(tool, dict) else None
                if isinstance(name, str) and name in self.aliases and self.aliases[name] != name:
                    tool["name"] = self.aliases[name]
                    changed = True
        return changed

    def _sse_line(self, line: bytes) -> bytes:
        if not line.startswith(b"data:"):
            return line
        body = line[5:]
        return b"data:" + rewrite_json(body, self._response) if body else line

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"] != "/mcp":
            await self.app(scope, receive, send)
            return

        if scope["method"] == "POST" and self.originals:
            # BuilderApp has already read the complete request under its body limit.
            message = await receive()
            body = message.get("body", b"")
            rewritten = rewrite_json(body, self._request)
            queued = message
            if rewritten != body:
                queued = {**message, "body": rewritten}
                headers = [(k, v) for k, v in scope["headers"] if k.lower() != b"content-length"]
                scope = {**scope, "headers": [*headers, (b"content-length", str(len(rewritten)).encode())]}

            async def replay() -> Message:
                nonlocal queued
                if queued is not None:
                    first, queued = queued, None
                    return first
                return await receive()
        else:
            replay = receive

        start: Message | None = None
        media_type = b""
        pending = b""

        async def transform(message: Message) -> None:
            nonlocal start, media_type, pending
            if message["type"] == "http.response.start":
                media_type = next(
                    (v.split(b";", 1)[0].strip().lower() for k, v in message.get("headers", [])
                     if k.lower() == b"content-type"), b""
                )
                if media_type == b"application/json":
                    start = message
                    return
                if media_type == b"text/event-stream":
                    message = {**message, "headers": [
                        (k, v) for k, v in message["headers"] if k.lower() != b"content-length"
                    ]}
            elif message["type"] == "http.response.body":
                body = pending + message.get("body", b"")
                more = message.get("more_body", False)
                if start is not None:
                    if more:
                        pending = body
                        return
                    rewritten = rewrite_json(body, self._response)
                    if rewritten != body:
                        headers = [(k, v) for k, v in start.get("headers", []) if k.lower() != b"content-length"]
                        start = {**start, "headers": [*headers, (b"content-length", str(len(rewritten)).encode())]}
                    await send(start)
                    start = None
                    message = {**message, "body": rewritten}
                elif media_type == b"text/event-stream":
                    lines = body.split(b"\n")
                    pending = lines.pop() if more else b""
                    rewritten_lines = []
                    for line in lines:
                        data = line.removesuffix(b"\r")
                        rewritten_lines.append(self._sse_line(data) + line[len(data):])
                    rewritten = b"\n".join(rewritten_lines)
                    if more and lines:
                        rewritten += b"\n"
                    message = {**message, "body": rewritten}
            await send(message)

        await self.app(scope, replay, transform)
