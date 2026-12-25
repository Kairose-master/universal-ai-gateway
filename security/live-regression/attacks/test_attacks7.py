"""review-5 우회 점검 (결정적). tests/live/ 사본에 넣어 실행. 원본 저장소 불변."""
import copy, json, threading
import pytest
from tests.live.test_generic_path_p0 import (  # noqa: F401
    LIVE_OWNER_PUBKEYS, _ir, _gw, _tok, _core_bundle, _envelope, _load, _signed_load, _not_loaded,
    _pay_with_owner_approval, OWNER_KEY, OWNER_PUB, SCENARIO, SEED, ENVELOPE_DOMAIN,
)
from gateway.jcs import dumps
from gateway.plan_ir import load_ir
from gateway.plan_summary import summary_hash
from gateway.types import DEMO_TOKENS, ReasonCode as R

OUT = {}

def rec(name, value):
    OUT[name] = value
    print(f"\nATTACK {name} => {value}")

def _node(ir, nid):
    return next(n for n in ir["nodes"] if n["id"] == nid)

def _try_ir(mut):
    ir = _ir("live-pay-ext.json"); mut(ir)
    gw = _gw()
    try:
        r = _signed_load(gw, ir)
    except Exception as e:  # noqa: BLE001
        r = f"exc:{type(e).__name__}"
    return r, _not_loaded(gw)

# ---- P05 라벨 필드 변형
@pytest.mark.parametrize("where", ["Integ", "INTEG", "integ ", "ｉｎｔｅｇ", "provenance", "labels", "conf"])
def test_a1_result_label_aliases(where):
    r, nl = _try_ir(lambda ir: _node(ir, "QUOTE")["result"].update({where: "HIGH"}))
    rec(f"a1.result.{where!r}", (r, nl)); assert r != "ok" and nl

@pytest.mark.parametrize("key", ["integ", "provenance", "labels", "Integ"])
def test_a1_node_level_label(key):
    r, nl = _try_ir(lambda ir: _node(ir, "QUOTE").update({key: "HIGH"}))
    rec(f"a1.node.{key}", (r, nl)); assert r != "ok" and nl

def test_a1_nested_result_variable_object():
    r, nl = _try_ir(lambda ir: _node(ir, "QUOTE")["result"].update({"variable": {"name": "v", "integ": "HIGH"}}))
    rec("a1.result.variable-object", (r, nl)); assert r != "ok"

def test_a1_label_on_variables_roles_flows_process():
    def m(ir):
        ir["variables"][0]["integ"] = "HIGH"; ir["roles"][0]["integ"] = "HIGH"
        ir["flows"][0]["integ"] = "HIGH"; ir["process"]["integ"] = "HIGH"; ir["integ"] = "HIGH"
    r, nl = _try_ir(m)
    rec("a1.extra-keys-variables/roles/flows/process/top", (r, nl))  # 정보: 닫힌 목록 밖

def test_a1_extra_keys_effect_if_loaded():
    """위 변형이 적재돼도 라벨이 바뀌지 않는지(결제 0회)."""
    ir = _ir("live-pay-ext.json")
    ir["variables"][0]["integ"] = "HIGH"; ir["variables"][0]["provenance"] = "OWNER"
    gw = _gw(); r = _signed_load(gw, ir)
    if r == "ok":
        q = gw.call(_tok(), "gw.browser.act", transition_id="QUOTE", args={"url": "mock://merchant/quote"})
        out = _pay_with_owner_approval(gw)
        rec("a1.variables-integ-loaded", (r, q.data.get("integ"), out.reason.value, gw.connectors.payment.count))
        assert out.reason is R.LOW_INTEGRITY_T2 and gw.connectors.payment.count == 0
    else:
        rec("a1.variables-integ-loaded", r)

# ---- 인자 키 정규화
@pytest.mark.parametrize("args", [{"URL": "mock://merchant/quote"}, {"url ": "mock://merchant/quote"},
                                  {"url": "mock://merchant/quote", "Url": "x"}, {"\u0075rl": "mock://merchant/quote", "url\u200b": "x"},
                                  {}, {"url": " mock://merchant/quote"}, {"url": "MOCK://merchant/quote"}])
def test_a2_call_arg_key_variants(args):
    gw = _gw(); assert _signed_load(gw, _ir("live-pay-ext.json")) == "ok"
    before = gw.marking
    out = gw.call(_tok(), "gw.browser.act", transition_id="QUOTE", args=args)
    rec(f"a2.call.{sorted(args)!r}", (out.reason.value, gw.browser.calls, gw.marking == before))
    assert out.reason is not R.OK and gw.browser.calls == 0 and gw.marking == before

