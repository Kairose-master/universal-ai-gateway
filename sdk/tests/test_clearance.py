"""높은 등급 본문은 낮은 허가 범위의 모델 메시지에 들어가지 않는다."""

import json

from assistant_adapters import (
    AnthropicAdapter,
    AssistantSession,
    McpAdapter,
    OpenAIAdapter,
    ScriptedGateway,
    ToolCall,
)
from gateway.enforce import Outcome
from gateway.types import ConfLevel, ReasonCode

SECRET = "병원 예약 14:10"
PLAN = "sha256:" + "ef" * 32


def _outcome() -> Outcome:
    data = {
        "title": SECRET,
        "session_taint": {"conf": "L3_PRIVATE", "integ": "HIGH"},
        "envelope": [
            {"id": "agenda", "conf": "L1_TEAM", "integ": "HIGH", "body": "회의 안건"},
            {"id": "private", "conf": "L3_PRIVATE", "integ": "HIGH", "body": SECRET},
        ],
    }
    record = {
        "session_taint": {"conf": "L3_PRIVATE", "integ": "HIGH"},
        "labels": {"conf": "L3_PRIVATE", "integ": "HIGH"},
        "decision": "allow",
        "reason_code": "ok",
    }
    return Outcome(ReasonCode.OK, "0x0001", data, record)


def _render(clearance: ConfLevel) -> list[str]:
    gateway = ScriptedGateway("owner-A", PLAN, _outcome())
    session = AssistantSession(gateway, clearance=clearance)
    call = ToolCall("read-1", "gw.memory.read", {"transition_id": "R", "args": {"doc": "doc-1"}})
    turn = session.submit_call(call)
    encoded = []
    for adapter in (OpenAIAdapter(session), AnthropicAdapter(session), McpAdapter(session)):
        encoded.append(json.dumps(adapter.render(turn), ensure_ascii=False))
    return encoded


def test_l1_response_omits_l3_payload() -> None:
    for message in _render(ConfLevel.L1_TEAM):
        assert SECRET not in message
        assert "병원" not in message
        assert "session_taint" not in message
        assert "L3_PRIVATE" not in message
        assert "회의 안건" not in message
        assert "no_read_up" in message


def test_l3_response_keeps_payload_and_drops_taint() -> None:
    for message in _render(ConfLevel.L3_PRIVATE):
        assert SECRET in message
        assert "회의 안건" in message
        assert "session_taint" not in message


def test_mixed_envelope_keeps_l1_section_only() -> None:
    data = {
        "envelope": [
            {"id": "agenda", "conf": "L1_TEAM", "integ": "HIGH", "body": "회의 안건"},
            {"id": "private", "conf": "L3_PRIVATE", "integ": "HIGH", "body": SECRET},
        ]
    }
    record = {"labels": {"conf": "L1_TEAM", "integ": "HIGH"}}
    gateway = ScriptedGateway("owner-A", PLAN, Outcome(ReasonCode.OK, "0x0001", data, record))
    session = AssistantSession(gateway, clearance=ConfLevel.L1_TEAM)
    turn = session.submit_call(ToolCall("mix", "gw.memory.read", {"args": {"doc": "doc-1"}}))
    message = json.dumps(OpenAIAdapter(session).render(turn), ensure_ascii=False)
    assert "회의 안건" in message
    assert SECRET not in message
    assert "L3_PRIVATE" not in message
