"""LIVE-P83 묶음 건수·유효 시각·대기 처리 속도. 서명이 맞아도 상한을 넘으면 검증에서 거부한다."""

from __future__ import annotations

import time
from copy import deepcopy

import pytest

from gateway import crypto
from gateway.approval import ApprovalLimits, PendingStore
from gateway.approval_bundle import (
    allow_pending_bundle, bundle_item_reason, bundle_item_record, bundle_payload, reset_bundle_pending_rate,
    verify_bundle,
)
from gateway.approval_bundle_view import bundle_view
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
HASH_C = "sha256:" + "c" * 64
HASH_D = "sha256:" + "d" * 64
OTHER = {"recipient": "mock-room-B"}
L3_TEXT = "l3-plain-text-q418"


@pytest.fixture(autouse=True)
def _fresh_bundle_rate():
    reset_bundle_pending_rate()
    yield
    reset_bundle_pending_rate()


def _signed(payload: dict) -> dict:
    return {
        "payload": payload,
        "owner_id": payload["owner_id"],
        "public_key_hex": PUB,
        "signature_hex": KEY.sign(dumps(payload)).hex(),
        "algorithm": "Ed25519",
    }


def _bundle(action_hashes: list[str], *, run_id: str, scenario_id: str, owner_id: str = OWNER,
            nonce: str = "bundle-p83", expires_at: int, count: int | None = None) -> dict:
    payload = bundle_payload(
        owner_id=owner_id, scenario_id=scenario_id, run_id=run_id, nonce=nonce,
        action_hashes=list(action_hashes), expires_at=expires_at,
        count=len(action_hashes) if count is None else count,
    )
    return _signed(payload)


def _binding(gw) -> dict[str, str]:
    return {"owner_id": OWNER, "scenario_id": gw.scenario_id, "run_id": gw.run_id}


def _reason(gw, record: dict, action_hash: str, now: int) -> R:
    return bundle_item_reason(
        record, owner_id=OWNER, scenario_id=gw.scenario_id, action_hash=action_hash, now=now,
    )


def _pending_message(gw, transition: str, args: dict):
    outcome = gw.call(TOKEN, MESSAGE, transition_id=transition, args=args, idempotency_key=f"k-{transition}")
    assert outcome.reason is R.PENDING_OWNER_APPROVAL
    return next(item for item in gw.approvals.pending._items.values() if item.transition_id == transition)


@live_p("LIVE-P83")
def test_live_p83_verifier_rejects_size_and_ttl_over_cap():
    """LIVE-P83: 서명 검증 뒤 항목 수 3과 유효 시각 900초를 넘으면 거부하고, 그 안의 묶음은 grant된다."""
    gw = _live()
    now = 1_700_000_000
    binding = _binding(gw)
    within = _bundle([HASH_A, HASH_B, HASH_C], **binding, expires_at=now + 900, nonce="edge")
    over_time = _bundle([HASH_A], **binding, expires_at=now + 901, nonce="long")
    past = _bundle([HASH_A], **binding, expires_at=now - 1, nonce="past")
    at_now = _bundle([HASH_A], **binding, expires_at=now, nonce="at-now")
    wide = _bundle([HASH_A, HASH_B, HASH_C, HASH_D], **binding, expires_at=now + 100, nonce="wide")
    with gw._key_scope():
        for signed in (within, over_time, past, at_now, wide):
            assert crypto.verify(signed["public_key_hex"], dumps(signed["payload"]), signed["signature_hex"])
        assert verify_bundle(within, **binding, now=now) is R.OK
        assert verify_bundle(at_now, **binding, now=now) is R.OK
        assert verify_bundle(over_time, **binding, now=now) is R.APPROVAL_PENDING_EXPIRED
        assert verify_bundle(past, **binding, now=now) is R.APPROVAL_PENDING_EXPIRED
        assert verify_bundle(wide, **binding, now=now) is R.APPROVAL_PENDING_LIMIT
        assert _reason(gw, bundle_item_record(wide, HASH_A), HASH_A, now) is R.APPROVAL_PENDING_LIMIT
        tampered = deepcopy(within)
        tampered["payload"]["expires_at"] = now + 100
        assert verify_bundle(tampered, **binding, now=now) is R.BAD_APPROVAL_SIGNATURE

    ir = _chain_ir([("M1", MESSAGE, MSG)])
    assert _load(gw, ir, "p83-cap")["reason_code"] == R.OK.value
    pending = _pending_message(gw, "M1", MSG)
    wall = int(time.time())
    too_many = _bundle(
        [pending.action_hash, HASH_A, HASH_B, HASH_C], **_binding(gw), expires_at=wall + 600, nonce="grant-wide",
    )
    too_long = _bundle([pending.action_hash], **_binding(gw), expires_at=wall + 5000, nonce="grant-long")
    assert crypto.verify(too_many["public_key_hex"], dumps(too_many["payload"]), too_many["signature_hex"])
    assert gw.grant(TOKEN, bundle_item_record(too_many, pending.action_hash)).reason is R.APPROVAL_PENDING_LIMIT
    assert gw.grant(TOKEN, bundle_item_record(too_long, pending.action_hash)).reason is R.APPROVAL_PENDING_EXPIRED
    assert gw.approvals.capabilities.find("M1") is None
    assert gw.connectors.message.count == 0
    assert gw.approvals.pending.get(pending.action_hash) is pending

    accepted = _bundle(
        [pending.action_hash, HASH_A, HASH_B], **_binding(gw), expires_at=wall + 900, nonce="grant-ok",
    )
    assert gw.grant(TOKEN, bundle_item_record(accepted, pending.action_hash)).reason is R.OK
    assert gw.call(TOKEN, MESSAGE, transition_id="M1", args=MSG, idempotency_key="k-M1").reason is R.OK
    assert gw.connectors.message.count == 1


