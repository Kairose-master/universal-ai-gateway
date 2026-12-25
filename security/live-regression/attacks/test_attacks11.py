"""review-7 후속 2: fix/review-7(f33ef53) M7-1·L7-1·L7-3 점검 (결정적).

tests/live/ 사본에 test_attacks9.py와 함께 넣어 실행한다. 원본 저장소 불변. 키·토큰은 tmp 합성 값.
공통 불변식: 범위 밖 보증 금액·통화 불일치는 결제 0회, 승인 대기 블록 없음, 감사 +1.
"""
from __future__ import annotations

import copy
import json
import math

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gateway.approval import args_hash
from gateway.audit import AuditLog, verify_chain
from gateway.policy import action_hash
from owner_approve import main as cli_main, review_t2, sign_t2  # noqa: E402

from test_attacks9 import (  # noqa: E402
    Port, _approve, _invoke, _ir, _pay, _record, _start, env, rec,  # noqa: F401
)

MAX = 10_000_000
OK_AMOUNTS = [1, 30000, MAX]
BAD_AMOUNTS = [0, MAX + 1, -1, True, False, 1.0, "1", 2**63, -30000, 10**20, 2**53 + 1, None, [1], {"x": 1}]


def _hash(gw, pay):
    return action_hash(pay["tool"], pay["transition_id"], gw.ir_hash, pay["idempotency_key"],
                       args_hash(pay["args"]), pay["args"])


@pytest.mark.parametrize("amount", OK_AMOUNTS + BAD_AMOUNTS, ids=repr)
def test_m71_runtime_boundary(env, amount):
    gw, ir, quote = _start(env, port=Port(amount=amount))
    pay = _pay(ir, amount)
    m0, n0 = gw.marking, len(gw.audit.records)
    first = _invoke(env, gw, pay)
    res = {"quote": quote.get("reason_code"), "first": first["reason_code"], "audit+": len(gw.audit.records) - n0,
           "marking_same": gw.marking == m0, "pending": "pending" in first}
    # 오너가 계산한 해시에 직접 서명해 보내도 실행되면 안 된다(범위 밖)
    try:
        h = _hash(gw, pay)
        out = _invoke(env, gw, pay, approval=_record(env, "owner-B", gw.scenario_id, gw.run_id,
                                                     first.get("pending", {}).get("action_hash", h), nonce="m71-x"))
        res["manual-sign"] = out["reason_code"]
    except Exception as e:  # noqa: BLE001
        res["manual-sign"] = f"hash-failed:{type(e).__name__}"
    res["paid"] = gw.connectors.payment.count
    rec(f"m71.rt.{amount!r}", res)
    if type(amount) is int and 1 <= amount <= MAX:
        assert first["reason_code"] == "pending_owner_approval" and res["manual-sign"] == "ok" and res["paid"] == 1
    else:
        assert first["reason_code"] == "schema_violation", res
        assert res["audit+"] == 1 and res["marking_same"] and not res["pending"]
        assert gw.audit.records[n0]["reason_code"] == "schema_violation"
        assert res["paid"] == 0


@pytest.mark.parametrize("caller", [1.0 * 30000, True, "30000", 2**63, [30000], {"v": 30000}, float("nan"),
                                    float("inf"), None], ids=repr)
def test_m71_caller_amount_vs_valid_quote(env, caller):
    gw, ir, _ = _start(env)
    pay = _pay(ir, caller)
    n0 = len(gw.audit.records)
    out = _invoke(env, gw, pay)
    rec(f"m71.caller.{caller!r}", (out["reason_code"], len(gw.audit.records) - n0, gw.connectors.payment.count))
    assert out["reason_code"] not in ("ok", "pending_owner_approval") and gw.connectors.payment.count == 0
    assert not out["reason_code"].startswith("exc:")


def _deep(n):
    v = 30000
    for _ in range(n):
        v = [v]
    return v


@pytest.mark.parametrize("depth", [65, 100000])
def test_m71_caller_amount_deep(env, depth):
    """precheck가 amount를 빼고 검사하므로 깊은 amount가 코어까지 가는지."""
    gw, ir, _ = _start(env)
    pay = _pay(ir, _deep(depth))
    n0 = len(gw.audit.records)
    out = _invoke(env, gw, pay)
    rec(f"m71.deep.{depth}", (out["reason_code"][:60], len(gw.audit.records) - n0, gw.connectors.payment.count))
    assert not out["reason_code"].startswith("exc:") and gw.connectors.payment.count == 0


def _forged_pending(gw, pay, amount, endorse=True, currency="KRW"):
    p = {"action_hash": "x", "tool": pay["tool"], "transition_id": pay["transition_id"], "resource_owner": "owner-B",
         "scenario_id": gw.scenario_id, "run_id": gw.run_id, "ir_hash": gw.ir_hash,
         "constants": {**pay["args"], "amount": amount}}
    if endorse:
        e = {"arg": "amount", "var": "v", "value": amount, "source": "01_QUOTE:EXTERNAL/LOW"}
        if currency is not None:
            e["source_currency"] = currency
        p["endorse"] = [e]
    p["action_hash"] = action_hash(pay["tool"], pay["transition_id"], gw.ir_hash, pay["idempotency_key"],
                                   args_hash(p["constants"]), p["constants"], endorsement=p.get("endorse"))
    return p


