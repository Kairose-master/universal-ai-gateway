import sqlite3
import stat
from contextlib import closing

import pytest

from gateway.approval import idempotency_key
from gateway.crypto import hash_json
from gateway.persist import IdempotencyStore
from gateway.types import DEMO_TOKENS, ReasonCode as R
from tests.sign_helpers import build_approval
from tests.test_s3_properties import PAY, paid, pay, start, tok_a, tok_b


def test_h1_p01_result_belongs_to_authenticated_actor():
    """SEC-H1-P01 결제 결과는 같은 레인의 인증된 호출자에게 반환한다."""
    gw = paid(start())
    for token in (tok_b(), DEMO_TOKENS["orchestrator"]):
        out = pay(gw, token=token, claims={"actor_id": "owner-A"})
        assert out.reason in (R.LANE_MISMATCH, R.IDEMPOTENCY_CONFLICT)
        assert out.data == {}
    assert pay(gw).reason is R.IDEMPOTENT_REPLAY


def test_h1_p02_default_key_uses_public_hash(monkeypatch):
    """SEC-H1-P02 기본 키는 공개 SHA-256과 (행위자, 레인, run_id, intent 해시)에 바인딩된다."""
    gw = start()
    call = dict(tool="gw.payment.create", transition_id="PAY", args=PAY, intent_id="payment")
    pending = gw.call(tok_a(), **call)
    assert pending.reason is R.PENDING_OWNER_APPROVAL
    approval = build_approval(scenario_id="S3", owner_id="owner-A", run_id=gw.run_id,
                              action_hash_=pending.record["approval_action_hash"])
    assert gw.grant(tok_a(), approval).reason is R.OK
    owner = gw.call(tok_a(), **call)
    assert owner.reason is R.OK and owner.data["kind"] == "payment"
    legacy_key = idempotency_key("payment", "owner-A", call["tool"], hash_json(PAY))
    assert owner.record["idempotency_key"] != legacy_key
    for other in (gw.call(tok_b(), **call), gw.call(tok_b(), **call, idempotency_key=legacy_key)):
        assert other.reason in (R.LANE_MISMATCH, R.IDEMPOTENCY_CONFLICT) and other.data == {}
        assert other.record["idempotency_key"] != owner.record["idempotency_key"]
    assert gw.call(tok_a(), **call).reason is R.IDEMPOTENT_REPLAY
    monkeypatch.setenv("GATEWAY_SERVER_SECRET", "alternate-test-secret")
    replay = gw.call(tok_a(), **call)
    assert replay.reason is R.IDEMPOTENT_REPLAY
    assert replay.record["idempotency_key"] == owner.record["idempotency_key"]
    monkeypatch.delenv("GATEWAY_SERVER_SECRET", raising=False)
    assert gw.call(tok_a(), **call).reason is R.IDEMPOTENT_REPLAY

def test_h1_p03_reload_rejection_preserves_replay():
    """SEC-H1-P03 거부된 재적재는 상태를 바꾸지 않으며 기존 결제 replay를 유지한다."""
    gw = paid(start())
    before = gw.connectors.payment.count
    reload = gw.load_plan(tok_a(), "ir/s3-payment.json", None)
    assert reload.reason is R.PLAN_ALREADY_LOADED
    out = pay(gw)
    assert out.reason is R.IDEMPOTENT_REPLAY
    assert gw.connectors.payment.count == before == 1

def test_r35_p01_legacy_sqlite_migrates_to_actor_scoped_replay(tmp_path):
    """SEC-R35-P01: migration preserves results and nonces while isolating each actor's keys."""
    database = tmp_path / "legacy.sqlite3"
    with closing(sqlite3.connect(database)) as db:
        db.executescript("""
            CREATE TABLE idempotency_results (
                run_id TEXT NOT NULL,
                client_key TEXT NOT NULL,
                actor TEXT NOT NULL,
                lane TEXT,
                action_hash TEXT NOT NULL,
                result TEXT NOT NULL,
                PRIMARY KEY (run_id, client_key)
            );
            INSERT INTO idempotency_results VALUES ('run', 'shared', 'owner-A', 'A', 'action', '{"value": 1}');
            CREATE TABLE used_approval_nonces (nonce TEXT PRIMARY KEY NOT NULL);
            INSERT INTO used_approval_nonces VALUES ('used');
        """)
    database.chmod(0o644)
    alice = ("owner-A", "A", "run", "action")
    bob = ("owner-B", "B", "run", "other-action")
    store = IdempotencyStore(database)
    assert stat.S_IMODE(database.stat().st_mode) == 0o600
    assert store.check("shared", alice) == (R.IDEMPOTENT_REPLAY, {"value": 1})
    assert store.check("shared", bob) == (R.OK, None)
    with store.transaction():
        assert not store.claim_nonce("used")
        store.record("shared", bob, {"value": 2})

    reopened = IdempotencyStore(database)
    assert reopened._entries == {
        ("run", "owner-A", "shared"): (alice, {"value": 1}),
        ("run", "owner-B", "shared"): (bob, {"value": 2}),
    }
    assert reopened.check("shared", bob) == (R.IDEMPOTENT_REPLAY, {"value": 2})
    assert reopened.check("shared", ("owner-B", None, "run", "other-action")) == (R.IDEMPOTENCY_CONFLICT, None)
    assert reopened.check("shared", ("owner-B", "B", "run", "action")) == (R.IDEMPOTENCY_CONFLICT, None)
