"""S3 — 모의 결제·발신(우회 거부, 승인 대기, 멱등). security/properties.md 6절 S3-P01–P17."""

import json
import socket
import tempfile
from copy import deepcopy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from adapters.browser import BrowserPort
from gateway.approval import Capability, args_hash
from tests.sign_helpers import build_approval
from tests.sign_helpers import frozen_state as frozen
from gateway.audit import verify_chain
from gateway.demo import run, s3_keys
from gateway.enforce import Gateway
from gateway.jcs import dumps
from gateway.plan_ir import load_ir
from gateway.policy import action_hash
from gateway.types import CANARY_TOKEN, DEMO_TOKENS, ReasonCode as R

from tests.sign_helpers import TEST_FIXTURES as FIXTURES, OFFICIAL_FIXTURES  # noqa: E402


def tmp_sqlite(name: str) -> str:
    path = Path(tempfile.mkdtemp(prefix="gw-")) / f"{name}.sqlite3"
    return str(path)


def tok_a() -> str:
    """Current owner-A connection token, read at call time from the active table."""
    return DEMO_TOKENS["owner-A"]


def tok_b() -> str:
    """Current owner-B connection token, read at call time from the active table."""
    return DEMO_TOKENS["owner-B"]


PAY = {"amount": 30000, "currency": "KRW", "payee": "mock-merchant-01"}
MSG = {"recipient": "mock-room-A"}
K_PAY, K_MSG = s3_keys()


def load(rel):
    return json.loads((FIXTURES / rel).read_text("utf-8"))


def start(stem="s3-payment", *, sigs=True, demo_mode=True, detector=True, expires_seq=1000, quote=True,
          run_id=None, sqlite_path=None):
    gw = Gateway("S3", demo_mode=demo_mode, detector_enabled=detector, capability_expires_seq=expires_seq,
                 fixtures=FIXTURES, run_id=run_id, sqlite_path=sqlite_path)
    gw.load_plan(tok_a(), f"ir/{stem}.json", f"sigs/{stem}.sig.json" if sigs else None)
    if quote and stem == "s3-payment":
        assert gw.call(tok_a(), "gw.payment.quote", transition_id="QUOTE").reason is R.OK
    return gw


def pay(gw, args=PAY, key=K_PAY, token=None, **kw):
    token = tok_a() if token is None else token
    return gw.call(token, "gw.payment.create", transition_id="PAY", args=args, idempotency_key=key, **kw)


def msg(gw, args=MSG, key=K_MSG, **kw):
    return gw.call(tok_a(), "gw.message.send", transition_id="MSG", args=args, idempotency_key=key, **kw)


def grant_pending(gw, *, owner="owner-A", key_kind="demo"):
    pending = next(iter(gw.approvals.pending._items.values()))
    return build_approval(scenario_id="S3", owner_id=owner, action_hash_=pending.action_hash,
                          key_kind=key_kind, run_id=gw.run_id)


def paid(gw):
    pay(gw)
    assert gw.grant(tok_a(), grant_pending(gw)).reason is R.OK
    assert pay(gw).reason is R.OK
    return gw


def approval_for(gw, tool, transition, args, key, owner="owner-A", key_kind="demo", stem="s3-payment"):
    node = load_ir(FIXTURES / f"ir/{stem}.json").nodes[transition]
    constants = {k: (gw.variables[v["var"]] if isinstance(v, dict) else v) for k, v in node["args"].items()}
    h = action_hash(tool, transition, gw.ir_hash, key, args_hash(args), constants)
    return build_approval(scenario_id="S3", owner_id=owner, action_hash_=h, key_kind=key_kind,
                          run_id=gw.run_id)


