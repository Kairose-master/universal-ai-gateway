"""Anthropic Messages 도구 사용 블록을 Intent로 바꾼다."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .base import BaseAdapter
from .filter import model_json
from .intent import ToolCall
from .session import Turn


class AnthropicAdapter(BaseAdapter):
    """`tool_use` 블록을 읽고, `tool_result` 블록을 만든다."""

    _transport_failure = "Anthropic Messages transport failed"

    def handle(self, message: Mapping[str, Any]) -> list[dict[str, Any]]:
        try:
            return super().handle(message)
        except Exception:
            pass
        raise RuntimeError("Anthropic tool use handling failed") from None

    def tool_calls(self, message: Mapping[str, Any]) -> list[ToolCall]:
        content = message.get("content")
        if isinstance(content, str):
            return []
        if not isinstance(content, list):
            return []
        return [_parse_block(block) for block in content if _is_tool_use(block)]

    def render(self, turn: Turn) -> dict[str, Any]:
        try:
            return {
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": turn.call_id,
                        "content": model_json(turn.body),
                        "is_error": turn.decision == "deny",
                    }
                ],
            }
        except Exception:
            pass
        raise RuntimeError("Anthropic tool result rendering failed") from None


def _is_tool_use(block: object) -> bool:
    return isinstance(block, Mapping) and block.get("type") == "tool_use"


def _parse_block(block: Mapping[str, Any]) -> ToolCall:
    call_id = block.get("id")
    name = block.get("name")
    if not isinstance(call_id, str) or not call_id or not isinstance(name, str):
        text_id = call_id if isinstance(call_id, str) and call_id else "invalid"
        return ToolCall(text_id, name if isinstance(name, str) else "", {}, error="schema_violation")
    raw_input = block.get("input", {})
    if not isinstance(raw_input, Mapping):
        return ToolCall(call_id, name, {}, error="schema_violation")
    return ToolCall(call_id, name, dict(raw_input))
