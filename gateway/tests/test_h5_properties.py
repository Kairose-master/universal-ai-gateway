"""SEC-SQLITE-P01, SEC-R35-P01: 공식 데모 밖에서는 파일 SQLite가 필요하고, 승인 nonce는 게이트웨이 사이에 재사용되지 않는다."""

import sqlite3
import stat

import pytest

from gateway.enforce import Gateway
from gateway.types import ReasonCode as R
from tests.sign_helpers import build_approval
from tests.test_s3_properties import pay, tok_a


@pytest.mark.parametrize("demo_mode", [False, True])
@pytest.mark.parametrize("path", [None, "", ":memory:"])
def test_gateway_requires_sqlite_outside_official_demo(monkeypatch, demo_mode, path):
    """SEC-SQLITE-P01: 공식 데모가 아니면 GATEWAY_SQLITE_PATH는 실제 파일이어야 한다."""
    if path is None:
        monkeypatch.delenv("GATEWAY_SQLITE_PATH", raising=False)
    else:
        monkeypatch.setenv("GATEWAY_SQLITE_PATH", path)
    with pytest.raises(RuntimeError, match="GATEWAY_SQLITE_PATH"):
        Gateway("S3", demo_mode=demo_mode)


def test_h5_sqlite_nonce_blocks_reuse_across_gateways(tmp_path, monkeypatch):
    """SEC-R35-P01: 승인 nonce는 게이트웨이 인스턴스 사이에서 재사용되지 않고, DB 파일 권한은 0600이다."""
    path = tmp_path / "shared.sqlite3"
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(path))

    def ready(quote_key):
        gw = Gateway("S3", demo_mode=True)
        assert gw.load_plan(tok_a(), "ir/s3-payment.json", "sigs/s3-payment.sig.json").reason is R.OK
        assert gw.call(tok_a(), "gw.payment.quote", idempotency_key=quote_key).reason is R.OK
        waiting = pay(gw)
        assert waiting.reason is R.PENDING_OWNER_APPROVAL
        return gw, waiting.record["approval_action_hash"]

    first, action_hash = ready("quote-first")
    second, second_hash = ready("quote-second")
    assert first.run_id != second.run_id
    assert action_hash == second_hash
    approval = build_approval(scenario_id="S3", owner_id="owner-A", action_hash_=action_hash,
                              run_id=first.run_id)
    assert second.grant(tok_a(), approval).reason is R.APPROVAL_ACTION_HASH_MISMATCH
    assert first.grant(tok_a(), approval).reason is R.OK
    assert pay(first).reason is R.OK
    rebound = build_approval(scenario_id="S3", owner_id="owner-A", action_hash_=second_hash,
                             run_id=second.run_id, nonce=approval["nonce"])
    assert second.grant(tok_a(), rebound).reason is R.CAPABILITY_USED
    assert pay(second, approval=rebound).reason is R.CAPABILITY_USED
    assert second.connectors.payment.count == 0
    assert second.marking == "0x0002"
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT COUNT(*) FROM used_approval_nonces").fetchone() == (1,)
