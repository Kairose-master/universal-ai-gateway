"""LIVE-P572 광장 연결과 모임 의도의 재현성을 확인한다."""

import hashlib
import json

import pytest

from assistant_adapters.gemini_adapter import GeminiAdapter
from assistant_adapters.intent import ToolCall, propose_intent
from assistant_adapters.plaza_attach import ATTACHABLE, attach_record, propose_for
from assistant_adapters.registry import get_adapter

OWNERS = ("owner-A", "owner-B", "owner-C")
SLOT = "sat-1500"
KEY_ENV = (
    "ANTHROPIC_API_KEY",
    "GATEWAY_CONNECTION_TOKEN",
    "GEMINI_API_KEY",
    "GOOGLE_API_KEY",
    "OPENAI_API_KEY",
)


def test_live_p572_attachable_matches_registry():
    assert ATTACHABLE == ("anthropic", "gemini", "mcp", "openai")
    assert get_adapter("gemini") is GeminiAdapter
    for name in ATTACHABLE:
        assert attach_record("owner-A", name)["adapter_class"] == get_adapter(name).__name__


@pytest.mark.parametrize("owner", OWNERS)
@pytest.mark.parametrize("adapter", ATTACHABLE)
def test_live_p572_deterministic_without_credentials(owner, adapter, monkeypatch, capsys, caplog):
    def run():
        return attach_record(owner, adapter), propose_for(owner, adapter, SLOT)

    for name in KEY_ENV:
        monkeypatch.delenv(name, raising=False)
    record, proposal = run()
    reference = json.dumps((record, proposal), sort_keys=True)
    assert json.dumps(run(), sort_keys=True) == reference

    sentinels = {name: f"synthetic-live-p572-{index}" for index, name in enumerate(KEY_ENV)}
    for name, value in sentinels.items():
        monkeypatch.setenv(name, value)
    assert json.dumps(run(), sort_keys=True) == reference

    fields = {"owner": owner, "adapter": adapter, "adapter_class": get_adapter(adapter).__name__}
    attach_hash = hashlib.sha256(json.dumps(fields, sort_keys=True).encode("utf-8")).hexdigest()
    assert record == {**fields, "attach_hash": attach_hash}

    tool = "mesh.meetup.propose"
    expected = propose_intent(
        call=ToolCall("expected", tool, {"args": {"slot": SLOT}}),
        owner_id=owner,
        ir_hash="",
    )
    assert proposal == {
        "owner": owner, "adapter": adapter, "slot": SLOT,
        "tool": tool, "intent_hash": expected.digest,
    }
    captured = capsys.readouterr()
    for value in sentinels.values():
        assert all(value not in output for output in (reference, captured.out, captured.err, caplog.text))


@pytest.mark.parametrize(
    ("owner", "adapter", "reason"),
    [
        ("owner-D", "openai", "광장에 등록된 주인이 아니다."),
        ("owner-A", "missing", "광장에 연결할 수 없는 어댑터다."),
        ("owner-A", "webhook", "광장에 연결할 수 없는 어댑터다."),
        ("owner-A", None, "광장에 연결할 수 없는 어댑터다."),
    ],
)
def test_live_p572_rejects_invalid_connection(owner, adapter, reason):
    with pytest.raises(ValueError) as attach_error:
        attach_record(owner, adapter)
    with pytest.raises(ValueError) as proposal_error:
        propose_for(owner, adapter, SLOT)
    assert str(attach_error.value) == str(proposal_error.value) == reason


@pytest.mark.parametrize("slot", ["", "SAT-1500", "sat_1500", "sat-1500\n", "a" * 58, None])
def test_live_p572_rejects_invalid_slot(slot):
    with pytest.raises(ValueError) as error:
        propose_for("owner-A", "openai", slot)
    assert str(error.value) == "모임 슬롯의 형식이 올바르지 않다."
