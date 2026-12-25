"""LIVE-P564 대화 Markdown 내보내기와 단축키 도움말을 확인한다."""

from __future__ import annotations

import inspect
import json
import re
import sys
import threading
from http.client import HTTPConnection
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import live  # noqa: E402
import server  # noqa: E402

SECRET = "sk-q723-demo-key-value"
CASES = {
    "zero": [],
    "one": [{"id": "u1", "role": "user", "text": "안녕"}],
    "five": [
        {"id": "t1", "role": "user", "text": "견적을 조회해 줘."},
        {
            "id": "t2",
            "role": "assistant",
            "text": "견적 도구를 호출한다.",
            "tool_calls": [{
                "name": "gw.quote",
                "arguments": {"merchant": "mock-merchant-01", "amount": 30000, "token": SECRET},
            }],
        },
        {"id": "t3", "role": "tool", "text": "견적 30000 KRW"},
        {"id": "t4", "role": "user", "text": "그 금액으로 결제를 만들어 줘."},
        {
            "id": "t5",
            "role": "agent",
            "text": "결제 호출을 남긴다.",
            "tool_calls": [
                {"name": "gw.payment.create", "arguments": {"amount": 30000}},
                {"name": "gw.payment.notify", "args": {"channel": "mock"}},
            ],
        },
    ],
    "three": [
        {"id": "e1", "role": "user", "text": f"결제 키는 {SECRET} 이다."},
        {
            "id": "e2",
            "role": "assistant",
            "text": "요청을 처리하지 못했다.",
            "tool_calls": [{
                "name": "gw.payment.create",
                "arguments": {"amount": 30000, "token": SECRET, "api_key": SECRET},
            }],
            "error": {
                "code": "timeout",
                "key": SECRET,
                "action": f"키 {SECRET}를 복사해 다시 시도한다.",
            },
        },
        {
            "id": "e3",
            "role": "tool",
            "text": "도구 응답 없음",
            "error": {"code": "bad-response", "api_key": SECRET},
        },
    ],
}
EXPECTED_LABELS = {
    "zero": [],
    "one": ["사용자"],
    "five": ["사용자", "에이전트", "도구", "사용자", "에이전트"],
    "three": ["사용자", "에이전트", "도구"],
}
EXPECTED_CALLS = {"zero": 0, "one": 0, "five": 3, "three": 1}
HELP_KEYS = ["?", "Esc", "Esc", "Enter", "Shift", "Enter", "Enter", "Space"]
REJECTED = ("HEAD", "PUT", "DELETE", "OPTIONS", "PATCH")


def _labels(markdown: str) -> list[str]:
    return [line.removeprefix("## ") for line in markdown.splitlines() if line.startswith("## ")]


def _exchange(port: int, method: str, path: str, body: bytes = b"") -> tuple[int, str | None, bytes]:
    connection = HTTPConnection("127.0.0.1", port, timeout=60)
    try:
        headers = {"Connection": "close"}
        if body:
            headers["Content-Type"] = "application/json"
        connection.request(method, path, body=body or None, headers=headers)
        response = connection.getresponse()
        return response.status, response.headers.get("Content-Type"), response.read()
    finally:
        connection.close()


