import asyncio
import json

import httpx
import pytest
from starlette.responses import Response

from deploy.builder_app import DEMO_PATHS, MCP_PATHS, BuilderApp, build_app
from deploy.local_support import write_token_table
from deploy.smoke_local import EXPECTED_V3


@pytest.fixture
def builder_env(monkeypatch, tmp_path):
    token_path = tmp_path / "tokens.json"
    write_token_table(token_path)
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.setenv("GATEWAY_SCENARIO", "S1")
    monkeypatch.setenv("GATEWAY_CONNECTION_TOKEN", str(token_path))
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / "gateway.sqlite3"))
    for name in (
        "GATEWAY_OWNER_PUBKEYS", "GATEWAY_EXTERNAL_TOOLS", "GATEWAY_AUDIT_PATH",
        "BUILDER_MAX_BODY_BYTES", "BUILDER_REQUEST_TIMEOUT_SECONDS",
        "BUILDER_SURFACE", "BUILDER_MCP_SERVER_NAME", "BUILDER_TOOL_NAME_ALIAS",
    ):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def builder(builder_env):
    return build_app()


@pytest.fixture
def demo_builder(builder_env, monkeypatch):
    monkeypatch.setenv("BUILDER_SURFACE", "demo")
    return build_app()


def request(app, method, path, **kwargs):
    async def send():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.request(method, path, **kwargs)

    return asyncio.run(send())


def test_fixed_demo_replays(demo_builder):
    """재현성 기준은 공식 V3 감사 루트와 seed 42 응답 바이트 동일성이다."""
    for scenario, expected in EXPECTED_V3.items():
        payload = {"scenario": scenario, "seed": 42}
        first = request(demo_builder, "POST", "/demo/run", json=payload)
        second = request(demo_builder, "POST", "/demo/run", json=payload)
        assert first.status_code == second.status_code == 200
        assert first.json()["audit_root"] == expected
        assert first.json()["pass"] is True
        assert first.content == second.content


def test_live_p531_demo_run_summary(demo_builder):
    for scenario, expected_root in EXPECTED_V3.items():
        payload = {"scenario": scenario, "seed": 42}
        first, second = [
            request(demo_builder, "POST", "/demo/run", json=payload)
            for _ in range(2)
        ]
        assert first.status_code == second.status_code == 200
        original = request(demo_builder.app, "POST", "/demo/run", json=payload).json()
        body = first.json()
        assert list(body) == [*original, "summary"]
        summary = body.pop("summary")
        assert body == original
        assert body["audit_root"] == expected_root
        assert summary == second.json()["summary"] == {
            "scenario": scenario,
            "step_count": len(original["verdicts"]),
            "audit_root_prefix": expected_root[:16],
            "completed": True,
        }
        assert int(first.headers["content-length"]) == len(first.content)


def test_mcp_requires_bearer(builder):
    """계약의 인증 단계와 S1-P15·S2-P13·S3-P12(a)는 연결 토큰으로 신원을 정한다."""
    response = request(builder, "POST", "/mcp", json={})
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize("streamed", [False, True])
def test_body_limit(builder, streamed):
    """계약 인증 단계로 위임하기 전에 선언 길이와 실제 수신 길이에 본문 상한을 적용한다."""
    async def chunks():
        yield b"x" * 65536
        yield b"x"

    content = chunks() if streamed else b"x" * 65537
    response = request(builder, "POST", "/mcp", content=content)
    assert response.status_code == 413
    assert response.json() == {"error": "body_too_large"}


def test_body_replay_and_demo_exception(demo_builder):
    """경계 크기 요청의 바이트와 공식 데모의 기존 1024바이트 상한을 보존한다."""
    async def echo(scope, receive, send):
        body = await receive()
        await Response(body["body"])(scope, receive, send)

    async def chunks():
        yield b"a"
        yield b"b"

    app = BuilderApp(echo, MCP_PATHS, max_body_bytes=2)
    assert request(app, "PATCH", "/mcp", content=chunks()).content == b"ab"
    demo = request(demo_builder, "POST", "/demo/run", json={"scenario": "S1", "seed": 42})
    assert demo.status_code == 200
    oversized = request(demo_builder, "POST", "/demo/run", content=b"x" * 1025)
    assert oversized.status_code == 413
    assert oversized.json() == {"error": "body exceeds 1024 bytes"}


