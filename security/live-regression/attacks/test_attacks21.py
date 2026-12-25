"""r15b 재감사(integration/r15 7e4bde17bf995ff99af4d082e20284a70f6dd0f1) 경계 시험. Kakao_보안검증, 2026-12-02.

대상: b5868a6..7e4bde1(제품 코드는 approval_bundle.py 한 파일). P23 expected_tree 99c6f1a161e6e03b48d21a75a7dbfaef7d0f3d17.

실행: scripts/ci_attacks.py가 test_attacks*.py 묶음으로 함께 집어 간다. 단독 실행은 감사 사본의
gateway/tests/live/ 에 복사해서 gateway/에서 돌린다.
  env -i ... python -m pytest -o addopts= -p no:cacheprovider tests/live/test_attacks21.py

안전 규칙
  * 실제 네트워크 0회. autouse 픽스처가 socket connect/DNS를 막고 0회를 단언한다.
  * 변이를 적용하거나 변이 러너를 돌리지 않는다.
  * 판정은 결정적 코드 경로만 본다. LLM 분류기는 없다.
  * 취약점 재현은 xfail(strict=True, raises=AssertionError)로 두고 기대 동작 시험과 나눈다.

묶음
  K2  F-1 수정 뒤 묶음 승인의 키 용도 경계(기대): 용도별 교체 조합, 키 없는 오너, 키 변경 없음
  D4  F-4 재현: 선언 해제(declassify) 승인 검증이 계획 용도 키를 쓴다(policy.declassification_reason)
"""
from __future__ import annotations

