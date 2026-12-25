"""C16 확인 상태 영속을 검증한다.

고정 키·고정 시각·봉투마다 다른 고정 nonce를 쓴다. DEMO_MODE=0이고 시험마다 새 SQLite 파일을 쓴다.
"""

from __future__ import annotations

import hashlib
import json
import stat

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from gateway import crypto

from gateway.connectors import MockConnector
from gateway.orchestrator import OrchestratedLiveGateway
from gateway.orchestrator_confirm_store import ConfirmStore
from gateway.types import DEMO_TOKENS, ReasonCode as R

from .test_c16_orchestrator import (
    KEYS, OTOK, PUBS, ROTATED_B, _c16_env, _confirm, _connector_calls, _propose, spies,
)
from .test_generic_path_p0 import live_p

PAY = {"amount": 30000, "currency": "KRW", "payee": "mock-merchant-01"}
_STATE_NAME = "confirm-state.json"


@pytest.fixture(autouse=True)
def _persist_env(_c16_env):
    """C16 오케스트레이터 시험과 같은 고정 시각·키·SQLite 환경을 쓴다."""
    return _c16_env


def _open(tmp_path, name: str, *, run_id: str, state):
    gw = OrchestratedLiveGateway(
        "LIVE", demo_mode=False, sqlite_path=tmp_path / f"{name}.sqlite",
        run_id=run_id, confirm_state_path=state,
    )
    assert isinstance(gw.connectors.message, MockConnector)
    return gw


def _private_material() -> list[bytes]:
    """시험 서명 키의 원문과 16진 표기. 저장 파일에 이 바이트가 0건이어야 한다."""
    seeds = (
        hashlib.sha256(b"c16-test:owner-A").digest(),
        hashlib.sha256(b"c16-test:owner-B").digest(),
        hashlib.sha256(b"c16-test:owner-B:rotated").digest(),
    )
    blobs: list[bytes] = []
    for key in (*KEYS.values(), ROTATED_B):
        raw = key.private_bytes(
            serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption(),
        )
        blobs.extend((raw, raw.hex().encode(), raw.hex().upper().encode()))
    for seed in seeds:
        blobs.extend((seed, seed.hex().encode(), seed.hex().upper().encode()))
    return blobs


def _quiet(gw, counts) -> None:
    assert counts == {"dispatch": 0, "fire": 0, "commit": 0}
    assert _connector_calls(gw) == {"payment": 0, "message": 0, "calendar": 0, "form": 0}


def test_live_p98_same_path_restores_confirmations_and_release(tmp_path, spies):
    """LIVE-P98: 같은 경로로 다시 연 인스턴스는 확인을 복원하고 레인 주인의 release는 ok다.

    저장 파일 모드는 소유자 읽기·쓰기이고, 비밀 키 원문 개수는 0이다.
    제안자의 release와 결제 호출은 orchestrator_no_exec다. 실행 횟수는 0이다.
    """
    state = tmp_path / "state"
    run_id = "c16-p98-persist-run"
    gw = _open(tmp_path, "persist", run_id=run_id, state=state)
    proposal = _propose(gw)
    submitted = gw.submit(OTOK, proposal)
    assert submitted.reason is R.OK
    review = submitted.data
    ir_hash = review["ir_hash"]
    assert _confirm(gw, review, "A", "c16-p98-keep-A-nonce").reason is R.OK
    assert _confirm(gw, review, "B", "c16-p98-keep-B-nonce").reason is R.OK

    path = state / _STATE_NAME
    assert stat.S_IMODE(state.stat().st_mode) == 0o700
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert sorted(child.name for child in state.iterdir()) == [_STATE_NAME]
    body = path.read_bytes()
    assert sum(body.count(blob) for blob in _private_material()) == 0
    assert body.count(b"PRIVATE KEY") == 0
    assert body.count(b"private_key") == 0
    signature = gw._proposals[ir_hash].confirmations["A"][1]["signature_hex"]  # noqa: SLF001
    assert signature.encode() in body
    assert b"c16-p98-keep-A-nonce" in body and b"c16-p98-keep-B-nonce" in body

    restored = _open(tmp_path, "persist", run_id=run_id, state=state)
    assert set(restored._proposals[ir_hash].confirmations) == {"A", "B"}  # noqa: SLF001
    assert restored._proposals[ir_hash].confirmations["A"][0]["nonce"] == "c16-p98-keep-A-nonce"  # noqa: SLF001
    assert restored.release(OTOK, ir_hash).reason is R.ORCHESTRATOR_NO_EXEC
    assert restored.call(OTOK, "gw.payment.create", transition_id="PAY", args=PAY,
                         idempotency_key="c16-pay").reason is R.ORCHESTRATOR_NO_EXEC
    assert restored.release(DEMO_TOKENS["owner-B"], ir_hash).reason is R.OK
    assert restored.ir_hash == ir_hash
    assert restored.ir is not None and restored.machine is not None
    _quiet(restored, spies)


