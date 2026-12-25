"""(속성 ID 없음) 빌더 호출 클라이언트의 LIVE-P616 계약을 확인한다."""

import json
import os
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from threading import Thread

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "builder_endpoint_call.py"
KEY = "local-test-key-q769"


def reply(text):
    message = {"results": {"message": {"text": text}}}
    return {"outputs": [{"outputs": [message]}]}


@pytest.fixture
def endpoint():
    requests = []
    response = {"status": 200, "body": reply("확인"), "headers": {}}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            raw = self.rfile.read(int(self.headers["Content-Length"]))
            requests.append((self.path, self.headers["x-api-key"], self.headers["Content-Type"], raw))
            self.send_response(response["status"])
            for name, value in response["headers"].items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(json.dumps(response["body"]).encode("utf-8"))

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/agent/v1/run", requests, response
        finally:
            server.shutdown()
            thread.join()


def run(*args, key=KEY):
    env = os.environ.copy()
    env.pop("AGENTFLOW_API_KEY", None)
    if key is not None:
        env["AGENTFLOW_API_KEY"] = key
    result = subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True, encoding="utf-8", env=env, timeout=10,
    )
    assert KEY not in result.stdout + result.stderr
    return result


def test_live_p616_post_and_output(endpoint, tmp_path):
    url, requests, response = endpoint
    response["body"] = reply(f"확인\n{KEY}")
    input_file = tmp_path / "input.txt"
    input_file.write_text("입력\n", encoding="utf-8")
    plain = run("--url", url, "--input", "입력\n")
    structured = run("--url", url, "--input-file", str(input_file), "--json", "--timeout", "2")
    assert plain.returncode == structured.returncode == 0
    assert plain.stderr == structured.stderr == ""
    assert plain.stdout == "확인\n[가림]\n"
    assert json.loads(structured.stdout) == {"text": "확인\n[가림]"}
    assert len(requests) == 2
    assert requests[0] == requests[1]
    path, key, content_type, raw = requests[0]
    assert (path, key, content_type) == ("/agent/v1/run", KEY, "application/json")
    assert json.loads(raw) == {"input_value": "입력\n", "input_type": "chat", "output_type": "chat"}


@pytest.mark.parametrize(
    "status,body,headers,cause,action",
    [
        (200, {}, {}, "응답 본문이 비어 있다", "Playground"),
        (200, reply(" \n"), {}, "응답 본문이 비어 있다", "출력 카드"),
        (401, {"echo": KEY}, {}, "인증에 실패", "만료 및 폐기"),
        (403, {"error": "scope_denied"}, {}, "scope_denied", "키의 호출 대상"),
        (404, {}, {}, "Endpoint를 찾을 수 없다", "운영 상태"),
        (413, {}, {}, "서버의 크기 한도", "입력 내용을 줄인다"),
        (422, {}, {}, "본문을 처리할 수 없다", "지원하는 입력"),
        (429, {}, {"Retry-After": "17"}, "호출 빈도 한도", "17초 뒤 수동으로"),
        (429, {}, {"Retry-After": KEY}, "호출 빈도 한도", "대기 시간을 확인"),
        (500, {}, {}, "모델 또는 도구", "호출 상세"),
        (307, {}, {"Location": "/agent/v1/run"}, "HTTP 307", "호출 상세"),
    ],
    ids=["missing", "blank", "401", "403", "404", "413", "422", "429", "429-invalid", "500", "307"],
)
def test_live_p616_response_errors(endpoint, status, body, headers, cause, action):
    url, requests, response = endpoint
    response.update(status=status, body=body, headers=headers)
    result = run("--url", url, "--input", "입력", "--json")
    assert result.returncode == 1
    assert result.stdout == ""
    cause_line, action_line = result.stderr.splitlines()
    assert cause in cause_line
    assert action in action_line
    assert len(requests) == 1


def test_live_p616_help_and_missing_key(endpoint):
    url, requests, _ = endpoint
    help_result = run("--help", key=None)
    assert help_result.returncode == 0
    assert "usage:" in help_result.stdout.lower()
    assert "--input-file" in help_result.stdout
    assert help_result.stderr == ""

    result = run("--url", url, "--input", "입력", key=None)
    assert result.returncode == 2
    assert result.stdout == ""
    cause, action = result.stderr.splitlines()
    assert "설정되지 않았다" in cause
    assert "AGENTFLOW_API_KEY에 API 키를 설정한다" in action

    rejected_key = run("--url", url, "--input", "입력", "--api-key", KEY)
    assert rejected_key.returncode == 2
    assert requests == []


@pytest.mark.parametrize("address", [
    "http://localhost/agent/v1/run",
    "http://127.0.0.2/agent/v1/run",
    "http://127.0.0.1.example.invalid/agent/v1/run",
    "http://127.0.0.1@example.invalid/agent/v1/run",
    "http://[::1]/agent/v1/run",
    "ftp://127.0.0.1/agent/v1/run",
    "https://example.invalid",
])
def test_live_p616_rejects_address(address):
    result = run("--url", address, "--input", "입력")
    assert result.returncode == 2
    assert result.stdout == ""
    cause, action = result.stderr.splitlines()
    assert "허용되지 않는 호출 주소" in cause
    assert "HTTPS" in action


def test_live_p616_body_limit(endpoint, tmp_path):
    url, requests, _ = endpoint
    path = tmp_path / "input.txt"
    empty_body = b'{"input_value":"","input_type":"chat","output_type":"chat"}'
    # UTF-8 바이트와 JSON 이스케이프를 포함해 한도에 맞춘다.
    prefix = '한"'
    padding = "x" * (1_000_000 - len(empty_body) - len(prefix.encode("utf-8")) - 1)
    path.write_text(prefix + padding, encoding="utf-8")
    args = ("--url", url, "--input-file", str(path))
    assert run(*args).returncode == 0
    assert len(requests[0][-1]) == 1_000_000

    path.write_text(prefix + padding + "x", encoding="utf-8")
    result = run(*args)
    assert result.returncode == 2
    assert result.stdout == ""
    cause, action = result.stderr.splitlines()
    assert "1 MB를 넘었다" in cause
    assert "입력 내용을 줄인다" in action
    assert len(requests) == 1
