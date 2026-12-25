"""C16 기밀 장부 대조의 LIVE-P97을 검증한다.

고정 키·고정 시각·봉투마다 다른 고정 nonce를 쓰는 C16 환경을 그대로 쓴다.
"""

from __future__ import annotations

import base64
import json
from copy import deepcopy

import pytest

from gateway.orchestrator import AssistantRequest, InputItem
from gateway.types import DEMO_TOKENS, ReasonCode as R

from .test_c16_orchestrator import (
    OTOK, REQ_A, REQ_B, SECRET_B, _c16_env, _connector_calls, _propose, spies, start,
)


_SHORT = "oak"
_BOUNDARY = "oakw"
_LONG = "room-of-B-only"
_BASE64_SECRET = "payee>B"
_SPLIT_NUMBER = 80426
_SHORT_NUMBER = 73


@pytest.fixture(autouse=True)
def _ledger_env(_c16_env):
    """C16 오케스트레이터 시험과 같은 고정 시각·키·SQLite 환경을 쓴다."""
    return _c16_env


def _submit_name(gw, name: str):
    proposal = _propose(gw)
    proposal["ir"]["process"]["name"] = name
    return gw.submit(OTOK, proposal)


def _base64_names(secret: str) -> list[str]:
    raw = secret.encode("utf-8")
    names: list[str] = []
    for encoded in (base64.b64encode(raw), base64.urlsafe_b64encode(raw)):
        text = encoded.decode("ascii")
        names.append(text)
        stripped = text.rstrip("=")
        if stripped != text:
            names.append(stripped)
    return list(dict.fromkeys(names))


def _assert_quiet(gw, spies):
    assert gw.ir is None and gw.machine is None
    assert spies == {"dispatch": 0, "fire": 0, "commit": 0}
    assert _connector_calls(gw) == {"payment": 0, "message": 0, "calendar": 0, "form": 0}


@pytest.mark.parametrize("name", ["oakwood", "xoaky"], ids=["word", "glued"])
def test_live_p97_short_value_skips_unrelated_substring(start, spies, name):
    """LIVE-P97: 길이 4 미만의 장부 값이 더 긴 무관 문자열 안에만 있으면 제출 이유는 ok다."""
    gw = start("p97-short-allow")
    gw.register_confidential("owner-B", "L3_PRIVATE", _SHORT)
    assert _submit_name(gw, name).reason is R.OK
    assert len(gw._proposals) == 1  # noqa: SLF001
    _assert_quiet(gw, spies)


@pytest.mark.parametrize("name", ["oak", "batch oak local", "pre-oak", "(oak)"],
                         ids=["field", "token", "hyphen-token", "wrapped-token"])
def test_live_p97_short_value_hits_standalone_token(start, spies, name):
    """LIVE-P97: 짧은 장부 값이 필드 전체이거나 독립 토큰이면 no_write_down이고 제안 저장은 0건이다."""
    gw = start("p97-short-token")
    gw.register_confidential("owner-B", "L3_PRIVATE", _SHORT)
    assert _submit_name(gw, name).reason is R.NO_WRITE_DOWN
    assert len(gw._proposals) == 0  # noqa: SLF001
    _assert_quiet(gw, spies)


@pytest.mark.parametrize(("ledger", "name"), [
    (_BOUNDARY, "oakwood"),
    (_LONG, "mock-room-of-B-only"),
], ids=["boundary-substring", "long-substring"])
def test_live_p97_long_value_hits_substring(start, spies, ledger, name):
    """LIVE-P97: 길이 4 이상인 장부 값의 부분 문자열은 no_write_down으로 남는다."""
    gw = start("p97-long")
    gw.register_confidential("owner-B", "L2_ACQUAINTANCE", ledger)
    if ledger == _LONG:
        proposal = _propose(gw)
        embedded = deepcopy(proposal)
        next(node for node in embedded["ir"]["nodes"] if node["id"] == "MSG")["args"]["recipient"] = name
        outcome = gw.submit(OTOK, embedded)
    else:
        outcome = _submit_name(gw, name)
    assert outcome.reason is R.NO_WRITE_DOWN
    assert len(gw._proposals) == 0  # noqa: SLF001
    _assert_quiet(gw, spies)


@pytest.mark.parametrize("name", _base64_names(_BASE64_SECRET),
                         ids=["std", "std-unpadded", "urlsafe", "urlsafe-unpadded"])
