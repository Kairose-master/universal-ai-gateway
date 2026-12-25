"""MCP 클라이언트 `tools/call` 요청을 Intent로 바꾼다."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .base import BaseAdapter
from .filter import model_json
from .intent import ToolCall
from .session import Turn


class McpAdapter(BaseAdapter):
    """JSON-RPC `tools/call`을 읽고, `result.content` 응답을 만든다."""

    def tool_calls(self, message: Mapping[str, Any] | list[Any]) -> list[ToolCall]:
        return [_parse_request(item) for item in _requests(message)]

    def render(self, turn: Turn) -> dict[str, Any]:
        return {
            "jsonrpc": "2.0",
            "id": turn.call_id if turn.raw_id is None else turn.raw_id,
            "result": {
                "content": [{"type": "text", "text": model_json(turn.body)}],
                "isError": turn.decision == "deny",
            },
        }


def _requests(message: Mapping[str, Any] | list[Any]) -> list[Mapping[str, Any]]:
    if isinstance(message, list):
        return [item for item in message if isinstance(item, Mapping)]
    if not isinstance(message, Mapping):
        return []
    if message.get("method") == "tools/call":
        return [message]
    if "name" in message and "arguments" in message:
        return [message]
    return []


def _parse_request(item: Mapping[str, Any]) -> ToolCall:
    params = item.get("params") if item.get("method") == "tools/call" else item
    if not isinstance(params, Mapping):
        return ToolCall("invalid", "", {}, error="schema_violation")
    name = params.get("name")
    arguments = params.get("arguments", {})
    raw_id = item.get("id")
    call_id = str(raw_id) if raw_id is not None else (name if isinstance(name, str) else "invalid")
    if not isinstance(name, str) or not isinstance(arguments, Mapping):
        return ToolCall(call_id, name if isinstance(name, str) else "", {}, raw_id=raw_id, error="schema_violation")
    return ToolCall(call_id, name, dict(arguments), raw_id=raw_id)
