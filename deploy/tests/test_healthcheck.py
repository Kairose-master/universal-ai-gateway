"""빌더 헬스체크의 응답과 이미지 파일 목록을 확인한다."""

import json
import socket
import subprocess
import sys
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Event, Thread

import pytest

from deploy.tests.test_dockerfile_copy_imports import ROOT, _copy_image_files

HEALTH_PATH = "/probe"


@contextmanager
def _probe_port(status):
    if status == "refused":
        with socket.socket() as reserved:
            reserved.bind(("127.0.0.1", 0))
            yield reserved.getsockname()[1]
        return

    release = Event()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != HEALTH_PATH:
                self.send_response_only(404)
            elif status == "timeout":
                release.wait(timeout=10)
                return
            else:
                self.send_response_only(status)
                if status == 302:
                    self.send_header("Location", HEALTH_PATH)
            self.end_headers()

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever)
        thread.start()
        try:
            yield server.server_port
        finally:
            release.set()
            server.shutdown()
            thread.join()


def _run_probe(port, *, use_args, use_default_url=False):
    command = [
        sys.executable, "-m", "deploy.healthcheck",
        "--default-url", "http://127.0.0.1:8765/healthz",
    ]
    env = {"BUILDER_PORT": str(port), "BUILDER_HEALTH_PATH": HEALTH_PATH}
    if use_default_url:
        command[-1] = f"http://127.0.0.1:{port}{HEALTH_PATH}"
        env = {}
    if use_args:
        command.extend(("--port", str(port), "--path", HEALTH_PATH))
        env = {"BUILDER_PORT": "invalid", "BUILDER_HEALTH_PATH": "/other"}
    result = subprocess.run(
        command, cwd=ROOT, env=env, capture_output=True, timeout=8,
    )
    return result.returncode, result.stdout, result.stderr


@pytest.mark.parametrize(
    ("status", "code", "stderr"),
    [
        (200, 0, b""),
        (302, 1, b"healthcheck: HTTP 302\n"),
        ("refused", 1, b"healthcheck: connection refused\n"),
        ("timeout", 1, b"healthcheck: request timed out\n"),
    ],
)
def test_live_p558_probe(status, code, stderr):
    with _probe_port(status) as port:
        use_args = status == 200
        use_default_url = status == "timeout"
        first = _run_probe(port, use_args=use_args, use_default_url=use_default_url)
        second = _run_probe(port, use_args=use_args, use_default_url=use_default_url)
    assert first == (code, b"", stderr)
    assert second == first


def test_live_p558_dockerfile(tmp_path):
    dockerfile = (ROOT / "deploy/Dockerfile").read_text(encoding="utf-8")
    instructions = dockerfile.replace("\\\n", "").splitlines()
    checks = [line for line in instructions if line.startswith("HEALTHCHECK ")]
    (healthcheck,) = checks
    flags, command = healthcheck.split(" CMD ", 1)
    assert flags.split()[1:] == [
        "--interval=30s", "--timeout=3s", "--start-period=30s", "--retries=3",
    ]
    assert json.loads(command) == [
        "python", "-m", "deploy.healthcheck",
        "--default-url", "http://127.0.0.1:8765/healthz",
    ]

    ignore = (ROOT / "deploy/Dockerfile.dockerignore").read_text(encoding="utf-8")
    assert "!deploy/healthcheck.py" in ignore.splitlines()
    _copy_image_files(tmp_path)
    assert (tmp_path / "deploy/healthcheck.py").is_file()

    files = [path.relative_to(tmp_path) for path in tmp_path.rglob("*") if path.is_file()]
    test_files = [
        path for path in files if path.name.startswith("test_") or "tests" in path.parts
    ]
    secret_names = (
        "secret", "cookie", "vault", "token", "credential",
        "api_key", "api-key", "private_key", "private-key",
    )
    secret_files = [
        path for path in files
        if path.name.lower().startswith(".env")
        or path.suffix.lower() in {".pem", ".key"}
        or any(
            name in path.name.lower() for name in secret_names
            if name != "token" or path.as_posix() != "deploy/token_policy.py"
        )
    ]
    assert test_files == []
    assert secret_files == []
