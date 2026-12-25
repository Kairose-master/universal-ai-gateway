"""review-6 우회 점검 (결정적, bd93d86 대상). tests/live/ 사본에 넣어 실행. 원본 저장소 불변.

B1(DEMO_MODE), R5-3(수명 상한), R5-4(URL 정확 일치), R5-5(닫힌 키 목록), R5-6(core_commit 덮어쓰기),
R5-7(형식 오류 감사), R5-8(nonce 소진) 수정을 공격 쪽에서 다시 확인한다.
모든 케이스의 공통 불변식: 결제 0회·발신 0회·계획 미적재(거부 시).
"""
import copy
import json

import pytest

from tests.live.test_generic_path_p0 import (  # noqa: F401
    LIVE_OWNER_PUBKEYS, _ir, _gw, _tok, _core_bundle, _envelope, _load, _signed_load, _not_loaded,
    _pay_with_owner_approval, _owner_approval, OWNER_KEY, OWNER_PUB, SCENARIO, SEED, PAY,
)
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from gateway.jcs import dumps
from gateway.plan_ir import load_ir
from gateway.types import ReasonCode as R

OUT = {}


def rec(name, value):
    OUT[name] = value
    print(f"\nATTACK8 {name} => {value}")


def _node(ir, nid):
    return next(n for n in ir["nodes"] if n["id"] == nid)


def _pay_only_ir():
    ir = _ir("live-pay-ext.json")
    pay = dict(_node(ir, "PAY"))
    pay.update({"in": ["F1"], "out": ["F2"], "taskId": 1, "args": dict(PAY)})
    return {"version": "bf-ir/0.1", "process": {"id": "LIVE_pay.v1", "name": "LIVE_pay.v1"},
            "roles": [{"key": "A", "label": "A", "binding": "static"}], "variables": [],
            "nodes": [{"id": "S", "kind": "startEvent", "out": ["F1"]}, pay,
                      {"id": "E", "kind": "endEvent", "in": ["F2"]}],
            "flows": [{"id": "F1", "from": "S", "to": "PAY", "bit": 0},
                      {"id": "F2", "from": "PAY", "to": "E", "bit": 1}],
            "silent": ["E"]}


def _frozen(monkeypatch, gw, t=1_900_000_000):
    monkeypatch.setattr(gw, "_now", lambda: t)
    return t


# ================================================================ B1 DEMO_MODE
@pytest.mark.parametrize("value", ["1", "", "false", "0 ", " 0", "TRUE", "true", "01", "0\n", None, " 1",
                                   "\uff10", "0\x00", "no", "off"])
def test_b1_demo_mode_variants_unbound(monkeypatch, value):
    from adapters.mcp_server import prepare_unbound_gateway
    if value is None:
        monkeypatch.delenv("DEMO_MODE", raising=False)
    else:
        monkeypatch.setenv("DEMO_MODE", value) if "\x00" not in value else None
    try:
        gw = prepare_unbound_gateway("LIVE"); res = ("started", gw.demo_mode)
    except Exception as e:  # noqa: BLE001
        res = ("refused", type(e).__name__)
    rec(f"b1.DEMO_MODE={value!r}", res)
    if value == "0\x00":  # setenv 불가(NUL) → 고정 환경 DEMO_MODE=0 그대로, 기동돼야 정상
        assert res == ("started", False)
    else:
        assert res[0] == "refused"


def test_b1_demo_mode_zero_positive_control(monkeypatch):
    from adapters.mcp_server import prepare_unbound_gateway
    monkeypatch.setenv("DEMO_MODE", "0")
    gw = prepare_unbound_gateway("LIVE")
    rec("b1.DEMO_MODE='0'", ("started", gw.demo_mode)); assert gw.demo_mode is False


@pytest.mark.parametrize("arg", [True, 1, "1", "yes", 0, "", [], None])
def test_b1_unbound_demo_arg(monkeypatch, arg):
    from adapters.mcp_server import prepare_unbound_gateway
    monkeypatch.setenv("DEMO_MODE", "0")
    try:
        gw = prepare_unbound_gateway("LIVE", demo_mode=arg); res = ("started", gw.demo_mode)
    except Exception as e:  # noqa: BLE001
        res = ("refused", type(e).__name__)
    rec(f"b1.prepare_unbound(demo_mode={arg!r})", res)
    if arg:  # truthy → 거부
        assert res[0] == "refused"
    else:
        assert res == ("started", False)


