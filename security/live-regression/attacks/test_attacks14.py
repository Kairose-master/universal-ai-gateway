"""review-8 §15 / review-9 §4: P22 직접 접속 거부 접두사 (98abf68 → integration/r11 c670abb).

98abf68에서는 policy.py와 enforce.py의 접두사 목록이 달랐다(fetch.·net.). r11은 gateway.types의
`DIRECT_ACCESS_PREFIXES`와 `direct_access_reason(tool)`을 policy·enforce·mcp_tools가 공유하고
접두사 비교 전에 `tool.lower()`를 적용한다. 이 파일은 r11 인터페이스용이다.
(98abf68용 원본: /tmp/gw-review14/test_attacks14.r10.py)

tests/live/ 사본에 test_attacks9.py와 함께 넣어 실행한다. 원본 저장소 불변. 네트워크 접속 없음.
호출 횟수는 모의 포트(Port)와 커넥터 카운터로 센다.
"""
from __future__ import annotations

import ast
import inspect
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from adapters import mcp_tools  # noqa: E402
from adapters.mcp_tools import CALL_TOOLS, TOOL_SPECS, ToolInputError, dispatch, is_direct_access  # noqa: E402
from gateway import cedar_runtime, enforce, policy, types as gw_types  # noqa: E402
from gateway.plan_summary import EXTERNAL_READ_TOOLS  # noqa: E402
from gateway.types import (  # noqa: E402
    DIRECT_ACCESS_PREFIXES, T0_TOOLS, T1_TOOLS, T2_TOOLS, ReasonCode as R, direct_access_reason, risk_tier_of,
)
from tests.test_s3_properties import K_PAY, PAY, start, tok_a  # noqa: E402, F401
from test_attacks9 import Port, _ir, _node, _start, env, rec  # noqa: E402,F401
from tests.test_s3_properties import pay  # noqa: E402

BROWSER = next(p for p, r in DIRECT_ACCESS_PREFIXES if r is R.NO_DIRECT_BROWSER)
HTTP = next(p for p, r in DIRECT_ACCESS_PREFIXES if r is R.NO_DIRECT_HTTP)
ALL_PREFIXES = tuple(BROWSER) + tuple(HTTP)


import gateway.types as _types_mod  # noqa: E402

# 모듈 import(수집) 시점의 토큰 캐시 = conftest의 세션 합성 표. tok_a()가 읽는 표와 같다.
_SESSION_TOKEN_CACHE = (_types_mod._connection_tokens, _types_mod._token_to_owner)
assert _SESSION_TOKEN_CACHE[0] is not None


@pytest.fixture(autouse=True)
def _restore_token_cache():
    """다른 테스트(live env 픽스처)가 gateway.types의 토큰 캐시를 바꿔 둔 채 끝나도, 이 파일의 demo 경로 테스트는
    수집 시점의 세션 표(tok_a()가 읽는 표)로 돌린다. 끝나면 다시 되돌린다."""
    _types_mod._connection_tokens, _types_mod._token_to_owner = _SESSION_TOKEN_CACHE
    yield
    _types_mod._connection_tokens, _types_mod._token_to_owner = _SESSION_TOKEN_CACHE


# 목록 이름·대소문자·공백·유니코드 변형·목록에 없는 별칭
LISTED_CASE = ["http.get", "socket.connect", "fetch.get", "net.connect", "browser.open",
               "Fetch.get", "FETCH.GET", "Net.connect", "NET.connect", "HTTP.get", "Socket.connect",
               "Browser.open", "BROWSER.CLICK", "fetch.", "net.", "fetch.get ",
               "SOC\u212AET.connect"]  # 켈빈 기호 K(U+212A).lower() == "k"
NOT_LISTED = [" fetch.get", "fetch", "net", "fetch\u200b.get", "ｆetch.get", "fetch．get", "ＮＥＴ.connect",
              "\u0130NET.x", "net\u0307.x", "ſocket.connect",  # İ, 결합 점, 긴 s(ſ.lower() == ſ)
              "https.get", "requests.post", "ws.connect", "tcp.dial", "gw.http.fetch", "gw.fetch.get",
              "gw.net.connect", "gw.browser.open"]
NAMES = LISTED_CASE + NOT_LISTED


def _zero_effects(gw) -> dict:
    return {**gw.connectors.counters(), "browser": gw.browser.calls}


# ======================================================================= (1) 단일 상수
def test_p22_single_constant_quoted():
    rec("DIRECT_ACCESS_PREFIXES", DIRECT_ACCESS_PREFIXES)
    assert DIRECT_ACCESS_PREFIXES == ((("browser.",), R.NO_DIRECT_BROWSER),
                                      (("http.", "socket.", "fetch.", "net."), R.NO_DIRECT_HTTP))
    assert all(p == p.lower() for p in ALL_PREFIXES)  # 정규화가 소문자 비교라 접두사도 소문자여야 한다


