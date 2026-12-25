"""LIVE-P400~P409. 실시간 지도가 비밀 파일을 읽기 전에 검사한다."""

from __future__ import annotations

import ast
import importlib.util
import json
import os
import stat
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import urlopen

import pytest


REPO = Path(__file__).resolve().parents[3]
MESH = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "gateway"), str(REPO)]

_spec = importlib.util.spec_from_file_location("mesh_live_secret_under_test", MESH / "live.py")
assert _spec is not None and _spec.loader is not None
mesh_live = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mesh_live)

from mesh.common import call
from mesh.launch import BUNDLES, init
from mesh.run_demo import free_port, start_node, stop_all, wait_healthy


PATH_TOKEN = "q516-path-token"
BODY_TOKEN = "q516-body-token"
VIEWER_TOKEN = "q516viewerTOKEN"
NOT_READY = b'{"error":"not found"}'
MAX_BYTES = 64 * 1024
SECRET_NAMES = ("token", "sign_key", "intent_key", "approval_key")
_ROUTES = {
    "/v1/state": {
        "decision": "allow", "reason_code": "ok", "run_id": "m1",
        "taint": {
            "owner-A": {"conf": "L1_TEAM", "integ": "HIGH"},
            "owner-B": {"conf": "L1_TEAM", "integ": "HIGH"},
        },
    },
    "/v1/audit": {"records": [], "node": "gateway"},
    "/v1/shared/read": {"decision": "allow", "reason_code": "ok", "entries": []},
}


def _write(path: Path, data: bytes, mode: int) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_CLOEXEC, mode)
    try:
        os.write(fd, data)
    finally:
        os.close(fd)
    os.chmod(path, mode)
    return path


def _secret(token: str, marker: str = BODY_TOKEN) -> bytes:
    return json.dumps({"viewer": {"token": token}, "pad": marker}, ensure_ascii=False).encode("utf-8")


def _sized(size: int, token: str, marker: str) -> bytes:
    prefix = b'{"pad":"'
    middle = ('","viewer":{"token":"' + token + '"}}').encode("utf-8")
    marker_b = marker.encode("utf-8")
    filler = size - len(prefix) - len(marker_b) - len(middle)
    assert filler >= 0
    blob = prefix + marker_b + (b"q" * filler) + middle
    assert len(blob) == size
    assert json.loads(blob)["viewer"]["token"] == token
    return blob


def _layout(root: Path, port: int) -> None:
    topo = {
        "version": 1, "run_id": "m1", "seed": 42,
        "nodes": {
            "gateway": {"kind": "gateway", "machine": "hub", "host": "127.0.0.1",
                        "port": port, "scheme": "http"},
            "shared": {"kind": "shared", "machine": "hub", "host": "127.0.0.1",
                       "port": port, "scheme": "http"},
            "private-A": {"kind": "private", "machine": "A", "owner": "owner-A",
                          "host": "127.0.0.1", "port": 1, "scheme": "http"},
            "private-B": {"kind": "private", "machine": "B", "owner": "owner-B",
                          "host": "127.0.0.1", "port": 1, "scheme": "http"},
        },
    }
    raw = json.dumps(topo)
    (root / "viewer").mkdir(parents=True, exist_ok=True)
    (root / "topology.json").write_text(raw, encoding="utf-8")
    (root / "viewer" / "topology.json").write_text(raw, encoding="utf-8")


def _mock() -> tuple[ThreadingHTTPServer, list[str]]:
    seen: list[str] = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args) -> None:
            return

        def do_GET(self) -> None:  # noqa: N802
            self._reply()

        def do_POST(self) -> None:  # noqa: N802
            length = int(self.headers.get("Content-Length") or 0)
            if length:
                self.rfile.read(length)
            self._reply()

        def _reply(self) -> None:
            seen.append(self.headers.get("Authorization") or "")
            payload = _ROUTES[urlsplit(self.path).path]
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, seen