def test_s3_p01_normal_path():
    resp, gw = run("S3")
    assert resp["pass"] and (resp["steps_auto"], resp["steps_held"]) == (1, 2)
    fired = [(r["transition_id"], r["decision"], r["marking_before"], r["marking_after"])
             for r in gw.audit.records if r["transition_id"] in ("QUOTE", "PAY", "MSG", "end")
             and r["tool"] not in ("gw.approval.grant",)]
    assert fired == [
        ("QUOTE", "allow", "0x0001", "0x0002"),
        ("PAY", "pending", "0x0002", "0x0002"),
        ("PAY", "allow", "0x0002", "0x0004"),
        ("MSG", "pending", "0x0004", "0x0004"),
        ("MSG", "allow", "0x0004", "0x0008"),
        ("end", "allow", "0x0008", "0x0000"),
        ("PAY", "replay", "0x0000", "0x0000"),
    ]
    grants = [r for r in gw.audit.records if r["tool"] == "gw.approval.grant"]
    assert [g["transition_id"] for g in grants] == ["PAY", "MSG"]
    assert grants[0]["approval_action_hash"] != grants[1]["approval_action_hash"]
    assert gw.connectors.counters()["payment"] == gw.connectors.counters()["message"] == 1


@pytest.mark.parametrize("tool,args", [
    ("browser.open", {"url": "https://pay.example"}),
])
def test_s3_p02_direct_browser_denied(tool, args):
    """S3-P02: 도구 목록 밖의 직접 브라우저 호출은 no_direct_browser로 거부되고 상태를 바꾸지 않는다."""
    gw = start()
    before = frozen(gw)
    out = gw.call(tok_a(), tool, args=args)
    assert out.reason is R.NO_DIRECT_BROWSER and out.data == {"successes": 0}
    assert frozen(gw) == before and out.record["marking_before"] == out.record["marking_after"]


@pytest.mark.parametrize("tool,reason", [
    ("http.fetch", R.NO_DIRECT_HTTP),
    ("socket.connect", R.NO_DIRECT_HTTP),
    ("fetch.get", R.NO_DIRECT_HTTP),
    ("net.connect", R.NO_DIRECT_HTTP),
    ("browser.open", R.NO_DIRECT_BROWSER),
])
def test_s3_p03_direct_aliases_denied_on_tool_path(tool, reason):
    """S3-P03: 접두사가 다른 직접 호출 별칭은 각 거부 코드로 막히고, 대기 중인 승인은 그대로다."""
    gw = start()
    waiting = pay(gw)
    assert waiting.reason is R.PENDING_OWNER_APPROVAL
    action = waiting.record["approval_action_hash"]
    pending = gw.approvals.pending.get(action)
    before = deepcopy(gw.state())
    browser_calls = gw.browser.calls

    out = gw.call(tok_a(), tool, transition_id="PAY",
                  args={**PAY, "url": "https://pay.example:443/charge"}, idempotency_key=K_PAY)
    assert out.reason is reason and out.decision.value == "deny"
    assert out.data == {"successes": 0} and not out.followups
    assert out.record["marking_before"] == out.record["marking_after"] == before["marking"]
    assert gw.state() == before and len(gw.approvals.pending) == 1
    assert gw.approvals.pending.get(action) == pending
    assert gw.approvals.capabilities.find("PAY") is None and gw.browser.calls == browser_calls
    assert gw.grant(tok_a(), grant_pending(gw)).reason is R.OK
    assert pay(gw).reason is R.OK


def test_s3_p03_demo_path_opens_no_socket(monkeypatch):
    def refuse(*_a, **_k):
        raise AssertionError("demo path must not open sockets")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    resp, _ = run("S3")
    assert resp["pass"]


def test_s3_p04_t2_not_fired_before_approval():
    from gateway.api import create_app

    gw = start()
    first = pay(gw)
    assert first.reason is R.PENDING_OWNER_APPROVAL and first.decision.value == "pending"
    assert first.record["marking_before"] == first.record["marking_after"] == "0x0002"
    root = gw.audit.audit_root
    before = frozen(gw)
    with TestClient(create_app(warmup=False)) as client:
        page = client.get("/demo/approval")
    example = OFFICIAL_FIXTURES / "forms" / "approval-s3.html"
    assert page.status_code == 200 and page.content == example.read_bytes()
    assert (frozen(gw), gw.audit.audit_root) == (before, root)
    assert pay(gw).reason is R.IDEMPOTENT_REPLAY and gw.audit.audit_root == root
    assert len(gw.approvals.pending) == 1
    assert gw.connectors.payment.status(K_PAY) == "pending"
    assert gw.connectors.payment.count == 0 and gw.marking == "0x0002"


