"""LIVE-P526 전송 실패별 조치와 메시지 재현성을 확인한다."""

import json
import socket
from concurrent.futures import ThreadPoolExecutor
from traceback import format_exception
from urllib.request import ProxyHandler, Request, build_opener

import pytest

from assistant_adapters import AnthropicAdapter, OpenAIAdapter
from assistant_adapters.gemini_adapter import GeminiAdapter


TOKEN = "synthetic-live-p526-token"


class LocalTransport:
    def __init__(self, address):
        host, port = address
        self.url = f"http://{host}:{port}"
        self.opener = build_opener(ProxyHandler({}))

    def exchange(self, request):
        headers = {"Authorization": f"Bearer {request['token']}"}
        with self.opener.open(Request(self.url, headers=headers), timeout=0.5) as response:
            return json.load(response)


def respond(listener, reply):
    connection, _ = listener.accept()
    with connection:
        connection.settimeout(3)
        with connection.makefile("rb") as request:
            for line in request:
                if line == b"\r\n":
                    break
        if reply is None:
            assert connection.recv(1) == b""
        else:
            connection.sendall(reply)


@pytest.mark.parametrize("adapter_class", [OpenAIAdapter, AnthropicAdapter, GeminiAdapter])
@pytest.mark.parametrize(
    ("failure", "reply", "cause", "action"),
    [
        ("closed", None, "연결에 실패했다.", "주소와 포트"),
        (
            "401",
            f"HTTP/1.1 401 {TOKEN}\r\nContent-Length: 0\r\n\r\n".encode(),
            "인증을 거부했다(HTTP 401).",
            "토큰 표 경로",
        ),
        ("timeout", None, "시간이 초과됐다.", "시간 제한 설정"),
        (
            "format",
            f"HTTP/1.1 200 OK\r\nContent-Length: {len(TOKEN)}\r\n\r\n{TOKEN}".encode(),
            "JSON으로 읽을 수 없다.",
            "JSON 형식과 인코딩",
        ),
    ],
    ids=["closed", "401", "timeout", "format"],
)
def test_live_p526_transport_error_messages(adapter_class, failure, reply, cause, action):
    with socket.socket() as listener, ThreadPoolExecutor(max_workers=1) as pool:
        listener.bind(("127.0.0.1", 0))
        listener.settimeout(3)
        adapter = adapter_class(None, LocalTransport(listener.getsockname()))
        if failure != "closed":
            listener.listen()

        messages = []
        for _ in range(2):
            server = pool.submit(respond, listener, reply) if failure != "closed" else None
            with pytest.raises(RuntimeError) as caught:
                adapter.run({"token": TOKEN})
            if server is not None:
                server.result(timeout=4)
            error = caught.value
            assert type(error) is RuntimeError
            assert error.__cause__ is None
            assert error.__context__ is None
            assert TOKEN not in "".join(format_exception(error))
            message = str(error)
            assert cause in message
            assert action in message
            messages.append(message)

    assert messages[0] == messages[1]
