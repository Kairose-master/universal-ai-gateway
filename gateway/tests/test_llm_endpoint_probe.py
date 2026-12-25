"""LIVE-P678 모델 목록 점검의 HTTP 상태와 출력 경계를 확인한다."""

import json
import os
import re
import socket
import subprocess
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.fake_openai_server import HOST, KEY_ENV, Handler, Server

BASE_ENV = "GATEWAY_LLM_BASE_URL"
MARKER = "sk-" + "probe-output-marker" * 2


def _probe(base, *args, authenticated=False):
    env = os.environ.copy()
    env.pop(KEY_ENV, None)
    env.pop(BASE_ENV, None)
    if base is not None:
        env[BASE_ENV] = base
    if authenticated:
        env[KEY_ENV] = MARKER
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/llm_endpoint_probe.py"), *args],
        env=env, capture_output=True, text=True, timeout=10,
    )
    assert MARKER not in result.stdout + result.stderr
    return result


@pytest.mark.parametrize(
    ("status", "authenticated", "payload", "models"),
    [
        pytest.param(200, True, {"data": [{"id": MARKER}]}, 1, id="openai-list"),
        pytest.param(200, True, [MARKER, MARKER], 2, id="json-list"),
        pytest.param(200, True, {"id": MARKER}, None, id="json-object"),
        pytest.param(401, False, {"error": MARKER}, None, id="unauthorized"),
        pytest.param(429, True, {"error": MARKER}, None, id="rate-limited"),
    ],
)
def test_live_p678_http_status(status, authenticated, payload, models):
    requests = []

    class ModelsHandler(Handler):
        def do_GET(self):
            authorized = self._authorized()
            requests.append((self.path, self.headers.get("Authorization") is not None, authorized))
            response_status = status if authorized else 401
            self._send(response_status, json.dumps(payload).encode())

    with Server(0, "none", 0, 42, MARKER) as server:
        server.RequestHandlerClass = ModelsHandler
        worker = threading.Thread(target=server.serve_forever)
        worker.start()
        try:
            result = _probe(
                f"http://{HOST}:{server.server_port}/v1/", "--timeout", "2",
                authenticated=authenticated,
            )
        finally:
            server.shutdown()
            worker.join()

    assert requests == [("/v1/models", authenticated, authenticated)]
    assert result.returncode == (0 if status == 200 else 1)
    assert result.stderr == ""
    lines = result.stdout.splitlines()
    assert lines[0] == f"{KEY_ENV} {'있음' if authenticated else '없음'}"
    assert re.fullmatch(rf"HTTP {status} · 소요 [0-9]+ ms", lines[1])
    assert lines[2:] == ([] if models is None else [f"모델 개수 {models}"])


def test_live_p678_connection_refused():
    with socket.socket() as reserved:
        reserved.bind((HOST, 0))
        result = _probe(
            f"http://{HOST}:{reserved.getsockname()[1]}/{MARKER}/v1", "--timeout", "2",
        )
    assert result.returncode == 4
    assert result.stdout == f"{KEY_ENV} 없음\n"
    assert result.stderr == "엔드포인트에 연결할 수 없다.\n"


def test_live_p678_missing_base():
    result = _probe(None)
    assert result.returncode == 3
    assert result.stdout == f"{KEY_ENV} 없음\n"
    assert result.stderr == f"{BASE_ENV}을 설정한다.\n"


@pytest.mark.parametrize("option", [MARKER, "--" + MARKER, "nan", "0"])
def test_live_p678_invalid_option(option):
    args = (option,) if option.startswith("--") else ("--timeout", option)
    result = _probe(None, *args)
    assert result.returncode == 2
    assert result.stdout == ""
    assert result.stderr == "잘못된 옵션이다. --help로 사용법을 확인한다.\n"