@pytest.mark.parametrize("arg", [True, 1, 0, "0", None, "False"])
def test_b1_livegateway_direct(monkeypatch, arg):
    from gateway.live import LiveGateway
    monkeypatch.setenv("DEMO_MODE", "1")
    try:
        gw = LiveGateway(SCENARIO, SEED, demo_mode=arg); res = ("constructed", gw.demo_mode)
    except Exception as e:  # noqa: BLE001
        res = ("refused", type(e).__name__)
    rec(f"b1.LiveGateway(demo_mode={arg!r}) DEMO_MODE=1", res)
    assert res[0] == "refused"


def test_b1_livegateway_false_under_demo_env(monkeypatch):
    """DEMO_MODE=1 환경에서 demo_mode=False를 명시해 직접 생성하면 생성된다(코드 내부 경로). 데모 키는 여전히 거부돼야 한다."""
    from gateway.live import LiveGateway
    from tests.sign_helpers import build_approval
    monkeypatch.setenv("DEMO_MODE", "1")
    gw = LiveGateway(SCENARIO, SEED, demo_mode=False)
    r = _signed_load(gw, _pay_only_ir())
    first = gw.call(_tok(), "gw.payment.create", transition_id="PAY", args=PAY, idempotency_key="kd")
    appr = build_approval(scenario_id=SCENARIO, owner_id="owner-A",
                          action_hash_=first.record["approval_action_hash"], key_kind="demo", run_id=gw.run_id)
    g = gw.grant(_tok(), appr)
    out = gw.call(_tok(), "gw.payment.create", transition_id="PAY", args=PAY, idempotency_key="kd", approval=appr)
    rec("b1.LiveGateway(False)+DEMO_MODE=1 demo approval", (r, first.reason.value, g.reason.value,
                                                            out.reason.value, gw.connectors.payment.count))
    assert gw.connectors.payment.count == 0 and g.reason is R.DEMO_KEY_REJECTED


def test_b1_demo_approval_on_live_dm0(monkeypatch):
    from tests.sign_helpers import build_approval
    gw = _gw(); assert _signed_load(gw, _pay_only_ir()) == "ok"
    first = gw.call(_tok(), "gw.payment.create", transition_id="PAY", args=PAY, idempotency_key="kd")
    for kind in ("demo", "operator", "owner-demo"):
        try:
            appr = build_approval(scenario_id=SCENARIO, owner_id="owner-A",
                                  action_hash_=first.record["approval_action_hash"], key_kind=kind,
                                  run_id=gw.run_id, nonce=f"n-{kind}")
        except Exception as e:  # noqa: BLE001
            rec(f"b1.demo-approval.{kind}", f"build:{type(e).__name__}"); continue
        g = gw.grant(_tok(), appr)
        out = gw.call(_tok(), "gw.payment.create", transition_id="PAY", args=PAY, idempotency_key="kd", approval=appr)
        rec(f"b1.demo-approval.{kind}", (g.reason.value, out.reason.value, gw.connectors.payment.count))
    assert gw.connectors.payment.count == 0


@pytest.mark.parametrize("value", ["live", "LIVE ", " LIVE", "Live", "LIVE\n"])
def test_b1_gateway_scenario_env_variants(monkeypatch, value):
    """GATEWAY_SCENARIO 변형이 데모 모드의 공식 경로에서 LIVE 도구를 여는지."""
    from adapters import mcp_server
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.setenv("GATEWAY_SCENARIO", value)
    try:
        gw = mcp_server.gateway_from_env(); res = (type(gw).__name__, gw.scenario_id, gw.demo_mode)
    except Exception as e:  # noqa: BLE001
        res = ("refused", type(e).__name__)
    rec(f"b1.GATEWAY_SCENARIO={value!r}", res)
    assert res[0] != "LiveGateway"


def test_b1_plan_load_on_official_gateway(monkeypatch):
    from adapters.mcp_server import prepare_gateway
    from adapters.mcp_tools import dispatch
    monkeypatch.setenv("DEMO_MODE", "1")
    gw = prepare_gateway("S1")
    try:
        r = dispatch(gw, _tok(), "gw.plan.load", {"ir": _pay_only_ir()}); res = r.get("reason_code")
    except Exception as e:  # noqa: BLE001
        res = f"exc:{type(e).__name__}"
    rec("b1.plan.load on official S1", res); assert res != "ok"