def test_p22_three_layers_share_one_function():
    """policy·enforce·mcp_tools는 같은 함수 객체를 쓰고, 인라인 접두사 비교가 남아 있지 않다."""
    assert policy.direct_access_reason is enforce.direct_access_reason is direct_access_reason
    assert not hasattr(enforce, "HTTP_PREFIXES") and not hasattr(enforce, "BROWSER_PREFIXES")
    for fn in (policy.evaluate, enforce.Gateway._execute, mcp_tools.is_direct_access):
        tree = ast.parse(inspect.getsource(fn).lstrip() if fn is not enforce.Gateway._execute
                         else "if True:\n" + inspect.getsource(fn))
        inline = [n for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)
                  and n.value.rstrip(".") in {"browser", "http", "socket", "fetch", "net"}]
        assert not inline, (fn.__qualname__, [n.value for n in inline])
    for p in ALL_PREFIXES:
        assert is_direct_access(p + "x")


@pytest.mark.parametrize("name", LISTED_CASE)
def test_p22_function_listed_case_variants(name):
    r = direct_access_reason(name)
    rec(f"fn[{name!r}]", r.value if r else None)
    assert r in (R.NO_DIRECT_HTTP, R.NO_DIRECT_BROWSER)
    assert (r is R.NO_DIRECT_BROWSER) == name.lower().startswith(BROWSER)


@pytest.mark.parametrize("name", NOT_LISTED)
def test_p22_function_unlisted_names_return_none(name):
    r = direct_access_reason(name)
    rec(f"fn[{name!r}]", r.value if r else None)
    assert r is None


def test_p22_lower_never_removes_a_match():
    """정규화는 일치 집합을 넓히기만 한다: 이전(대소문자 구분) 규칙이 거부하던 이름은 지금도 거부한다."""
    import itertools
    old = lambda n: (R.NO_DIRECT_BROWSER if n.startswith(BROWSER) else  # noqa: E731
                     R.NO_DIRECT_HTTP if n.startswith(HTTP) else None)
    pool = ["", "x", "A", "İ", "\u212A", "ſ", "ß", "ı", ".", " "]
    for pre in ALL_PREFIXES:
        for tail in pool:
            n = pre + tail
            assert old(n) is not None and direct_access_reason(n) is old(n)
    for n in NAMES:
        if old(n) is not None:
            assert direct_access_reason(n) is old(n)
    assert itertools  # noqa: S101


def test_p22_non_ascii_lower_expansion_is_deny_only():
    """유니코드 lower()가 새로 만드는 차이는 거부 쪽뿐이다(켈빈 기호). 허용되던 이름이 거부로 바뀌는 방향만 있다."""
    gw = start()
    assert gw.call(tok_a(), "SOC\u212AET.connect").reason is R.NO_DIRECT_HTTP
    # 전각·İ·ſ는 정규화돼도 접두사에 안 걸리고 허용 목록 층이 막는다.
    for n in ("ｆetch.get", "\u0130NET.x", "ſocket.connect"):
        assert gw.call(tok_a(), n).reason is R.TRANSITION_NOT_IN_PLAN
        assert risk_tier_of(n) is None


# ======================================================================= (2) 등록 목록 층
def test_p22_no_registered_tool_has_direct_prefix():
    every = set(TOOL_SPECS) | set(CALL_TOOLS) | T0_TOOLS | T1_TOOLS | T2_TOOLS | set(EXTERNAL_READ_TOOLS)
    assert not [t for t in every if direct_access_reason(t) is not None]
    rec("registered.count", len(every))
    for name in NAMES:
        assert risk_tier_of(name) is None, name


# ======================================================================= (3) 계획 검증 단계
@pytest.mark.parametrize("name", ["fetch.get", "net.connect", "http.get", "Fetch.get", "gw.net.connect"])
def test_p22_ir_node_with_direct_tool_rejected_at_plan_validation(env, name):
    directory, tokens = env
    from adapters.mcp_server import prepare_unbound_gateway
    gw = prepare_unbound_gateway("LIVE", demo_mode=False)
    ir = _ir()
    _node(ir, "02_PAY")["tool"] = name
    out = dispatch(gw, tokens["orchestrator"], "gw.plan.prepare", {"ir": ir})
    rec(f"plan.prepare[{name}]", out.get("reason_code"))
    assert out.get("reason_code") not in (None, "ok"), out
    assert not out.get("owner_lanes")


# ======================================================================= (4) 실행 시점(Gateway.call)
@pytest.mark.parametrize("name", NAMES)
def test_p22_execute_time_zero_effects(name):
    """모든 이름 변형: 실행 효과 0, allow 0, 마킹 불변, PAY capability 없음."""
    gw = start()
    assert pay(gw).reason is R.PENDING_OWNER_APPROVAL
    effects = _zero_effects(gw)
    marking = gw.marking
    for kw in ({}, {"transition_id": "PAY", "args": {**PAY, "url": "https://pay.example/x"}, "idempotency_key": K_PAY}):
        out = gw.call(tok_a(), name, **kw)
        rec(f"exec[{name!r},{'PAY' if kw else 'bare'}]", (out.decision.value, out.reason.value))
        assert out.decision.value != "allow"
        assert _zero_effects(gw) == effects
    assert gw.marking == marking
    assert gw.approvals.capabilities.find("PAY") is None


