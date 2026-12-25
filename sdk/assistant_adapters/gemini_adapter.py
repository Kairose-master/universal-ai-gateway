"""Gemini generateContent 함수 호출을 Intent로 바꾼다."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

from .base import BaseAdapter
from .filter import model_json
from .intent import ToolCall
from .session import Turn


class GeminiAdapter(BaseAdapter):
    """`functionCall` 파트를 읽고 `functionResponse` 파트를 만든다."""

    _transport_failure = "Gemini generateContent transport failed"

    def handle(self, message: Mapping[str, Any]) -> list[dict[str, Any]]:
        try:
            return super().handle(message)
        except Exception:
            pass
        raise RuntimeError("Gemini function call handling failed") from None

    def tool_calls(self, message: Mapping[str, Any]) -> list[ToolCall]:
        if "candidates" in message:
            candidates = message["candidates"]
            if not isinstance(candidates, list) or not candidates:
                return []
            candidate = candidates[0]
            if not isinstance(candidate, Mapping):
                return []
            message = candidate.get("content")
        if not isinstance(message, Mapping):
            return []
        parts = message.get("parts")
        if not isinstance(parts, list):
            return []
        return [
            _parse_call(part["functionCall"], index)
            for index, part in enumerate(parts)
            if isinstance(part, Mapping) and "functionCall" in part
        ]

    def render(self, turn: Turn) -> dict[str, Any]:
        try:
            response = {**turn.raw_id, "response": json.loads(model_json(turn.body))}
            return {"role": "user", "parts": [{"functionResponse": response}]}
        except Exception:
            pass
        raise RuntimeError("Gemini function response rendering failed") from None


def _parse_call(item: object, index: int) -> ToolCall:
    fallback_id = f"gemini-part-{index}"
    if not isinstance(item, Mapping):
        return ToolCall(fallback_id, "", {}, {"name": ""}, "schema_violation")

    wire_id = item.get("id")
    name = item.get("name")
    arguments = item.get("args", {})
    valid_id = isinstance(wire_id, str) and bool(wire_id)
    wire_fields = {"name": name if isinstance(name, str) else ""}
    if valid_id:
        wire_fields["id"] = wire_id
    call_id = wire_id if valid_id else fallback_id

    if not wire_fields["name"] or ("id" in item and not valid_id) or not isinstance(arguments, Mapping):
        return ToolCall(call_id, wire_fields["name"], {}, wire_fields, "schema_violation")
    return ToolCall(call_id, name, dict(arguments), wire_fields)