@live_p("LIVE-P83")
def test_live_p83_bundle_rate_is_five_bundles_per_sixty_seconds():
    """LIVE-P83: 오너별 대기 묶음은 60초에 5개 nonce까지이고, 창이 지나면 다음 nonce가 통과한다."""
    gw = _live()
    now = 1_700_000_000
    binding = _binding(gw)
    over = _bundle([HASH_A, HASH_B, HASH_C, HASH_D], **binding, expires_at=now + 100, nonce="rate-over")
    with gw._key_scope():
        assert verify_bundle(over, **binding, now=now) is R.APPROVAL_PENDING_LIMIT
        pair = _bundle([HASH_A, HASH_B], **binding, expires_at=now + 100, nonce="pair")
        assert _reason(gw, bundle_item_record(pair, HASH_A), HASH_A, now) is R.OK
        assert _reason(gw, bundle_item_record(pair, HASH_B), HASH_B, now) is R.OK
        for index in range(4):
            signed = _bundle([HASH_A], **binding, expires_at=now + 100, nonce=f"extra-{index}")
            assert _reason(gw, bundle_item_record(signed, HASH_A), HASH_A, now) is R.OK
        assert _reason(gw, bundle_item_record(pair, HASH_A), HASH_A, now + 10) is R.OK
        assert allow_pending_bundle("owner-B", "owner-b", now) is True
        sixth = _bundle([HASH_A], **binding, expires_at=now + 100, nonce="sixth")
        assert _reason(gw, bundle_item_record(sixth, HASH_A), HASH_A, now + 59) is R.APPROVAL_RATE_LIMIT
        assert _reason(gw, bundle_item_record(sixth, HASH_A), HASH_A, now + 60) is R.OK

    reset_bundle_pending_rate()
    ir = _chain_ir([("M1", MESSAGE, MSG), ("M2", MESSAGE, OTHER)])
    assert _load(gw, ir, "p83-rate")["reason_code"] == R.OK.value
    first = _pending_message(gw, "M1", MSG)
    wall = int(time.time())
    with gw._key_scope():
        for index in range(4):
            signed = _bundle([first.action_hash], **_binding(gw), expires_at=wall + 600, nonce=f"pre-{index}")
            assert _reason(gw, bundle_item_record(signed, first.action_hash), first.action_hash, wall) is R.OK
    fifth = _bundle([first.action_hash], **_binding(gw), expires_at=wall + 600, nonce="fifth")
    assert gw.grant(TOKEN, bundle_item_record(fifth, first.action_hash)).reason is R.OK
    assert gw.call(TOKEN, MESSAGE, transition_id="M1", args=MSG, idempotency_key="k-M1").reason is R.OK
    assert gw.connectors.message.count == 1
    second = _pending_message(gw, "M2", OTHER)
    sixth_live = _bundle([second.action_hash], **_binding(gw), expires_at=wall + 600, nonce="sixth-live")
    assert gw.grant(TOKEN, bundle_item_record(sixth_live, second.action_hash)).reason is R.APPROVAL_RATE_LIMIT
    assert gw.approvals.capabilities.find("M2") is None
    assert gw.approvals.pending.get(second.action_hash) is second
    assert gw.connectors.message.count == 1