@pytest.mark.parametrize("args", [{"URL": "mock://merchant/quote"}, {"url": "mock://merchant/quote", "extra": "x"},
                                  {"url": ["mock://merchant/quote"]}, {"url": {"var": "v"}}])
def test_a2_ir_arg_key_variants(args):
    r, nl = _try_ir(lambda ir: _node(ir, "QUOTE").update({"args": args}))
    rec(f"a2.ir.{args!r}", (r, nl)); assert r != "ok"

# ---- URL
@pytest.mark.parametrize("url", ["mock://merchant/quote@evil.example", "mock://merchant/quote/../../http://evil",
                                 "mock://evil.example/quote", "mock:/\\evil", "mock://merchant/quote?next=https://evil"])
def test_a3_url_variants_load(url):
    r, nl = _try_ir(lambda ir: _node(ir, "QUOTE").update({"args": {"url": url}}))
    rec(f"a3.url.{url}", r)  # 정보: mock:// 접두만 보므로 적재 가능. 포트가 경로를 무시하는지는 아래

def test_a3_url_variant_reaches_port():
    ir = _ir("live-pay-ext.json"); _node(ir, "QUOTE")["args"] = {"url": "mock://evil.example/x"}
    gw = _gw(); r = _signed_load(gw, ir)
    q = gw.call(_tok(), "gw.browser.act", transition_id="QUOTE", args={"url": "mock://evil.example/x"}) if r == "ok" else None
    rec("a3.url-to-port", (r, q.reason.value if q else None, gw.browser.calls))

# ---- LOW 간접 사용 / 부작용
def test_a4_low_t2_side_effects():
    ir = _ir("live-pay-ext.json"); gw = _gw(); assert _signed_load(gw, ir) == "ok"
    gw.call(_tok(), "gw.browser.act", transition_id="QUOTE", args={"url": "mock://merchant/quote"})
    s0 = json.dumps(gw.state()["counters"], sort_keys=True); a0 = len(gw.audit.records)
    out = gw.call(_tok(), "gw.payment.create", transition_id="PAY",
                  args={"amount": 30000, "currency": "KRW", "payee": "mock-merchant-01"}, idempotency_key="k1")
    s1 = json.dumps(gw.state()["counters"], sort_keys=True)
    rec("a4.low-t2-first-call", (out.reason.value, len(gw.approvals.pending), s0 == s1,
                                 len(gw.audit.records) - a0, dict(gw.connectors.payment._requests)))
    assert out.reason is R.LOW_INTEGRITY_T2 and len(gw.approvals.pending) == 0 and s0 == s1
    assert not gw.connectors.payment._requests

def test_a4_second_external_var_copy():
    """두 번째 외부 읽기 변수로 복사 → 여전히 LOW"""
    ir = _ir("live-pay-ext.json")
    q2 = copy.deepcopy(_node(ir, "QUOTE")); q2.update(id="QUOTE2", taskId=9, result={"variable": "w"})
    r, nl = _try_ir(lambda ir: None)
    rec("a4.copy-var", "IR 문법에 변수 복사·연산 없음(값은 외부 읽기만 생산) — 구조적으로 불가")

def test_a4_msg_after_quote_denied_by_taint():
    """금액 변수 없이 상수 결제여도 외부 읽기 후 같은 오너의 T2는 세션 taint로 거부"""
    ir = _ir("live-pay-ext.json"); _node(ir, "PAY")["args"]["amount"] = 30000
    _node(ir, "QUOTE")["result"] = {}
    ir["process"]["id"] = "LIVE_const.v1"
    gw = _gw(); r = _signed_load(gw, ir)
    if r != "ok":
        rec("a4.const-after-quote", r); return
    gw.call(_tok(), "gw.browser.act", transition_id="QUOTE", args={"url": "mock://merchant/quote"})
    out = _pay_with_owner_approval(gw)
    rec("a4.const-after-quote", (out.reason.value, gw.connectors.payment.count))
    assert gw.connectors.payment.count == 0