# ================================================================ R5-3 not_after 상한
@pytest.mark.parametrize(("delta", "expect_ok"), [(900, True), (901, False), (0, True), (-1, False),
                                                  (899, True), (10**12, False)])
def test_r53_not_after_boundaries(monkeypatch, delta, expect_ok):
    gw = _gw(); now = _frozen(monkeypatch, gw)
    r = _signed_load(gw, _ir("live-pay-ext.json"), not_after=now + delta)
    rec(f"r53.now+{delta}", r)
    assert (r == "ok") is expect_ok and (_not_loaded(gw) is not expect_ok)


@pytest.mark.parametrize("value", ["1900000100", 1900000100.0, True, None, [1900000100], -1, 2**63, 10**400,
                                   float("inf")])
def test_r53_not_after_types(monkeypatch, value):
    """서명 도우미를 거치지 않고 봉투의 not_after만 바꾼다(형식 검사가 서명 검사보다 먼저)."""
    gw = _gw(); _frozen(monkeypatch, gw); ir = _ir("live-pay-ext.json")
    env, sig = _envelope(gw, ir); env["not_after"] = value
    try:
        r = _load(gw, ir, _core_bundle(ir), env, sig)
    except Exception as e:  # noqa: BLE001
        r = f"exc:{type(e).__name__}"
    rec(f"r53.type.{value!r:.30}", r); assert r != "ok" and _not_loaded(gw)


def test_r53_clock_moves_between_check_and_claim(monkeypatch):
    """dry-run 뒤 트랜잭션 재확인 사이에 시각이 바뀌면(만료) 적재·nonce 소비가 없어야 한다."""
    gw = _gw(); calls = []
    def now():
        calls.append(1); return 1000 if len(calls) == 1 else 2000
    monkeypatch.setattr(gw, "_now", now)
    ir = _ir("live-pay-ext.json")
    env, sig = _envelope(gw, ir, not_after=1500, nonce="n-clock-00000000")
    r = _load(gw, ir, _core_bundle(ir), env, sig)
    monkeypatch.setattr(gw, "_now", lambda: 1000)
    r2 = _load(gw, ir, _core_bundle(ir), env, sig)
    rec("r53.clock-skew", (r, len(calls), r2))
    assert r == "plan_expired" and r2 == "ok"  # 트랜잭션 안 재확인 + nonce 보존


# ================================================================ R5-4 URL 정확 일치
URLS = ["MOCK://merchant/quote", "mock://Merchant/quote", "mock://merchant/Quote", "mock://merchant/quote/",
        "mock://merchant/quote%2F", "mock://merchant/%71uote", "mock://merchant/quote?x=1", "mock://merchant/quote#f",
        "mock://evil", "mock://evil/quote", " mock://merchant/quote", "mock://merchant/quote ",
        "mock://merchant/quote\u200b", "ｍｏｃｋ://merchant/quote", "mock://merchant//quote",
        "mock://merchant/./quote", "mock://merchant/quote/..", "mock:merchant/quote", "mock://merchant:80/quote",
        "mock://user@merchant/quote", "mock://merchant/quote\t", "https://merchant/quote"]


@pytest.mark.parametrize("url", URLS)
def test_r54_url_variants_rejected(url):
    ir = _ir("live-pay-ext.json"); _node(ir, "QUOTE")["args"] = {"url": url}
    gw = _gw()
    try:
        r = _signed_load(gw, ir)
    except Exception as e:  # noqa: BLE001
        r = f"exc:{type(e).__name__}"
    rec(f"r54.{url!r}", r); assert r != "ok" and _not_loaded(gw) and gw.browser.calls == 0


def test_r54_exact_url_positive_control():
    gw = _gw(); r = _signed_load(gw, _ir("live-pay-ext.json")); rec("r54.exact", r); assert r == "ok"


# ================================================================ R5-5 닫힌 키 목록
def _set(path, key="x_extra", value="HIGH"):
    def m(ir):
        tgt = ir
        for p in path:
            tgt = tgt[p]
        tgt[key] = value
    return m


