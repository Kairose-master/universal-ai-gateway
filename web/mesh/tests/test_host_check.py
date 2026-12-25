"""Host allow list on the memory map server."""

import ast
import http.client
import os
import socket
import subprocess
import sys
from pathlib import Path

import pytest


MESH = Path(__file__).resolve().parents[1]
STATE = MESH / "fixtures/m2-state.json"


def _start(env: dict[str, str], bind: str = "127.0.0.1") -> tuple[subprocess.Popen, int]:
    proc = subprocess.Popen(
        [sys.executable, str(MESH / "server.py"), "--host", bind, "--port", "0"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env,
    )
    assert proc.stdout is not None
    line = proc.stdout.readline()
    if not line:
        err = proc.stderr.read() if proc.stderr is not None and proc.poll() is not None else ""
        raise AssertionError(err or "server did not listen")
    return proc, ast.literal_eval(line.removeprefix("Listening on "))[1]


def _stop(proc: subprocess.Popen) -> None:
    proc.terminate()
    proc.wait(timeout=5)


def _get(port: int, path: str, host: str, address: str = "127.0.0.1") -> tuple[int, bytes]:
    connection = http.client.HTTPConnection(address, port, timeout=3)
    try:
        connection.request("GET", path, headers={"Host": host})
        response = connection.getresponse()
        return response.status, response.read()
    finally:
        connection.close()


def test_listed_host_returns_200_and_unlisted_host_returns_400():
    env = os.environ.copy()
    env.pop("MESH_MAP_ALLOWED_HOSTS", None)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc, port = _start(env)
    try:
        for host in ("127.0.0.1", "localhost"):
            status, body = _get(port, "/api/state", host)
            assert status == 200
            assert body == STATE.read_bytes()
        assert _get(port, "/", "[::1]") == (400, b'{"error":"invalid_host"}')
        for path in ("/api/state", "/api/live-state"):
            status, body = _get(port, path, "evil.example")
            assert status == 400
            assert body == b'{"error":"invalid_host"}'
    finally:
        _stop(proc)

    env["MESH_MAP_ALLOWED_HOSTS"] = "map.example"
    proc, port = _start(env)
    try:
        status, body = _get(port, "/api/state", "map.example")
        assert status == 200
        assert body == STATE.read_bytes()
        status, body = _get(port, "/api/live-state", "evil.example")
        assert status == 400
        assert body == b'{"error":"invalid_host"}'
        status, body = _get(port, "/api/state", "127.0.0.1")
        assert status == 400
        assert body == b'{"error":"invalid_host"}'
    finally:
        _stop(proc)


def test_ipv6_loopback_host_and_explicit_allow_list():
    try:
        with socket.socket(socket.AF_INET6, socket.SOCK_STREAM) as probe:
            probe.bind(("::1", 0))
    except OSError:
        pytest.skip("IPv6 loopback is unavailable")

    env = os.environ.copy()
    env.pop("MESH_MAP_ALLOWED_HOSTS", None)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc, port = _start(env, "::1")
    try:
        for host in ("[::1]", f"[::1]:{port}"):
            assert _get(port, "/", host, "::1")[0] == 200
        assert _get(port, "/", "evil.example", "::1") == (400, b'{"error":"invalid_host"}')
    finally:
        _stop(proc)

    env["MESH_MAP_ALLOWED_HOSTS"] = "map.example"
    proc, port = _start(env, "::1")
    try:
        assert _get(port, "/", "map.example", "::1")[0] == 200
        assert _get(port, "/", "[::1]", "::1") == (400, b'{"error":"invalid_host"}')
    finally:
        _stop(proc)
