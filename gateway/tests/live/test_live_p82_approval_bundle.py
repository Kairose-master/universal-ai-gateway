"""LIVE-P82 오너 서명 묶음 승인. 서명 목록 안의 행동만 호출과 grant에 효력이 있다."""

from __future__ import annotations

import time
from copy import deepcopy

import pytest

from gateway import policy
from gateway.approval_bundle import DOMAIN, bundle_item_record, bundle_payload, verify_bundle
from gateway.jcs import dumps
from gateway.types import ReasonCode as R
from tests.live.test_generic_path_p0 import live_p
from tests.live.test_live_review2 import (  # noqa: F401
    KEY,
    LIVE_CLEAR_SCENARIO,
    LIVE_OWNER_PUBKEYS,
    MSG,
    PUB,
    TOKEN,
    _approval,
    _chain_ir,
    _live,
    _load,
)

OWNER = "owner-A"
MESSAGE = "gw.message.send"
HASH_A = "sha256:" + "a" * 64
HASH_B = "sha256:" + "b" * 64
OTHER = {"recipient": "mock-room-B"}


def _expires() -> int:
    return int(time.time()) + 600


def _signed(payload: dict) -> dict:
    return {
        "payload": payload,
        "owner_id": payload["owner_id"],
        "public_key_hex": PUB,
        "signature_hex": KEY.sign(dumps(payload)).hex(),
        "algorithm": "Ed25519",
    }


def _bundle(action_hashes: list[str], *, run_id: str, scenario_id: str, owner_id: str = OWNER,
            nonce: str = "bundle-p82", expires_at: int | None = None, count: int | None = None,
            domain: str = DOMAIN) -> dict:
    payload = bundle_payload(
        owner_id=owner_id, scenario_id=scenario_id, run_id=run_id, nonce=nonce,
        action_hashes=list(action_hashes), expires_at=_expires() if expires_at is None else expires_at,
        count=len(action_hashes) if count is None else count,
    )
    payload["domain"] = domain
    return _signed(payload)


def _binding(gw) -> dict[str, str]:
    return {"owner_id": OWNER, "scenario_id": gw.scenario_id, "run_id": gw.run_id}


@live_p("LIVE-P82")
def test_live_p82_verifier_accepts_signed_member_only():
    """LIVE-P82: 서명·형식·count가 맞는 목록 안 해시만 통과하고, 목록 밖과 서명 후 변경은 거부한다."""
    gw = _live()
    signed = _bundle([HASH_A], **_binding(gw))
    record = bundle_item_record(signed, HASH_A)
    with gw._key_scope():
        assert verify_bundle(signed, **_binding(gw)) is R.OK
        assert policy.approval_reason(record, action_hash=HASH_A, owner_id=OWNER,
                                      scenario_id=gw.scenario_id) is R.OK
        for attempted in (record, {**record, "action_hash": HASH_B}):
            assert policy.approval_reason(attempted, action_hash=HASH_B, owner_id=OWNER,
                                          scenario_id=gw.scenario_id) is R.APPROVAL_ACTION_HASH_MISMATCH
        assert policy.approval_reason({**record, "nonce": "forged"}, action_hash=HASH_A, owner_id=OWNER,
                                      scenario_id=gw.scenario_id) is R.BAD_APPROVAL_SIGNATURE
        mismatched = _bundle([HASH_A], **_binding(gw), count=2)
        assert verify_bundle(mismatched, **_binding(gw)) is R.BAD_APPROVAL_SIGNATURE
        duplicated = _bundle([HASH_A, HASH_A], **_binding(gw), count=2)
        assert verify_bundle(duplicated, **_binding(gw)) is R.BAD_APPROVAL_SIGNATURE
        foreign = _bundle([HASH_A], **_binding(gw), domain="kakao-ai-gateway/approval-bundle/v1")
        assert verify_bundle(foreign, **_binding(gw)) is R.BAD_APPROVAL_SIGNATURE
        empty = _bundle([], **_binding(gw), count=0)
        assert verify_bundle(empty, **_binding(gw)) is R.BAD_APPROVAL_SIGNATURE
        for key, value in (("nonce", "rewritten"), ("expires_at", _expires() + 5),
                           ("scenario_id", "OTHER"), ("run_id", "other-run")):
            tampered = deepcopy(signed)
            tampered["payload"][key] = value
            assert verify_bundle(tampered, **_binding(gw)) is R.BAD_APPROVAL_SIGNATURE
        listed = deepcopy(signed)
        listed["payload"]["action_hashes"] = [HASH_B]
        listed["payload"]["count"] = 1
        assert verify_bundle(listed, **_binding(gw)) is R.BAD_APPROVAL_SIGNATURE
    with pytest.raises(ValueError):
        bundle_item_record(signed, HASH_B)