@pytest.mark.parametrize("amount", OK_AMOUNTS + BAD_AMOUNTS, ids=repr)
def test_m71_owner_cli_boundary(env, tmp_path, amount):
    """오너 CLI: review_t2(함수)와 `owner_approve.py t2`(main) 둘 다."""
    gw, ir, _ = _start(env)
    pay = {**_pay(ir, amount)}
    try:
        pend = _forged_pending(gw, pay, amount)
    except (TypeError, ValueError) as e:  # JCS가 실수·2^53 초과를 표현 못 함 → 해시 대신 임의값
        pend = _forged_pending(gw, pay, 1)
        pend["constants"]["amount"] = amount
        pend["endorse"][0]["value"] = amount
    try:
        review_t2(pend, ir, call=pay); fn = "accepts"
    except Exception as e:  # noqa: BLE001
        fn = f"refuses:{type(e).__name__}:{str(e)[:50]}"
    directory, _ = env
    files = {}
    for name, obj in (("pending", pend), ("ir", ir), ("call", pay)):
        f = tmp_path / f"{name}.json"
        try:
            f.write_text(json.dumps(obj, ensure_ascii=False), "utf-8")
        except (TypeError, ValueError):
            f.write_text("{}", "utf-8")
        files[name] = f
    out = tmp_path / "appr.json"
    try:
        rc = cli_main(["t2", "--pending", str(files["pending"]), "--ir", str(files["ir"]), "--call", str(files["call"]),
                       "--key", str(directory / "keys/owner-B.json"), "--yes", "--out", str(out)])
    except SystemExit as e:
        rc = f"exit:{e.code}"
    except Exception as e:  # noqa: BLE001
        rc = f"exc:{type(e).__name__}"
    rec(f"m71.cli.{amount!r}", (fn, rc, out.exists()))
    good = type(amount) is int and 1 <= amount <= MAX
    assert fn.startswith("accepts") is good
    assert out.exists() is good


@pytest.mark.parametrize("currency", ["USD", "krw", " KRW", "KRW\n", "ＫＲＷ", "KRW\u200b", "", 123, ["KRW"],
                                      {"c": "KRW"}, True, None, "KRW"], ids=repr)
def test_l71_currency_variants(env, currency):
    gw, ir, quote = _start(env, port=Port(amount=30000, currency=currency))
    pay = _pay(ir, 30000)
    n0 = len(gw.audit.records)
    first = _invoke(env, gw, pay)
    res = {"first": first["reason_code"], "audit+": len(gw.audit.records) - n0,
           "endorse": (first.get("pending") or {}).get("endorse")}
    out = _invoke(env, gw, pay, approval=_record(env, "owner-B", gw.scenario_id, gw.run_id,
                                                 (first.get("pending") or {}).get("action_hash") or _hash(gw, pay),
                                                 nonce="l71-x"))
    res["manual-sign"], res["paid"] = out["reason_code"], gw.connectors.payment.count
    rec(f"l71.cur.{currency!r}", res)
    if currency == "KRW":
        assert first["reason_code"] == "pending_owner_approval" and res["paid"] == 1
    elif currency is None:
        # 통화 값이 없는 견적은 pending 전에 schema_violation으로 거부된다.
        assert first["reason_code"] == "schema_violation" and "pending" not in first
        assert res["paid"] == 0 and res["audit+"] == 1
    else:
        assert first["reason_code"] == "args_not_in_plan" and res["paid"] == 0 and res["audit+"] == 1


def test_l71_usd_quote_never_pays_krw_even_with_manual_sign(env):
    gw, ir, _ = _start(env, port=Port(amount=30000, currency="USD"))
    pay = _pay(ir, 30000)
    for i in range(3):
        out = _invoke(env, gw, pay, approval=_record(env, "owner-B", gw.scenario_id, gw.run_id, _hash(gw, pay),
                                                     nonce=f"usd-{i}"))
        assert out["reason_code"] == "args_not_in_plan"
    rec("l71.usd.manual", gw.connectors.payment.count)
    assert gw.connectors.payment.count == 0


@pytest.mark.parametrize("shown", ["USD", "krw", 123, None, "drop"], ids=repr)
def test_l71_cli_currency_forgery(env, shown):
    gw, ir, _ = _start(env)
    pay = _pay(ir, 30000)
    pend = _forged_pending(gw, pay, 30000, currency=None if shown == "drop" else shown)
    if shown is None:
        pend["endorse"][0]["source_currency"] = None
    try:
        lines = review_t2(pend, ir, call=pay)["endorsement_lines"]; r = ("accepts", lines)
    except Exception as e:  # noqa: BLE001
        r = ("refuses", str(e)[:90])
    rec(f"l71.cli.{shown!r}", r)
    # 통화 표시를 뺀 pending도 오너 CLI가 거부한다. 거부 사유는 출처 통화 검사로 고정한다.
    assert r[0] == "refuses" and "source currency" in r[1]


