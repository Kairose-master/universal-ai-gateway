"""Chat error response and text rendering contracts."""

from __future__ import annotations

import io
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import server  # noqa: E402


@pytest.mark.parametrize(
    ("method", "path", "body", "status"),
    [
        ("GET", "/missing", b"", 404),
        ("GET", "/static/missing", b"", 404),
        ("GET", "/api/sessions/S1", b"", 500),
        ("POST", "/missing", b"", 404),
        ("POST", "/api/messages", b"{", 400),
        ("POST", "/api/messages", b"[]", 400),
        ("POST", "/api/messages", b"{}", 400),
        ("POST", "/api/messages", b'{"conversation_id":"missing","text":"hi"}', 404),
        ("POST", "/api/messages", json.dumps({"conversation_id": "S1", "text": "x" * 4001}).encode(), 400),
        ("POST", "/api/messages", b'{"conversation_id":"S1","text":"hi","assistant_id":"missing"}', 400),
        ("POST", "/api/messages", b"x" * (server.MAX_BODY + 1), 413),
    ],
)
def test_chat_error_json_fields(monkeypatch, method, path, body, status) -> None:
    def fail_session(_scenario):
        raise RuntimeError("/internal/example")

    monkeypatch.setattr(server, "session_body", fail_session)
    handler = server.Handler.__new__(server.Handler)
    handler.path = path
    handler.headers = {"content-length": str(len(body))}
    handler.rfile = io.BytesIO(body)
    responses = []
    handler._bytes = lambda *response: responses.append(response)

    getattr(handler, f"do_{method}")()

    [(raw, content_type, actual_status)] = responses
    assert actual_status == status
    assert content_type == "application/json; charset=utf-8"
    payload = json.loads(raw)
    assert set(payload) == {"error"}
    assert isinstance(payload["error"], str)
    assert "/internal/example" not in payload["error"]


def test_chat_error_banner_renders_text_content() -> None:
    source = (ROOT / "static" / "error_banner.js").read_text(encoding="utf-8")
    assert 'document.querySelector("#chat-error")' in source
    assert re.search(r"\bbanner\.textContent\s*=\s*.*\bmessage\b", source)
    assert "innerHTML" not in source
    assert re.findall(r"\bbody\?\.([\w]+)", source) == ["reason_code"]
