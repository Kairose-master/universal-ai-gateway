"""(속성 ID 없음) LIVE-P626의 도구 목록 점검 계약을 검증한다."""

import json
from pathlib import Path

import pytest

@pytest.fixture
def lint(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2]))
    from scripts import builder_tool_lint

    return builder_tool_lint


def _tool(name="gw.payment.create"):
    return {
        "name": name,
        "description": "모의 결제 전에 요청 내용을 보여 주며 주인 승인이 필요하다.",
        "inputSchema": {
            "type": "object",
            "properties": {"amount": {"type": "integer", "description": "모의 결제 금액"}},
            "required": ["amount"],
        },
    }


def _schema(**changes):
    tool = _tool()
    tool["inputSchema"].update(changes)
    return tool


def _property(**changes):
    tool = _tool()
    tool["inputSchema"]["properties"]["amount"].update(changes)
    return tool


SYNTHETIC_SECRET = "fake42" * 6


@pytest.mark.parametrize(("rule", "tools"), [
    ("a", [_tool("GW.payment.create")]),
    ("a", [_tool("a" * 65)]),
    ("a", [_tool(), _tool()]),
    ("b", [{**_tool(), "description": "Place a mock payment after owner approval."}]),
    ("b", [{**_tool(), "description": "모의 결제"}]),
    ("b", [{**_tool(), "description": "가" * 301}]),
    ("b", [{**_tool(), "description": _tool()["description"] + "\r\n" * 3 + "별도 문장이다."}]),
    ("c", [_schema(type="array")]),
    ("c", [_schema(required=["missing"])]),
    ("c", [_schema(required="amount")]),
    ("c", [_property(type=None)]),
    ("c", [_property(description="mock payment amount")]),
    ("d", [{**_tool(), "description": _tool()["description"] + " " + SYNTHETIC_SECRET}]),
    ("d", [_property(examples=[{"nested": [SYNTHETIC_SECRET]}])]),
    ("d", [_property(examples=[{SYNTHETIC_SECRET: "값"}])]),
])
def test_live_p626_rejects_invalid_tools(lint, rule, tools):
    rows = {row["rule"]: row for row in lint.lint_tools(tools)}
    assert rows[rule]["status"] == "FAIL"
    assert rows[rule]["issues"]
    assert SYNTHETIC_SECRET not in json.dumps(rows)


def test_live_p626_passes_valid_tools(lint):
    tools = [_tool(), _tool("gw_payment_create"), _tool("a" * 64)]
    rows = lint.lint_tools(tools)
    assert [row["rule"] for row in rows] == list("abcde")
    assert all(row["status"] == "PASS" and not row["issues"] for row in rows)


def test_live_p626_warning_and_fail_exit_codes(lint, monkeypatch, capsys):
    tool = {**_tool("gw_doc_merge_section"), "description": "공유 문서의 두 섹션을 받아 한 섹션으로 병합한다."}
    monkeypatch.setattr(lint, "fetch_tools", lambda *args, **kwargs: [tool])
    assert lint.main(["--json"]) == 0
    first = capsys.readouterr()
    assert lint.main(["--json"]) == 0
    assert first == capsys.readouterr()
    assert json.loads(first.out)["checks"][-1]["status"] == "WARN"
    tool["inputSchema"]["required"] = ["missing"]
    assert lint.main([]) == 1
    assert "| c | 입력 스키마 | FAIL | 1 |" in capsys.readouterr().out


@pytest.mark.parametrize("url", [
    "http://192.0.2.1/mcp",
    "http://localhost.example/mcp",
    "http://127.0.0.1@example.test/mcp",
    "http://[::ffff:192.0.2.1]/mcp",
    "http://127.0.0.1:65536/mcp",
    "file://127.0.0.1/mcp",
])
def test_live_p626_rejects_non_loopback_before_fetch(lint, url, monkeypatch):
    def unexpected_request(*args, **kwargs):
        pytest.fail("잘못된 주소로 목록 수집을 시작했다.")

    monkeypatch.setattr(lint, "fetch_tools", unexpected_request)
    with pytest.raises(ValueError):
        lint.validate_local_url(url)
    with pytest.raises(SystemExit) as error:
        lint.main(["--url", url])
    assert error.value.code == 2


@pytest.mark.parametrize("url", ["http://127.0.0.1:8765/mcp", "http://localhost/mcp", "http://[::1]/mcp"])
def test_live_p626_accepts_loopback(lint, url):
    assert lint.validate_local_url(url).path == "/mcp"