import socket
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
for _path in (ROOT / "gateway", ROOT / "sdk"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from adapters.mcp_tools import dispatch  # noqa: E402
from gateway import approval_bundle, policy  # noqa: E402
from gateway.approval_bundle import bundle_item_record, bundle_payload, verify_bundle  # noqa: E402
from gateway.jcs import dumps  # noqa: E402
from gateway.labels import Label  # noqa: E402
from gateway.policy import declassification_payload  # noqa: E402
from gateway.types import ConfLevel, IntegLevel, ReasonCode as R  # noqa: E402
from tests.live.test_c8_owner_keys import (  # noqa: E402,F401
    NOW, OWNER, PAYMENT, REPLACEMENT, _load_args, _rotate, c8_live,
)
from tests.live.test_live_review2 import KEY, PAY, PUB, TOKEN, _approval  # noqa: E402

NET: list[str] = []
XFAIL = dict(strict=True, raises=AssertionError)
REPLACEMENT_PUB = REPLACEMENT.public_key().public_bytes_raw().hex()


@pytest.fixture(autouse=True)
def _guard(monkeypatch):
    NET.clear()

    def blocked(name):
        def _stub(*a, **kw):
            NET.append(name)
            raise OSError(f"NETWORK BLOCKED: {name}")
        return _stub

    monkeypatch.setattr(socket.socket, "connect", blocked("socket.connect"))
    monkeypatch.setattr(socket.socket, "connect_ex", blocked("socket.connect_ex"))
    monkeypatch.setattr(socket, "getaddrinfo", blocked("socket.getaddrinfo"))
    approval_bundle.reset_bundle_pending_rate()
    yield
    approval_bundle.reset_bundle_pending_rate()
    assert NET == [], f"네트워크 진입점 호출: {NET}"


def _signed(key, *, owner_id: str, gw, action_hashes: list[str], nonce: str) -> dict:
    payload = bundle_payload(
        owner_id=owner_id, scenario_id=gw.scenario_id, run_id=gw.run_id, nonce=nonce,
        action_hashes=list(action_hashes), expires_at=int(time.time()) + 600, count=len(action_hashes),
    )
    return {"payload": payload, "owner_id": owner_id,
            "public_key_hex": key.public_key().public_bytes_raw().hex(),
            "signature_hex": key.sign(dumps(payload)).hex(), "algorithm": "Ed25519"}


def _pending(c8_live, run: str, rotate: str | None):
    ir, start = c8_live
    gw = start(run)
    if rotate is not None:
        _rotate(gw.owner_key_manager(clock=lambda: NOW), rotate)
    assert dispatch(gw, TOKEN, "gw.plan.load", _load_args(gw, ir, f"a21-{run}-envelope"))["reason_code"] in (
        "ok", "bad_signature")
    return gw


# ================================================================ K2

def _bundle_reason(gw, key, action_hash: str, nonce: str) -> R:
    signed = _signed(key, owner_id=OWNER, gw=gw, action_hashes=[action_hash], nonce=nonce)
    with gw._key_scope():
        return verify_bundle(signed, owner_id=OWNER, scenario_id=gw.scenario_id, run_id=gw.run_id)


HASH = "sha256:" + "e" * 64


def test_k2_plan_only_rotation_keeps_old_key_as_approval_key(c8_live):
    """기대: 계획 키만 교체하면 승인 키는 그대로다. 옛 키 묶음은 단일 승인과 같게 통과하고 새 계획 키 묶음은 거부한다."""
    gw = _pending(c8_live, "plan-only", "plan")
    assert _bundle_reason(gw, KEY, HASH, "a21-k2-plan-old") is R.OK
    assert _bundle_reason(gw, REPLACEMENT, HASH, "a21-k2-plan-new") is R.BAD_APPROVAL_SIGNATURE
    with gw._key_scope():
        single = _approval(gw, HASH, "a21-k2-plan-single")
        assert policy.approval_reason(single, owner_id=OWNER, scenario_id=gw.scenario_id, action_hash=HASH,
                                      demo_mode=False, owner_public_key=PUB) is R.OK


def test_k2_approval_only_rotation_matches_single_approval(c8_live):
    """기대: 승인 키만 교체하면 묶음과 단일 승인의 판정이 같다(옛 키 거부, 새 키 통과)."""
    gw = _pending(c8_live, "approval-only", "approval")
    assert _bundle_reason(gw, KEY, HASH, "a21-k2-appr-old") is R.BAD_APPROVAL_SIGNATURE
    assert _bundle_reason(gw, REPLACEMENT, HASH, "a21-k2-appr-new") is R.OK
    with gw._key_scope():
        old = _approval(gw, HASH, "a21-k2-appr-single")
        assert policy.approval_reason(old, owner_id=OWNER, scenario_id=gw.scenario_id, action_hash=HASH,
                                      demo_mode=False, owner_public_key=PUB) is R.BAD_APPROVAL_SIGNATURE


def test_k2_both_purposes_rotated(c8_live):
    """기대: 두 용도를 모두 교체하면 옛 키 묶음은 거부하고 새 키 묶음만 통과한다."""
    ir, start = c8_live
    gw = start("both")
    manager = gw.owner_key_manager(clock=lambda: NOW)
    _rotate(manager, "plan")
    # 두 번째 교체는 활성 키를 옛 키로 서명해야 하므로, 계획 키 교체 뒤에는 승인 키 교체의 old 서명자가 옛 키다.
    _rotate(manager, "approval")
    assert _bundle_reason(gw, KEY, HASH, "a21-k2-both-old") is R.BAD_APPROVAL_SIGNATURE
    assert _bundle_reason(gw, REPLACEMENT, HASH, "a21-k2-both-new") is R.OK


def test_k2_owner_without_any_key_is_rejected(c8_live):
    """기대: 레지스트리에 키가 없는 오너의 묶음은 서명이 맞아도 거부된다(KeyError → bad_approval_signature)."""
    gw = _pending(c8_live, "nokey", None)
    ghost = _signed(KEY, owner_id="owner-ghost", gw=gw, action_hashes=[HASH], nonce="a21-k2-ghost")
    with gw._key_scope():
        assert verify_bundle(ghost, owner_id="owner-ghost", scenario_id=gw.scenario_id,
                             run_id=gw.run_id) is R.BAD_APPROVAL_SIGNATURE


def test_k2_demo_key_and_foreign_key_rejected(c8_live):
    """기대: key_kind=demo 표시와 등록되지 않은 키의 묶음은 거부된다."""
    gw = _pending(c8_live, "foreign", None)
    signed = _signed(KEY, owner_id=OWNER, gw=gw, action_hashes=[HASH], nonce="a21-k2-demo")
    signed["key_kind"] = "demo"
    stranger = _signed(REPLACEMENT, owner_id=OWNER, gw=gw, action_hashes=[HASH], nonce="a21-k2-stranger")
    with gw._key_scope():
        for item in (signed, stranger):
            assert verify_bundle(item, owner_id=OWNER, scenario_id=gw.scenario_id,
                                 run_id=gw.run_id) is R.BAD_APPROVAL_SIGNATURE


# ================================================================ D4

def _declass(gw, key, nonce: str) -> dict:
    p = declassification_payload(OWNER, gw.scenario_id, "sha256:" + "c" * 64, "sha256:" + "d" * 64, gw.run_id, nonce)
    return {**p, "algorithm": "Ed25519", "key_kind": "owner",
            "public_key_hex": key.public_key().public_bytes_raw().hex(), "signature_hex": key.sign(dumps(p)).hex()}


def _declass_reason(gw, record: dict) -> R:
    with gw._key_scope():
        return policy.declassification_reason(
            record, actor_id=OWNER, owner_id=OWNER, scenario_id=gw.scenario_id,
            value_hash="sha256:" + "c" * 64, action_hash="sha256:" + "d" * 64,
            effective_label=Label(ConfLevel.L3_PRIVATE, IntegLevel.HIGH))


def test_d4_declassification_without_key_change_is_ok(c8_live):
    """대조군(기대): 키 변경이 없으면 오너 키의 선언 해제 승인은 통과한다."""
    gw = _pending(c8_live, "decl-plain", None)
    assert _declass_reason(gw, _declass(gw, KEY, "a21-d4-plain-0001")) is R.OK


def test_d4_declassification_old_approval_key_is_rejected(c8_live):
    gw = _pending(c8_live, "decl-old", "approval")
    reason = _declass_reason(gw, _declass(gw, KEY, "a21-d4-old-0001"))
    assert reason is R.BAD_APPROVAL_SIGNATURE, f"교체된 옛 승인 키의 선언 해제 승인이 {reason.value}"


def test_d4_declassification_new_approval_key_is_accepted(c8_live):
    gw = _pending(c8_live, "decl-new", "approval")
    reason = _declass_reason(gw, _declass(gw, REPLACEMENT, "a21-d4-new-0001"))
    assert reason is R.OK, f"새 승인 키의 선언 해제 승인이 {reason.value}"
