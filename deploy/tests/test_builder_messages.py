"""(속성 ID 없음) LIVE-P651의 빌더 공개 문구와 응답 필드를 확인한다."""

import re

import pytest

from deploy import builder_messages as messages
from deploy.builder_app import build_app
from deploy.tests.test_demo_tools import _content, _mcp, builder_env
from gateway.types import load_connection_tokens

_FORBIDDEN = re.compile(
    r"\b(?:sk|ghp|xox[baprs])[-_][\w-]+|\bBearer\s+\S+|[a-f0-9]{32,}"
    r"|/(?:tmp|home|workspace|var|etc)/|\blocalhost\b|\b127\.0\.0\.1\b"
    r"|\b[\w.-]+\.(?:internal|local|localhost)\b",
    re.IGNORECASE,
)
_COMMON_FIELDS = {
    "tool", "owner", "status", "reason_code", "summary", "needs_other_owner",
    "confirm_url", "audit_url", "detail",
}


def _sentences(text):
    for sentence in re.split(r"(?<=\.)\s+", text):
        assert len(sentence) <= 60, sentence
        assert sentence.endswith("요."), sentence
        assert not _FORBIDDEN.search(sentence), sentence


def test_live_p651_message_catalog():
    samples = {
        "amount": messages.format_amount(30000, "KRW"),
        "count": 123456,
        "field": "recipient",
    }
    for group in (
        messages.TOOL_DESCRIPTIONS, messages.INPUT_DESCRIPTIONS, messages.REASON_MESSAGES,
        messages.TOOL_MESSAGES, messages.INPUT_ERRORS, messages.LINK_MESSAGES,
    ):
        for template in group.values():
            _sentences(template.format(**samples))
    for label in messages.LINK_LABELS.values():
        assert len(label) <= 60
        assert not _FORBIDDEN.search(label)
    assert samples["amount"] == "30,000원"
    assert messages.format_amount(12345, "USD") == "12,345 USD"


@pytest.mark.parametrize("base", ["", "http://demo.example", "https://demo.example:bad", "https://demo.example"])
def test_live_p651_mcp_copy_and_fields(builder_env, monkeypatch, base):
    monkeypatch.setenv("BUILDER_DEMO_TOOLS", "1")
    monkeypatch.setenv("GATEWAY_SCENARIO", "S3")
    monkeypatch.setenv("BUILDER_PUBLIC_BASE_URL", base)
    app = build_app()
    token = load_connection_tokens()["owner-A"]
    requests = {
        "plaza_schedule": ({}, {"calls", "slots", "slot", "slot_count", "submitted_owners"}),
        "plaza_share_doc": ({"ids": ["missing"]}, {"calls", "documents", "blocked"}),
        "plaza_pay": ({"action": "request"}, {"calls", "quote"}),
        "plaza_message": ({}, {"calls"}),
        "approval_link": ({}, {"pending"}),
        "audit_link": ({}, {"record_count", "audit_root", "decisions", "recent"}),
    }
    calls = [
        ("tools/call", {"name": name, "arguments": arguments})
        for name, (arguments, _) in requests.items()
    ]
    invalid = [
        ("tools/call", {"name": "plaza_pay", "arguments": {"amount": True}}),
        ("tools/call", {"name": "plaza_message", "arguments": {"recipient": []}}),
    ]
    listed, *results = _mcp(app, token, [("tools/list", {}), *calls, *invalid])
    tools = {tool["name"]: tool for tool in listed["tools"]}
    for name, (_, detail_fields), result in zip(requests, requests.values(), results[:len(requests)], strict=True):
        assert set(result) == {"content", "structuredContent", "isError"}
        payload = _content(result)
        assert set(payload) == _COMMON_FIELDS
        assert set(payload["detail"]) == detail_fields
        sentences, *links = payload["summary"]["untrusted_content"].splitlines()
        _sentences(sentences)
        tool = tools[name]
        assert tool["description"] == messages.TOOL_DESCRIPTIONS[name]
        _sentences(tool["description"])
        for field in tool["inputSchema"]["properties"].values():
            _sentences(field["description"])
        if name in {"plaza_pay", "plaza_message"}:
            assert messages.OWNER_CONFIRMATION in sentences
            assert messages.OWNER_CONFIRMATION in tool["description"]

        if base == "https://demo.example":
            assert payload["audit_url"] == f"{base}/link/audit"
            assert not links
        else:
            assert payload["confirm_url"] is payload["audit_url"] is None
            assert links[-1] == "감사 링크 /link/audit"

        if name == "plaza_pay":
            assert "30,000원" in sentences
            assert payload["detail"]["quote"] == {"amount": 30000, "currency": "KRW"}
            if base == "https://demo.example":
                assert re.fullmatch(r"https://demo\.example/link/confirm/[a-f0-9]{64}", payload["confirm_url"])
            else:
                assert re.fullmatch(r"확인 링크 /link/confirm/[a-f0-9]{64}", links[0])
        elif name == "approval_link":
            for pending in payload["detail"]["pending"]:
                assert set(pending) == {"tool", "transition_id", "kind", "confirm_url"}

    for result in results[len(requests):]:
        assert result["isError"] is True
        payload = result["structuredContent"]
        assert set(payload) == {"error", "detail"}
        assert payload["error"] == "invalid_tool_input"
        detail = payload["detail"]["untrusted_content"]
        assert messages.OWNER_CONFIRMATION in detail
        _sentences(detail)