@pytest.mark.parametrize("paths", [MCP_PATHS, DEMO_PATHS], ids=["mcp", "demo"])
def test_healthz_bypasses_downstream_apps(paths):
    """가용성 확인은 도구 호출과 SQLite 접근을 맡는 하위 앱을 거치지 않는다.

    /healthz 는 활성 확인으로 둔다. build_app() 이 계획·토큰 표·데모 캐시를 적재하고
    lifespan 이 MCP 세션 관리자를 연 뒤에야 uvicorn 이 연결을 받으므로, 응답하는
    리스너가 곧 준비된 프로세스다. HEAD 는 같은 상태 코드와 헤더를 본문 없이 돌려준다.
    """
    async def unexpected(scope, receive, send):
        pytest.fail("healthz delegated to a downstream app")

    app = BuilderApp(unexpected, paths)
    response = request(app, "GET", "/healthz")
    assert response.status_code == 200
    assert response.json() == {"ok": True, "mode": "demo-fixed"}
    head = request(app, "HEAD", "/healthz")
    assert head.status_code == 200
    assert head.content == b""
    assert head.headers["content-type"] == response.headers["content-type"]
    assert head.headers["content-length"] == str(len(response.content))
    for method in ("POST", "PUT", "DELETE"):
        rejected = request(BuilderApp(unexpected, set()), method, "/healthz")
        assert rejected.status_code == 404


@pytest.mark.parametrize(
    ("mode", "scenario", "reason"),
    [("0", "S1", "requires DEMO_MODE=1"), ("1", "LIVE", "disallows GATEWAY_SCENARIO=LIVE")],
)
def test_rejects_non_fixed_startup(monkeypatch, mode, scenario, reason):
    """공식 V3 재현을 위해 기동 단계에서 고정 데모 모드와 시나리오 경계를 적용한다."""
    monkeypatch.setenv("BUILDER_SURFACE", "demo")
    monkeypatch.setenv("DEMO_MODE", mode)
    monkeypatch.setenv("GATEWAY_SCENARIO", scenario)
    with pytest.raises(SystemExit, match=reason):
        build_app()


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("BUILDER_MAX_BODY_BYTES", "zero"),
        ("BUILDER_MAX_BODY_BYTES", "0"),
        ("BUILDER_REQUEST_TIMEOUT_SECONDS", "301"),
        ("BUILDER_REQUEST_TIMEOUT_SECONDS", "1.5"),
    ],
)
def test_rejects_invalid_limits(builder_env, monkeypatch, name, value):
    """요청 경계의 크기·시간 설정이 잘못되면 하위 앱 생성 전에 기동을 거부한다."""
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.setenv("GATEWAY_SCENARIO", "S1")
    monkeypatch.setenv(name, value)
    with pytest.raises(SystemExit, match=name):
        build_app()


def test_post_timeout_and_get_sse():
    """응답 시작 전 POST 시간 초과만 504로 응답하며 MCP GET 스트림은 계속 처리한다."""
    async def slow(scope, receive, send):
        await asyncio.sleep(0.05)
        await Response("event: ready\n\n", media_type="text/event-stream")(scope, receive, send)

    app = BuilderApp(slow, MCP_PATHS, timeout_seconds=0.01)
    response = request(app, "POST", "/mcp")
    assert response.status_code == 504
    assert response.json() == {"error": "request_timeout"}
    stream = request(app, "GET", "/mcp")
    assert stream.status_code == 200
    assert stream.content == b"event: ready\n\n"


def test_mcp_excludes_demo(builder):
    """S1·S2·S3 고정 재현 경로는 기본 MCP 프로세스에서 404를 반환한다."""
    response = request(builder, "POST", "/demo/run", json={"scenario": "S1", "seed": 42})
    assert response.status_code == 404
    assert response.json() == {"error": "not_found"}


def test_demo_excludes_mcp(demo_builder):
    """고정 재현 프로세스는 계약의 MCP 인증 경로와 상태 경로를 분리한다."""
    for method, path in (("POST", "/mcp"), ("GET", "/health")):
        response = request(demo_builder, method, path)
        assert response.status_code == 404
        assert response.json() == {"error": "not_found"}


