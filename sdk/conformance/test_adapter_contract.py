"""P85 어댑터 계약을 같은 시나리오로 확인한다."""

import hashlib
import hmac
import io
import json
import sys
from pathlib import Path

import anyio
import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from assistant_adapters import (
    AnthropicAdapter,
    FakeTransport,
    McpAdapter,
    OpenAIAdapter,
    ProposedIntent,
)
from assistant_adapters.webhook_adapter import WebhookAdapter
from examples.mcp_stdio_server import serve
from gateway.enforce import Outcome
from gateway.types import ReasonCode

OWNER = "owner-A"
PLAN_HASH = "sha256:" + "ab" * 32
TOOL = "gw.memory.read"
ALIAS = "gw_memory_read"
ARGS = {"doc": "doc-1", "ids": ["section-1"]}
ARGUMENTS = {"transition_id": "READ", "args": ARGS}
PRIVATE_DATA = {"body": "synthetic private section"}
PRIVATE_LABEL = {"labels": {"conf": "L3_PRIVATE", "integ": "HIGH"}}
EXPECTED_DIGEST = "sha256:1b878517235f903e2ebf29f46d42fa503b159ce11063aa55585910f9aeed1d95"


def _rpc(method, request_id, **params):
    return {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}


def _mcp_call(request_id=7):
    return _rpc("tools/call", request_id, name=TOOL, arguments=ARGUMENTS)


def _openai_body(session):
    message = {"choices": [{"message": {"tool_calls": [{
        "id": "call_openai",
        "type": "function",
        "function": {"name": ALIAS, "arguments": json.dumps(ARGUMENTS, sort_keys=True)},
    }]}}]}
    response, = OpenAIAdapter(session, FakeTransport(message)).run({})
    return json.loads(response["content"])


def _anthropic_body(session):
    message = {"content": [{
        "type": "tool_use", "id": "toolu_anthropic", "name": ALIAS, "input": ARGUMENTS,
    }]}
    response, = AnthropicAdapter(session, FakeTransport(message)).run({})
    return json.loads(response["content"][0]["content"])


def _webhook_body(session):
    signing_material = b"synthetic P85 webhook material"
    body = json.dumps({"tool_calls": [{
        "id": "call_webhook", "name": TOOL, "arguments": ARGUMENTS,
    }]}).encode("utf-8")
    headers = {
        "X-Webhook-Signature": hmac.digest(signing_material, body, "sha256").hex(),
        "X-Webhook-Body-SHA256": hashlib.sha256(body).hexdigest(),
    }
    response, = WebhookAdapter(session, secret=signing_material).handle(body, headers)
    return json.loads(response["content"])


def _mcp_body(session):
    request = _mcp_call()
    response, = McpAdapter(session, FakeTransport(request)).run(request)
    return _read_mcp_body(response)


def _read_mcp_body(response, request_id=7):
    assert response["jsonrpc"] == "2.0"
    assert response["id"] == request_id
    return json.loads(response["result"]["content"][0]["text"])


def _stdio_body(session):
    stdin = io.StringIO("".join(json.dumps(_mcp_call(i)) + "\n" for i in (7, 8)))
    stdout = io.StringIO()
    serve(session, stdin, stdout)
    first, second = map(json.loads, stdout.getvalue().splitlines())
    body = _read_mcp_body(first)
    assert _read_mcp_body(second, request_id=8) == body
    return body


@pytest.mark.parametrize(
    ("reason", "expected"),
    [
        pytest.param(
            ReasonCode.ARGS_NOT_IN_PLAN,
            {"decision": "deny", "reason_code": "args_not_in_plan"},
            id="P85-b-deny",
        ),
        pytest.param(
            ReasonCode.PENDING_OWNER_APPROVAL,
            {"decision": "pending", "reason_code": "pending_owner_approval"},
            id="P85-b-pending",
        ),
        pytest.param(
            ReasonCode.OK,
            {"decision": "allow", "reason_code": "ok",
             "result": {"withheld": True, "reason_code": "no_read_up"}},
            id="P85-c-no-read-up",
        ),
    ],
)
@pytest.mark.parametrize(
    "invoke",
    [
        pytest.param(_openai_body, id="openai"),
        pytest.param(_anthropic_body, id="anthropic"),
        pytest.param(_webhook_body, id="webhook"),
        pytest.param(_mcp_body, id="mcp"),
        pytest.param(_stdio_body, id="mcp-stdio"),
    ],
)
def test_p85_intent_and_verdict_contract(invoke, reason, expected, make_session):
    # Gateways may attach data to any verdict. The adapter controls its projection.
    outcome = Outcome(reason, "0x0001", PRIVATE_DATA, PRIVATE_LABEL)
    session, port = make_session(OWNER, PLAN_HASH, outcome)

    assert invoke(session) == expected

    count = 2 if invoke is _stdio_body else 1
    assert len(port.submissions) == count
    for proposal in port.submissions:
        # P85-a. The only gateway entry point receives an unsigned Intent proposal.
        assert isinstance(proposal, ProposedIntent)
        assert (proposal.tool, proposal.arguments, proposal.transition_id) == (TOOL, ARGS, "READ")
        assert proposal.intent.owner_id == OWNER
        assert proposal.intent.ir_hash == PLAN_HASH
        assert proposal.intent.signature_hex == ""
        # P85-d. The fixed fixture digest is shared across adapters and repeated calls.
        assert proposal.digest == EXPECTED_DIGEST
    assert port.executions == (count if reason is ReasonCode.OK else 0)


def test_p85_mcp_stdio_entry_point():
    script = Path(__file__).resolve().parents[1] / "examples" / "mcp_stdio_server.py"
    parameters = StdioServerParameters(command=sys.executable, args=[str(script)])

    async def check():
        with anyio.fail_after(15):
            async with stdio_client(parameters) as (receive, send):
                async with ClientSession(receive, send) as client:
                    initialized = await client.initialize()
                    assert initialized.protocol_version == "2025-03-26"
                    assert initialized.capabilities.tools is not None
                    tool, = (await client.list_tools()).tools
                    assert tool.name == TOOL
                    assert tool.input_schema["type"] == "object"
                    result = await client.call_tool(tool.name, ARGUMENTS)
                    assert result.is_error is False
                    content, = result.content
                    assert content.type == "text"
                    assert json.loads(content.text) == {
                        "decision": "pending", "reason_code": "pending_owner_approval",
                    }

    anyio.run(check)