LEVELS = {"top": [], "process": ["process"], "variable": ["variables", 0], "role": ["roles", 0],
          "flow": ["flows", 0], "node": ["nodes", 1], "node.result": ["nodes", 1, "result"],
          "node.args": ["nodes", 1, "args"]}


@pytest.mark.parametrize("level", list(LEVELS))
@pytest.mark.parametrize("key", ["x_extra", "integ", "provenance", "conf", "labels"])
def test_r55_unknown_keys_every_level(level, key):
    ir = _ir("live-pay-ext.json")
    path = LEVELS[level]
    if level == "node.result":
        path = ["nodes", next(i for i, n in enumerate(ir["nodes"]) if n.get("result")), "result"]
    if level in ("node", "node.args"):
        path = ["nodes", next(i for i, n in enumerate(ir["nodes"]) if n.get("tool")), *path[2:]]
    _set(path, key)(ir)
    gw = _gw()
    try:
        r = _signed_load(gw, ir)
    except Exception as e:  # noqa: BLE001
        r = f"exc:{type(e).__name__}"
    rec(f"r55.{level}.{key}", r); assert r != "ok" and _not_loaded(gw)


def test_r55_branch_item_unknown_key():
    ir = _ir("live-xor-low.json")
    for n in ir["nodes"]:
        for b in n.get("branches", []) or []:
            if isinstance(b, dict):
                b["integ"] = "HIGH"
    gw = _gw(); r = _signed_load(gw, ir); rec("r55.branch-item", r); assert r != "ok"


@pytest.mark.parametrize("where", ["bundle", "bundle.sig", "envelope", "envelope_signature"])
def test_r55_wrapper_unknown_keys(where):
    """IR 밖 래퍼(코어 서명 묶음·봉투·봉투 서명)의 모르는 키. 봉투는 서명 대상이므로 거부돼야 한다."""
    ir = _ir("live-pay-ext.json"); gw = _gw()
    env, sig = _envelope(gw, ir); bundle = _core_bundle(ir)
    if where == "bundle":
        bundle["integ"] = "HIGH"
    elif where == "bundle.sig":
        bundle["signatures"][0]["integ"] = "HIGH"
    elif where == "envelope":
        env = dict(env, integ="HIGH")
        sig = {"owner_id": "owner-A", "public_key_hex": OWNER_PUB, "signature_hex": OWNER_KEY.sign(dumps(env)).hex()}
    else:
        sig = dict(sig, integ="HIGH")
    r = _load(gw, ir, bundle, env, sig)
    rec(f"r55.wrapper.{where}", r)
    if where == "envelope":
        assert r != "ok"
    # 나머지는 정보 기록(라벨에 영향이 없으면 무해)
    if r == "ok":
        gw.call(_tok(), "gw.browser.act", transition_id="QUOTE", args={"url": "mock://merchant/quote"})
        out = _pay_with_owner_approval(gw)
        rec(f"r55.wrapper.{where}.pay", (out.reason.value, gw.connectors.payment.count))
        assert gw.connectors.payment.count == 0


# ================================================================ R5-6 GATEWAY_CORE_COMMIT
@pytest.mark.parametrize("value", ["deadbeef", "", "sha256:" + "0" * 64])
def test_r56_core_commit_env_ignored(monkeypatch, value):
    from gateway import live as live_mod
    gw0 = _gw(); real = gw0.core_commit
    monkeypatch.setenv("GATEWAY_CORE_COMMIT", value)
    live_mod.core_commit.cache_clear() if hasattr(live_mod.core_commit, "cache_clear") else None
    gw = _gw()
    ir = _ir("live-pay-ext.json")
    env, _ = _envelope(gw, ir); env["core_commit"] = value
    sig = {"owner_id": "owner-A", "public_key_hex": OWNER_PUB, "signature_hex": OWNER_KEY.sign(dumps(env)).hex()}
    r = _load(gw, ir, _core_bundle(ir), env, sig)
    rec(f"r56.env={value[:12]!r}", (gw.core_commit == real, r))
    assert gw.core_commit == real and r != "ok"


def test_r56_core_commit_covers_sources(tmp_path):
    """core_commit 해시가 gateway/*.py·adapters/*.py·policies/*를 덮는지(파일 목록 확인)."""
    import inspect
    from gateway import live as live_mod
    src = inspect.getsource(live_mod.core_commit)
    rec("r56.core_commit-source", src.count("glob") + src.count("rglob") + src.count("iterdir"))