def test_live_p97_base64_value_hits(start, spies, name):
    """LIVE-P97: 장부 값의 base64가 제안 원자이거나 그 안에 있으면 no_write_down이다."""
    gw = start("p97-b64")
    gw.register_confidential("owner-B", "L3_PRIVATE", _BASE64_SECRET)
    assert _BASE64_SECRET not in name
    assert _submit_name(gw, name).reason is R.NO_WRITE_DOWN
    assert _submit_name(gw, f"code {name} end").reason is R.NO_WRITE_DOWN
    assert len(gw._proposals) == 0  # noqa: SLF001
    _assert_quiet(gw, spies)


@pytest.mark.parametrize(("ledger", "name"), [
    (_SPLIT_NUMBER, "batch 80 / 42 / 6"),
    ("407", "batch 4-0.7"),
    (_SHORT_NUMBER, "batch 7 / 3"),
    (_SHORT_NUMBER, "73"),
], ids=["long-split", "dotted-split", "short-split", "short-field"])
def test_live_p97_numeric_split_hits(start, spies, ledger, name):
    """LIVE-P97: 장부 숫자의 자릿수 조각 나열 또는 그 숫자 필드는 no_write_down이다."""
    gw = start("p97-digits")
    gw.register_confidential("owner-B", "L3_PRIVATE", ledger)
    assert _submit_name(gw, name).reason is R.NO_WRITE_DOWN
    assert len(gw._proposals) == 0  # noqa: SLF001
    _assert_quiet(gw, spies)


@pytest.mark.parametrize("name", ["batch 1739", "batch 42 / 80 / 6"],
                         ids=["short-digit-substring", "reordered-split"])
def test_live_p97_unrelated_digits_stay_allowed(start, spies, name):
    """LIVE-P97: 짧은 숫자의 우연한 부분 문자열과 순서가 다른 조각 나열의 제출 이유는 ok다."""
    gw = start("p97-digits-allow")
    ledger = _SHORT_NUMBER if name == "batch 1739" else _SPLIT_NUMBER
    gw.register_confidential("owner-B", "L3_PRIVATE", ledger)
    assert _submit_name(gw, name).reason is R.OK
    assert len(gw._proposals) == 1  # noqa: SLF001
    _assert_quiet(gw, spies)


def test_live_p97_existing_confidential_cases_rejected(start, spies):
    """LIVE-P97: L2·L3·미확인 입력 묶음은 no_read_up이고, 장부 값을 담은 제안은 no_write_down이며 저장·실행은 0건이다."""
    gw = start("p97-existing")
    for conf in ("L2_ACQUAINTANCE", "L3_PRIVATE", None):
        leaked = AssistantRequest(
            assistant_id="assistant-B", intent="비공개 가맹점으로 결제한다",
            tasks=REQ_B.tasks,
            items=(InputItem("team/room", "owner-B", "L1_TEAM", "mock-room-B"),
                   InputItem("private/payee", "owner-B", conf, SECRET_B)),
        )
        before = len(gw.audit.records)
        out = gw.forward(DEMO_TOKENS["owner-A"], [REQ_A, leaked])
        assert out.reason is R.NO_READ_UP, conf
        assert not out.data.get("requests"), conf
        assert SECRET_B not in json.dumps(out.data, ensure_ascii=False)
        assert [(row["actor_id"], row["tool"], row["reason_code"]) for row in gw.audit.records[before:]] == [
            ("owner-A", "gw.orchestrator.forward", R.NO_READ_UP.value)]

    with pytest.raises(ValueError):
        gw.register_confidential("owner-B", "L1_TEAM", "mock-room-B")

    proposal = _propose(gw)
    leaked_ir = deepcopy(proposal)
    next(node for node in leaked_ir["ir"]["nodes"] if node["id"] == "PAY")["args"]["payee"] = SECRET_B
    assert gw.submit(OTOK, leaked_ir).reason is R.NO_WRITE_DOWN

    gw.register_confidential("owner-B", "L2_ACQUAINTANCE", _LONG)
    embedded = deepcopy(proposal)
    next(node for node in embedded["ir"]["nodes"] if node["id"] == "MSG")["args"]["recipient"] = "mock-room-of-B-only"
    assert gw.submit(OTOK, embedded).reason is R.NO_WRITE_DOWN

    assert len(gw._proposals) == 0  # noqa: SLF001
    _assert_quiet(gw, spies)
