"""LIVE-P86 Anthropic Messages 도구 사용 경로의 인증 값 비기록."""

import json
import logging
import traceback

import pytest

from assistant_adapters import AnthropicAdapter, AssistantSession, FakeTransport, ScriptedGateway
from assistant_adapters.session import Turn
from gateway.types import ConfLevel


@pytest.fixture(params=[
    pytest.param(("p86.test.api.value", "p86.test.header.value", "p86.test.bearer.value"),
                 id="LIVE-P86"),
])
def credentials(request, monkeypatch):
    values = request.param
    monkeypatch.setenv("ANTHROPIC_API_KEY", values[0])
    return values


@pytest.fixture
def tool_message():
    return {"content": [{
        "type": "tool_use",
        "id": "toolu_p86",
        "name": "gw_memory_read",
        "input": {"transition_id": "READ", "args": {"doc": "doc-1"}},
    }]}


@pytest.fixture
def session():
    port = ScriptedGateway.pending("owner-A", "sha256:" + "ab" * 32)
    return AssistantSession(port, clearance=ConfLevel.L1_TEAM)


def _assert_no_credentials(credentials, caplog, capfd, exception=None):
    captured = capfd.readouterr()
    outputs = [caplog.text, captured.out, captured.err]
    if exception is not None:
        outputs.extend((str(exception), repr(exception), "".join(traceback.format_exception(exception))))
    for value in credentials:
        assert all(value not in output for output in outputs)


def test_live_p86_tool_use_success(credentials, session, tool_message, caplog, capfd):
    """LIVE-P86 성공 경로는 인증 값을 기록하지 않고 도구 호출과 렌더 필드를 보존한다."""
    caplog.set_level(logging.DEBUG)
    _, header, bearer = credentials
    request = {"model": "fake", "messages": [], "headers": {
        "x-api-key": header,
        "Authorization": f"Bearer {bearer}",
    }}
    transport = FakeTransport(tool_message)

    result, = AnthropicAdapter(session, transport).run(request)

    assert transport.requests == [request]
    proposal, = session.port.submissions
    assert proposal.tool == "gw.memory.read"
    assert proposal.arguments == {"doc": "doc-1"}
    assert proposal.transition_id == "READ"
    assert result == {"role": "user", "content": [{
        "type": "tool_result",
        "tool_use_id": "toolu_p86",
        "content": json.dumps({"decision": "pending", "reason_code": "pending_owner_approval"},
                              separators=(",", ":")),
        "is_error": False,
    }]}
    _assert_no_credentials(credentials, caplog, capfd)


@pytest.mark.parametrize("entry", [
    "run",
    "handle",
    "render",
])
def test_live_p86_tool_use_failure(entry, credentials, session, tool_message, monkeypatch, caplog, capfd):
    """LIVE-P86 실패 경로는 원본 예외의 인증 값을 진단 출력에 노출하지 않는다."""
    caplog.set_level(logging.DEBUG)
    api_key, header, bearer = credentials

    def fail():
        raise RuntimeError(f"api_key={api_key} x-api-key={header} Authorization=Bearer {bearer}")

    class FailingTransport(FakeTransport):
        def exchange(self, request):
            super().exchange(request)
            fail()

    class FailingBody(dict):
        def items(self):
            fail()

    adapter = AnthropicAdapter(session, FailingTransport(tool_message))
    with pytest.raises(RuntimeError) as caught:
        if entry == "run":
            adapter.run({"model": "fake", "messages": []})
        elif entry == "handle":
            monkeypatch.setattr(session, "submit_call", lambda call: fail())
            adapter.handle(tool_message)
        else:
            turn = Turn("toolu_p86", None, "deny", "schema_violation", FailingBody(decision="deny"))
            adapter.render(turn)

    logging.getLogger(__name__).debug("Anthropic diagnostic", exc_info=caught.value)
    traceback.print_exception(caught.value)
    _assert_no_credentials(credentials, caplog, capfd, caught.value)
    assert caught.value.__context__ is None
