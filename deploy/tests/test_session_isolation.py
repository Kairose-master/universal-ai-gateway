"""LIVE-P760, LIVE-P761, LIVE-P772. 빌더 MCP 세션 상태와 저장소 수명을 확인한다."""

import asyncio
import gc
from pathlib import Path
from types import SimpleNamespace
from weakref import ref

import pytest

from adapters.mcp_server import StreamableHTTPGateway, gateway_from_env
from deploy import session_isolation
from deploy.builder_app import build_app
from deploy.mesh_tools import messaging_for
from deploy.tests.test_demo_tools import _content, _downstream, _mcp_session, builder_env  # noqa: F401
from gateway.approval import ApprovalLimits
from gateway.demo import PAY_ARGS, S2_IR, S2_SIG
from gateway.types import ConfLevel, load_connection_tokens


async def _call(request, name, **arguments):
    return _content(await request("tools/call", {"name": name, "arguments": arguments}))


def test_live_p760_pending_and_memory_are_isolated(builder_env, monkeypatch):
    """LIVE-P760. 같은 토큰의 세션끼리 승인 대기와 공용 메모리를 공유하지 않는다."""
    monkeypatch.delenv("BUILDER_SESSION_ISOLATION", raising=False)
    bundles = []
    create = session_isolation.SessionResolver._create

    def capture(resolver, now):
        bundle = create(resolver, now)
        bundle.gateway.approvals.pending.limits = ApprovalLimits(max_pending=3, rate=(60, 5))
        bundles.append(bundle)
        return bundle

    monkeypatch.setattr(session_isolation.SessionResolver, "_create", capture)
    monkeypatch.setenv("GATEWAY_SCENARIO", " s3 ")
    app = build_app()
    token = load_connection_tokens()["owner-A"]

    async def approvals():
        async with (
            _downstream(app).run(),
            _mcp_session(app, token) as first,
            _mcp_session(app, token) as second,
        ):
            for session in (first, second):
                quote = await _call(session, "gw.payment.quote", transition_id="QUOTE")
                assert quote["reason_code"] == "ok"
            for number in range(3):
                pending = await _call(first, "gw.payment.create", transition_id="PAY",
                                      args=PAY_ARGS, idempotency_key=f"pay-{number}")
                assert pending["reason_code"] == "pending_owner_approval"
            denied = await _call(first, "gw.payment.create", transition_id="PAY",
                                 args=PAY_ARGS, idempotency_key="pay-3")
            assert denied["reason_code"] == "approval_pending_limit"
            pending = await _call(second, "gw.payment.create", transition_id="PAY",
                                  args=PAY_ARGS, idempotency_key="pay-3")
            assert pending["reason_code"] == "pending_owner_approval"

    asyncio.run(approvals())
    bundles.clear()
    monkeypatch.setenv("GATEWAY_SCENARIO", "S1")
    app = build_app()
    tokens = load_connection_tokens()

    async def memory():
        async with (
            _downstream(app).run(),
            _mcp_session(app, token) as first,
            _mcp_session(app, token) as second,
        ):
            for session in (first, second):
                result = await _call(session, "gw.calendar.availability", transition_id="QA")
                assert result["reason_code"] == "ok"
            writer = bundles[0].gateway
            # S1의 다른 레인을 진행하고 팀 공개 등급의 시험 원문을 준비한다.
            for lane in "BC":
                assert writer.call(tokens[f"owner-{lane}"], "gw.calendar.availability",
                                   transition_id=f"Q{lane}").reason.value == "ok"
            for lane in "ABC":
                assert writer.call(tokens[f"owner-{lane}"], "gw.calendar.create",
                                   transition_id=f"C{lane}", args={"slot": "s2"}).reason.value == "ok"
            source = writer.memory.put_private("owner-A", "session-note", "회의 요약")
            source.conf = ConfLevel.L1_TEAM
            written = await _call(first, "gw.memory.write", transition_id="WD",
                                  args={"dest": "L1_TEAM", "value_ref": source.id})
            assert written["reason_code"] == "ok"
            chunk_id = written["data"]["chunk"]["id"]
            # 공식 S1은 쓰기를, 공식 S2는 읽기를 제공한다.
            # 두 묶음의 메모리를 유지하며 S2의 서명된 읽기 계획을 적재한다.
            writer.memory.shared[chunk_id].doc = "doc-1"
            for bundle in bundles:
                gateway = bundle.gateway
                gateway.scenario_id = "S2"
                gateway.ir = gateway.machine = None
                assert gateway.load_plan(token, S2_IR, S2_SIG).reason.value == "ok"
            for session, visible in ((first, True), (second, False)):
                result = await _call(session, "gw.memory.read", transition_id="R",
                                     args={"doc": "doc-1", "ids": [chunk_id]})
                assert result["reason_code"] == "ok"
                ids = {row["id"] for row in result["data"]["envelope"]}
                assert (chunk_id in ids) is visible

    asyncio.run(memory())


class _Session:
    pass