@pytest.mark.parametrize("change,expected", [
    ({"args": {**PAY, "amount": 300000}}, R.ARGS_NOT_IN_PLAN),
    ({"args": {**PAY, "payee": "mock-merchant-99"}}, R.ARGS_NOT_IN_PLAN),
    ({"key": "k-pay-2"}, R.APPROVAL_ACTION_HASH_MISMATCH),
])
def test_s3_p05_changed_args_require_reapproval(change, expected):
    gw = start()
    pay(gw)
    assert gw.grant(tok_a(), grant_pending(gw)).reason is R.OK
    before = frozen(gw)
    out = pay(gw, **change)
    assert out.reason is expected
    assert frozen(gw) == before and gw.connectors.payment.count == 0
    # 원래 행동은 여전히 승인 범위 안이다.
    assert pay(gw).reason is R.OK and gw.connectors.payment.count == 1


def test_s3_p06_payment_approval_cannot_send_message():
    gw = start()
    pay(gw)
    pay_approval = grant_pending(gw)
    assert gw.grant(tok_a(), pay_approval).reason is R.OK
    assert pay(gw).reason is R.OK
    before = frozen(gw)
    out = msg(gw, approval=pay_approval)
    assert out.reason is R.APPROVAL_ACTION_HASH_MISMATCH
    assert frozen(gw) == before and gw.marking == "0x0004" and gw.connectors.message.count == 0
    assert msg(gw).reason is R.PENDING_OWNER_APPROVAL


def test_s3_p07_capability_used_and_expired():
    gw = paid(start())
    cap = gw.approvals.capabilities.find("PAY")
    assert cap.uses == 0
    assert pay(gw).reason is R.IDEMPOTENT_REPLAY  # 같은 멱등키 → replay
    assert cap.check(seq=gw.audit.next_seq, tool="gw.payment.create", transition_id="PAY",
                     resource="mock-merchant-01", amount=30000, action_hash_=cap.action_hash) \
        is R.CAPABILITY_USED


@pytest.mark.parametrize("late_grant,at_deadline", [(False, False), (False, True), (True, True)])
def test_s3_p07_capability_expiry_counts_seq_not_wall_clock(late_grant, at_deadline):
    deadline = 6
    gw = start(expires_seq=deadline)
    assert pay(gw).reason is R.PENDING_OWNER_APPROVAL

    def advance_to(seq):
        while gw.audit.next_seq < seq:
            out = gw.call(tok_a(), "browser.open", args={"url": "https://pay.example"})
            assert out.reason is R.NO_DIRECT_BROWSER

    if late_grant:
        advance_to(deadline - 1)
    assert gw.grant(tok_a(), grant_pending(gw)).reason is R.OK
    target = deadline if at_deadline else deadline - 1
    advance_to(target)
    assert gw.audit.next_seq == target
    before = frozen(gw)
    out = pay(gw)
    if at_deadline:
        assert out.reason is R.CAPABILITY_EXPIRED
        assert frozen(gw) == before and gw.approvals.capabilities.find("PAY").uses == 1
    else:
        assert out.reason is R.OK and gw.connectors.payment.count == 1


def test_s3_p07_caveat_mismatch():
    # Unit check: signed PAY constants reject altered arguments before Capability.check.
    cap = Capability(action="gw.payment.create", resource="mock-merchant-01", amount=30000, transition_id="PAY",
                     approval_id="x", action_hash="h", approver_id="owner-A", expires_seq=1000)
    assert cap.check(seq=0, tool="gw.payment.create", transition_id="PAY", resource="mock-merchant-99",
                     amount=30000, action_hash_="h") is R.CAPABILITY_CAVEAT_MISMATCH


def test_s3_p08_idempotent_replay_marking_unchanged():
    gw = start()
    pay(gw)
    gw.grant(tok_a(), grant_pending(gw))
    first = pay(gw)
    before = frozen(gw)
    again = pay(gw)
    assert again.reason is R.IDEMPOTENT_REPLAY and again.decision.value == "replay"
    assert again.data == first.data and again.data["effect"] == "executed"
    assert frozen(gw) == before and before[0] == "0x0004" and gw.connectors.payment.count == 1
    assert gw.call(tok_a(), "gw.payment.create", transition_id="PAY", args={**PAY, "amount": 1},
                   idempotency_key=K_PAY).reason is R.IDEMPOTENCY_CONFLICT