@live_p("LIVE-P98")
def test_live_p98_restore_uses_instance_key_registry(tmp_path, monkeypatch, spies):
    """LIVE-P98: 복원은 인스턴스 키 레지스트리로만 서명을 검증한다.

    전역 레지스트리가 저장 때의 키여도 인스턴스 키가 다르면 확인은 0건이고 release는 unsigned_plan이다.
    """
    state = tmp_path / "state"
    run_id = "c16-p98-scope-run"
    gw = _open(tmp_path, "scope", run_id=run_id, state=state)
    proposal = _propose(gw)
    submitted = gw.submit(OTOK, proposal)
    assert submitted.reason is R.OK
    review = submitted.data
    ir_hash = review["ir_hash"]
    assert _confirm(gw, review, "A", "c16-p98-scope-A-nonce").reason is R.OK
    assert _confirm(gw, review, "B", "c16-p98-scope-B-nonce").reason is R.OK

    monkeypatch.setattr(crypto, "_default_registry", crypto.KeyRegistry(
        demo_mode=False, extra_pubkeys=PUBS, use_env=False))
    foreign = {
        owner: Ed25519PrivateKey.from_private_bytes(
            hashlib.sha256(f"c16-test-foreign:{owner}".encode()).digest(),
        ).public_key().public_bytes_raw().hex()
        for owner in ("owner-A", "owner-B")
    }
    assert set(foreign.values()).isdisjoint(PUBS.values())
    monkeypatch.setenv("GATEWAY_OWNER_PUBKEYS", json.dumps(foreign))

    restored = _open(tmp_path, "scope-foreign", run_id=run_id, state=state)
    assert restored.key_registry.public_key_hex("owner-A") == foreign["owner-A"]
    assert crypto.public_key_hex("owner-A") == PUBS["owner-A"]
    assert restored._proposals[ir_hash].confirmations == {}  # noqa: SLF001
    assert restored.release(DEMO_TOKENS["owner-B"], ir_hash).reason is R.UNSIGNED_PLAN
    assert restored.ir is None and restored.machine is None
    _quiet(restored, spies)


def test_live_p98_without_path_keeps_memory_only(tmp_path, spies):
    """LIVE-P98: 경로가 없는 새 인스턴스는 이전 확인이 없고 release는 lane_mismatch다.

    확인을 받은 인스턴스의 release는 ok다. 상태 파일은 0개다.
    """
    run_id = "c16-p98-memory-run"
    gw = _open(tmp_path, "memory", run_id=run_id, state=None)
    proposal = _propose(gw)
    submitted = gw.submit(OTOK, proposal)
    assert submitted.reason is R.OK
    review = submitted.data
    ir_hash = review["ir_hash"]
    assert _confirm(gw, review, "A", "c16-p98-memory-A-nonce").reason is R.OK
    assert _confirm(gw, review, "B", "c16-p98-memory-B-nonce").reason is R.OK
    assert gw._confirm_store is None  # noqa: SLF001
    assert set(gw._proposals[ir_hash].confirmations) == {"A", "B"}  # noqa: SLF001

    fresh = _open(tmp_path, "memory-fresh", run_id=run_id, state=None)
    assert fresh._proposals == {}  # noqa: SLF001
    assert fresh.release(DEMO_TOKENS["owner-B"], ir_hash).reason is R.LANE_MISMATCH
    assert fresh.ir is None and fresh.machine is None

    assert gw.release(DEMO_TOKENS["owner-A"], ir_hash).reason is R.OK
    assert gw.ir_hash == ir_hash
    assert list(tmp_path.rglob(_STATE_NAME)) == []
    _quiet(gw, spies)