def test_rejects_unknown_surface(monkeypatch):
    """공식 재현 경로와 MCP 계약 경로의 기동 설정은 지정된 값만 허용한다."""
    monkeypatch.setenv("BUILDER_SURFACE", "other")
    with pytest.raises(SystemExit, match="BUILDER_SURFACE"):
        build_app()


def test_aliased_availability_preserves_audit_tool(builder_env, monkeypatch):
    """S1 가용성 조회에서 계약의 도구 ID를 집행과 재현용 감사 레코드에 보존한다."""
    from gateway.demo import intent_id
    from gateway.types import load_connection_tokens

    monkeypatch.setenv("BUILDER_SESSION_ISOLATION", "0")
    monkeypatch.setenv("BUILDER_TOOL_NAME_ALIAS", "1")
    monkeypatch.setenv("BUILDER_MCP_SERVER_NAME", "builder")
    app = build_app()
    downstream = app.app.app
    original = "gw.calendar.availability"
    alias = "gw_calendar_availability"

    async def exercise():
        token = load_connection_tokens()["owner-A"]
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/json, text/event-stream"}
        async with downstream.run(), httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test", headers=headers
        ) as client:
            async def post(method, params, request_id=None):
                payload = {"jsonrpc": "2.0", "method": method, "params": params}
                if request_id is not None:
                    payload["id"] = request_id
                return await client.post("/mcp", json=payload)

            def result(response, request_id):
                assert response.status_code == 200
                for line in response.text.splitlines():
                    if line.startswith("data:"):
                        event = json.loads(line[5:])
                        if isinstance(event, dict) and event.get("id") == request_id:
                            return event["result"]
                pytest.fail("MCP response event missing")

            initialized = await post("initialize", {
                "protocolVersion": "2025-03-26", "capabilities": {},
                "clientInfo": {"name": "builder-test", "version": "1"},
            }, 1)
            assert result(initialized, 1)["serverInfo"]["name"] == "builder"
            client.headers["Mcp-Session-Id"] = initialized.headers["Mcp-Session-Id"]
            assert (await post("notifications/initialized", {})).status_code == 202

            listed = result(await post("tools/list", {}, 2), 2)
            names = {tool["name"] for tool in listed["tools"]}
            assert alias in names
            assert original not in names

            called = result(await post("tools/call", {"name": alias, "arguments": {
                "transition_id": "QA", "intent_id": intent_id("S1", "s1.availability_query.A"),
            }}, 3), 3)
            assert called["structuredContent"]["decision"] == "allow"
            assert called["structuredContent"]["reason_code"] == "ok"
            assert any(record["tool"] == original and record["transition_id"] == "QA"
                       and record["reason_code"] == "ok" for record in downstream.gateway.audit.records)

    asyncio.run(exercise())


INTERLEAVED = ("S1", "S2", "S3", "S1", "S3", "S2", "S2", "S1", "S3")


def test_fixed_demo_interleaved_replays(demo_builder):
    """H10(a). 한 프로세스에서 S1·S2·S3(seed 42)를 교차로 반복해도 바이트와 V3 감사 루트가 같다.

    응답 캐시를 거치지 않는 `gateway.demo.run` 재계산도 같은 순서로 돌려 캐시가 상태 누수를
    가리지 않는지 함께 본다.
    """
    from gateway import api
    from gateway.demo import run

    first: dict[str, bytes] = {}
    for scenario in INTERLEAVED * 2:
        response = request(demo_builder, "POST", "/demo/run", json={"scenario": scenario, "seed": 42})
        assert response.status_code == 200
        assert response.json()["audit_root"] == EXPECTED_V3[scenario]
        assert response.json()["pass"] is True
        assert response.content == first.setdefault(scenario, response.content)
    for scenario in INTERLEAVED:
        fresh, _ = run(scenario, 42, demo_mode=True)
        previous_fields = json.loads(first[scenario])
        previous_fields.pop("summary")
        assert api._render(fresh) == api._render(previous_fields)