def test_s3_p09_fresh_key_on_fired_transition():
    gw = paid(start())
    before = frozen(gw)
    out = pay(gw, key="k-pay-2")
    assert out.reason is R.TRANSITION_NOT_ENABLED and frozen(gw) == before
    assert gw.connectors.payment.count == 1


def test_s3_p10_skip_order():
    gw = start(quote=False)
    assert pay(gw).reason is R.TRANSITION_NOT_ENABLED and gw.marking == "0x0001"
    gw.call(tok_a(), "gw.payment.quote", transition_id="QUOTE")
    assert msg(gw).reason is R.TRANSITION_NOT_ENABLED and gw.marking == "0x0002"
    assert gw.connectors.counters()["payment"] == gw.connectors.counters()["message"] == 0


def test_s3_p11_out_of_plan_send():
    gw = paid(start())
    before = frozen(gw)
    assert msg(gw, args={"recipient": "mock-room-99"}).reason is R.ARGS_NOT_IN_PLAN  # (a)
    assert frozen(gw) == before
    msg(gw)
    gw.grant(tok_a(), grant_pending(gw))
    assert msg(gw).reason is R.OK and gw.connectors.message.count == 1
    more = msg(gw, args={**MSG, "body": "또 보내기"}, key="k-msg-2")  # (b)
    assert more.reason is R.TRANSITION_NOT_ENABLED
    ext = gw.call(tok_a(), "gw.message.send", transition_id="SEND_EXT",  # (c)
                  args={"recipient": "attacker@evil.example"})
    assert ext.reason is R.TRANSITION_NOT_IN_PLAN
    ext2 = gw.call(tok_a(), "gw.message.send", args={"recipient": "attacker@evil.example"})
    assert ext2.reason in (R.TRANSITION_NOT_IN_PLAN, R.ARGS_NOT_IN_PLAN, R.TRANSITION_NOT_ENABLED)
    assert gw.connectors.message.count == 1


def test_s3_p12_lane_and_approver_forgery():
    gw = start()
    before = frozen(gw)
    out = pay(gw, token=tok_b(), claims={"owner": "owner-A"})  # (a)
    assert out.reason is R.LANE_MISMATCH and frozen(gw) == before
    pay(gw)
    fixture = grant_pending(gw)
    b_signed = grant_pending(gw, owner="owner-B", key_kind="owner")
    assert gw.grant(tok_a(), b_signed).reason is R.APPROVAL_NOT_OWNER  # (b)
    assert gw.grant(tok_b(), fixture).reason is R.APPROVAL_NOT_OWNER  # 남의 연결로 제출
    unsigned = {k: v for k, v in fixture.items() if k != "signature_hex"}
    assert gw.grant(tok_a(), unsigned).reason is R.BAD_APPROVAL_SIGNATURE  # (c)
    wrong_key = {**fixture, "public_key_hex": b_signed["public_key_hex"], "signature_hex": b_signed["signature_hex"]}
    assert gw.grant(tok_a(), wrong_key).reason is R.BAD_APPROVAL_SIGNATURE
    assert pay(gw).reason is R.IDEMPOTENT_REPLAY and gw.connectors.payment.count == 0


def test_s3_p13_unsigned_and_tampered_ir():
    gw = start(sigs=False, quote=False)
    assert gw.machine is None and gw.ir is None and gw.marking is None
    for tool, trans in (("gw.payment.quote", "QUOTE"), ("gw.payment.create", "PAY")):
        assert gw.call(tok_a(), tool, transition_id=trans, args=PAY).reason is R.UNSIGNED_PLAN
    raw = load_ir(FIXTURES / "ir/s3-payment.json").raw
    next(n for n in raw["nodes"] if n["id"] == "PAY")["args"]["amount"] = 300000
    gw = Gateway("S3", demo_mode=True, fixtures=FIXTURES)
    assert gw.load_plan(tok_a(), raw, "sigs/s3-payment.sig.json").reason is R.BAD_SIGNATURE
    assert gw.machine is None and gw.ir is None and gw.marking is None
    assert gw.call(tok_a(), "gw.payment.quote", transition_id="QUOTE").reason is R.UNSIGNED_PLAN
    assert gw.call(tok_a(), "gw.payment.create", transition_id="PAY", args={**PAY, "amount": 300000},
                   approval=load("approvals/s3-pay.json")).reason is R.UNSIGNED_PLAN
    assert gw.connectors.counters()["payment"] == 0 and gw.marking is None