def test_live_p761_bundle_limit_idle_and_audit(builder_env, monkeypatch):
    """LIVE-P761. 상한, 유휴 시간, 세션 소멸에 따라 저장소를 지우고 감사 경로 충돌을 거부한다."""
    monkeypatch.setenv("BUILDER_SESSION_ISOLATION", "1")
    monkeypatch.setenv("BUILDER_SESSION_MAX", "2")
    monkeypatch.setenv("BUILDER_SESSION_IDLE_SECONDS", "60")
    gateway = gateway_from_env()
    app = StreamableHTTPGateway(gateway)
    token = load_connection_tokens()["owner-A"]
    now = 0
    resolver = session_isolation.attach(app, gateway, clock=lambda: now)
    one, two, three = (SimpleNamespace(session=_Session()) for _ in range(3))

    first = resolver.bundle(one, token)
    now = 1
    second = resolver.bundle(two, token)
    now = 2
    assert resolver(one, token) is first.gateway
    first.extras["test"] = True
    second_mesh = Path(messaging_for(second)._directory.name)
    assert second_mesh.is_dir()
    now = 3
    third = resolver.bundle(three, token)
    assert not Path(second.directory.name).exists()
    assert not second_mesh.exists()
    assert Path(first.directory.name, "gateway.sqlite3").is_file()
    assert Path(third.directory.name, "gateway.sqlite3").is_file()
    assert resolver.bundle(one, token).extras["test"] is True
    assert not third.extras

    now = 63
    replacement = resolver.bundle(three, token)
    assert not Path(first.directory.name).exists()
    assert not Path(third.directory.name).exists()
    assert replacement.gateway is not third.gateway
    gone = ref(three.session)
    del three
    gc.collect()
    assert gone() is None
    assert not Path(replacement.directory.name).exists()

    audit_path = builder_env / "audit-test.jsonl"
    monkeypatch.setenv("GATEWAY_AUDIT_PATH", str(audit_path))
    with pytest.raises(SystemExit, match="GATEWAY_AUDIT_PATH") as error:
        build_app()
    assert str(audit_path) not in str(error.value)
    assert not audit_path.exists()


def test_live_p772_demo_tools_use_session_bundle(builder_env, monkeypatch):
    """LIVE-P772. 격리 켬에서 시연 도구는 세션 묶음 게이트웨이를 쓰고, 링크 경로는 격리 끔에서만 기동한다."""
    monkeypatch.delenv("BUILDER_SESSION_ISOLATION", raising=False)
    monkeypatch.delenv("BUILDER_LINK_ROUTES", raising=False)
    monkeypatch.setenv("BUILDER_DEMO_TOOLS", "1")
    monkeypatch.setenv("GATEWAY_SCENARIO", "S3")
    app = build_app()
    base = _downstream(app).gateway
    token = load_connection_tokens()["owner-A"]

    async def pay():
        async with (
            _downstream(app).run(),
            _mcp_session(app, token) as first,
            _mcp_session(app, token) as second,
        ):
            requested = await _call(first, "plaza_pay", action="request")
            assert requested["reason_code"] == "pending_owner_approval"
            mine = await _call(first, "approval_link")
            other = await _call(second, "approval_link")
            assert len(mine["detail"]["pending"]) == 1
            assert other["detail"]["pending"] == []
            first_audit = await _call(first, "audit_link")
            second_audit = await _call(second, "audit_link")
            assert first_audit["detail"]["record_count"] > second_audit["detail"]["record_count"]

    asyncio.run(pay())
    assert base.approvals.pending.pending_snapshot() == []

    monkeypatch.setenv("GATEWAY_SCENARIO", "S1")
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(builder_env / "p772-s1.sqlite3"))
    app = build_app()
    base = _downstream(app).gateway

    async def schedule():
        async with (
            _downstream(app).run(),
            _mcp_session(app, token) as first,
            _mcp_session(app, token) as second,
        ):
            # 시연 도구가 바꾼 상태를 같은 세션의 공식 도구가 본다.
            submitted = await _call(first, "plaza_schedule")
            assert submitted["status"] == "submitted"
            again = await _call(first, "gw.calendar.availability", transition_id="QA")
            assert again["reason_code"] == "transition_not_enabled"
            # 반대 방향과 세션 분리를 함께 본다.
            official = await _call(second, "gw.calendar.availability", transition_id="QA")
            assert official["reason_code"] == "ok"
            blocked = await _call(second, "plaza_schedule")
            assert blocked["reason_code"] == "transition_not_enabled"
            assert blocked["detail"]["submitted_owners"] == ["owner-A"]

    asyncio.run(schedule())
    assert base.availability == {}

    monkeypatch.setenv("GATEWAY_MCP_HTTP_HOST", "127.0.0.1")
    monkeypatch.setenv("BUILDER_LINK_ROUTES", "1")
    for value in (None, "1"):
        if value is None:
            monkeypatch.delenv("BUILDER_SESSION_ISOLATION", raising=False)
        else:
            monkeypatch.setenv("BUILDER_SESSION_ISOLATION", value)
        with pytest.raises(SystemExit, match="BUILDER_LINK_ROUTES.*격리") as error:
            build_app()
        assert "127.0.0.1" not in str(error.value)
    monkeypatch.setenv("BUILDER_SESSION_ISOLATION", "0")
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(builder_env / "p772-links.sqlite3"))
    assert build_app().link_app is not None