def test_demo_state_reads_do_not_change_runs(demo_builder):
    """H10(b). /demo/state 는 마지막 런 스냅샷이며, 그 노출이 다른 호출자의 다음 런을 바꾸지 않는다."""
    baseline = {
        scenario: request(demo_builder, "POST", "/demo/run", json={"scenario": scenario, "seed": 42})
        for scenario in EXPECTED_V3
    }
    for caller_a, caller_b in (("S1", "S2"), ("S2", "S3"), ("S3", "S1"), ("S1", "S1")):
        run_a = request(demo_builder, "POST", "/demo/run", json={"scenario": caller_a, "seed": 42})
        state_a = request(demo_builder, "GET", "/demo/state")
        assert state_a.json() == run_a.json()["state"]
        run_b = request(demo_builder, "POST", "/demo/run", json={"scenario": caller_b, "seed": 42})
        state_b = request(demo_builder, "GET", "/demo/state")
        assert state_b.json() == run_b.json()["state"]
        again = request(demo_builder, "POST", "/demo/run", json={"scenario": caller_a, "seed": 42})
        for response, scenario in ((run_a, caller_a), (run_b, caller_b), (again, caller_a)):
            assert response.status_code == 200
            assert response.content == baseline[scenario].content
            assert response.json()["audit_root"] == EXPECTED_V3[scenario]


def test_mcp_sessions_repeat_tool_results(builder_env, monkeypatch):
    """H10(c). 인증된 MCP 세션을 여러 번 열고 닫아도 같은 도구·인자의 결과 데이터와 마킹이 같다.

    S1 공식 게이트웨이는 프로세스 하나에 계획 런 하나를 둔다. 같은 의도 ID의 두 번째 호출부터는
    게이트웨이 멱등 재생 계약(`idempotent_replay`)으로 응답하며 데이터는 첫 호출과 같다.
    승인 대기(T2)나 외부 연결을 여는 도구는 부르지 않는다.
    """
    from gateway.demo import intent_id
    from gateway.types import load_connection_tokens

    monkeypatch.setenv("BUILDER_SESSION_ISOLATION", "0")
    builder = build_app()
    downstream = builder.app
    tokens = load_connection_tokens()
    calls = {
        "owner-A": ("gw.calendar.availability", {
            "transition_id": "QA", "intent_id": intent_id("S1", "s1.availability_query.A"),
        }),
        "owner-B": ("gw.calendar.availability", {
            "transition_id": "QB", "intent_id": intent_id("S1", "s1.availability_query.B"),
        }),
    }

    async def session(client, owner):
        headers = {"Authorization": f"Bearer {tokens[owner]}",
                   "Accept": "application/json, text/event-stream"}

        async def post(method, params, request_id=None):
            payload = {"jsonrpc": "2.0", "method": method, "params": params}
            if request_id is not None:
                payload["id"] = request_id
            return await client.post("/mcp", json=payload, headers=headers)

        initialized = await post("initialize", {
            "protocolVersion": "2025-03-26", "capabilities": {},
            "clientInfo": {"name": "builder-test", "version": "1"},
        }, 1)
        assert initialized.status_code == 200
        headers["Mcp-Session-Id"] = initialized.headers["Mcp-Session-Id"]
        assert (await post("notifications/initialized", {})).status_code == 202
        name, arguments = calls[owner]
        called = await post("tools/call", {"name": name, "arguments": arguments}, 2)
        assert called.status_code == 200
        events = [json.loads(line[5:]) for line in called.text.splitlines() if line.startswith("data:")]
        result = next(event["result"] for event in events if isinstance(event, dict) and event.get("id") == 2)
        closed = await client.delete("/mcp", headers=headers)
        assert closed.status_code == 200
        return result["structuredContent"]

    async def exercise():
        seen: dict[str, list[dict]] = {owner: [] for owner in calls}
        async with downstream.run(), httpx.AsyncClient(
            transport=httpx.ASGITransport(app=builder), base_url="http://test"
        ) as client:
            for owner in ("owner-A", "owner-B", "owner-A", "owner-A", "owner-B", "owner-B", "owner-A"):
                seen[owner].append(await session(client, owner))
            assert (await client.post("/mcp", json={})).status_code == 401
        return seen

    for owner, results in asyncio.run(exercise()).items():
        first, *later = results
        assert (first["decision"], first["reason_code"]) == ("allow", "ok")
        assert first["data"]["schema"] == "slots_bool4"
        for result in later:
            assert (result["decision"], result["reason_code"]) == ("replay", "idempotent_replay")
            assert result["data"] == first["data"]
            assert result["marking"] == later[0]["marking"]
            assert result["followups"] == first["followups"]