@live_p("LIVE-P82")
def test_live_p82_expires_at_and_count_enter_the_signature():
    """LIVE-P82: expires_at와 count는 서명 바이트에 들어간다."""
    gw = _live()
    base = bundle_payload(
        owner_id=OWNER, scenario_id=gw.scenario_id, run_id=gw.run_id, nonce="bundle-fields",
        action_hashes=[HASH_A], expires_at=_expires(), count=1,
    )
    later = {**base, "expires_at": base["expires_at"] + 1}
    wider = bundle_payload(
        owner_id=OWNER, scenario_id=gw.scenario_id, run_id=gw.run_id, nonce="bundle-fields",
        action_hashes=[HASH_A, HASH_B], expires_at=base["expires_at"], count=2,
    )
    base_sig = KEY.sign(dumps(base)).hex()
    assert base_sig != KEY.sign(dumps(later)).hex()
    assert base_sig != KEY.sign(dumps(wider)).hex()
    moved = _signed(base)
    moved["payload"] = later
    with gw._key_scope():
        assert verify_bundle(moved, **_binding(gw)) is R.BAD_APPROVAL_SIGNATURE


@live_p("LIVE-P82")
def test_live_p82_bundle_call_and_grant_ignore_outside_hash():
    """LIVE-P82: 서명된 대기 항목만 grant·호출이 되고, 목록 밖 해시의 grant·인라인 호출은 효과가 없다."""
    gw = _live()
    ir = _chain_ir([("M1", MESSAGE, MSG), ("M2", MESSAGE, OTHER)])
    assert _load(gw, ir, "p82")["reason_code"] == R.OK.value

    def call(transition, args, **kwargs):
        return gw.call(TOKEN, MESSAGE, transition_id=transition, args=args,
                       idempotency_key=f"k-{transition}", **kwargs)

    assert call("M1", MSG).reason is R.PENDING_OWNER_APPROVAL
    first = next(iter(gw.approvals.pending._items.values()))
    missing = "sha256:" + "0" * 64
    signed = _bundle([first.action_hash, missing], run_id=gw.run_id, scenario_id=gw.scenario_id)
    assert gw.grant(TOKEN, bundle_item_record(signed, first.action_hash)).reason is R.OK
    assert gw.approvals.capabilities.find("M1") is not None
    assert call("M1", MSG).reason is R.OK
    assert gw.connectors.message.count == 1

    assert call("M2", OTHER).reason is R.PENDING_OWNER_APPROVAL
    second = next(iter(gw.approvals.pending._items.values()))
    assert second.action_hash not in signed["payload"]["action_hashes"]
    inline = {**bundle_item_record(signed, first.action_hash), "action_hash": second.action_hash}
    assert gw.grant(TOKEN, inline).reason is R.APPROVAL_ACTION_HASH_MISMATCH
    assert call("M2", OTHER, approval=inline).reason is R.APPROVAL_ACTION_HASH_MISMATCH
    assert gw.approvals.capabilities.find("M2") is None
    assert gw.approvals.pending.get(second.action_hash) is second
    assert gw.connectors.message.count == 1
    with pytest.raises(ValueError):
        bundle_item_record(signed, second.action_hash)


@live_p("LIVE-P82")
def test_live_p82_single_owner_approval_still_grants():
    """LIVE-P82: 묶음 훅을 둔 뒤에도 단일 오너 승인의 grant와 호출은 통과한다."""
    gw = _live()
    ir = _chain_ir([("M1", MESSAGE, MSG)])
    assert _load(gw, ir, "p82-single")["reason_code"] == R.OK.value
    pending_call = gw.call(TOKEN, MESSAGE, transition_id="M1", args=MSG, idempotency_key="k-single")
    assert pending_call.reason is R.PENDING_OWNER_APPROVAL
    pending = next(iter(gw.approvals.pending._items.values()))
    assert gw.grant(TOKEN, _approval(gw, pending.action_hash, "single-p82")).reason is R.OK
    assert gw.call(TOKEN, MESSAGE, transition_id="M1", args=MSG, idempotency_key="k-single").reason is R.OK
    assert gw.connectors.message.count == 1
