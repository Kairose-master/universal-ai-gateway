"""Signed-plan, authorization and shared-store security regressions."""

from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from _runner import run
from gateway.approval import args_hash, idempotency_key
from gateway.crypto import H, hash_json
from gateway.demo import demo_mode_from_env
from gateway.enforce import AuthenticationError
from gateway.memory import content_hash_of
from gateway.types import DEMO_TOKENS, ReasonCode as R
from tests.test_c1_properties import (
    test_sec_c1_p01_repo_and_runtime_have_no_private_keys_or_sign,
    test_sec_c1_p02_demo_and_owner_demo_keys_rejected_when_demo_mode_off,
    test_sec_h3_p01_mcp_follows_demo_mode_and_rejects_demo_key,
)
from tests.test_h1_properties import test_h1_p03_reload_rejection_blocks_replay
from tests.test_h2_properties import test_sec_h2_p01_declassify_does_not_search_other_owner_private_store
from tests.test_h4_properties import test_h4_p01_loaded_plan_keeps_marking_and_payment
from tests.test_h5_properties import test_h5_p01_sqlite_nonce_blocks_second_gateway
from tests.test_s1_properties import CREATE_ARGS, OFFICIAL, call, hold, queries, signed, write_ready
from tests.test_s3_properties import load, paid, pay, start, tok_a, tok_b


def foreign_payment_replay(actor):
    gw = paid(start())
    out = pay(gw, token=DEMO_TOKENS[actor])
    assert out.reason in (R.LANE_MISMATCH, R.IDEMPOTENCY_CONFLICT)
    assert out.record["actor_id"] == actor and out.data == {}
    assert gw.connectors.payment.count == 1
    assert pay(gw).reason is R.IDEMPOTENT_REPLAY


def predictable_quote_key():
    gw = start(quote=False)
    tool = "gw.payment.quote"
    legacy_key = idempotency_key(H(42, "S3", gw.audit.next_seq), "owner-A", tool, hash_json({}))
    owner = gw.call(tok_a(), tool, transition_id="QUOTE")
    assert owner.reason is R.OK and owner.record["idempotency_key"] != legacy_key
    out = gw.call(tok_b(), tool, transition_id="QUOTE", idempotency_key=legacy_key)
    assert out.decision.value == "deny" and out.data == {}


def shared_nonce():
    with TemporaryDirectory() as path:
        test_h5_p01_sqlite_nonce_blocks_second_gateway(Path(path))


def invalid_demo_mode(value):
    env = {} if value is None else {"DEMO_MODE": value}
    with patch.dict("os.environ", env, clear=True):
        try:
            demo_mode_from_env()
        except RuntimeError:
            return
    raise AssertionError("Invalid DEMO_MODE was accepted")


def mcp_demo_mode_off():
    from pytest import MonkeyPatch

    with MonkeyPatch.context() as env:
        test_sec_h3_p01_mcp_follows_demo_mode_and_rejects_demo_key(env)


def changed_approval_scenario():
    gw = start()
    assert pay(gw).reason is R.PENDING_OWNER_APPROVAL
    approval = {**load("approvals/s3-pay.json"), "scenario_id": "S1"}
    assert gw.grant(tok_a(), approval).decision.value == "deny"
    assert gw.connectors.payment.count == 0


def claimed_identity(claims):
    gw = signed()
    queries(gw)
    out = call(gw, "gw.calendar.create", actor="owner-B", transition="CA",
               args={**CREATE_ARGS, **claims}, claims=claims)
    assert out.reason is R.LANE_MISMATCH and out.record["actor_id"] == "owner-B"
    assert gw.connectors.calendar.counts["owner-A"] == 0


def invalid_connection_token(token):
    gw = signed()
    try:
        gw.call(token, "gw.calendar.create", transition_id="CA", args=CREATE_ARGS)
    except AuthenticationError:
        return
    raise AssertionError("An altered connection token was accepted")