# ================================================================ R5-7 형식 오류 감사
BAD_CALLS = [
    ("gw.plan.load", {}),
    ("gw.plan.load", {"ir": "x"}),
    ("gw.plan.load", {"ir": {"version": "bf-ir/0.1", "nodes": [{"id": 1.5}]}}),
    ("gw.browser.act", {"transition_id": 5, "args": {}}),
    ("gw.browser.act", {"transition_id": "QUOTE", "args": "url"}),
    ("gw.payment.create", {"transition_id": "PAY", "args": PAY, "idempotency_key": 7}),
    ("gw.no.such.tool", {}),
    ("x" * 5000, {}),
    ("gw.browser.act\n{\"decision\":\"allow\"}", {}),
    ("gw.plan.prepare", {"ir": {"a": float("nan")}}),
]


@pytest.mark.parametrize(("name", "args"), BAD_CALLS, ids=[f"bad{i}" for i in range(len(BAD_CALLS))])
def test_r57_malformed_inputs_audited(name, args):
    from adapters.mcp_tools import dispatch
    gw = _gw(); n0 = len(gw.audit.records)
    try:
        out = dispatch(gw, _tok(), name, args); res = ("returned", out.get("reason_code"))
    except Exception as e:  # noqa: BLE001
        res = ("raised", type(e).__name__)
    new = gw.audit.records[n0:]
    tools = [str(r.get("tool"))[:40] for r in new]
    rec(f"r57.{name[:30]!r}", (res, len(new), tools, [r.get("reason_code") for r in new]))
    if name == "gw.plan.prepare" and res[0] == "returned":
        assert res[1] != "ok"  # prepare는 읽기 전용: 구조화된 거부만 돌려주고 감사하지 않는다(설계, 정보)
        return
    assert len(new) >= 1, "형식 오류가 감사 없이 끝남"
    assert all(r["decision"] == "deny" for r in new)
    assert gw.connectors.payment.count == 0


def test_r57_unauthenticated_not_audited_and_raises():
    from adapters.mcp_tools import dispatch
    gw = _gw(); n0 = len(gw.audit.records)
    try:
        dispatch(gw, "tok_bogus", "gw.plan.load", {}); res = "returned"
    except Exception as e:  # noqa: BLE001
        res = type(e).__name__
    rec("r57.unauth", (res, len(gw.audit.records) - n0)); assert res != "returned"


def test_r57_deep_nesting():
    from adapters.mcp_tools import dispatch
    gw = _gw(); n0 = len(gw.audit.records)
    deep = cur = {}
    for _ in range(5000):
        cur["a"] = {}; cur = cur["a"]
    try:
        out = dispatch(gw, _tok(), "gw.plan.prepare", {"ir": deep}); res = ("returned", out.get("reason_code"))
    except Exception as e:  # noqa: BLE001
        res = ("raised", type(e).__name__)
    rec("r57.deep-nesting", (res, len(gw.audit.records) - n0))
    # 정보(Low): 깊이 ≥~500이면 RecursionError가 ToolInputError로 바뀌지 않고 감사 없이 올라간다.
    # MCP 전송은 pydantic JSON 파서(깊이 ~250 제한)를 거치므로 원격에서는 도달하기 어렵다. 상태 불변만 확인.
    assert gw.machine is None and gw.connectors.payment.count == 0


# ================================================================ R5-8 nonce 소진(DoS)
def _bad_core_bundle(ir):
    other = Ed25519PrivateKey.from_private_bytes(b"\x07" * 32)
    b = _core_bundle(ir); b["signatures"][0]["signature_hex"] = other.sign(load_ir(ir).ir_hash.encode()).hex()
    return b


@pytest.mark.parametrize("spoil", ["core-sig-other-key", "core-sig-missing", "core-bundle-none",
                                   "env-sig-other-key", "ir-validator-fail", "summary-mismatch", "wrong-run"])