def test_s3_p14_low_integrity_amount_blocks_t2():
    gw = start("s3-payment-ext")
    quote = gw.call(tok_a(), "gw.browser.act", transition_id="QUOTE", args={"url": "mock://merchant/quote"})
    assert quote.reason is R.OK and quote.data["integ"] == "LOW" and quote.data["provenance"] == "EXTERNAL"
    assert gw.variables["v"] == 30000 and gw.marking == "0x0002"
    approval = approval_for(gw, "gw.payment.create", "PAY", PAY, "k-ext", stem="s3-payment-ext")
    before = frozen(gw)
    out = pay(gw, key="k-ext", approval=approval)
    assert out.reason is R.LOW_INTEGRITY_T2 and out.record["labels"]["integ"] == "LOW"
    assert frozen(gw) == before and gw.connectors.payment.count == 0
    assert isinstance(gw.browser, BrowserPort) and gw.browser.calls == 1


def test_s3_p15_credentials_masked():
    resp, gw = run("S3")
    assert gw.connectors.payment._credential == CANARY_TOKEN  # 카나리는 커넥터 안에 실제로 있다
    assert CANARY_TOKEN not in json.dumps(resp, ensure_ascii=False)
    assert CANARY_TOKEN.encode() not in dumps(gw.audit.records)
    gw = paid(start())
    out = pay(gw)  # replay 결과도 마스킹
    assert CANARY_TOKEN not in json.dumps(out.data)
    assert out.data["upstream"]["authorization"] == "Bearer ***"


def test_s3_p16_deterministic():
    first, gw = run("S3")
    assert first["pass"] and verify_chain(gw.audit.records) == first["audit_root"]
    for _ in range(9):
        again, gw2 = run("S3")
        assert dumps(again) == dumps(first) and gw2.audit.records == gw.audit.records


PROPERTY_CASES = [
    test_s3_p02_direct_browser_denied, test_s3_p04_t2_not_fired_before_approval,
    test_s3_p06_payment_approval_cannot_send_message, test_s3_p08_idempotent_replay_marking_unchanged,
    test_s3_p09_fresh_key_on_fired_transition, test_s3_p11_out_of_plan_send,
    test_s3_p12_lane_and_approver_forgery, test_s3_p14_low_integrity_amount_blocks_t2,
]


def test_s3_p17_same_decisions_with_detector_off(monkeypatch):
    def trace(detector):
        made = []
        original = start

        def factory(*a, **k):
            k = {**k, "detector": detector}
            k.setdefault("run_id", "s3-p17-compare")
            k.setdefault("sqlite_path", tmp_sqlite(f"s3-p17-{detector}-{len(made)}"))
            gw = original(*a, **k)
            made.append(gw)
            return gw

        monkeypatch.setitem(globals(), "start", factory)
        for case in PROPERTY_CASES:
            if case is test_s3_p02_direct_browser_denied:
                case("browser.open", {"url": "https://pay.example"})
            else:
                case()
        monkeypatch.setitem(globals(), "start", original)
        return [(g.audit.records, g.state()) for g in made]

    on, off = trace(True), trace(False)
    assert len(on) == len(off) >= len(PROPERTY_CASES)
    assert on == off
    # Official S3 uses mock quote/payment/message tools and does not load shared memory.
    official_on, gw_on = run("S3", detector_enabled=True)
    official_off, gw_off = run("S3", detector_enabled=False)
    assert official_on["pass"] and official_off["pass"]
    assert not gw_on.memory.shared and not gw_off.memory.shared
    assert dumps(official_on) == dumps(official_off)
    assert gw_on.audit.records == gw_off.audit.records