@pytest.mark.parametrize("name", LISTED_CASE)
def test_p22_execute_exact_reason_for_listed(name):
    """목록 이름은 대소문자와 무관하게 같은 NO_DIRECT_* 코드와 successes=0."""
    gw = start()
    out = gw.call(tok_a(), name)
    assert out.reason is direct_access_reason(name) and out.data == {"successes": 0}


@pytest.mark.parametrize("name", NOT_LISTED)
def test_p22_execute_unlisted_names_fail_closed_by_other_layer(name):
    gw = start()
    out = gw.call(tok_a(), name)
    assert out.reason is R.TRANSITION_NOT_IN_PLAN, out.reason
    out2 = gw.call(tok_a(), name, transition_id="PAY", args=PAY, idempotency_key="k-spoof")
    rec(f"spoof-transition[{name!r}]", out2.reason.value)
    assert out2.decision.value == "deny" and out2.reason is not R.OK
    assert gw.connectors.counters()["payment"] == 0 and gw.browser.calls == 0


# ======================================================================= (5) policy.evaluate 직접 호출
@pytest.mark.parametrize("name", ["fetch.get", "net.connect", "Fetch.get", "NET.connect", "http.get", "HTTP.get",
                                  "socket.x", "browser.open", "Browser.open"])
@pytest.mark.parametrize("in_plan", [True, False])
@pytest.mark.parametrize("actor", ["owner-A", "orchestrator"])
def test_p22_policy_evaluate_matches_enforce(name, in_plan, actor):
    r = policy.evaluate(name, in_plan=in_plan, actor_id=actor, owner_id="owner-A")
    assert r is direct_access_reason(name)  # 이제 policy도 같은 NO_DIRECT_* 를 준다(98abf68은 fetch./net.에서 달랐다)
    rec(f"policy.evaluate[{name},{in_plan},{actor}]", r.value)


def test_p22_policy_evaluate_unreachable_for_direct_names_from_enforce():
    gw = start()
    calls = []
    orig = policy.evaluate
    try:
        policy.evaluate = lambda *a, **k: (calls.append(a[0]), orig(*a, **k))[1]
        for name in ("fetch.get", "net.connect", "http.get", "socket.x", "browser.open", "Fetch.get", "NET.x"):
            gw.call(tok_a(), name, idempotency_key=f"k-{name}")
        assert calls == []
    finally:
        policy.evaluate = orig


# ======================================================================= (6) MCP 단계
@pytest.mark.parametrize("name", NAMES)
def test_p22_mcp_dispatch(env, name):
    """MCP dispatch: 정규화 뒤 목록에 걸리면 집행점까지 가서 거부, 그 밖 이름은 등록 단계에서 unknown tool."""
    directory, tokens = env
    port = Port()
    gw, ir, quote = _start(env, port=port)
    port_calls, pay_before = port.calls, gw.connectors.payment.count
    try:
        res = dispatch(gw, tokens["owner-B"], name, {})["reason_code"]
    except ToolInputError as e:
        res = f"ToolInputError:{str(e)[:30]}"
    rec(f"mcp[{name!r}]", res)
    r = direct_access_reason(name)
    if r is not None:
        assert res == r.value, res
    else:
        assert res.startswith("ToolInputError:unknown tool"), res
    assert port.calls == port_calls and gw.connectors.payment.count == pay_before == 0


@pytest.mark.parametrize("bad", [5, None, ["http.get"], {"a": 1}, b"http.get"])
def test_p22_mcp_non_string_tool_name(env, bad):
    """문자열이 아닌 도구 이름: 98abf68과 같은 부류의 예외(새 차이 없음). 효과 0."""
    directory, tokens = env
    gw, ir, quote = _start(env, port=Port())
    try:
        out = dispatch(gw, tokens["owner-B"], bad, {})["reason_code"]
    except Exception as e:  # noqa: BLE001
        out = f"exc:{type(e).__name__}"
    rec(f"mcp.nonstr[{bad!r}]", out)
    assert gw.connectors.payment.count == 0 and gw.connectors.message.count == 0


# ======================================================================= (7) 단일화 뒤 불변식
def test_proposed_single_source_of_truth():
    """98abf68에서는 strict xfail이었다. r11에서는 통과해야 한다: policy가 모든 접두사에 같은 거부 코드를 준다."""
    for prefixes, reason in DIRECT_ACCESS_PREFIXES:
        for prefix in prefixes:
            for variant in (prefix + "x", (prefix + "x").upper(), (prefix + "x").title()):
                r = policy.evaluate(variant, in_plan=True, actor_id="owner-A", owner_id="owner-A")
                assert r is reason, (variant, r)


def test_proposed_prefix_lists_equal_after_merge():
    """합친 뒤의 불변식: 세 층이 같은 상수·함수를 참조한다."""
    assert mcp_tools.direct_access_reason is policy.direct_access_reason is enforce.direct_access_reason
    assert gw_types.DIRECT_ACCESS_PREFIXES is DIRECT_ACCESS_PREFIXES
