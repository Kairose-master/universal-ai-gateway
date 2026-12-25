"""OpenAI Chat Completions 함수 호출을 Intent로 바꾼다."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .base import BaseAdapter, decode_arguments
from .filter import model_json
from .intent import ToolCall
from .session import Turn


def assistant_message(payload: Mapping[str, Any]) -> Mapping[str, Any]:
    choices = payload.get("choices")
    if isinstance(choices, list) and choices and isinstance(choices[0], Mapping):
        message = choices[0].get("message")
        if isinstance(message, Mapping):
            return message
    return payload


class OpenAIAdapter(BaseAdapter):
    """함수 호출 `tool_calls`를 읽고, `role=tool` 결과 메시지를 만든다."""

    _transport_failure = "OpenAI transport exchange failed"

    def tool_calls(self, message: Mapping[str, Any]) -> list[ToolCall]:
        message = assistant_message(message)
        raw_calls = message.get("tool_calls") or []
        if not isinstance(raw_calls, list):
            return []
        return [_parse_call(item) for item in raw_calls]

    def render(self, turn: Turn) -> dict[str, Any]:
        return {
            "role": "tool",
            "tool_call_id": turn.call_id,
            "content": model_json(turn.body),
        }


def _parse_call(item: object) -> ToolCall:
    if not isinstance(item, Mapping):
        return ToolCall("invalid", "", {}, error="schema_violation")
    call_id = item.get("id")
    function = item.get("function")
    if not isinstance(call_id, str) or not call_id or not isinstance(function, Mapping):
        return ToolCall(call_id if isinstance(call_id, str) and call_id else "invalid", "", {}, error="schema_violation")
    name = function.get("name")
    if not isinstance(name, str):
        return ToolCall(call_id, "", {}, error="schema_violation")
    try:
        arguments = decode_arguments(function.get("arguments", {}))
    except ValueError:
        return ToolCall(call_id, name, {}, error="schema_violation")
    return ToolCall(call_id, name, arguments)
