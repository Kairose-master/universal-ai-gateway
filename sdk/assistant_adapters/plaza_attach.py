"""광장 시연에서 가짜 전송으로 비서를 연결하고 모임 의도를 만든다."""

from __future__ import annotations

import hashlib
import json
import re

from gateway.types import ConfLevel

from .base import BaseAdapter
from .registry import get_adapter
from .session import AssistantSession, ScriptedGateway
from .transport import FakeTransport, Transport

_OWNERS = ("owner-A", "owner-B", "owner-C")
_ADAPTERS = {
    name: get_adapter(name) for name in ("anthropic", "gemini", "mcp", "openai")
}
ATTACHABLE = tuple(sorted(_ADAPTERS))

_TOOL = "mesh.meetup.propose"
_CALL_ID = "plaza-propose"
_SLOT_RE = re.compile(r"[a-z0-9][a-z0-9-]{0,56}")


def _create(owner: str, adapter: str, response: dict, *, transport: Transport | None = None) -> tuple[BaseAdapter, ScriptedGateway]:
    if owner not in _OWNERS:
        raise ValueError("광장에 등록된 주인이 아니다.")
    if adapter not in ATTACHABLE:
        raise ValueError("광장에 연결할 수 없는 어댑터다.")
    port = ScriptedGateway.pending(owner, "")
    session = AssistantSession(port, clearance=ConfLevel.L1_TEAM)
    selected = FakeTransport(response) if transport is None else transport
    return _ADAPTERS[adapter](session, selected), port


def attach_record(owner: str, adapter: str) -> dict:
    """연결 메타데이터와 그 정렬 JSON의 SHA-256을 반환한다."""
    instance, _ = _create(owner, adapter, {})
    record = {"owner": owner, "adapter": adapter, "adapter_class": type(instance).__name__}
    digest = hashlib.sha256(json.dumps(record, sort_keys=True).encode("utf-8")).hexdigest()
    return {**record, "attach_hash": digest}


def propose_for(owner: str, adapter: str, slot: str) -> dict:
    """가짜 전송으로 만든 서명 전 SDK 의도의 요약을 반환한다."""
    if not isinstance(slot, str) or not _SLOT_RE.fullmatch(slot):
        raise ValueError("모임 슬롯의 형식이 올바르지 않다.")
    arguments = {"args": {"slot": slot}}
    response = {
        "anthropic": {"content": [{
            "type": "tool_use", "id": _CALL_ID, "name": _TOOL, "input": arguments,
        }]},
        "gemini": {"parts": [{"functionCall": {
            "id": _CALL_ID, "name": _TOOL, "args": arguments,
        }}]},
        "mcp": {
            "jsonrpc": "2.0", "id": _CALL_ID, "method": "tools/call",
            "params": {"name": _TOOL, "arguments": arguments},
        },
        "openai": {"tool_calls": [{
            "id": _CALL_ID, "type": "function",
            "function": {"name": _TOOL, "arguments": json.dumps(arguments, sort_keys=True)},
        }]},
    }
    instance, port = _create(owner, adapter, response.get(adapter, {}) if isinstance(adapter, str) else {})
    instance.run({})
    proposal, = port.submissions
    return {
        "owner": proposal.intent.owner_id,
        "adapter": adapter,
        "slot": proposal.arguments["slot"],
        "tool": proposal.tool,
        "intent_hash": proposal.digest,
    }