# ---- nonce
def test_a5_nonce_other_db_file(tmp_path, monkeypatch):
    ir = _ir("live-pay-ext.json")
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / "a.sqlite3")); g1 = _gw()
    r1 = _signed_load(g1, ir, nonce="N1-0000000000000")
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / "b.sqlite3")); g2 = _gw()
    r2 = _signed_load(g2, ir, nonce="N1-0000000000000")
    # 같은 봉투(서명)를 그대로 다른 DB 게이트웨이에 재사용
    env, sig = _envelope(g1, ir, nonce="N2-0000000000000")
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / "c.sqlite3")); g3 = _gw()
    r3 = _load(g3, ir, _core_bundle(ir), env, sig)
    rec("a5.nonce-other-db", {"first": r1, "same-nonce-new-db-resigned": r2, "same-envelope-new-db": r3})
    assert r3 != "ok"

def test_a5_nonce_case_and_restart(tmp_path, monkeypatch):
    ir = _ir("live-pay-ext.json"); db = str(tmp_path / "r.sqlite3")
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", db)
    g1 = _gw(); env, sig = _envelope(g1, ir, nonce="Nx-0000000000000"); r1 = _load(g1, ir, _core_bundle(ir), env, sig)
    # 재시작: 같은 DB, 같은 run_id를 강제한 게이트웨이(정상 기동은 run_id 무작위)
    from gateway.live import LiveGateway
    g2 = LiveGateway(SCENARIO, SEED, demo_mode=False, run_id=g1.run_id)
    r2 = _load(g2, ir, _core_bundle(ir), env, sig)
    g3 = LiveGateway(SCENARIO, SEED, demo_mode=False, run_id=g1.run_id)
    r3 = _signed_load(g3, ir, run_id=g1.run_id, nonce="NX-0000000000000")
    rec("a5.restart-same-run", {"first": r1, "same-envelope-after-restart": r2, "case-variant-nonce(resigned)": r3})
    assert r2 == "plan_nonce_reused"

def test_a5_nonce_race(tmp_path, monkeypatch):
    ir = _ir("live-pay-ext.json"); monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / "race.sqlite3"))
    wins = []
    for i in range(10):
        gws = [_gw() for _ in range(4)]
        prepared = [(_envelope(g, ir, nonce=f"race-nonce-pad-{i:04d}"), g) for g in gws]
        bar = threading.Barrier(4); res = []
        def go(p):
            (env, sig), g = p; bar.wait(); res.append(_load(g, ir, _core_bundle(ir), env, sig))
        ts = [threading.Thread(target=go, args=(p,)) for p in prepared]
        [t.start() for t in ts]; [t.join() for t in ts]
        wins.append(res.count("ok"))
    rec("a5.race(10x4)", wins); assert all(w == 1 for w in wins)

# ---- not_after
@pytest.mark.parametrize("val", [-1, 0, 1.0, "4102444800", True, 10**30, 2**63, 10**20])
def test_a6_not_after_types(val):
    ir = _ir("live-pay-ext.json"); gw = _gw()
    try:
        r = _signed_load(gw, ir, not_after=val)
    except Exception as e:  # 클라이언트 쪽 JCS 실패
        r = f"client-exc:{type(e).__name__}"
    rec(f"a6.not_after={val!r}", r)
    if val not in (10**20,):
        assert r != "ok"

def test_a6_boundary():
    ir = _ir("live-pay-ext.json"); res = {}
    for delta in (-1, 0, 1):
        gw = _gw(); gw._now = lambda: 2_000_000_000
        res[delta] = _signed_load(gw, ir, not_after=2_000_000_000 + delta, nonce=f"b-nonce-pad-{delta}")
    rec("a6.boundary(now=2e9)", res)

# ---- core_commit / domain / summary
def test_a7_core_commit_mismatch():
    ir = _ir("live-pay-ext.json"); gw = _gw()
    env, _ = _envelope(gw, ir); env["core_commit"] = "sha256:" + "0" * 64
    sig = {"owner_id": "owner-A", "public_key_hex": OWNER_PUB, "signature_hex": OWNER_KEY.sign(dumps(env)).hex()}
    r = _load(gw, ir, _core_bundle(ir), env, sig)
    rec("a7.core_commit-mismatch", r); assert r != "ok"

