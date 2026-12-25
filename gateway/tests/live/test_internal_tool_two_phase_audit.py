"""N2: 내부 도구의 ok 감사는 효과가 끝난 뒤에만 싱크에 남는다.

gw.calendar.availability는 발송·결제·외부 도구 밖의 내부 도구다.
감사 싱크를 켠 호출에서 효과 시점의 ok는 0건이고, 실패가 끝나면 ok는 0건,
성공이 끝나면 ok는 1건이다.
"""

from __future__ import annotations

import json
import socket
from pathlib import Path

import pytest

from gateway.audit import verify_chain
from gateway.demo import S1_IR, S1_SIG
from gateway.enforce import Gateway
from gateway.jcs import dumps
from gateway.types import DEMO_TOKENS, ReasonCode
from tests.live.test_audit_persist import configure

pytestmark = pytest.mark.skipif(not hasattr(socket, "SO_PEERCRED"), reason="Linux P19 audit sink")

TOOL = "gw.calendar.availability"
TRANSITION = "QA"


def _rows(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line and "checkpoint" not in line]


def _tool_rows(path: Path) -> list[dict]:
    return [row for row in _rows(path)
            if row.get("tool") == TOOL and row.get("transition_id") == TRANSITION]


def _codes(path: Path) -> list[str]:
    return [row["reason_code"] for row in _tool_rows(path)]


def _ready(monkeypatch, tmp_path: Path) -> tuple[Gateway, str, Path]:
    _, path, _, _ = configure(monkeypatch, tmp_path)
    gateway = Gateway("S1", demo_mode=True, sqlite_path=tmp_path / "live.sqlite")
    gateway.load_calendar()
    token = DEMO_TOKENS["owner-A"]
    assert gateway.load_plan(token, S1_IR, S1_SIG).reason is ReasonCode.OK
    return gateway, token, path


def test_n2_internal_tool_failure_leaves_zero_ok(monkeypatch, tmp_path):
    """N2: 내부 도구 효과가 실패하면 감사 싱크의 ok는 0건이다."""
    gateway, token, path = _ready(monkeypatch, tmp_path)
    seen: list[list[str]] = []
    original = gateway._commit_effect

    def fail(call, prepared, cap):
        seen.append(_codes(path))
        if call.tool == TOOL:
            raise RuntimeError("internal effect failed")
        return original(call, prepared, cap)

    monkeypatch.setattr(gateway, "_commit_effect", fail)
    before = gateway.marking
    with pytest.raises(RuntimeError, match="^internal effect failed$"):
        gateway.call(token, TOOL, transition_id=TRANSITION)
    assert seen == [["effect_attempt"]]
    assert _codes(path) == ["effect_attempt", "effect_failed"]
    assert [row["reason_code"] for row in _tool_rows(path)].count("ok") == 0
    assert gateway.marking == before
    assert "owner-A" not in gateway.availability
    assert verify_chain(gateway.audit.records) == gateway.audit.audit_root


def test_n2_internal_tool_success_writes_one_ok_after_effect(monkeypatch, tmp_path):
    """N2: 내부 도구 효과가 성공한 뒤 감사 싱크의 ok는 1건이다."""
    gateway, token, path = _ready(monkeypatch, tmp_path)
    seen: list[list[str]] = []
    original = gateway._commit_effect

    def watch(call, prepared, cap):
        if call.tool == TOOL:
            seen.append(_codes(path))
        return original(call, prepared, cap)

    monkeypatch.setattr(gateway, "_commit_effect", watch)
    out = gateway.call(token, TOOL, transition_id=TRANSITION)
    assert out.reason is ReasonCode.OK
    assert seen == [["effect_attempt"]]
    assert _codes(path) == ["ok"]
    assert "owner-A" in gateway.availability
    recorded = [row["reason_code"] for row in gateway.audit.records
                if row.get("tool") == TOOL and row.get("transition_id") == TRANSITION]
    assert recorded == ["ok"]
    assert verify_chain(gateway.audit.records) == gateway.audit.audit_root
    assert path.read_bytes() == b"".join(dumps(row) + b"\n" for row in gateway.audit.records)


def test_n2_internal_tool_rewind_failure_is_audit_sink_failed(monkeypatch, tmp_path):
    """효과 뒤 되감기 실패는 AUDIT_SINK_FAILED이고, 효과와 멱등 기록은 남는다."""
    gateway, token, path = _ready(monkeypatch, tmp_path)
    original = gateway._commit_effect

    def concurrent_append(call, prepared, cap):
        out = original(call, prepared, cap)
        if call.tool == TOOL:
            with open(path, "ab") as handle:
                handle.write(b'{"concurrent":1}\n')
        return out

    monkeypatch.setattr(gateway, "_commit_effect", concurrent_append)
    before = gateway.marking
    before_entries = len(gateway.approvals.idempotency._entries)
    out = gateway.call(token, TOOL, transition_id=TRANSITION)
    assert out.reason is ReasonCode.AUDIT_SINK_FAILED
    assert gateway.marking != before
    assert "owner-A" in gateway.availability
    assert _codes(path) == ["effect_attempt"]
    entries = gateway.approvals.idempotency._entries
    assert len(entries) == before_entries + 1
    stored = [result for _, result in entries.values() if result.get("schema") == "slots_bool4"]
    assert len(stored) == 1 and "slots" in stored[0]
    recorded = [row["reason_code"] for row in gateway.audit.records
                if row.get("tool") == TOOL and row.get("transition_id") == TRANSITION]
    assert recorded == ["effect_attempt"]
    assert verify_chain(gateway.audit.records) == gateway.audit.audit_root
    vector = gateway.availability["owner-A"]
    again = gateway.call(token, TOOL, transition_id=TRANSITION)
    assert again.reason is ReasonCode.AUDIT_SINK_FAILED
    assert gateway.availability["owner-A"] is vector
    assert _codes(path) == ["effect_attempt"]
    assert len(gateway.approvals.idempotency._entries) == len(entries)
