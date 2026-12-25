"""(속성 ID 없음) LIVE-P607에 연결된 광장 어댑터 꽂기 행렬이다."""

import json

import pytest

from assistant_adapters.plaza_attach import ATTACHABLE, attach_record, propose_for

OWNERS = ("owner-A", "owner-B", "owner-C")
SLOT = "sat-1500"
PROPOSAL_KEYS = frozenset({"adapter", "intent_hash", "owner", "slot", "tool"})
UNKNOWN_CODE = "광장에 연결할 수 없는 어댑터다."
# M9 개인 원문. 반환 기록에 있으면 실패한다.
PRIVATE_TEXTS = (
    "보드게임 동호회 원문-A7f3 목요일 저녁 모임",
    "산책 코스 원문-B9c2 한강 북단 5km",
    "커피 취향 원문-C4d1 산미 강한 원두",
)
SIGNATURE_MARKERS = ("signature_hex", "approval_sig", "signature")
_UNKNOWN_CASES = (
    ("webhook", "webhook"),
    ("missing", "missing"),
    ("OpenAI", "OpenAI"),
    ("", "empty"),
    (None, "none"),
    ("not-in-attachable", "not-in-attachable"),
)


def _unknown_params():
    return tuple(
        pytest.param(name, id=label)
        for name, label in _UNKNOWN_CASES
        if name not in ATTACHABLE
    )


def _pair(owner, adapter):
    return attach_record(owner, adapter), propose_for(owner, adapter, SLOT)


def _blob(record, proposal):
    return json.dumps((record, proposal), sort_keys=True, ensure_ascii=False)


@pytest.mark.parametrize("adapter", ATTACHABLE)
@pytest.mark.parametrize("owner", OWNERS)
def test_live_p607_repeat_same(owner, adapter):
    """LIVE-P607 같은 입력의 두 호출은 같은 JSON 바이트를 낸다."""
    assert _blob(*_pair(owner, adapter)) == _blob(*_pair(owner, adapter))


@pytest.mark.parametrize("adapter", ATTACHABLE)
@pytest.mark.parametrize("owner", OWNERS)
def test_live_p607_record_omits_private_and_signature(owner, adapter):
    """LIVE-P607 연결 기록과 제안 요약에 개인 원문과 서명 표기가 없다."""
    record, proposal = _pair(owner, adapter)
    blob = _blob(record, proposal)
    for text in PRIVATE_TEXTS:
        assert text not in blob
    for marker in SIGNATURE_MARKERS:
        assert marker not in blob


@pytest.mark.parametrize("adapter", _unknown_params())
def test_live_p607_unknown_adapter_same_code(adapter):
    """LIVE-P607 알 수 없는 어댑터의 꽂기와 제안은 같은 오류 코드로 거부된다."""
    with pytest.raises(ValueError) as attach_error:
        attach_record("owner-A", adapter)
    with pytest.raises(ValueError) as proposal_error:
        propose_for("owner-A", adapter, SLOT)
    assert attach_error.value.args == proposal_error.value.args == (UNKNOWN_CODE,)


@pytest.mark.parametrize("adapter", ATTACHABLE)
def test_live_p607_proposal_keys_same(adapter):
    """LIVE-P607 제안의 필수 키 집합은 어댑터마다 같다."""
    observed = {frozenset(propose_for(owner, adapter, SLOT)) for owner in OWNERS}
    assert observed == {PROPOSAL_KEYS}
