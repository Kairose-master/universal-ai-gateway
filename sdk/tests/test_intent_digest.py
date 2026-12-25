"""같은 도구 호출은 같은 Intent 해시를 만든다."""

from assistant_adapters import (
    AnthropicAdapter,
    AssistantSession,
    McpAdapter,
    OpenAIAdapter,
    ScriptedGateway,
    ToolCall,
)
from gateway.types import ConfLevel

PLAN = "sha256:" + "cd" * 32
PAY_ARGS = {"amount": 30000, "currency": "KRW", "payee": "mock-merchant-01"}


def session() -> AssistantSession:
    return AssistantSession(ScriptedGateway.pending("owner-A", PLAN), clearance=ConfLevel.L1_TEAM)


def test_same_call_same_digest() -> None:
    current = session()
    call = ToolCall("call-a", "gw.payment.create", {"transition_id": "PAY", "args": dict(PAY_ARGS)})
    first = current.propose(call)
    second = current.propose(call)
    signed = first.signed("ab" * 32)
    assert first.digest == second.digest == signed.digest
    assert first.intent.signature_hex == ""
    assert first.intent.tool == "gw.payment.create"
    assert first.claims == {}


def test_three_adapters_share_digest() -> None:
    current = session()
    openai = OpenAIAdapter(current).tool_calls({
        "tool_calls": [
            {
                "id": "call_left",
                "type": "function",
                "function": {
                    "name": "gw_payment_create",
                    "arguments": (
                        '{"args":{"currency":"KRW","payee":"mock-merchant-01","amount":30000},'
                        '"transition_id":"PAY"}'
                    ),
                },
            }
        ]
    })
    anthropic = AnthropicAdapter(current).tool_calls({
        "role": "assistant",
        "content": [
            {
                "type": "tool_use",
                "id": "toolu_right",
                "name": "gw_payment_create",
                "input": {"transition_id": "PAY", "args": dict(PAY_ARGS)},
            }
        ],
    })
    mcp = McpAdapter(current).tool_calls({
        "jsonrpc": "2.0",
        "id": 3,
        "method": "tools/call",
        "params": {
            "name": "gw.payment.create",
            "arguments": {"transition_id": "PAY", "args": dict(PAY_ARGS), "owner": "owner-B"},
        },
    })
    digests = [current.propose(call).digest for call in (openai[0], anthropic[0], mcp[0])]
    assert digests[0] == digests[1] == digests[2]
    assert openai[0].call_id != anthropic[0].call_id
    claimed = current.propose(mcp[0])
    assert claimed.intent.owner_id == "owner-A"
    assert claimed.claims == {"owner": "owner-B"}


def test_completion_envelope_matches_direct_message() -> None:
    current = session()
    envelope = {
        "choices": [
            {
                "message": {
                    "tool_calls": [
                        {
                            "id": "call_env",
                            "type": "function",
                            "function": {
                                "name": "gw_payment_quote",
                                "arguments": {"transition_id": "QUOTE", "args": {}},
                            },
                        }
                    ]
                }
            }
        ]
    }
    direct = {
        "tool_calls": [
            {
                "id": "call_direct",
                "type": "function",
                "function": {
                    "name": "gw.payment.quote",
                    "arguments": '{"transition_id":"QUOTE","args":{}}',
                },
            }
        ]
    }
    adapter = OpenAIAdapter(current)
    left = current.propose(adapter.tool_calls(envelope)[0]).digest
    right = current.propose(adapter.tool_calls(direct)[0]).digest
    assert left == right