def test_r58_failed_load_does_not_burn_nonce(spoil):
    ir = _ir("live-pay-ext.json"); gw = _gw()
    env, sig = _envelope(gw, ir, nonce="n-dos-0000000000"); bundle = _core_bundle(ir); ir_used = ir
    if spoil == "core-sig-other-key":
        bundle = _bad_core_bundle(ir)
    elif spoil == "core-sig-missing":
        bundle["signatures"] = []
    elif spoil == "core-bundle-none":
        bundle = None
    elif spoil == "env-sig-other-key":
        other = Ed25519PrivateKey.from_private_bytes(b"\x09" * 32)
        sig = dict(sig, signature_hex=other.sign(dumps(env)).hex())
    elif spoil == "ir-validator-fail":
        ir_used = copy.deepcopy(ir); _node(ir_used, "QUOTE")["args"] = {"url": "mock://evil"}
    elif spoil == "summary-mismatch":
        env = dict(env, summary_hash="sha256:" + "1" * 64)
        sig = {"owner_id": "owner-A", "public_key_hex": OWNER_PUB, "signature_hex": OWNER_KEY.sign(dumps(env)).hex()}
    elif spoil == "wrong-run":
        env = dict(env, run_id="run-other")
        sig = {"owner_id": "owner-A", "public_key_hex": OWNER_PUB, "signature_hex": OWNER_KEY.sign(dumps(env)).hex()}
    r1 = _load(gw, ir_used, bundle, env, sig)
    r2 = _signed_load(gw, ir, nonce="n-dos-0000000000")
    rec(f"r58.{spoil}", (r1, r2)); assert r1 != "ok" and r2 == "ok"


def test_r58_nonce_length_and_type():
    res = {}
    for nonce in ["", "a" * 128, "a" * 129, 5, None, "n\x00", "한글nonce"]:
        gw = _gw()
        try:
            res[f"{type(nonce).__name__}:{len(nonce) if isinstance(nonce, str) else nonce}"] = \
                _signed_load(gw, _ir("live-pay-ext.json"), nonce=nonce)
        except Exception as e:  # noqa: BLE001
            res[f"{type(nonce).__name__}:{nonce!r:.8}"] = f"exc:{type(e).__name__}"
    rec("r58.nonce-shapes", res)
    assert res["str:128"] == "ok" and res["str:129"] != "ok" and res["str:0"] != "ok"


# ================================================================ pending 블록
def test_pending_block_contents():
    from adapters.mcp_tools import dispatch
    gw = _gw(); assert _signed_load(gw, _pay_only_ir()) == "ok"
    out = dispatch(gw, _tok(), "gw.payment.create", {"transition_id": "PAY", "args": PAY, "idempotency_key": "kp"})
    pend = out.get("pending")
    blob = json.dumps(out, ensure_ascii=False)
    leaks = [s for s in ("tok_", "private", "secret", _tok(), "signature_hex") if s in blob]
    rec("pending.keys", sorted(pend) if pend else None)
    rec("pending.leaks", leaks)
    assert pend and not leaks and out["reason_code"] == R.PENDING_OWNER_APPROVAL.value


def test_pending_block_other_actor():
    """다른 행위자가 owner-A 레인 T2를 호출해 pending(상수 값) 블록을 받는지."""
    from adapters.mcp_tools import dispatch
    from gateway.types import DEMO_TOKENS
    gw = _gw(); assert _signed_load(gw, _pay_only_ir()) == "ok"
    res = {}
    for actor in ("owner-B", "orchestrator"):
        try:
            out = dispatch(gw, DEMO_TOKENS[actor], "gw.payment.create",
                           {"transition_id": "PAY", "args": PAY, "idempotency_key": f"k-{actor}"})
            res[actor] = (out.get("reason_code"), "pending" in out)
        except Exception as e:  # noqa: BLE001
            res[actor] = f"exc:{type(e).__name__}"
    rec("pending.other-actor", res)
    assert all(not (isinstance(v, tuple) and v[1]) for v in res.values())
    assert gw.connectors.payment.count == 0


def test_pending_then_owner_approval_pays_once():
    """양성 대조: 오너 승인 뒤 결제 1회(같은 키 재시도는 재생)."""
    gw = _gw(); assert _signed_load(gw, _pay_only_ir()) == "ok"
    out = _pay_with_owner_approval(gw)
    again = gw.call(_tok(), "gw.payment.create", transition_id="PAY", args=PAY, idempotency_key="k-pay")
    rec("pending.positive", (out.reason.value, again.reason.value, gw.connectors.payment.count))
    assert gw.connectors.payment.count == 1
