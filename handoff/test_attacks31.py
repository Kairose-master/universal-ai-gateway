"""r25 공격 시험(무인증 탐색 경로). 토큰 값은 단언에만 쓰고 출력하지 않는다.

실행: 저장소 루트에서 `python -m pytest handoff/test_attacks31.py` (builder_env 픽스처는 deploy/tests/test_demo_tools.py).
- 통과해야 하는 시험: 방어가 지금 유효함을 고정한다.
- strict xfail(raises=AssertionError): 아직 고쳐지지 않은 발견. 고치면 XPASS(strict)로 실패해 표시를 지우게 한다.
"""
import asyncio
import json
import os

import httpx
import pytest

from deploy.builder_app import build_app
from deploy.tests.test_demo_tools import _downstream, builder_env  # noqa: F401
from gateway.types import connection_tokens, load_connection_tokens

ACC = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}
REFUSED = {"jsonrpc": "2.0", "id": None, "error": {"code": -32001, "message": "authentication_failed"}}
CALL = {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "gw.calendar.read", "arguments": {}}}
LIST = {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}
INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}}


def _app(monkeypatch, mode):
    if mode == "absent":
        monkeypatch.delenv("GATEWAY_CONNECTION_TOKEN")
    return build_app()


def _drive(app, scenario):
    async def main():
        async with _downstream(app).run(), httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app, raise_app_exceptions=False), base_url="http://test") as c:
            return await scenario(c)
    return asyncio.run(main())


async def _post(c, body=None, raw=None, headers=None):
    return await c.post("/mcp", headers={**ACC, **(headers or {})},
                        content=raw if raw is not None else json.dumps(body))


CALL_FORMS = [
    CALL,
    {**CALL, "method": "Tools/Call"}, {**CALL, "method": "tools/call "}, {**CALL, "method": " tools/call"},
    {**CALL, "method": "tools/call\u200b"}, {**CALL, "method": "tools/list/../call"},
    {k: v for k, v in CALL.items() if k != "id"},                      # 알림 형태
    [LIST, CALL], [CALL], [],                                            # 배치
    {**CALL, "jsonrpc": "1.0"}, {k: v for k, v in CALL.items() if k != "jsonrpc"},
    {**CALL, "method": None}, {**CALL, "method": 5}, 5, "x", None,
    {"jsonrpc": "2.0", "id": 1, "method": "resources/read", "params": {"uri": "file:///etc/passwd"}},
    {"jsonrpc": "2.0", "id": 1, "method": "prompts/list"},
    {"jsonrpc": "2.0", "id": 1, "method": "logging/setLevel", "params": {"level": "debug"}},
    {"jsonrpc": "2.0", "id": 1, "method": "completion/complete", "params": {}},
]


@pytest.mark.parametrize("mode", ["present", "absent"])
def test_unauth_non_discovery_forms_are_all_401(builder_env, monkeypatch, mode):
    app = _app(monkeypatch, mode)

    async def scenario(c):
        return [(r.status_code, r.json()) for r in [await _post(c, f) for f in CALL_FORMS]]
    for status, body in _drive(app, scenario):
        assert status == 401 and body == REFUSED


@pytest.mark.parametrize("mode", ["present", "absent"])
def test_unauth_discovery_creates_no_session_and_leaks_nothing(builder_env, monkeypatch, mode):
    app = _app(monkeypatch, mode)

    async def scenario(c):
        out = []
        for _ in range(40):
            out.append(await _post(c, INIT))
            out.append(await _post(c, LIST))
        return out
    responses = _drive(app, scenario)
    assert all(r.status_code == 200 and "mcp-session-id" not in r.headers for r in responses)
    blob = "".join(r.text for r in responses)
    for marker in ("/tmp", "/home", "/app", "Traceback", "sqlite", "GATEWAY_", "BUILDER_", "secret", "token="):
        assert marker not in blob
    if mode == "absent":
        # 표 없음 상태에서 임시 토큰이 응답에 나오지 않는다(값은 출력하지 않고 포함 여부만 본다).
        assert not any(t in blob for t in connection_tokens().values())


def test_absent_mode_env_is_clean_and_tokens_are_strong_and_unique(builder_env, monkeypatch):
    monkeypatch.delenv("GATEWAY_CONNECTION_TOKEN")
    app = build_app()
    assert "GATEWAY_CONNECTION_TOKEN" not in os.environ
    first = dict(connection_tokens())
    assert set(first) >= {"owner-A", "owner-B", "owner-C", "orchestrator"}
    assert all(len(v) >= 64 for v in first.values()) and len(set(first.values())) == len(first)
    # 두 번째 기동은 다른 표를 만든다(재사용 없음).
    import gateway.types as gt
    monkeypatch.setattr(gt, "_connection_tokens", None, raising=False)
    monkeypatch.setattr(gt, "_token_to_owner", None, raising=False)
    build_app()
    assert set(connection_tokens().values()).isdisjoint(first.values())

    async def scenario(c):
        # 임시 토큰을 알아도 표 없음 상태에서는 도구 호출이 열리지 않는다.
        r = await _post(c, CALL, headers={"Authorization": "Bearer " + first["owner-A"]})
        return r.status_code, r.json()
    assert _drive(app, scenario) == (401, REFUSED)


@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="F-29: method가 배열·객체이면 집합 검사 TypeError로 무인증 500")
@pytest.mark.parametrize("mode", ["present", "absent"])
def test_f29_unhashable_method_is_401_not_500(builder_env, monkeypatch, mode):
    app = _app(monkeypatch, mode)

    async def scenario(c):
        return [(await _post(c, {"jsonrpc": "2.0", "id": 1, "method": m})).status_code
                for m in (["tools/list"], {"a": 1}, [[]], [{}])]
    assert _drive(app, scenario) == [401, 401, 401, 401]


@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="F-30: MAX_DISCOVERY_BODY(16384)가 단일 청크 본문에서 적용되지 않는다")
@pytest.mark.parametrize("mode", ["present", "absent"])
def test_f30_discovery_body_limit_is_enforced(builder_env, monkeypatch, mode):
    app = _app(monkeypatch, mode)
    big = {**INIT, "params": {**INIT["params"], "pad": "a" * 20000}}

    async def scenario(c):
        return (await _post(c, big)).status_code
    assert _drive(app, scenario) in {401, 413}


@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="F-31(권고): 표 없음 상태가 명시 플래그 없이 조용히 열린다. 플래그 도입 후 이 시험의 기대를 켠다")
def test_f31_absent_table_requires_explicit_opt_in(builder_env, monkeypatch):
    monkeypatch.delenv("GATEWAY_CONNECTION_TOKEN")
    monkeypatch.delenv("BUILDER_DISCOVERY_ONLY", raising=False)
    try:
        build_app()
        raised = False
    except (SystemExit, RuntimeError):
        raised = True
    assert raised, "표가 없고 플래그도 없는데 기동했다"
