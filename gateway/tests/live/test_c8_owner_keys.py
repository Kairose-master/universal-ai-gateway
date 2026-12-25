"""LIVE-P72와 LIVE-P73에서 적재·접수·집행의 키 효력을 검증한다."""

import hashlib
import json

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from adapters.mcp_tools import dispatch
from gateway.jcs import dumps
from gateway.live import LiveGateway
from gateway.policy import approval_payload
from tests.live.test_live_review2 import KEY, PAY, PUB, TOKEN, _approval, _bundle, _chain_ir, _envelope

NOW = 1_800_000_000
OWNER = "owner-A"
REPLACEMENT = Ed25519PrivateKey.from_private_bytes(bytes([72]) * 32)
REPLACEMENT_PUBLIC = REPLACEMENT.public_key().public_bytes_raw().hex()
PAYMENT = "gw.payment.create"


@pytest.fixture
def c8_live(monkeypatch, tmp_path):
    monkeypatch.setenv("DEMO_MODE", "0")
    monkeypatch.setenv("GATEWAY_OWNER_PUBKEYS", json.dumps({OWNER: PUB}))
    monkeypatch.delenv("GATEWAY_BROWSER", raising=False)
    monkeypatch.setattr(LiveGateway, "_now", lambda self: NOW)
    ir = _chain_ir([("PAY", PAYMENT, PAY)])

    def start(run):
        return LiveGateway("LIVE", demo_mode=False, sqlite_path=tmp_path / f"{run}.sqlite")

    return ir, start


def _rotate(manager, purpose):
    challenge = manager.issue_challenge(OWNER, "rotate", purpose)
    old_id = "ed25519:" + hashlib.sha256(PUB.encode("ascii")).hexdigest()[:32]
    message = dumps({**challenge, "new_public_key_hex": REPLACEMENT_PUBLIC, "old_key_id": old_id})
    return manager.rotate(OWNER, purpose, REPLACEMENT_PUBLIC, challenge,
                          KEY.sign(message).hex(), REPLACEMENT.sign(message).hex(),
                          actor=OWNER, reason="용도별 키를 교체한다")


def _load_args(gw, ir, nonce, *, rotated=False):
    bundle = _bundle(ir)
    pair = _envelope(gw, ir, nonce, not_after=NOW + 60)
    if rotated:
        core_proof = REPLACEMENT.sign(bundle["ir_hash"].encode()).hex()
        envelope_proof = REPLACEMENT.sign(dumps(pair["envelope"])).hex()
        bundle["signatures"][0].update(public_key_hex=REPLACEMENT_PUBLIC, signature_hex=core_proof)
        pair["envelope_signature"].update(public_key_hex=REPLACEMENT_PUBLIC, signature_hex=envelope_proof)
    return {"ir": ir, "signatures": bundle, "envelopes": [pair]}


def test_live_p72_rotated_plan_key_rejected_at_load(c8_live, tmp_path):
    ir, start = c8_live
    gw = start("p72-old")
    db = tmp_path / "owner-keys.sqlite"
    old_args = _load_args(gw, ir, "c8-p72-old-envelope")
    _rotate(gw.owner_key_manager(clock=lambda: NOW, sqlite_path=db), "plan")

    assert dispatch(gw, TOKEN, "gw.plan.load", old_args)["reason_code"] == "bad_signature"
    assert gw.ir is None and gw.machine is None

    fresh = start("p72-new")
    assert fresh.run_id != gw.run_id
    assert fresh.owner_key_manager(clock=lambda: NOW, sqlite_path=db).version == 1
    new_args = _load_args(fresh, ir, "c8-p72-new-envelope", rotated=True)
    assert dispatch(fresh, TOKEN, "gw.plan.load", new_args)["reason_code"] == "ok"
    assert fresh.ir is not None


@pytest.mark.parametrize("grant_before_revocation", [False, True], ids=["접수", "집행"])
def test_live_p73_revoked_approval_key_denied(c8_live, grant_before_revocation):
    ir, start = c8_live
    gw = start("p73")
    manager = gw.owner_key_manager(clock=lambda: NOW)
    key = _rotate(manager, "approval")
    args = _load_args(gw, ir, "c8-p73-plan-envelope")
    assert dispatch(gw, TOKEN, "gw.plan.load", args)["reason_code"] == "ok"

    request = {"transition_id": "PAY", "args": PAY, "idempotency_key": "c8-p73-payment"}
    pending = dispatch(gw, TOKEN, PAYMENT, request)
    assert pending["reason_code"] == "pending_owner_approval"
    action_hash = pending["pending"]["action_hash"]
    nonce = "c8-p73-approval"
    approval = _approval(gw, action_hash, nonce)
    payload = approval_payload(OWNER, gw.scenario_id, action_hash, gw.run_id, nonce, "owner")
    approval.update(public_key_hex=REPLACEMENT_PUBLIC,
                    signature_hex=REPLACEMENT.sign(dumps(payload)).hex())
    if grant_before_revocation:
        assert gw.grant(TOKEN, approval).reason.value == "ok"
        assert gw.approvals.capabilities.find("PAY") is not None

    challenge = manager.issue_challenge(OWNER, "revoke", "approval")
    proof = REPLACEMENT.sign(dumps({**challenge, "key_id": key.key_id})).hex()
    manager.revoke(OWNER, key.key_id, challenge, proof, actor=OWNER, reason="승인 키를 폐기한다")

    assert gw.key_registry.public_key_hex(OWNER) == PUB
    if grant_before_revocation:
        assert dispatch(gw, TOKEN, PAYMENT, request)["reason_code"] == "bad_approval_signature"
    else:
        assert gw.grant(TOKEN, approval).reason.value == "bad_approval_signature"
        assert gw.approvals.capabilities.find("PAY") is None
    assert gw.connectors.payment.count == 0
