"""Gemini 함수 호출 변환과 LIVE-P86 인증 값 비기록 계약."""

import logging
import traceback
from uuid import uuid4

import pytest

from assistant_adapters import AssistantSession, FakeTransport, ScriptedGateway
from assistant_adapters.gemini_adapter import GeminiAdapter
from assistant_adapters.session import Turn
from gateway.types import ConfLevel


@pytest.fixture
def session():
    port = ScriptedGateway.pending("owner-A", "sha256:" + "ab" * 32)
    return AssistantSession(port, clearance=ConfLevel.L1_TEAM)


@pytest.fixture
def gemini_case():
    api_key = f"synthetic-p86-key-{uuid4()}"
    bearer = f"synthetic-p86-bearer-{uuid4()}"
    authorization = f"Bearer {bearer}"
    request = {"contents": [], "headers": {"x-goog-api-key": api_key, "Authorization": authorization}}
    function_call = {
        "name": "gw_memory_read", "id": "call-p86",
        "args": {"transition_id": "READ", "args": {"doc": "doc-1"}},
    }
    content = {"role": "model", "parts": [{"text": "read"}, {"functionCall": function_call}]}
    return request, (api_key, authorization, bearer), content


def _assert_credentials_absent(values, caplog, capfd, *diagnostics):
    output = capfd.readouterr()
    for surface in (caplog.text, output.out, output.err, *diagnostics):
        assert sum(surface.count(value) for value in values) == 0


def test_live_p86_gemini_function_call_success(gemini_case, session, caplog, capfd):
    caplog.set_level(logging.DEBUG)
    request, values, content = gemini_case
    transport = FakeTransport({"candidates": [
        {"content": content}, {"content": content},
    ]})
    adapter = GeminiAdapter(session, transport)

    result, = adapter.run(request)

    assert transport.requests == [request]
    proposal, = session.port.submissions
    assert (proposal.call_id, proposal.tool, proposal.transition_id, proposal.arguments) == (
        "call-p86", "gw.memory.read", "READ", {"doc": "doc-1"},
    )
    assert result == {"role": "user", "parts": [{"functionResponse": {
        "name": "gw_memory_read", "id": "call-p86",
        "response": {"decision": "pending", "reason_code": "pending_owner_approval"},
    }}]}
    _assert_credentials_absent(values, caplog, capfd, repr(adapter), repr(transport), repr(result))


@pytest.mark.parametrize("entry", ["run", "handle", "render"])
def test_live_p86_gemini_failure_hides_credentials(entry, gemini_case, session, monkeypatch, caplog, capfd):
    caplog.set_level(logging.DEBUG)
    request, values, content = gemini_case

    def fail():
        raise RuntimeError(f"API key {values[0]} Authorization: {values[1]}")

    class FailingTransport(FakeTransport):
        def exchange(self, request):
            super().exchange(request)
            fail()

    class FailingBody(dict):
        def items(self):
            fail()

    transport = FailingTransport(content)
    adapter = GeminiAdapter(session, transport)
    with pytest.raises(RuntimeError, match="^Gemini ") as caught:
        if entry == "run":
            adapter.run(request)
        elif entry == "handle":
            monkeypatch.setattr(session, "submit_call", lambda call: fail())
            adapter.handle(content)
        else:
            body = FailingBody(decision="deny", reason_code="schema_violation")
            turn = Turn("call-p86", None, "deny", "schema_violation", body, {"name": "gw_memory_read"})
            adapter.render(turn)

    error = caught.value
    logging.getLogger(__name__).debug("Gemini diagnostic", exc_info=error)
    traceback.print_exception(error)
    _assert_credentials_absent(values, caplog, capfd, str(error), repr(error), repr(adapter), repr(transport))
    assert error.__context__ is None
    assert error.__cause__ is None
    assert not session.port.submissions


def test_gemini_idless_parallel_calls_keep_part_order(gemini_case, session):
    _, _, content = gemini_case
    first = dict(content["parts"][1]["functionCall"])
    del first["id"]
    second = {**first, "name": "gw.memory.read"}
    content["parts"].append({"functionCall": second})
    content["parts"][1]["functionCall"] = first

    results = GeminiAdapter(session).handle(content)

    assert [proposal.call_id for proposal in session.port.submissions] == ["gemini-part-1", "gemini-part-2"]
    assert [result["parts"][0]["functionResponse"]["name"] for result in results] == [
        "gw_memory_read", "gw.memory.read",
    ]
    assert all("id" not in result["parts"][0]["functionResponse"] for result in results)


@pytest.mark.parametrize("function_call", [
    None, {"args": {}}, {"name": "gw_memory_read", "args": []}, {"name": "gw_memory_read", "id": 123},
])
def test_gemini_malformed_function_call_is_denied(function_call, session):
    result, = GeminiAdapter(session).handle({"parts": [{"functionCall": function_call}]})

    assert result["parts"][0]["functionResponse"]["response"] == {
        "decision": "deny", "reason_code": "schema_violation",
    }
    assert not session.port.submissions