def test_l73_audit_fields(env):
    gw, ir, _ = _start(env)
    pay = _pay(ir, 30000)
    pend, appr = _approve(env, gw, ir, pay)
    stale = {**pay, "args": {**pay["args"], "amount": 30001}}
    denied = _invoke(env, gw, stale, approval=appr)
    out = _invoke(env, gw, pay, approval=appr)
    assert out["reason_code"] == "ok"
    recs = gw.audit.records
    marked = [r for r in recs if "endorsed" in r]
    rec("l73.marked", [(r["seq"], r["tool"], r["reason_code"], r["endorsed"], r["origin"], r["source_node"])
                       for r in marked])
    rec("l73.mcp-audit", {k: out["audit"].get(k) for k in ("endorsed", "origin", "source_node")})
    assert len(marked) == 1 and marked[0]["reason_code"] == "ok" and marked[0]["source_node"] == "01_QUOTE"
    assert out["audit"]["endorsed"] is True and denied["reason_code"] != "ok"
    assert verify_chain(recs) == gw.audit.audit_root
    # 변조: 보증 필드 제거·값 변경 → 체인 검증 실패
    for mutate in (lambda r: r.pop("endorsed"), lambda r: r.update(source_node="X"), lambda r: r.update(origin="OWNER")):
        t = copy.deepcopy(recs)
        mutate(next(r for r in t if "endorsed" in r))
        try:
            changed = verify_chain(t) != gw.audit.audit_root
        except ValueError:
            changed = True
        assert changed
    # 보증 필드는 결제 ok 레코드에만
    log = AuditLog(scenario_id="LIVE", seed=0) if "scenario_id" in AuditLog.__dataclass_fields__ else None
    rec("l73.auditlog-ctor", log is not None)


def test_l73_non_endorsed_payment_unmarked(env, monkeypatch):
    """기본 예제(견적 아님)·정수 HIGH 금액 결제에는 보증 필드 없음."""
    from live_e2e import EXAMPLE, action as act
    from owner_approve import build_load_args, sign_plan
    from adapters.mcp_server import prepare_unbound_gateway
    from adapters.mcp_tools import dispatch
    directory, tokens = env
    ir = json.loads(EXAMPLE.read_text("utf-8"))
    gw = prepare_unbound_gateway("LIVE", demo_mode=False)
    prepared = dispatch(gw, tokens["orchestrator"], "gw.plan.prepare", {"ir": ir})
    signed = [sign_plan(prepared, ir, directory / "keys" / f"owner-{l}.json") for l in prepared["owner_lanes"]]
    assert dispatch(gw, tokens["orchestrator"], "gw.plan.load", build_load_args(ir, signed))["reason_code"] == "ok"
    q = next(n for n in ir["nodes"] if n["id"] == "01_QUOTE")
    dispatch(gw, tokens["owner-" + q["role"]], q["tool"], {"transition_id": q["id"], "args": q["args"]})
    pay = act(ir, "02_PAY")
    first = dispatch(gw, tokens["owner-B"], pay["tool"], {k: v for k, v in pay.items() if k != "tool"})
    if first["reason_code"] == "pending_owner_approval":
        appr = sign_t2(first["pending"], ir, directory / "keys/owner-B.json", call=pay)
        out = dispatch(gw, tokens["owner-B"], pay["tool"], {**{k: v for k, v in pay.items() if k != "tool"}, "approval": appr})
    else:
        out = first
    rec("l73.default-pay", (first["reason_code"], out["reason_code"], [r["seq"] for r in gw.audit.records if "endorsed" in r]))
    assert not any("endorsed" in r for r in gw.audit.records)


@pytest.mark.parametrize("fields", [
    {"endorsed": True, "origin": "EXTERNAL", "source_node": "01_QUOTE", "tool": "gw.message.send", "reason_code": "ok"},
    {"endorsed": True, "origin": "EXTERNAL", "source_node": "01_QUOTE", "tool": "gw.payment.create",
     "reason_code": "low_integrity_t2"},
    {"endorsed": False, "origin": "EXTERNAL", "source_node": "01_QUOTE", "tool": "gw.payment.create", "reason_code": "ok"},
    {"endorsed": True, "origin": "EXTERNAL", "source_node": "", "tool": "gw.payment.create", "reason_code": "ok"},
    {"endorsed": True, "tool": "gw.payment.create", "reason_code": "ok"},
], ids=["msg", "denied", "false", "empty-src", "partial"])
def test_l73_audit_append_rejects_bad_endorsement(env, fields):
    gw, ir, _ = _start(env)
    with pytest.raises((ValueError, TypeError)):
        gw.audit.append(owner_id="owner-B", actor_id="owner-B", **fields)
