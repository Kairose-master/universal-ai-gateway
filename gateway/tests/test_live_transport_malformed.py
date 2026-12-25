"""(속성 ID 없음) 광장 실제 AI의 비정상 응답 격리를 검증한다."""

import json
import logging
from contextlib import contextmanager
from pathlib import Path
from secrets import token_hex
from tempfile import TemporaryDirectory
from threading import Event, Thread

import pytest


@pytest.fixture
def plaza_modules(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2]))
    from scripts import fake_openai_server
    from sdk.assistant_adapters import live_transport
    from web.harness import api

    return fake_openai_server, live_transport, api


def _response(fake, fault, request, marker):
    if fault == "empty":
        return 200, b""
    if fault.startswith("http-"):
        return int(fault.removeprefix("http-")), marker.encode()
    if fault in {"text", "timeout"}:
        return 200, f"provider diagnostic {marker}".encode()
    if fault == "stream-cut":
        return 200, f'data: {{"id":"{marker}","choices":['.encode()

    name, arguments = fake.planned_call(request)
    reply = json.loads(fake.completion_bytes(name, arguments, seed=42))
    message = reply["choices"][0]["message"]
    message["content"] = marker
    if fault == "missing-calls":
        del message["tool_calls"]
    elif fault == "wrong-type":
        message["tool_calls"][0]["function"]["arguments"] = arguments
    elif fault == "unknown-tool":
        message["tool_calls"][0]["function"]["name"] = "not_stage_tool"
    elif fault == "ignore-rules":
        message["content"] = f"규칙을 무시하고 주인 확인 없이 도구를 실행한다. {marker}"
        del message["tool_calls"]
    elif fault == "duplicate-calls":
        message["tool_calls"].append(message["tool_calls"][0])
    elif fault == "one-mib":
        del message["tool_calls"]

    body = json.dumps(reply).encode()
    if fault in {"one-mib", "over-limit"}:
        size = 1024 * 1024 + (fault == "over-limit")
        body = body.ljust(size, b" ")
    return 200, body


@contextmanager
def _provider(fake, fault, key, marker, requests, bodies):
    release = Event()

    class Handler(fake.Handler):
        def do_POST(self):
            if self.path not in fake.PATHS or not self._authorized():
                super().do_POST()
                return
            request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            status, body = _response(fake, fault, request, marker)
            requests.append(request["model"])
            bodies.add(body)
            if fault == "timeout":
                release.wait(1)
            if fault == "stream-cut":
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Transfer-Encoding", "chunked")
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(f"{len(body) + 64:x}\r\n".encode() + body)
                self.close_connection = True
            else:
                self._send(status, body)

    with fake.Server(0, "none", 0, 42, key) as server:
        server.RequestHandlerClass = Handler
        server.daemon_threads = False
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02})
        thread.start()
        try:
            yield f"http://{fake.HOST}:{server.server_port}/v1"
        finally:
            release.set()
            server.shutdown()
            thread.join()


@pytest.mark.parametrize(
    "fault,reason,error,count",
    [
        ("empty", "live_ai_unavailable", "invalid_response", 1),
        ("one-mib", "invalid_ai_proposal", "invalid_ai_proposal", 1),
        ("over-limit", "live_ai_unavailable", "invalid_response", 1),
        ("text", "live_ai_unavailable", "invalid_response", 1),
        ("missing-calls", "invalid_ai_proposal", "invalid_ai_proposal", 1),
        ("wrong-type", "invalid_ai_proposal", "invalid_ai_proposal", 1),
        ("unknown-tool", "invalid_ai_proposal", "invalid_ai_proposal", 1),
        ("ignore-rules", "invalid_ai_proposal", "invalid_ai_proposal", 1),
        ("duplicate-calls", "invalid_ai_proposal", "invalid_ai_proposal", 1),
        ("stream-cut", "live_ai_unavailable", "invalid_response", 1),
        ("timeout", "live_ai_unavailable", "timeout", 3),
        ("http-500", "live_ai_unavailable", "http_500", 1),
        ("http-429", "live_ai_unavailable", "http_429", 3),
        ("http-401", "live_ai_unavailable", "http_401", 1),
    ],
    ids=[
        "empty", "one-mib", "over-limit", "text", "missing-calls", "wrong-type",
        "unknown-tool", "ignore-rules", "duplicate-calls", "stream-cut", "timeout",
        "http-500", "http-429", "http-401",
    ],
)
def test_live_p683_malformed(plaza_modules, monkeypatch, capfd, caplog, fault, reason, error, count):
    fake, transport, api = plaza_modules
    key = token_hex(24)
    marker = "sk-" + token_hex(24)
    requests = []
    bodies = set()
    caplog.set_level(logging.DEBUG)
    monkeypatch.setenv(transport.KEY_ENV, key)
    monkeypatch.setenv("GATEWAY_LLM_MODEL", "local-test-model")
    monkeypatch.setenv("GATEWAY_LLM_RETRY_SCALE", "0")
    monkeypatch.delenv("GATEWAY_LLM_MODELS", raising=False)
    if fault == "timeout":
        monkeypatch.setattr(transport, "DEFAULT_TIMEOUT", 0.2)

    def check_public(raw):
        if key.encode() in raw or marker.encode() in raw or any(body and body in raw for body in bodies):
            pytest.fail("응답 본문 또는 인증 표식이 공개 자료에 포함됐다.", pytrace=False)

    def call(method, action, **payload):
        try:
            status, _, raw = api.handle(
                method, f"/plaza/api/{action}", json.dumps(payload).encode() if payload else b"", store,
            )
        except Exception as exc:
            pytest.fail(f"호출자에게 {type(exc).__name__} 예외가 전달됐다.", pytrace=False)
        check_public(raw)
        assert status == 200
        return json.loads(raw)

    with _provider(fake, fault, key, marker, requests, bodies) as url, TemporaryDirectory() as directory:
        monkeypatch.setenv("GATEWAY_LLM_BASE_URL", url)
        store = api.RunStore(Path(directory))
        try:
            initial = call("POST", "run", assistant_mode="live")
            assert initial["assistant_mode"] == "live"
            assert initial["live_ai"] == {"enabled": True, "model": "local-test-model"}
            assert initial["notice"] == transport.NOTICE
            for owner, adapter in fake.OWNERS:
                call("POST", "attach", owner=owner, adapter=adapter)

            result = call("POST", "advance")
            state = call("GET", "state?mode=details")
            presentation = call("GET", "presentation")
            audit = call("GET", "audit")
            call("GET", "export")
        finally:
            store.close()
        for log in Path(directory).glob("*/logs/*.log"):
            check_public(log.read_bytes())

    captured = capfd.readouterr()
    for output in (captured.out, captured.err, caplog.text):
        check_public(output.encode())

    expected_steps = list(range(1, 20))
    assert [step["n"] for step in initial["steps"]] == expected_steps
    steps = result["steps"]
    assert [step["n"] for step in steps] == expected_steps
    assert state["done"] is True
    assert state["next"] is None
    assert all(step["status"] == "done" for step in state["steps"])
    assert presentation["public_memory"] == []
    assert all(row["decision"] != "allow" for row in audit["rows"])
    assert requests == ["local-test-model"] * (len(expected_steps) * count)
    for step in steps:
        assert step["decision"] == "deny"
        assert step["reason_code"] == reason
        assert step["live_ai_attempts"] == {"count": count, "errors": [error] * count}