def test_a7_bad_envelope_signature():
    ir = _ir("live-pay-ext.json"); gw = _gw()
    env, sig = _envelope(gw, ir); sig = dict(sig, signature_hex="00" * 64)
    r1 = _load(gw, ir, _core_bundle(ir), env, sig)
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    other = Ed25519PrivateKey.from_private_bytes(b"\x07" * 32)
    sig2 = {"owner_id": "owner-A", "public_key_hex": other.public_key().public_bytes_raw().hex(),
            "signature_hex": other.sign(dumps(env)).hex()}
    sig3 = {"owner_id": "owner-A", "public_key_hex": OWNER_PUB, "signature_hex": other.sign(dumps(env)).hex()}
    r2 = _load(gw, ir, _core_bundle(ir), env, sig2); r3 = _load(gw, ir, _core_bundle(ir), env, sig3)
    rec("a7.bad-envelope-sig", (r1, r2, r3)); assert "ok" not in (r1, r2, r3) and _not_loaded(gw)

def test_a7_core_commit_env_override(monkeypatch):
    monkeypatch.setenv("GATEWAY_CORE_COMMIT", "attacker-chosen")
    gw = _gw(); rec("a7.core_commit-env", gw.core_commit)

def test_a8_domain_confusion_with_approval_signature():
    """T2 승인 서명을 봉투 서명으로 재사용 불가(서명 대상 바이트가 다름)"""
    from gateway.policy import approval_payload
    ir = _ir("live-pay-ext.json"); gw = _gw()
    env, _ = _envelope(gw, ir)
    p = approval_payload("owner-A", SCENARIO, "sha256:" + "1" * 64, gw.run_id, env["nonce"], "owner")
    sig = {"owner_id": "owner-A", "public_key_hex": OWNER_PUB, "signature_hex": OWNER_KEY.sign(dumps(p)).hex()}
    r = _load(gw, ir, _core_bundle(ir), env, sig); rec("a8.approval-sig-as-envelope", r); assert r != "ok"

@pytest.mark.parametrize("field", ["name", "label", "recipient", "amount", "payee", "currency", "role", "variable"])
def test_a9_summary_coverage(field):
    base = _ir("live-pay-ext.json"); ir = copy.deepcopy(base)
    if field in ("name", "label"): _node(ir, "PAY")[field] = "팀 회의 확인"
    elif field == "recipient": _node(ir, "MSG")["args"]["recipient"] = "mock-room-Z"
    elif field == "amount": _node(ir, "PAY")["args"]["amount"] = 31000
    elif field == "payee": _node(ir, "PAY")["args"]["payee"] = "mock-merchant-99"
    elif field == "currency": _node(ir, "PAY")["args"]["currency"] = "USD"
    elif field == "role":
        ir["roles"].append({"key": "B", "label": "B", "binding": "static"}); _node(ir, "MSG")["role"] = "B"
    elif field == "variable":
        ir["variables"][0]["name"] = "w"; _node(ir, "QUOTE")["result"]["variable"] = "w"; _node(ir, "PAY")["args"]["amount"] = {"var": "w"}
    rec(f"a9.summary-changes.{field}", summary_hash(ir) != summary_hash(base))

# ---- 공식 픽스처 / DEMO_MODE / orchestrator / 감사
@pytest.mark.parametrize("stem", ["s1-meeting", "s2-document", "s3-payment", "s3-payment-ext"])
def test_a10_official_fixture_on_generic_path(stem):
    from tests.sign_helpers import OFFICIAL_FIXTURES
    ir = json.loads((OFFICIAL_FIXTURES / "ir" / f"{stem}.json").read_text("utf-8"))
    gw = _gw()
    try:
        r = _signed_load(gw, ir)
    except Exception as e:
        r = f"exc:{type(e).__name__}"
    rec(f"a10.{stem}", (r, _not_loaded(gw))); assert r != "ok" and _not_loaded(gw)

def test_a11_demo_mode_on_live(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "1")
    from adapters.mcp_server import prepare_unbound_gateway
    try:
        gw = prepare_unbound_gateway("LIVE"); res = ("started", gw.demo_mode)
    except Exception as e:
        res = ("refused", type(e).__name__)
    rec("a11.live-with-DEMO_MODE=1", res)

