"""LIVE-P87 비서 목록과 로컬 메시지 도구 호출 계약."""

from __future__ import annotations

import json
import sys
import threading
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import assistants  # noqa: E402
import server  # noqa: E402


@pytest.fixture
def chat_url():
    with server.make_server(0) as httpd:
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        host, port = httpd.server_address
        try:
            yield f"http://{host}:{port}"
        finally:
            httpd.shutdown()
            thread.join(timeout=5)


def _message(chat_url, **fields):
    request = Request(
        chat_url + "/api/messages",
        data=json.dumps({"conversation_id": "S1", "text": "synthetic input", **fields}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=5) as response:
        return json.load(response)


@pytest.fixture
def tool_calls(monkeypatch):
    calls = []

    def make_tool(assistant_id):
        def call_tool(text):
            calls.append((assistant_id, text))
            return {"text": f"synthetic reply from {assistant_id}", "open_scenario": None}

        return call_tool

    for assistant_id in (*assistants.ADAPTERS, "synthetic"):
        monkeypatch.setitem(
            assistants.ADAPTERS, assistant_id, assistants.AssistantAdapter(make_tool(assistant_id))
        )
    return calls


def test_live_p87_switch_dispatches_only_to_selected_adapter(chat_url, tool_calls):
    """LIVE-P87 등록 목록에 합성 비서를 추가하고 메시지마다 선택한 도구만 호출한다."""
    with urlopen(chat_url + "/api/bootstrap", timeout=5) as response:
        ids = {row["id"] for row in json.load(response)["assistants"]}
    assert ids == {"openai", "anthropic", "mcp", "synthetic"}

    selected = ["openai", "anthropic", "synthetic", "mcp", "anthropic"]
    for assistant_id in selected:
        reply = _message(chat_url, assistant_id=assistant_id)
        assert reply["assistant_id"] == assistant_id
        assert reply["assistant"]["text"] == f"synthetic reply from {assistant_id}"
    assert tool_calls == [(assistant_id, "synthetic input") for assistant_id in selected]


def test_live_p87_missing_selection_uses_default(chat_url, tool_calls):
    """LIVE-P87 식별자 없이 보낸 기존 요청은 기본 어댑터를 사용한다."""
    assert _message(chat_url, assistant_id="mcp")["assistant_id"] == "mcp"
    assert _message(chat_url)["assistant_id"] == "openai"
    assert tool_calls == [("mcp", "synthetic input"), ("openai", "synthetic input")]


@pytest.mark.parametrize("assistant_id", ["unregistered", "", None, ["openai"], {"id": "mcp"}])
def test_live_p87_unknown_selection_is_rejected_before_dispatch(chat_url, tool_calls, assistant_id):
    """LIVE-P87 미등록 식별자와 잘못된 자료형에 400을 반환하고 도구 호출을 막는다."""
    with pytest.raises(HTTPError) as error:
        _message(chat_url, assistant_id=assistant_id)
    with error.value as response:
        assert response.code == 400
        assert json.load(response) == {"error": "unknown assistant"}
    assert tool_calls == []


def test_live_p87_preserves_loopback_and_read_only_static(chat_url):
    """LIVE-P87 기본 청취 주소와 정적 경로의 조회 전용 경계를 확인한다."""
    assert chat_url.startswith("http://127.0.0.1:")
    url = chat_url + "/static/app.js"
    with urlopen(url, timeout=5) as response:
        before = response.read()
        assert response.headers["Content-Type"] == "text/javascript; charset=utf-8"
    with pytest.raises(HTTPError) as error:
        urlopen(Request(url, data=b"{}", method="POST"), timeout=5)
    with error.value as response:
        assert response.code == 404
    with urlopen(url, timeout=5) as response:
        assert response.read() == before
    with pytest.raises(HTTPError) as error:
        urlopen(chat_url + "/static/../README.md", timeout=5)
    with error.value as response:
        assert response.code == 404