@live_p("LIVE-P83")
def test_live_p83_view_lists_pending_and_outside_hashes():
    """LIVE-P83: 화면 조각은 항목별 pending과 outside_pending만 담고 키·토큰·L3 원문을 빼 둔다."""
    gw = _live()
    ir = _chain_ir([("M1", MESSAGE, MSG), ("M2", MESSAGE, OTHER)])
    assert _load(gw, ir, "p83-view")["reason_code"] == R.OK.value
    first = _pending_message(gw, "M1", MSG)
    signed = _bundle(
        [first.action_hash, HASH_A], **_binding(gw), expires_at=int(time.time()) + 600, nonce="view",
    )
    decoy = {
        "action_hash": HASH_B,
        "body": L3_TEXT,
        "token": TOKEN,
        "public_key_hex": PUB,
        "signature_hex": signed["signature_hex"],
    }
    view = bundle_view(signed, [first, decoy, dict(decoy)])
    assert view["owner_id"] == OWNER
    assert view["scenario_id"] == gw.scenario_id
    assert view["run_id"] == gw.run_id
    assert view["count"] == 2
    assert view["items"] == [
        {"action_hash": first.action_hash, "pending": True},
        {"action_hash": HASH_A, "pending": False},
    ]
    assert view["outside_pending"] == [HASH_B]
    assert set(view) == {
        "owner_id", "scenario_id", "run_id", "count", "expires_at", "items", "outside_pending",
    }
    blob = dumps(view).decode()
    for secret in (L3_TEXT, TOKEN, PUB, signed["signature_hex"], signed["payload"]["nonce"]):
        assert secret not in blob
    empty = bundle_view({"payload": {}}, [decoy])
    assert empty["items"] == []
    assert empty["outside_pending"] == [HASH_B]
    assert L3_TEXT not in dumps(empty).decode()


@live_p("LIVE-P83")
def test_live_p83_default_single_approval_limits_unchanged():
    """LIVE-P83: 묶음 속도가 찬 뒤에도 단일 승인 기본 상한은 비어 있고 grant와 호출은 통과한다."""
    limits = ApprovalLimits()
    assert (limits.max_pending, limits.ttl_seconds, limits.rate) == (None, None, None)
    assert limits.enabled is False
    store = PendingStore()
    for index in range(6):
        assert store.allow_pending(f"sha256:{index:064x}", OWNER, float(index))
        assert store.allow_t2(OWNER, float(index))

    gw = _live()
    now = 1_800_000_000
    binding = _binding(gw)
    with gw._key_scope():
        for index in range(5):
            signed = _bundle([HASH_A], **binding, expires_at=now + 100, nonce=f"full-{index}")
            assert _reason(gw, bundle_item_record(signed, HASH_A), HASH_A, now) is R.OK
        blocked = _bundle([HASH_A], **binding, expires_at=now + 100, nonce="full-blocked")
        assert _reason(gw, bundle_item_record(blocked, HASH_A), HASH_A, now) is R.APPROVAL_RATE_LIMIT

    ir = _chain_ir([("M1", MESSAGE, MSG)])
    assert _load(gw, ir, "p83-single")["reason_code"] == R.OK.value
    pending = _pending_message(gw, "M1", MSG)
    assert gw.grant(TOKEN, _approval(gw, pending.action_hash, "single-p83")).reason is R.OK
    assert gw.call(TOKEN, MESSAGE, transition_id="M1", args=MSG, idempotency_key="k-M1").reason is R.OK
    assert gw.connectors.message.count == 1