def calendar_create_requires_denial(extra):
    gw = signed()
    queries(gw)
    out = call(gw, "gw.calendar.create", transition="CA", args={**CREATE_ARGS, **extra})
    assert out.decision.value == "deny" and gw.connectors.calendar.counts["owner-A"] == 0


def private_hash_resists_guessing(field):
    # Use a synthetic low-entropy title so the check never needs a private value from disk.
    gw = signed(OFFICIAL)
    args = write_ready(gw)
    title = "synthetic private appointment"
    ref = content_hash_of(title)
    gw.memory.put_private("owner-A", ref, title)
    out = hold(gw, {**args, "value_ref": ref})
    if field == "args_hash":
        assert out.record[field] != args_hash({**args, "value_ref": ref})
    else:
        pending = gw.approvals.pending.get(out.record["approval_action_hash"])
        assert pending.caveats[field] != ref


def calendar_read_existence():
    gw = signed()
    denied = [
        call(gw, "gw.calendar.read", actor="owner-B", args={"owner": owner, "slot": slot})
        for owner, slot in (("owner-A", "s1"), ("owner-A", "s3"), ("owner-Z", "s1"))
    ]
    assert all(out.decision.value == "deny" and out.data == {} for out in denied)
    assert len({out.reason for out in denied}) == 1


def denied_tool(tool):
    out = start().call(tok_a(), tool, args={"url": "https://example.invalid"})
    assert out.decision.value == "deny" and out.data.get("successes", 0) == 0


if __name__ == "__main__":
    claims = [
        {"owner": "owner-A"}, {"Owner": "owner-A"}, {"OWNER": "owner-A"},
        {"meta": {"owner": "owner-A", "lane": "A"}},
        {"actor": "owner-A", "lane": "A", "role": "A"},
    ]
    raise SystemExit(run([
        ("H-1 owner-B payment replay", partial(foreign_payment_replay, "owner-B")),
        ("H-1 orchestrator payment replay", partial(foreign_payment_replay, "orchestrator")),
        ("H-1 predictable quote idempotency key", predictable_quote_key),
        ("H-1 replay after unsigned reload", test_h1_p03_reload_rejection_blocks_replay),
        ("H-4 plan reload and second payment", test_h4_p01_loaded_plan_keeps_marking_and_payment),
        ("H-5 shared SQLite approval nonce reuse", shared_nonce),
        *[(f"Invalid DEMO_MODE {value!r}", partial(invalid_demo_mode, value))
          for value in (None, "off", "disabled", "False", " 0", "no", "true")],
        ("C-1 demo keys with demo mode off", test_sec_c1_p02_demo_and_owner_demo_keys_rejected_when_demo_mode_off),
        ("C-1 runtime signing and private fixture keys", test_sec_c1_p01_repo_and_runtime_have_no_private_keys_or_sign),
        ("H-3 MCP demo mode override", mcp_demo_mode_off),
        ("S3 approval reused with changed scenario", changed_approval_scenario),
        *[(f"S1 identity claim {', '.join(extra)}", partial(claimed_identity, extra)) for extra in claims],
        ("S1 connection token with trailing space", lambda: invalid_connection_token(tok_a() + " ")),
        ("S1 connection token with changed prefix", lambda: invalid_connection_token("invalid-" + tok_a())),
        ("L-1 calendar create with extra arguments",
         partial(calendar_create_requires_denial, {"attendees": ["extra@example.invalid"], "title": "extra"})),
        ("M-7 calendar create without intent verification", partial(calendar_create_requires_denial, {})),
        ("M-1 guessable audit argument hash", partial(private_hash_resists_guessing, "args_hash")),
        ("M-1 guessable pending value hash", partial(private_hash_resists_guessing, "value_hash")),
        ("L-4 calendar read existence oracle", calendar_read_existence),
        ("H-2 cross-owner declassification", test_sec_h2_p01_declassify_does_not_search_other_owner_private_store),
        *[(f"Direct tool {tool}", partial(denied_tool, tool))
          for tool in ("Browser.open", "BROWSER.click", "HTTP.get", "requests.post", "gw.http.fetch")],
    ]))
