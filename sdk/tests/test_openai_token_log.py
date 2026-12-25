"""LIVE-P86 OpenAI 함수 호출 경로의 인증 값 비기록 계약."""

import json
import logging
import traceback
from uuid import uuid4

import pytest

from assistant_adapters import AssistantSession, FakeTransport, OpenAIAdapter, ScriptedGateway
from gateway.types import ConfLevel


@pytest.fixture
def openai_case():
    api_key = f"synthetic-live-p86-key-{uuid4()}"
    bearer = "synthetic-live-p86-bearer"
    authorization = f"Bearer {bearer}"
    request = {
        "model": "fake",
        "messages": [],
        "api_key": api_key,
        "headers": {"Authorization": authorization},
    }
    port = ScriptedGateway.pending("owner-A", "sha256:" + "ab" * 32)
    session = AssistantSession(port, clearance=ConfLevel.L1_TEAM)
    return request, (api_key, authorization, bearer), port, session


def _assert_absent(values, caplog, capfd, diagnostic=""):
    output = capfd.readouterr()
    surfaces = {
        "log": caplog.text,
        "stdout": output.out,
        "stderr": output.err,
        "exception": diagnostic,
    }
    for surface, text in surfaces.items():
        assert sum(text.count(value) for value in values) == 0, surface


def test_live_p86_success_preserves_function_call(openai_case, caplog, capfd):
    """LIVE-P86 정상 run·handle·render의 출력과 함수 호출 변환을 확인한다."""
    caplog.set_level(logging.DEBUG)
    request, values, port, session = openai_case
    arguments = {"transition_id": "READ", "args": {"doc": "doc-1", "ids": ["section-1"]}}
    response = {"choices": [{"message": {"tool_calls": [{
        "id": "call_p86",
        "type": "function",
        "function": {"name": "gw_memory_read", "arguments": json.dumps(arguments)},
    }]}}]}
    transport = FakeTransport(response)

    rendered = OpenAIAdapter(session, transport).run(request)

    _assert_absent(values, caplog, capfd)
    proposal, = port.submissions
    assert (proposal.tool, proposal.transition_id, proposal.arguments) == (
        "gw.memory.read", "READ", arguments["args"],
    )
    assert rendered == [{
        "role": "tool",
        "tool_call_id": "call_p86",
        "content": '{"decision":"pending","reason_code":"pending_owner_approval"}',
    }]


def test_live_p86_transport_failure_hides_credentials(openai_case, caplog, capfd):
    """LIVE-P86 전송 오류의 로그·예외 문자열·traceback에 인증 값이 없어야 한다."""
    caplog.set_level(logging.DEBUG)
    request, values, port, session = openai_case

    class FailingTransport(FakeTransport):
        def exchange(self, request):
            raise RuntimeError(
                f"request failed with API key {request['api_key']} "
                f"and Authorization: {request['headers']['Authorization']}"
            )

    with pytest.raises(RuntimeError) as caught:
        OpenAIAdapter(session, FailingTransport({})).run(request)

    error = caught.value
    _assert_absent(values, caplog, capfd, str(error) + repr(error) + "".join(
        traceback.format_exception(error)
    ))
    assert str(error) == "OpenAI transport exchange failed"
    assert error.__context__ is None
    assert not port.submissions
