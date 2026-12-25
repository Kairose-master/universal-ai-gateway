"""LIVE-P556 SDK 전송 정책을 루프백에서 확인한다."""

import json
import socket
from collections import deque
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Event, Thread
from traceback import format_exception
from urllib.request import ProxyHandler, Request, build_opener

import pytest

from assistant_adapters import AnthropicAdapter, OpenAIAdapter, RetryExhaustedError
from assistant_adapters.gemini_adapter import GeminiAdapter


KEY = "retry" + "-fixture-" + "value"


class LocalTransport:
    def __init__(self, address):
        host, port = address
        self.url = f"http://{host}:{port}"
        self.opener = build_opener(ProxyHandler({}))
        self.timeouts = []

    def exchange(self, request, *, timeout=2.0):
        self.timeouts.append(timeout)
        headers = {"Authorization": f"Bearer {request['key']}"}
        with self.opener.open(Request(self.url, headers=headers), timeout=timeout) as response:
            return json.load(response)


@contextmanager
def loopback(statuses):
    if statuses == ():
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            yield listener.getsockname(), []
        return

    pending = deque(statuses)
    seen = []
    release = Event()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            status = pending.popleft() if pending else 500
            seen.append(status)
            if status is None:
                release.wait(timeout=5)
                return
            body = b"{}" if status == 200 else KEY.encode()
            self.send_response(status, "OK" if status == 200 else KEY)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        try:
            yield server.server_address, seen
        finally:
            release.set()
            server.shutdown()
            thread.join()


@pytest.mark.parametrize("adapter_class", [OpenAIAdapter, AnthropicAdapter, GeminiAdapter])
@pytest.mark.parametrize(
    ("case", "statuses", "attempts", "error_type", "cause", "status_code"),
    [
        ("refused", (), 3, RetryExhaustedError, "서버 연결에 실패했다", None),
        ("recovered", (503, 200), 2, None, None, None),
        ("exhausted", (500, 502, 503), 3, RetryExhaustedError, "HTTP 503", 503),
        ("client-error", (401,), 1, RuntimeError, "HTTP 401", None),
        ("slow", (None,), 1, RuntimeError, "요청 시간이 초과됐다", None),
    ],
    ids=["refused", "recovered", "exhausted", "client-error", "slow"],
)
def test_live_p556_loopback(adapter_class, case, statuses, attempts, error_type, cause, status_code):
    observations = []
    for _ in range(2):
        with loopback(statuses) as (address, seen):
            transport = LocalTransport(address)
            waits = []
            timeout = 0.25 if case == "slow" else 2.0
            adapter = adapter_class(None, transport, timeout=timeout, retries=2, sleep=waits.append)
            if error_type is None:
                result = adapter.run({"key": KEY})
                assert result == []
            else:
                with pytest.raises(error_type) as caught:
                    adapter.run({"key": KEY})
                error = caught.value
                assert type(error) is error_type
                assert cause in str(error)
                assert len(str(error).split(". ")) == 2
                assert str(error).endswith(".")
                assert error.__context__ is None
                assert error.__cause__ is None
                assert KEY not in "".join(format_exception(error))
                assert KEY not in repr(error)
                if isinstance(error, RetryExhaustedError):
                    assert error.attempts == attempts
                    assert error.status_code == status_code
                result = f"{type(error).__name__} {error}"
            assert transport.timeouts == [timeout] * attempts
            assert seen == list(statuses)
            assert waits == [0.25, 0.5][:attempts - 1]
            observations.append((len(transport.timeouts), result, tuple(seen), tuple(waits)))
    assert observations[0] == observations[1]
    print(adapter_class.__name__, case, observations)


@pytest.mark.parametrize(
    ("adapter_class", "message"),
    [
        (OpenAIAdapter, "OpenAI transport exchange failed"),
        (AnthropicAdapter, "Anthropic Messages transport failed"),
        (GeminiAdapter, "Gemini generateContent transport failed"),
    ],
)
def test_live_p556_defaults(adapter_class, message):
    with loopback((503,)) as (address, seen):
        transport = LocalTransport(address)

        class LegacyTransport:
            def exchange(self, request):
                return transport.exchange(request)

        with pytest.raises(RuntimeError) as caught:
            adapter_class(None, LegacyTransport()).run({"key": KEY})
        assert type(caught.value) is RuntimeError
        assert str(caught.value) == message
        assert KEY not in "".join(format_exception(caught.value))
        assert transport.timeouts == [2.0]
        assert seen == [503]
