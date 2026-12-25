import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_attacks9 import _start, _invoke, _pay, _record, env, rec  # noqa
from test_attacks11 import _hash
import pytest

@pytest.mark.parametrize("caller", ["orchestrator", "owner-A", "owner-C"])
def test_other_caller_with_owner_signature(env, caller):
    gw, ir, _ = _start(env)
    pay = _pay(ir, 30000)
    first = _invoke(env, gw, pay, actor=caller)
    h = (first.get("pending") or {}).get("action_hash") or _hash(gw, pay)
    out = _invoke(env, gw, pay, actor=caller, approval=_record(env, "owner-B", gw.scenario_id, gw.run_id, h, nonce="p-1"))
    rec(f"e2r7.{caller}", (first["reason_code"], out["reason_code"], gw.connectors.payment.count))
    assert gw.connectors.payment.count == 0