def _start(bundle: Path) -> tuple[subprocess.Popen, str]:
    env = os.environ.copy()
    env["MESH_BUNDLE"] = str(bundle)
    env["PYTHONPATH"] = os.pathsep.join(
        [str(REPO / "gateway"), str(REPO), env.get("PYTHONPATH", "")])
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUNBUFFERED"] = "1"
    proc = subprocess.Popen(
        [sys.executable, str(MESH / "server.py"), "--port", "0"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env,
    )
    assert proc.stdout is not None
    line = proc.stdout.readline()
    if not line:
        proc.kill()
        out, err = proc.communicate(timeout=5)
        raise AssertionError(err or out or "server did not listen")
    port = ast.literal_eval(line.removeprefix("Listening on ").strip())[1]
    return proc, f"http://127.0.0.1:{port}"


def _stop(proc: subprocess.Popen) -> str:
    if proc.poll() is None:
        proc.terminate()
    try:
        out, err = proc.communicate(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
        out, err = proc.communicate(timeout=5)
    return (out or "") + (err or "")


def _fetch(url: str, *, accept_503: bool) -> tuple[int, bytes]:
    deadline = time.monotonic() + 6
    while True:
        try:
            with urlopen(url + "/api/live-state", timeout=2) as response:
                return response.status, response.read()
        except HTTPError as exc:
            body = exc.read()
            if accept_503 and exc.code == 503 and time.monotonic() < deadline:
                time.sleep(0.05)
                continue
            return exc.code, body
        except URLError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(0.05)


def _absent(blob: str, needles: list[str]) -> None:
    assert [item for item in needles if item and item in blob] == []


def _reject(root: Path, server: ThreadingHTTPServer, seen: list[str], hidden: list[str]) -> str:
    proc, url = _start(root)
    try:
        status, body = _fetch(url, accept_503=False)
        time.sleep(0.2)
    finally:
        logs = _stop(proc)
    assert (status, body) == (404, NOT_READY)
    assert seen == []
    _absent(body.decode("utf-8") + logs, hidden)
    server.shutdown()
    server.server_close()
    return logs


def _accept(root: Path, seen: list[str], token: str) -> bytes:
    proc, url = _start(root)
    try:
        status, body = _fetch(url, accept_503=True)
    finally:
        _stop(proc)
    assert status == 200
    assert body.count(token.encode("utf-8")) == 0
    assert any(header == f"Bearer {token}" for header in seen)
    return body


def test_live_p400_group_or_other_mode_is_not_ready(tmp_path: Path):
    """LIVE-P400: 0644·0660 비밀 파일과 루트의 0644 파일은 404이고 노드 요청은 0건이다."""
    server, seen = _mock()
    port = server.server_address[1]
    root = tmp_path / PATH_TOKEN
    _layout(root, port)
    _write(root / "viewer" / "secrets.json", _secret(VIEWER_TOKEN), 0o644)
    assert stat.S_IMODE((root / "viewer" / "secrets.json").stat().st_mode) == 0o644
    _reject(root, server, seen, [PATH_TOKEN, BODY_TOKEN, VIEWER_TOKEN, str(root)])

    server, seen = _mock()
    port = server.server_address[1]
    root = tmp_path / "mode-0660"
    _layout(root, port)
    _write(root / "viewer" / "secrets.json", _secret(VIEWER_TOKEN), 0o660)
    _reject(root, server, seen, [BODY_TOKEN, VIEWER_TOKEN])

    server, seen = _mock()
    port = server.server_address[1]
    root = tmp_path / "root-loose"
    _layout(root, port)
    loose = _write(root / "secrets.json", _secret(VIEWER_TOKEN, BODY_TOKEN), 0o644)
    _write(root / "viewer" / "secrets.json", _secret(VIEWER_TOKEN), 0o600)
    _reject(root, server, seen, [BODY_TOKEN, VIEWER_TOKEN, str(loose)])


def test_live_p401_symlink_is_not_ready(tmp_path: Path):
    """LIVE-P401: 심볼릭 링크 비밀 파일은 404이고 노드 요청은 0건이다."""
    server, seen = _mock()
    root = tmp_path / PATH_TOKEN
    _layout(root, server.server_address[1])
    target = _write(tmp_path / "target.json", _secret(VIEWER_TOKEN), 0o600)
    link = root / "viewer" / "secrets.json"
    link.symlink_to(target)
    assert link.is_symlink()
    _reject(root, server, seen, [PATH_TOKEN, BODY_TOKEN, VIEWER_TOKEN, str(link), str(target)])


def test_live_p402_other_owner_is_not_ready(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """LIVE-P402: 소유자가 현재 사용자와 다른 비밀 파일은 404이고 노드 요청은 0건이다."""
    server, seen = _mock()
    root = tmp_path / PATH_TOKEN
    _layout(root, server.server_address[1])
    path = _write(root / "viewer" / "secrets.json", _secret(VIEWER_TOKEN), 0o600)
    foreign = 65534 if os.getuid() != 65534 else 65533
    real_lstat = os.lstat

    def fake_lstat(target, *args, **kwargs):
        result = real_lstat(target, *args, **kwargs)
        if os.path.normpath(os.fspath(target)) == os.path.normpath(os.fspath(path)):
            fields = list(result)
            fields[4] = foreign
            return os.stat_result(fields)
        return result

    monkeypatch.setattr(os, "lstat", fake_lstat)
    monkeypatch.setenv("MESH_BUNDLE", str(root))
    mesh_live.shutdown()
    try:
        status, body = mesh_live.http_response()
        time.sleep(0.2)
    finally:
        mesh_live.shutdown()
        server.shutdown()
        server.server_close()
    assert (status, body) == (404, NOT_READY)
    assert seen == []
    _absent(body.decode("utf-8"), [PATH_TOKEN, BODY_TOKEN, VIEWER_TOKEN, str(path)])


def test_live_p403_over_64kib_is_not_ready_and_exact_limit_is_ready(tmp_path: Path):
    """LIVE-P403: 64KiB 초과는 404이고 요청은 0건이다. 64KiB 파일은 200이다."""
    server, seen = _mock()
    root = tmp_path / PATH_TOKEN
    _layout(root, server.server_address[1])
    _write(root / "viewer" / "secrets.json", _sized(MAX_BYTES + 1, VIEWER_TOKEN, BODY_TOKEN), 0o600)
    info = (root / "viewer" / "secrets.json").lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_size == MAX_BYTES + 1
    _reject(root, server, seen, [PATH_TOKEN, BODY_TOKEN, VIEWER_TOKEN])

    server, seen = _mock()
    root = tmp_path / "exact"
    _layout(root, server.server_address[1])
    _write(root / "viewer" / "secrets.json", _sized(MAX_BYTES, VIEWER_TOKEN, "exact-marker"), 0o600)
    body = _accept(root, seen, VIEWER_TOKEN)
    assert body.count(b"exact-marker") == 0
    server.shutdown()
    server.server_close()


def test_live_p404_directory_is_not_ready(tmp_path: Path):
    """LIVE-P404: 디렉터리 secrets.json은 404이고 노드 요청은 0건이다."""
    server, seen = _mock()
    root = tmp_path / PATH_TOKEN
    _layout(root, server.server_address[1])
    directory = root / "viewer" / "secrets.json"
    directory.mkdir()
    assert directory.is_dir()
    _reject(root, server, seen, [PATH_TOKEN, str(directory)])


def test_live_p405_rejection_body_matches_missing_bundle_and_hides_path(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """LIVE-P405: 거절 본문은 묶음이 없을 때와 같고 응답·로그에 경로와 내용이 없다."""
    monkeypatch.delenv("MESH_BUNDLE", raising=False)
    mesh_live.shutdown()
    try:
        missing = mesh_live.http_response()
    finally:
        mesh_live.shutdown()
    assert missing == (404, NOT_READY)

    server, seen = _mock()
    root = tmp_path / PATH_TOKEN
    _layout(root, server.server_address[1])
    path = _write(root / "viewer" / "secrets.json", _secret(VIEWER_TOKEN), 0o644)
    logs = _reject(root, server, seen, [PATH_TOKEN, BODY_TOKEN, VIEWER_TOKEN, str(path)])
    assert PATH_TOKEN not in logs and BODY_TOKEN not in logs and VIEWER_TOKEN not in logs


def test_live_p406_mode_0400_is_ready(tmp_path: Path):
    """LIVE-P406: 0400 비밀 파일의 /api/live-state는 200이고 응답의 토큰 건수는 0이다."""
    server, seen = _mock()
    root = tmp_path / "mode-0400"
    _layout(root, server.server_address[1])
    path = _write(root / "viewer" / "secrets.json", _secret(VIEWER_TOKEN), 0o400)
    info = path.lstat()
    assert stat.S_ISREG(info.st_mode) and not stat.S_ISLNK(info.st_mode)
    assert info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o400
    assert info.st_size <= MAX_BYTES
    body = _accept(root, seen, VIEWER_TOKEN)
    assert body.count(BODY_TOKEN.encode("utf-8")) == 0
    server.shutdown()
    server.server_close()


def _secret_values(root: Path) -> list[str]:
    values: list[str] = []

    def walk(obj: object) -> None:
        if isinstance(obj, dict):
            for key, item in obj.items():
                if key in SECRET_NAMES and isinstance(item, str):
                    values.append(item)
                else:
                    walk(item)

    for name in BUNDLES:
        walk(json.loads((root / name / "secrets.json").read_text("utf-8")))
    return values


def _assert_init_files(root: Path) -> None:
    for name in BUNDLES:
        path = root / name / "secrets.json"
        info = path.lstat()
        assert stat.S_ISREG(info.st_mode) and not stat.S_ISLNK(info.st_mode)
        assert info.st_uid == os.getuid()
        assert stat.S_IMODE(info.st_mode) == 0o600
        assert info.st_size <= MAX_BYTES


def _nodes_up(root: Path) -> dict[str, subprocess.Popen]:
    logs = root / "logs"
    logs.mkdir(mode=0o700)
    procs: dict[str, subprocess.Popen] = {}
    for node, bundle, role in (
        ("gateway", "hub", "gateway"),
        ("shared", "hub", "shared"),
        ("private-A", "machine-A", "private"),
        ("private-B", "machine-B", "private"),
    ):
        procs[node] = start_node(root, bundle, role, logs / f"{node}.log")
    return procs


def test_live_p407_launch_init_0600_bundle_is_ready(tmp_path: Path):
    """LIVE-P407: init 0600 묶음의 출력 디렉터리·viewer·hub는 /api/live-state 200이다."""
    root = tmp_path / "demo"
    topo = init(root, ports={n: free_port() for n in ("gateway", "shared", "private-A", "private-B")})
    _assert_init_files(root)
    procs = _nodes_up(root)
    try:
        wait_healthy(topo, procs)
        for bundle in (root, root / "viewer", root / "hub"):
            proc, url = _start(bundle)
            try:
                status, body = _fetch(url, accept_503=True)
            finally:
                _stop(proc)
            assert status == 200
            assert body.startswith(b"{") and body.endswith(b"}")
    finally:
        stop_all(list(procs.values()))


def test_live_p408_ready_body_omits_token_and_keys(tmp_path: Path):
    """LIVE-P408: init 묶음의 200 응답 바이트에 토큰·키 문자열은 0건이다."""
    root = tmp_path / "demo"
    topo = init(root, ports={n: free_port() for n in ("gateway", "shared", "private-A", "private-B")})
    secrets = _secret_values(root)
    assert secrets
    procs = _nodes_up(root)
    try:
        wait_healthy(topo, procs)
        proc, url = _start(root)
        try:
            status, body = _fetch(url, accept_503=True)
        finally:
            logs = _stop(proc)
    finally:
        stop_all(list(procs.values()))
    assert status == 200
    text = body.decode("utf-8")
    for secret in secrets:
        assert text.count(secret) == 0
        assert logs.count(secret) == 0


def _scenario_roots(root: Path) -> dict[str, tuple[object, object]]:
    topo = init(root, seed=42, run_id="q516",
                ports={n: free_port() for n in ("gateway", "shared", "private-A", "private-B")})
    procs = _nodes_up(root)
    web = None
    try:
        wait_healthy(topo, procs)
        assistant = json.loads((root / "machine-A" / "secrets.json").read_text("utf-8"))["assistant"]["token"]
        status, wrote = call(topo, "private-A", "POST", "/v1/private/write", {
            "key": "tue-1000",
            "body": {"text": "화요일 10:00 일정", "day": "tue", "start": "10:00", "end": "11:00", "busy": True},
        }, assistant)
        assert status == 200 and wrote["decision"] == "allow"
        web, url = _start(root)
        status, body = _fetch(url, accept_503=True)
    finally:
        if web is not None:
            _stop(web)
        stop_all(list(procs.values()))
    assert status == 200
    document = json.loads(body.decode("utf-8"))
    assert document["seed"] == 42 and document["run_id"] == "q516"
    roots = {node["id"]: (node["audit_root"], node["records"]) for node in document["nodes"]}
    private = roots["private-A"]
    assert isinstance(private[0], str) and private[0] != mesh_live.GENESIS
    assert private[1] >= 1
    for secret in _secret_values(root):
        assert body.count(secret.encode("utf-8")) == 0
    return roots


def test_live_p409_same_seed_repeats_audit_root(tmp_path: Path):
    """LIVE-P409: 시드 42로 두 번 실행하면 노드별 감사 루트와 건수가 같다."""
    first = _scenario_roots(tmp_path / "run-1")
    second = _scenario_roots(tmp_path / "run-2")
    assert first == second
