"""서명된 REST 웹훅을 게이트웨이 도구 호출로 연결한다."""

from __future__ import annotations

import hashlib
import hmac
import json
from collections.abc import Mapping
from typing import Any

from .base import BaseAdapter
from .filter import model_json
from .intent import ToolCall
from .session import AssistantSession, Turn


class WebhookVerificationError(ValueError):
    """서명 또는 본문 해시 검증 실패."""


class WebhookPayloadError(ValueError):
    """인증된 본문의 JSON 형식 오류."""


class WebhookAdapter(BaseAdapter):
    """`handle(body, headers)`로 UTF-8 JSON 웹훅을 받는다.

    X-Webhook-Signature는 원본 바이트의 HMAC-SHA256 소문자 16진수,
    X-Webhook-Body-SHA256은 원본 바이트의 SHA-256 소문자 16진수다.
    본문은 id, name, arguments 객체를 담은 tool_calls 배열을 가진다.
    """

    def __init__(self, session: AssistantSession, *, secret: bytes) -> None:
        super().__init__(session)
        if not isinstance(secret, bytes) or not secret:
            raise ValueError("webhook signing key must be non-empty bytes")
        self._secret = secret

    def handle(self, body: bytes, headers: Mapping[str, str] | None = None) -> list[dict[str, Any]]:
        calls = self.tool_calls(body, headers)
        return [self.render(self.session.submit_call(call)) for call in calls]

    def tool_calls(self, body: bytes, headers: Mapping[str, str] | None = None) -> list[ToolCall]:
        if not isinstance(body, bytes) or headers is None:
            raise WebhookVerificationError("webhook verification failed")

        signature = hmac.digest(self._secret, body, "sha256").hex()
        digest = hashlib.sha256(body).hexdigest()
        if not (
            _matches_header(headers, "x-webhook-signature", signature)
            and _matches_header(headers, "x-webhook-body-sha256", digest)
        ):
            raise WebhookVerificationError("webhook verification failed")

        try:
            payload = json.loads(body.decode("utf-8"))
        except (ValueError, RecursionError):
            # JSONDecodeError retains the input document.
            payload = None

        calls = payload.get("tool_calls") if isinstance(payload, dict) else None
        if not isinstance(calls, list):
            raise WebhookPayloadError("invalid webhook payload")
        return [_parse_call(item) for item in calls]

    def render(self, turn: Turn) -> dict[str, Any]:
        return {"tool_call_id": turn.call_id, "content": model_json(turn.body)}


def _matches_header(headers: Mapping[str, str], name: str, expected: str) -> bool:
    keys = [key for key in headers if key.lower() == name]
    if len(keys) != 1:
        return False
    value = headers[keys[0]]
    return isinstance(value, str) and value.isascii() and hmac.compare_digest(value, expected)


def _parse_call(item: object) -> ToolCall:
    if not isinstance(item, dict):
        return ToolCall("invalid", "", {}, error="schema_violation")
    call_id = item.get("id")
    if not isinstance(call_id, str) or not call_id:
        return ToolCall("invalid", "", {}, error="schema_violation")
    name = item.get("name")
    arguments = item.get("arguments", {})
    if not isinstance(name, str) or not isinstance(arguments, dict):
        return ToolCall(call_id, "", {}, error="schema_violation")
    return ToolCall(call_id, name, arguments)