def test_live_p98_other_run_keeps_prior_confirmations_unusable(tmp_path, spies):
    """LIVE-P98: 다른 run_id로 같은 경로를 열면 확인은 비어 있고 release는 lane_mismatch다."""
    state = tmp_path / "state"
    gw = _open(tmp_path, "run-one", run_id="c16-p98-run-one", state=state)
    proposal = _propose(gw)
    submitted = gw.submit(OTOK, proposal)
    assert submitted.reason is R.OK
    review = submitted.data
    ir_hash = review["ir_hash"]
    assert _confirm(gw, review, "A", "c16-p98-run-A-nonce").reason is R.OK
    assert _confirm(gw, review, "B", "c16-p98-run-B-nonce").reason is R.OK

    other = _open(tmp_path, "run-two", run_id="c16-p98-run-two", state=state)
    assert other._proposals == {}  # noqa: SLF001
    assert other.release(DEMO_TOKENS["owner-B"], ir_hash).reason is R.LANE_MISMATCH
    assert other.ir is None and other.machine is None
    body = (state / _STATE_NAME).read_bytes()
    assert b"c16-p98-run-A-nonce" in body
    _quiet(other, spies)


def test_live_p98_store_write_failure_keeps_prior_confirmation(tmp_path, monkeypatch, spies):
    """LIVE-P98: 스냅샷 쓰기가 실패하면 이유는 audit_sink_failed이고 직전 확인만 남는다.

    다시 연 인스턴스도 실패한 레인의 확인은 없고, 남아 있는 레인의 release는 unsigned_plan이다.
    """
    state = tmp_path / "state"
    run_id = "c16-p98-fail-run"
    gw = _open(tmp_path, "fail", run_id=run_id, state=state)
    proposal = _propose(gw)
    submitted = gw.submit(OTOK, proposal)
    assert submitted.reason is R.OK
    review = submitted.data
    ir_hash = review["ir_hash"]
    assert _confirm(gw, review, "A", "c16-p98-fail-A-nonce").reason is R.OK

    original = ConfirmStore.save

    def boom(self, snapshot):
        raise OSError("confirm state write failed")

    monkeypatch.setattr(ConfirmStore, "save", boom)
    failed = _confirm(gw, review, "B", "c16-p98-fail-B-nonce")
    assert failed.reason is R.AUDIT_SINK_FAILED
    assert set(gw._proposals[ir_hash].confirmations) == {"A"}  # noqa: SLF001
    body = (state / _STATE_NAME).read_bytes()
    assert b"c16-p98-fail-A-nonce" in body
    assert b"c16-p98-fail-B-nonce" not in body
    assert stat.S_IMODE((state / _STATE_NAME).stat().st_mode) == 0o600

    monkeypatch.setattr(ConfirmStore, "save", original)
    restored = _open(tmp_path, "fail", run_id=run_id, state=state)
    assert set(restored._proposals[ir_hash].confirmations) == {"A"}  # noqa: SLF001
    assert restored.release(DEMO_TOKENS["owner-A"], ir_hash).reason is R.UNSIGNED_PLAN
    assert restored.ir is None and restored.machine is None
    _quiet(restored, spies)