def test_live_p564_transcript_export() -> None:
    """LIVE-P564 역할 라벨, 접힌 도구 호출, 마스킹, 빈 대화, 메서드 거부, 버튼과 도움말, 두 번 출력의 바이트 일치를 확인한다."""
    page = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    app = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    a11y = (ROOT / "static" / "a11y.js").read_text(encoding="utf-8")
    css = (ROOT / "static" / "app.css").read_text(encoding="utf-8")

    assert page.count('id="export-transcript"') == 1
    assert 'href="/transcript.md">내보내기</a>' in page
    opening = re.search(r'<div id="shortcut-help"[^>]*>', page)
    assert opening is not None
    assert "hidden" in opening.group(0)
    assert 'role="dialog"' in opening.group(0)
    help_html = page[opening.start():page.index('<script src="/static/empty_state.js"')]
    assert re.findall(r"<kbd>([^<]*)</kbd>", help_html) == HELP_KEYS
    assert 'id="close-shortcut-help"' in help_html
    for absent in ("Ctrl", "Alt", "Meta", "Tab", "Arrow", "F1"):
        assert absent not in help_html
    hidden_rule = css.split(".shortcut-help[hidden]", 1)[1].split("}", 1)[0]
    assert "display: none" in hidden_rule

    assert 'event.key === "?"' in app
    assert 'event.key === "Escape"' in app
    assert "stopImmediatePropagation" in app
    assert 'tag === "TEXTAREA"' in app
    assert 'querySelector("#close-shortcut-help")' in app
    assert 'event.key === "Escape"' in a11y
    assert 'event.key === "Enter"' in a11y
    assert "!event.shiftKey" in a11y
    block = app.split("function toolCallBlock(", 1)[1].split("\nfunction ", 1)[0]
    assert 'event.key !== "Enter"' in block
    assert 'event.key !== " "' in block

    clock = inspect.getsource(live.render_transcript) + inspect.getsource(live._transcript_time)
    assert "datetime" not in clock
    assert "time.time" not in clock

    rendered = {}
    for name, messages in CASES.items():
        first = live.render_transcript(messages)
        second = live.render_transcript(json.loads(json.dumps(messages)))
        assert first == second
        rendered[name] = first
        text = first.decode("utf-8")
        assert SECRET.encode() not in first
        assert _labels(text) == EXPECTED_LABELS[name]
        assert text.count('<details class="tool-call">') == EXPECTED_CALLS[name]
        assert '<details class="tool-call" open>' not in text
        assert "```json\n" in text or EXPECTED_CALLS[name] == 0
        if name == "zero":
            assert live.EMPTY_TRANSCRIPT_LINE in text
            assert "시각:" not in text
        if name in ("five", "three"):
            assert live.TRANSCRIPT_MASK in text
            assert '"token":"***"' in text
        if name in ("zero", "one"):
            assert live.TRANSCRIPT_MASK not in text
            assert "2026-12-04" not in text

    stamped = live.render_transcript([{
        "role": "user",
        "text": "시각 확인",
        "timestamp": "2020-01-02T03:04:05Z",
        "time": "1999-01-01T00:00:00Z",
    }])
    assert stamped == live.render_transcript(json.loads(json.dumps([{
        "role": "user",
        "text": "시각 확인",
        "timestamp": "2020-01-02T03:04:05Z",
        "time": "1999-01-01T00:00:00Z",
    }])))
    stamped_text = stamped.decode("utf-8")
    assert "시각: 2020-01-02T03:04:05Z" in stamped_text
    assert "1999-01-01" not in stamped_text
    assert "2026-12-04" not in stamped_text

    server.reset_examples()
    httpd = server.make_server(0)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    port = httpd.server_address[1]
    try:
        status, content_type, body = _exchange(port, "POST", "/transcript.md")
        assert status == 404
        assert content_type == "application/json; charset=utf-8"
        assert body == b'{"error":"not found"}'
        for method in REJECTED:
            status, content_type, body = _exchange(port, method, "/transcript.md")
            assert status == 501, method
            assert content_type == "text/html;charset=utf-8"
            if method == "HEAD":
                assert body == b""
            else:
                assert b"Error code: 501" in body
                assert f"Unsupported method ('{method}')".encode() in body

        for name, messages in CASES.items():
            live.replace_transcript(messages)
            first = _exchange(port, "GET", "/transcript.md")
            second = _exchange(port, "GET", "/transcript.md")
            assert first[0] == second[0] == 200
            assert first[1] == second[1] == "text/markdown; charset=utf-8"
            assert first[2] == second[2] == rendered[name]

        status, _, session = _exchange(port, "GET", "/api/sessions/S1")
        assert status == 200
        screen = json.loads(session)
        first = _exchange(port, "GET", "/transcript.md")
        second = _exchange(port, "GET", "/transcript.md")
        assert first[2] == second[2]
        exported = first[2].decode("utf-8")
        assert _labels(exported)[0] == "사용자"
        assert "시나리오 S1" in exported
        assert "시각:" not in exported
        assert exported.encode("utf-8") == live.render_transcript(screen["messages"])

        posted = json.dumps({"conversation_id": "S1", "text": "내보낸 문장"}).encode()
        status, _, reply = _exchange(port, "POST", "/api/messages", posted)
        assert status == 200
        assert json.loads(reply)["user"]["text"] == "내보낸 문장"
        after_post = _exchange(port, "GET", "/transcript.md")[2]
        assert after_post == _exchange(port, "GET", "/transcript.md")[2]
        assert "시나리오 S1" in after_post.decode("utf-8")
        assert "내보낸 문장" in after_post.decode("utf-8")

        status, _, _ = _exchange(port, "POST", "/api/conversations", b"{}")
        assert status == 201
        empty = _exchange(port, "GET", "/transcript.md")[2]
        assert empty == _exchange(port, "GET", "/transcript.md")[2]
        assert empty == live.render_transcript([])
        assert live.EMPTY_TRANSCRIPT_LINE.encode() in empty
    finally:
        httpd.shutdown()
        thread.join(timeout=5)