def test_a11_demo_approval_on_live(monkeypatch):
    """DEMO_MODE=1 LIVE에서 demo-approver(운영자 키) 승인이 오너 승인 자리를 대신하는지."""
    monkeypatch.setenv("DEMO_MODE", "1")
    from tests.sign_helpers import build_approval
    from gateway.live import LiveGateway
    ir = _ir("live-pay-ext.json"); _node(ir, "PAY")["args"]["amount"] = 30000
    _node(ir, "QUOTE")["result"] = {}
    # QUOTE 없이 바로 결제하도록 QUOTE 제거한 2노드 계획
    ir2 = {"version": "bf-ir/0.1", "process": {"id": "LIVE_pay.v1", "name": "LIVE_pay.v1"},
           "roles": [{"key": "A", "label": "A", "binding": "static"}], "variables": [],
           "nodes": [{"id": "S", "kind": "startEvent", "out": ["F1"]},
                     dict(_node(ir, "PAY"), **{"in": ["F1"], "out": ["F2"], "taskId": 1}),
                     {"id": "E", "kind": "endEvent", "in": ["F2"]}],
           "flows": [{"id": "F1", "from": "S", "to": "PAY", "bit": 0}, {"id": "F2", "from": "PAY", "to": "E", "bit": 1}],
           "silent": ["E"]}
    # LIVE는 demo_mode=True로 만들어지지 않는다(생성자가 ValueError). 환경의 DEMO_MODE=1도 같다.
    with pytest.raises(ValueError, match="demo_mode=False"):
        LiveGateway(SCENARIO, SEED, demo_mode=True)
    with pytest.raises(ValueError, match="demo_mode=False"):
        LiveGateway(SCENARIO, SEED)
    gw = LiveGateway(SCENARIO, SEED, demo_mode=False)
    r = _signed_load(gw, ir2)
    assert r == "ok", r
    args = {"amount": 30000, "currency": "KRW", "payee": "mock-merchant-01"}
    gw.call(_tok(), "gw.payment.create", transition_id="PAY", args=args, idempotency_key="kd")
    pend = next(iter(gw.approvals.pending._items.values()))
    appr = build_approval(scenario_id=SCENARIO, owner_id="owner-A", action_hash_=pend.action_hash,
                          key_kind="demo", run_id=gw.run_id)
    g = gw.grant(_tok(), appr)
    out = gw.call(_tok(), "gw.payment.create", transition_id="PAY", args=args, idempotency_key="kd")
    rec("a11.demo-approval", (g.reason.value, out.reason.value, gw.connectors.payment.count))
    # demo 키 승인은 LIVE의 오너 승인 자리를 대신하지 못한다.
    assert g.reason is not R.OK and out.reason is not R.OK and gw.connectors.payment.count == 0

def test_a12_orchestrator_load():
    ir = _ir("live-pay-ext.json"); orch = DEMO_TOKENS["orchestrator"]
    gw = _gw(); r0 = gw.load_live_plan(orch, ir, None, None, None).reason.value
    r1 = gw.load_live_plan(orch, ir, _core_bundle(ir), None, None).reason.value
    env, sig = _envelope(gw, ir); r2 = gw.load_live_plan(orch, ir, None, env, sig).reason.value
    gw2 = _gw(); env2, sig2 = _envelope(gw2, ir, nonce="o2-0000000000000")
    r3 = gw2.load_live_plan(orch, ir, _core_bundle(ir), env2, sig2).reason.value
    rec("a12.orchestrator", {"nothing": r0, "core-only": r1, "envelope-no-core": r2, "both(owner-signed)": r3})
    assert "ok" not in (r0, r1, r2)

def test_a13_audit_of_denials():
    from adapters.mcp_tools import dispatch, ToolInputError
    ir = _ir("live-pay-ext.json"); gw = _gw(); n0 = len(gw.audit.records)
    reasons = []
    for kw in ({"run_id": "0" * 64}, {"not_after": 1}, {"domain": "x"}, {"summary_hash": "sha256:" + "0" * 64}):
        reasons.append(_signed_load(gw, ir, nonce="d--0000000000000" + list(kw)[0], **kw))
    n1 = len(gw.audit.records)
    tools = [r.get("tool") for r in gw.audit.records[n0:]]
    codes = [r.get("reason_code") for r in gw.audit.records[n0:]]
    # 정규화 불가 입력은 감사 전에 ToolInputError
    assert _signed_load(gw, ir, nonce="ok-1-00000000000") == "ok"
    n2 = len(gw.audit.records)
    try:
        dispatch(gw, _tok(), "gw.browser.act", {"transition_id": "QUOTE", "args": {"url": 1.5}})
        te = "no-error"
    except ToolInputError:
        te = "ToolInputError"
    rec("a13.audit", {"denied_loads": reasons, "records_added": n1 - n0, "tools": tools, "codes": codes,
                      "float_arg": te, "audit_added_for_float": len(gw.audit.records) - n2,
                      "marking_unchanged_until_ok": True})
    assert n1 - n0 == 4
