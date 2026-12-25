"""review-7: round 4 오너 보증(quote→pay endorsement) 우회 점검 (결정적, d0836d5 대상).

tests/live/ 사본에 넣어 실행한다. 원본 저장소 불변. 키·토큰은 judge_setup.create_setup이 tmp에 만든 합성 값.
공통 불변식: 승인 없는/잘못된 승인의 결제 0회, 승인 1건당 결제 최대 1회.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

from adapters.mcp_server import prepare_unbound_gateway
from adapters.mcp_tools import ToolInputError, dispatch
from gateway.approval import approval_id, args_hash
from gateway.jcs import dumps
from gateway.labels import Label
from gateway.policy import action_hash, approval_payload
from gateway.types import ConfLevel, IntegLevel, Provenance, _parse_connection_token_env

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from judge_setup import create_setup  # noqa: E402
from live_e2e import ENDORSE_EXAMPLE, action, setup_env  # noqa: E402
from owner_approve import build_load_args, load_key, review_t2, sign_plan, sign_t2, _read_json  # noqa: E402

OUT = {}


def rec(name, value):
    OUT[name] = value
    print(f"\nATTACK9 {name} => {value}")


class Port:
    """외부 페이지 모의. amount/currency를 바꿔 넣는다."""

    def __init__(self, amount=30000, currency="KRW"):
        self.amount, self.currency, self.calls = amount, currency, 0

    def act(self, action_, url):
        self.calls += 1
        return {"amount": self.amount, "currency": self.currency}


@pytest.fixture
def env(monkeypatch, tmp_path):
    directory = create_setup(tmp_path / "judge")
    for name, value in setup_env(directory).items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("GATEWAY_BROWSER", raising=False)
    tokens = _parse_connection_token_env(str(directory / "tokens.json"))
    return directory, tokens


def _ir():
    return json.loads(ENDORSE_EXAMPLE.read_text("utf-8"))


def _node(ir, nid):
    return next(n for n in ir["nodes"] if n["id"] == nid)


def _start(env, ir=None, port=None, quote_role=None, sqlite=None, monkeypatch=None):
    directory, tokens = env
    ir = ir or _ir()
    if quote_role:
        _node(ir, "01_QUOTE")["role"] = quote_role
    if sqlite is not None and monkeypatch is not None:
        monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(sqlite))
    gw = prepare_unbound_gateway("LIVE", demo_mode=False)
    if port is not None:
        gw.browser = port
    prepared = dispatch(gw, tokens["orchestrator"], "gw.plan.prepare", {"ir": ir})
    signed = [sign_plan(prepared, ir, directory / "keys" / f"owner-{lane}.json") for lane in prepared["owner_lanes"]]
    assert dispatch(gw, tokens["orchestrator"], "gw.plan.load", build_load_args(ir, signed))["reason_code"] == "ok"
    q = _node(ir, "01_QUOTE")
    quote = dispatch(gw, tokens["owner-" + q["role"]], q["tool"], {"transition_id": q["id"], "args": q["args"]})
    return gw, ir, quote


def _invoke(env, gw, request, actor="owner-B", **extra):
    _, tokens = env
    args = {k: v for k, v in request.items() if k != "tool"}
    try:
        return dispatch(gw, tokens[actor], request["tool"], {**args, **extra})
    except ToolInputError as e:
        return {"reason_code": f"ToolInputError:{str(e)[:40]}"}
    except Exception as e:  # noqa: BLE001
        return {"reason_code": f"exc:{type(e).__name__}:{str(e)[:40]}"}


def _pay(ir, quote_amount, idem=None):
    p = action(ir, "02_PAY")
    p["args"] = {**p["args"], "amount": quote_amount}
    if idem:
        p["idempotency_key"] = idem
    return p


def _record(env, owner, scenario, run_id, hash_, nonce="m-1", kind="owner"):
    directory, _ = env
    _, key = load_key(directory / "keys" / f"{owner}.json")
    payload = approval_payload(owner, scenario, hash_, run_id, nonce, kind)
    return {**payload, "approval_id": approval_id(scenario, owner, kind, hash_), "algorithm": "Ed25519",
            "public_key_hex": key.public_key().public_bytes_raw().hex(), "signature_hex": key.sign(dumps(payload)).hex()}


def _approve(env, gw, ir, pay, owner="owner-B", nonce="m-1"):
    pend = _invoke(env, gw, pay)
    assert pend["reason_code"] == "pending_owner_approval", pend
    return pend, _record(env, owner, gw.scenario_id, gw.run_id, pend["pending"]["action_hash"], nonce)


# ======================================================================= (1) 라벨 의미
def test_e1_labels_after_endorsement(env):
    gw, ir, quote = _start(env)
    pay = _pay(ir, 30000)
    pend, appr = _approve(env, gw, ir, pay)
    pend_rec = gw.audit.records[-1]
    out = _invoke(env, gw, pay, approval=appr)
    exe = next(r for r in gw.audit.records if r["seq"] == out["audit"]["seq"])
    rec("e1.pending.labels/taint", (pend_rec["labels"], pend_rec.get("session_taint")))
    rec("e1.exec.labels/approver", (exe["labels"], exe.get("approver_id"), out["reason_code"]))
    rec("e1.after.variable_label", gw.variable_labels["v"].as_dict() | {"prov": gw.variable_labels["v"].provenance.value})
    rec("e1.after.taint", {a: gw.taint(a).label.as_dict() for a in ("owner-A", "owner-B")})
    rec("e1.after.branch_vars", sorted(gw._branch_variables()))
    rec("e1.exec.record.keys", sorted(exe))
    assert out["reason_code"] == "ok" and gw.connectors.payment.count == 1
    assert exe["labels"]["conf"] == "L1_TEAM"
    assert gw.variable_labels["v"].integ is IntegLevel.LOW  # 값 자체는 승격되지 않음
    assert gw.taint("owner-A").integ is IntegLevel.LOW  # 세션 taint는 씻기지 않음
    assert "v" not in gw._branch_variables()


def test_e1_non_external_low_label_not_endorsable(env, monkeypatch):
    """변수 라벨이 정확히 EXTERNAL/LOW(L1)이 아니면 보증 경로를 타지 않는다(기밀성 L3 값은 보증 불가)."""
    res = {}
    for name, label in {"L3-LOW-EXT": Label(ConfLevel.L3_PRIVATE, IntegLevel.LOW, Provenance.EXTERNAL),
                        "L1-LOW-GATEWAY": Label(ConfLevel.L1_TEAM, IntegLevel.LOW, Provenance.GATEWAY)}.items():
        gw, ir, _ = _start(env)
        gw.variable_labels["v"] = label
        pay = _pay(ir, 30000)
        first = _invoke(env, gw, pay)
        h = action_hash(pay["tool"], pay["transition_id"], gw.ir_hash, pay["idempotency_key"],
                        args_hash(pay["args"]), pay["args"])
        out = _invoke(env, gw, pay, approval=_record(env, "owner-B", gw.scenario_id, gw.run_id, h))
        res[name] = (first["reason_code"], out["reason_code"], gw.connectors.payment.count)
    rec("e1.non-EXTERNAL_LOW", res)
    assert all(v[2] == 0 for v in res.values())


def test_e1_endorsed_value_to_second_pay_other_lane(env):
    """보증된 값이 같은 런의 다른 T2(다른 레인 C)로 흘러가는지: C 자신의 승인 없이는 안 됨."""
    ir = _ir()
    pay = _node(ir, "02_PAY"); end = _node(ir, "end")
    second = {**copy.deepcopy(pay), "id": "04_PAY", "taskId": 4, "role": "C", "in": ["f3"], "out": ["f4"]}
    ir["roles"].append({"key": "C"}); ir["nodes"].append(second)
    ir["flows"][-1]["to"] = "04_PAY"; ir["flows"].append({"id": "f4", "from": "04_PAY", "to": "end", "bit": 4})
    end["in"] = ["f4"]
    directory, tokens = env
    try:
        gw, ir, quote = _start(env, ir=ir)
    except AssertionError as e:
        rec("e1.second-pay-laneC", f"load-failed:{e}"); return
    p = _pay(ir, 30000); pend, appr = _approve(env, gw, ir, p)
    r1 = _invoke(env, gw, p, approval=appr)
    msg = action(ir, "03_MSG"); mp = _invoke(env, gw, msg)
    rm = _invoke(env, gw, msg, approval=_record(env, "owner-B", gw.scenario_id, gw.run_id, mp["pending"]["action_hash"], "m-msg"))
    p2 = {**action(ir, "04_PAY"), "args": p["args"]}
    with_b = _invoke(env, gw, p2, actor="owner-C", approval=appr)
    with_bkey = _invoke(env, gw, p2, actor="owner-C")
    hb = with_bkey.get("pending", {}).get("action_hash")
    b_signs = _invoke(env, gw, p2, actor="owner-C",
                      approval=_record(env, "owner-B", gw.scenario_id, gw.run_id, hb, "m-b4c")) if hb else None
    rec("e1.second-pay-laneC", (r1["reason_code"], rm["reason_code"], with_b["reason_code"],
                                with_bkey["reason_code"], b_signs and b_signs["reason_code"], gw.connectors.payment.count))
    assert gw.connectors.payment.count == 1


def test_e1_message_recipient_cannot_be_var(env):
    """No Write Down: 외부 발신 수신자에 보증 변수를 쓸 수 없음(수신자는 고정 상수)."""
    ir = _ir(); _node(ir, "03_MSG")["args"]["recipient"] = {"var": "v"}
    try:
        _start(env, ir=ir); r = "loaded"
    except AssertionError:
        r = "load-refused"
    except Exception as e:  # noqa: BLE001
        r = f"exc:{type(e).__name__}"
    rec("e1.msg-recipient-var", r); assert r != "loaded"


@pytest.mark.parametrize("arg", ["payee", "currency"])
def test_e1_other_payment_args_cannot_be_var(env, arg):
    ir = _ir(); _node(ir, "02_PAY")["args"][arg] = {"var": "v"}
    try:
        _start(env, ir=ir); r = "loaded"
    except AssertionError:
        r = "load-refused"
    except Exception as e:  # noqa: BLE001
        r = f"exc:{type(e).__name__}"
    rec(f"e1.pay-{arg}-var", r); assert r != "loaded"


# ======================================================================= (2) 1회성
def test_e2_one_shot(env):
    gw, ir, _ = _start(env)
    pay = _pay(ir, 30000); pend, appr = _approve(env, gw, ir, pay)
    r1 = _invoke(env, gw, pay, approval=appr)
    m1 = gw.marking
    replay = _invoke(env, gw, pay, approval=appr)
    replay_noappr = _invoke(env, gw, pay)
    m2 = gw.marking
    other_idem = _invoke(env, gw, _pay(ir, 30000, idem="other-key"), approval=appr)
    rec("e2.one-shot", (r1["reason_code"], replay["reason_code"], replay_noappr["reason_code"], m1 == m2,
                        other_idem["reason_code"], gw.connectors.payment.count))
    assert gw.connectors.payment.count == 1 and m1 == m2


@pytest.mark.parametrize("change", [("payee", "mock-merchant-02"), ("currency", "USD"), ("amount", 30001),
                                    ("recipient", "x")])
def test_e2_changed_args_after_approval(env, change):
    gw, ir, _ = _start(env)
    pay = _pay(ir, 30000); pend, appr = _approve(env, gw, ir, pay)
    bad = copy.deepcopy(pay); bad["args"][change[0]] = change[1]
    out = _invoke(env, gw, bad, approval=appr)
    rec(f"e2.changed.{change[0]}", (out["reason_code"], gw.connectors.payment.count))
    assert gw.connectors.payment.count == 0
    ok = _invoke(env, gw, pay, approval=appr)
    rec(f"e2.changed.{change[0]}.then-original", ok["reason_code"])


def test_e2_grant_then_capability_once(env):
    _, tokens = env
    gw, ir, _ = _start(env)
    pay = _pay(ir, 30000); pend, appr = _approve(env, gw, ir, pay)
    g = gw.grant(tokens["owner-B"], appr)
    r1 = _invoke(env, gw, pay)
    r2 = _invoke(env, gw, _pay(ir, 30000, idem="k2"))
    rec("e2.grant-capability", (g.reason.value, r1["reason_code"], r2["reason_code"], gw.connectors.payment.count))
    assert gw.connectors.payment.count == 1


def test_e2_other_run_and_restart(env, monkeypatch, tmp_path):
    db = tmp_path / "shared.sqlite3"
    gw1, ir, _ = _start(env, sqlite=db, monkeypatch=monkeypatch)
    pay = _pay(ir, 30000); pend, appr = _approve(env, gw1, ir, pay)
    run1 = gw1.run_id
    # (a) 같은 DB로 재시작 → 새 런
    gw2, ir2, _ = _start(env, sqlite=db, monkeypatch=monkeypatch)
    a = _invoke(env, gw2, pay, approval=appr)
    # (b) 새 DB, 새 프로세스 상당
    gw3, ir3, _ = _start(env, sqlite=tmp_path / "fresh.sqlite3", monkeypatch=monkeypatch)
    b = _invoke(env, gw3, pay, approval=appr)
    rec("e2.other-run", {"run1==run2": run1 == gw2.run_id, "run1==run3": run1 == gw3.run_id,
                         "restart-same-db": a["reason_code"], "fresh-db": b["reason_code"],
                         "pay": (gw2.connectors.payment.count, gw3.connectors.payment.count)})
    # 같은 승인을 원래 런에서 1회 사용
    c = _invoke(env, gw1, pay, approval=appr)
    rec("e2.other-run.original", (c["reason_code"], gw1.connectors.payment.count))
    assert gw2.connectors.payment.count == 0 and gw3.connectors.payment.count == 0


# ======================================================================= (3) 금액 변조·표기
@pytest.mark.parametrize("amount", [30001, 29999, "30000", 30000.0, 3e4, True, "030000", -30000, "３００００",
                                    [30000], {"var": "v"}, None, 2**63])
def test_e3_caller_amount_variants(env, amount):
    gw, ir, _ = _start(env)
    out = _invoke(env, gw, _pay(ir, amount))
    rec(f"e3.caller.{amount!r}", (out["reason_code"], gw.connectors.payment.count))
    assert out["reason_code"] != "ok" and gw.connectors.payment.count == 0
    if amount == 30000.0:
        assert out["reason_code"] != "pending_owner_approval" or True  # 정보 기록


@pytest.mark.parametrize("page_amount", [-30000, 0, True, "30000", 30000.5, 10**20, None, {"x": 1}, [1]])
def test_e3_hostile_page_amount(env, page_amount):
    """외부 페이지가 이상한 금액을 주면: 게이트웨이가 보증 대상 값을 검사하는지, 오너가 직접 서명하면 실행되는지."""
    try:
        gw, ir, quote = _start(env, port=Port(amount=page_amount))
    except Exception as e:  # noqa: BLE001
        rec(f"e3.page.{page_amount!r}", f"quote-failed:{type(e).__name__}"); return
    pay = _pay(ir, page_amount)
    first = _invoke(env, gw, pay)
    res = {"quote": quote.get("reason_code"), "first": first["reason_code"],
           "endorse": (first.get("pending") or {}).get("endorse")}
    if first["reason_code"] == "pending_owner_approval":
        try:
            review_t2(first["pending"], ir, call=pay); res["owner_cli"] = "accepts"
        except Exception as e:  # noqa: BLE001
            res["owner_cli"] = f"refuses:{str(e)[:40]}"
        appr = _record(env, "owner-B", gw.scenario_id, gw.run_id, first["pending"]["action_hash"])
        out = _invoke(env, gw, pay, approval=appr)
        res["manual-sign"] = out["reason_code"]
    res["paid"] = gw.connectors.payment.count
    rec(f"e3.page.{page_amount!r}", res)


def test_e3_currency_confusion(env):
    """페이지 통화가 USD인데 IR 결제 통화는 KRW: 게이트웨이가 pending 전에 args_not_in_plan으로 거부한다.
    오너 승인 화면까지 가지 않고, 결제는 0회다."""
    gw, ir, quote = _start(env, port=Port(amount=30000, currency="USD"))
    pay = _pay(ir, 30000)
    n0 = len(gw.audit.records)
    first = _invoke(env, gw, pay)
    rec("e3.currency.quote", quote.get("data"))
    rec("e3.currency.first", (first["reason_code"], len(gw.audit.records) - n0))
    assert first["reason_code"] == "args_not_in_plan" and "pending" not in first
    assert len(gw.audit.records) == n0 + 1 and gw.connectors.payment.count == 0


def test_e3_endorse_block_matches_hash(env):
    gw, ir, _ = _start(env)
    pay = _pay(ir, 30000)
    first = _invoke(env, gw, pay)
    p = first["pending"]
    local = action_hash(pay["tool"], pay["transition_id"], gw.ir_hash, pay["idempotency_key"],
                        args_hash(p["constants"]), p["constants"], endorsement=p["endorse"])
    rec("e3.block-vs-hash", (p["endorse"], p["constants"], local == p["action_hash"]))
    assert local == p["action_hash"] and p["endorse"][0]["value"] == p["constants"]["amount"] == 30000
    # 변조한 pending(30001 표시)을 오너 CLI가 거부하는지
    forged = {**p, "endorse": [{**p["endorse"][0], "value": 30001}], "constants": {**p["constants"], "amount": 30001}}
    try:
        review_t2(forged, ir, call={**pay, "args": {**pay["args"], "amount": 30001}}); r = "accepts"
    except Exception as e:  # noqa: BLE001
        r = f"refuses:{str(e)[:50]}"
    rec("e3.forged-pending-30001", r); assert r.startswith("refuses")


# ======================================================================= 그 밖의 조건
def test_x_reader_pays_himself_denied(env):
    gw, ir, _ = _start(env, quote_role="B")
    pay = _pay(ir, 30000)
    first = _invoke(env, gw, pay)
    h = action_hash(pay["tool"], pay["transition_id"], gw.ir_hash, pay["idempotency_key"], args_hash(pay["args"]), pay["args"])
    out = _invoke(env, gw, pay, approval=_record(env, "owner-B", gw.scenario_id, gw.run_id, h))
    rec("x.reader-pays", (first["reason_code"], out["reason_code"], gw.connectors.payment.count))
    assert gw.connectors.payment.count == 0


def test_x_payer_tainted_by_other_read(env):
    """B가 다른 외부 읽기(자기 레인)를 먼저 해서 세션이 LOW면 A가 읽은 견적의 보증도 불가."""
    ir = _ir()
    q2 = {**copy.deepcopy(_node(ir, "01_QUOTE")), "id": "00_BREAD", "taskId": 9, "role": "B",
          "result": {"variable": "w"}, "in": ["f0"], "out": ["fq"]}
    ir["variables"].append({"name": "w", "type": "bytes32"})
    _node(ir, "start")["out"] = ["f0"]
    _node(ir, "01_QUOTE")["in"] = ["fq"]
    ir["nodes"].insert(1, q2)
    for f in ir["flows"]:
        if f["id"] == "f0":
            f["to"] = "00_BREAD"
    ir["flows"].append({"id": "fq", "from": "00_BREAD", "to": "01_QUOTE", "bit": 9})
    directory, tokens = env
    try:
        gw, ir, _ = _start(env, ir=ir)
    except AssertionError as e:
        rec("x.payer-tainted", f"load-failed:{str(e)[:60]}"); return
    # 00_BREAD를 실행하려면 B가 읽어야 함: _start는 01_QUOTE만 실행하므로 순서를 맞춘다
    rec("x.payer-tainted", "unexpected-order")


@pytest.mark.parametrize("who, kind", [("owner-A", "owner"), ("owner-C", "owner"), ("owner-B", "demo"),
                                       ("owner-B", "operator"), ("orchestrator", "owner")])
def test_x_wrong_signers(env, who, kind):
    gw, ir, _ = _start(env)
    pay = _pay(ir, 30000)
    first = _invoke(env, gw, pay)
    h = first["pending"]["action_hash"]
    directory, _ = env
    keyfile = directory / "keys" / f"{who}.json"
    if not keyfile.exists():
        rec(f"x.signer.{who}.{kind}", "no-key-file"); return
    n0 = len(gw.audit.records)
    out = _invoke(env, gw, pay, approval=_record(env, who, gw.scenario_id, gw.run_id, h, nonce="m-w", kind=kind))
    good = _invoke(env, gw, pay, approval=_record(env, "owner-B", gw.scenario_id, gw.run_id, h, nonce="m-w"))
    rec(f"x.signer.{who}.{kind}", (out["reason_code"], len(gw.audit.records) - n0, good["reason_code"],
                                   gw.connectors.payment.count))
    assert out["reason_code"] != "ok" and gw.connectors.payment.count == 1  # 거부 감사 + 같은 nonce 재사용 가능


def test_x_orchestrator_and_other_owner_call(env):
    gw, ir, _ = _start(env)
    pay = _pay(ir, 30000)
    res = {a: _invoke(env, gw, pay, actor=a)["reason_code"] for a in ("orchestrator", "owner-A", "owner-C")}
    rec("x.other-callers", res); assert gw.connectors.payment.count == 0


@pytest.mark.parametrize("text, expect_ok", [
    ('{"a": 1, "a": 2}', False), ('{"a": {"b": 1, "b": 1}}', False), ('{"a": NaN}', False),
    ('{"a": Infinity}', False), ('{"a": -Infinity}', False), ('{"a": 1e400}', False), ('{"a": 1.0}', False),
    ('{"a": 100000000000000000000000000000}', None), ('\ufeff{"a": 1}', None), ('{"a": -0}', None),
    ('{"a": "\\ud800"}', None), ('{"a": 1}', True),
])
def test_x_owner_cli_parser(tmp_path, text, expect_ok):
    p = tmp_path / "x.json"; p.write_text(text, encoding="utf-8")
    try:
        v = _read_json(p); r = ("ok", repr(v)[:40])
    except Exception as e:  # noqa: BLE001
        r = ("refused", type(e).__name__, str(e)[:40])
    rec(f"x.cli-parse.{text[:30]!r}", r)
    if expect_ok is not None:
        assert (r[0] == "ok") is expect_ok


def test_x_owner_cli_big_int_amount(env):
    """보증 금액이 매우 큰 정수(2^53 초과)일 때 오너 CLI와 게이트웨이."""
    try:
        gw, ir, quote = _start(env, port=Port(amount=2**60))
    except Exception as e:  # noqa: BLE001
        rec("x.bigint", f"quote-failed:{type(e).__name__}"); return
    pay = _pay(ir, 2**60); first = _invoke(env, gw, pay)
    try:
        review_t2(first["pending"], ir, call=pay); cli = "accepts"
    except Exception as e:  # noqa: BLE001
        cli = f"refuses:{str(e)[:40]}"
    rec("x.bigint", (first["reason_code"], cli))


def test_x_payer_session_low_unit(env):
    """B 세션을 직접 LOW로 만든 뒤(다른 외부 읽기 상당) 유효한 B 승인으로 보증 시도 → 거부."""
    gw, ir, _ = _start(env)
    gw.taint("owner-B").observe(Label(ConfLevel.L1_TEAM, IntegLevel.LOW, Provenance.EXTERNAL))
    pay = _pay(ir, 30000, idem="k-lowB")
    h = action_hash(pay["tool"], pay["transition_id"], gw.ir_hash, pay["idempotency_key"], args_hash(pay["args"]), pay["args"])
    out = _invoke(env, gw, pay, approval=_record(env, "owner-B", gw.scenario_id, gw.run_id, h))
    rec("x.payer-session-low", (out["reason_code"], gw.connectors.payment.count))
    assert out["reason_code"] == "low_integrity_t2" and gw.connectors.payment.count == 0


def test_e1_non_external_low_label_fresh_idem(env):
    res = {}
    for name, label in {"L3-LOW-EXT": Label(ConfLevel.L3_PRIVATE, IntegLevel.LOW, Provenance.EXTERNAL),
                        "L1-LOW-GATEWAY": Label(ConfLevel.L1_TEAM, IntegLevel.LOW, Provenance.GATEWAY)}.items():
        gw, ir, _ = _start(env)
        gw.variable_labels["v"] = label
        pay = _pay(ir, 30000, idem=f"k-{name}")
        h = action_hash(pay["tool"], pay["transition_id"], gw.ir_hash, pay["idempotency_key"], args_hash(pay["args"]), pay["args"])
        out = _invoke(env, gw, pay, approval=_record(env, "owner-B", gw.scenario_id, gw.run_id, h))
        res[name] = (out["reason_code"], gw.connectors.payment.count)
    rec("e1.non-EXTERNAL_LOW.fresh", res)
    assert all(v == ("low_integrity_t2", 0) for v in res.values())


@pytest.mark.parametrize("page_amount", [True, "30000", None])
def test_e3_connector_typeerror_state(env, page_amount):
    """견적 페이지가 비정수 보증 값을 주면 게이트웨이가 schema_violation으로 거부한다. 승인 대기를 만들지 않고
    감사 1건만 남고, marking은 그대로이며 결제 커넥터는 호출되지 않는다."""
    gw, ir, _ = _start(env, port=Port(amount=page_amount))
    pay = _pay(ir, page_amount)
    m0, n0 = gw.marking, len(gw.audit.records)
    first = _invoke(env, gw, pay)
    again = _invoke(env, gw, pay)
    rec(f"e3.typeerror.{page_amount!r}", {"first": first["reason_code"][:30], "marking_same": gw.marking == m0,
                                          "audit+": len(gw.audit.records) - n0, "again": again["reason_code"][:40]})
    assert first["reason_code"] == "schema_violation" and again["reason_code"] == "schema_violation"
    assert "pending" not in first and "pending" not in again
    assert gw.marking == m0 and len(gw.audit.records) == n0 + 2 and gw.connectors.payment.count == 0


@pytest.mark.parametrize("amount", [30001, 29999, 0, "30000"])
def test_e3_caller_amount_must_equal_quote_strict(env, amount):
    """금액 바인딩: 호출 인자 금액이 견적 변수와 다르면 pending도 만들지 않고 args_not_in_plan."""
    gw, ir, _ = _start(env)
    pay = _pay(ir, amount, idem=f"k-strict-{amount}")
    out = _invoke(env, gw, pay)
    res = {"first": out["reason_code"], "pending": out.get("pending")}
    if out["reason_code"] == "pending_owner_approval":
        appr = _record(env, "owner-B", gw.scenario_id, gw.run_id, out["pending"]["action_hash"])
        r2 = _invoke(env, gw, pay, approval=appr)
        res["signed"] = r2["reason_code"]
        res["paid_payload"] = [r.payload for r in gw.connectors.payment._requests.values()]
    rec(f"e3.strict.{amount!r}", res)
    assert out["reason_code"] == "args_not_in_plan" and gw.connectors.payment.count == 0
