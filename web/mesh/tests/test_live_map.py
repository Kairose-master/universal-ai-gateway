"""A3-P1~P4. 실시간 지도 응답에 비밀이 없고, 같은 기록은 같은 상태 JSON이 된다."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import urlopen

import pytest


REPO = Path(__file__).resolve().parents[3]
MESH = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "gateway"), str(REPO)]

_spec = importlib.util.spec_from_file_location("mesh_live_under_test", MESH / "live.py")
assert _spec is not None and _spec.loader is not None
mesh_live = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mesh_live)


def _chat():
    chat_dir = str(REPO / "web" / "chat")
    if chat_dir not in sys.path:
        sys.path.insert(0, chat_dir)
    import server as chat_server
    return chat_server


TOKEN = "a3viewerTOKEN" + "Qq" * 12
KEY = "a3signKEY" + "Kk" * 12
BODY = "a3privateBODY병원비밀"
AUTHOR = "editorQ470"
PREV = "sha256:" + "ab" * 32
FORBIDDEN_KEYS = {
    "token", "sign_key", "approval_key", "intent_key", "body", "authorization", "secrets", "echo",
}


def _plant(payload: dict) -> dict:
    return {**payload, "token": TOKEN, "sign_key": KEY, "body": BODY, "authorization": f"Bearer {TOKEN}"}


def _record(node: str, seq: int, prev: str, op: str, actor: str | None, decision: str,
            reason: str, *, key: str | None = None, label: dict | None = None) -> dict:
    fields = {
        "seq": seq, "node": node, "run_id": "m1", "op": op, "actor": actor,
        "decision": decision, "reason_code": reason, "key": key, "label": label,
        "content_hash": None, "peer_record_hash": None, "prev_hash": prev,
    }
    return fields


def _chain(*rows: dict) -> list[dict]:
    prev = mesh_live.GENESIS
    records = []
    for row in rows:
        fields = dict(row, prev_hash=prev)
        prev = mesh_live._mesh().chain_hash(fields)
        records.append(_plant(fields))
    return records


def _payloads() -> tuple[dict, dict]:
    gateway_records = _chain(
        _record("gateway", 0, "", "memory.write", "assistant-A", "deny", "no_write_down",
                key="note", label={"conf": "L3_PRIVATE", "integ": "HIGH"}),
        _record("gateway", 1, "", "state.read", "viewer", "allow", "ok"),
    )
    shared_records = _chain(
        _record("shared", 0, "", "shared.commit", "gateway", "allow", "ok", key="meeting-proposal",
                label={"conf": "L1_TEAM", "integ": "HIGH"}),
        _record("shared", 1, "", "shared.read", "viewer", "allow", "ok"),
    )
    gateway = {
        "/v1/state": _plant({
            "decision": "allow", "reason_code": "ok", "record_hash": mesh_live.GENESIS,
            "run_id": "m1", "records_before": 2, "audit_root_before": KEY,
            "taint": {
                "owner-A": {"conf": "L3_PRIVATE", "integ": "HIGH"},
                "owner-B": {"conf": "L1_TEAM", "integ": "HIGH"},
                "token": TOKEN,
            },
        }),
        "/v1/audit": _plant({"records": gateway_records, "node": "gateway"}),
    }
    shared = {
        "/v1/shared/read": _plant({
            "decision": "allow", "reason_code": "ok",
            "entries": [_plant({
                "key": "meeting-proposal",
                "text": "회의 제안: 화요일 15:00 A·B",
                "declassified_by": None,
                "author": AUTHOR,
                "version": 7,
                "prev_hash": PREV,
                "label": {"conf": "L1_TEAM", "integ": "HIGH"},
                "kind": "write",
            })],
        }),
        "/v1/audit": _plant({"records": shared_records, "node": "shared"}),
    }
    return gateway, shared


def _serve(routes: dict, port: int = 0) -> tuple[ThreadingHTTPServer, list[str]]:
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
            payload = routes[urlsplit(self.path).path]
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, seen


def _bundle(root: Path, gateway_port: int, shared_port: int) -> None:
    topo = {
        "version": 1, "run_id": "m1", "seed": 42,
        "nodes": {
            "gateway": {"kind": "gateway", "machine": "hub", "host": "127.0.0.1",
                        "port": gateway_port, "scheme": "http"},
            "shared": {"kind": "shared", "machine": "hub", "host": "127.0.0.1",
                       "port": shared_port, "scheme": "http"},
            "private-A": {"kind": "private", "machine": "A", "owner": "owner-A",
                          "host": "127.0.0.1", "port": 1, "scheme": "http"},
            "private-B": {"kind": "private", "machine": "B", "owner": "owner-B",
                          "host": "127.0.0.1", "port": 1, "scheme": "http"},
        },
        "actors": {
            "assistant-A": {"kind": "assistant", "owner": "owner-A", "machine": "A"},
            "assistant-B": {"kind": "assistant", "owner": "owner-B", "machine": "B"},
            "viewer": {"kind": "viewer"},
            "gateway": {"kind": "gateway"},
        },
    }
    (root / "viewer").mkdir(parents=True)
    (root / "topology.json").write_text(json.dumps(topo), encoding="utf-8")
    (root / "viewer" / "topology.json").write_text(json.dumps(topo), encoding="utf-8")
    secret = root / "viewer" / "secrets.json"
    fd = os.open(secret, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_CLOEXEC, 0o600)
    try:
        os.write(fd, json.dumps({"viewer": {"token": TOKEN}}).encode("utf-8"))
    finally:
        os.close(fd)
    os.chmod(secret, 0o600)


def _walk_keys(value: object) -> None:
    if isinstance(value, dict):
        assert FORBIDDEN_KEYS.isdisjoint(value)
        for item in value.values():
            _walk_keys(item)
    elif isinstance(value, list):
        for item in value:
            _walk_keys(item)


def _assert_clean(raw: bytes) -> dict:
    text = raw.decode("utf-8")
    assert text.count(TOKEN) == 0
    assert text.count(KEY) == 0
    assert text.count(BODY) == 0
    document = json.loads(text)
    _walk_keys(document)
    return document


def _child_env(bundle: Path | None) -> dict[str, str]:
    env = os.environ.copy()
    env.pop("MESH_BUNDLE", None)
    if bundle is not None:
        env["MESH_BUNDLE"] = str(bundle)
    env["PYTHONPATH"] = os.pathsep.join(
        [str(REPO / "gateway"), str(REPO), env.get("PYTHONPATH", "")])
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _start_mesh(env: dict[str, str]) -> tuple[subprocess.Popen, str]:
    proc = subprocess.Popen(
        [sys.executable, str(MESH / "server.py"), "--port", "0"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env,
    )
    assert proc.stdout is not None
    line = proc.stdout.readline()
    port = int(line.rsplit(" ", 1)[1].rstrip(")\n"))
    return proc, f"http://127.0.0.1:{port}"


def _stop(proc: subprocess.Popen) -> None:
    proc.terminate()
    proc.wait(timeout=5)


def _wait_live(url: str) -> bytes:
    deadline = time.monotonic() + 4
    last = ""
    while time.monotonic() < deadline:
        try:
            with urlopen(url + "/api/live-state", timeout=2) as response:
                assert response.status == 200
                assert response.headers["Content-Security-Policy"].startswith("default-src 'self'")
                return response.read()
        except HTTPError as exc:
            last = f"{exc.code}"
            if exc.code != 503:
                raise
            time.sleep(0.05)
    raise AssertionError(last)


def _transport(gateway: dict, shared: dict):
    def send(node: str, method: str, path: str, body: dict | None) -> tuple[int, dict]:
        table = gateway if node == "gateway" else shared
        if path not in table:
            raise OSError("missing")
        return 200, table[path]
    return send


def test_A3_P1_live_response_omits_planted_secrets(tmp_path: Path):
    gateway_routes, shared_routes = _payloads()
    gateway, gateway_auth = _serve(gateway_routes)
    shared, shared_auth = _serve(shared_routes)
    bundle = tmp_path / "bundle"
    try:
        _bundle(bundle, gateway.server_address[1], shared.server_address[1])
        proc, url = _start_mesh(_child_env(bundle))
        try:
            raw = _wait_live(url)
            with urlopen(url + "/api/state", timeout=2) as response:
                assert response.read() == (MESH / "fixtures" / "m2-state.json").read_bytes()
            with urlopen(url + "/?live=1", timeout=2) as response:
                assert response.read() == (MESH / "static" / "index.html").read_bytes()
        finally:
            _stop(proc)
        previous = os.environ.get("MESH_BUNDLE")
        os.environ["MESH_BUNDLE"] = str(bundle)
        try:
            with _chat().make_server(0) as httpd:
                thread = threading.Thread(target=httpd.serve_forever, daemon=True)
                thread.start()
                host, port = httpd.server_address
                try:
                    relayed = _wait_live(f"http://{host}:{port}")
                finally:
                    httpd.shutdown()
                    thread.join(timeout=5)
        finally:
            if previous is None:
                os.environ.pop("MESH_BUNDLE", None)
            else:
                os.environ["MESH_BUNDLE"] = previous
            loaded = sys.modules.get("kakao_web_mesh_live")
            if loaded is not None:
                loaded.shutdown()
    finally:
        gateway.shutdown()
        shared.shutdown()
    assert json.loads(relayed.decode("utf-8"))["steps"] == json.loads(raw.decode("utf-8"))["steps"]
    document = _assert_clean(raw)
    assert AUTHOR in raw.decode("utf-8")
    assert PREV in raw.decode("utf-8")
    assert document["shared_entries"][0]["version"] == 7
    assert document["shared_entries"][0]["text"] == "회의 제안: 화요일 15:00 A·B"
    assert [step["op"] for step in document["steps"]] == ["memory.write", "shared.commit"]
    assert document["steps"][0]["decision"] == "deny"
    assert document["steps"][0]["reason_code"] == "no_write_down"
    assert document["checks"]["chains_ok"] is True
    assert document["taint"]["owner-A"]["conf"] == "L3_PRIVATE"
    assert set(document["taint"]) == {"owner-A", "owner-B"}
    assert any(header == f"Bearer {TOKEN}" for header in gateway_auth + shared_auth)
    assert document["nodes"][0]["audit_known"] is False


def test_A3_P1_node_endpoints_omit_private_body(tmp_path: Path):
    from mesh.launch import init
    from mesh.node import build

    secret = "a3endpointBODY병원비밀"
    demo = tmp_path / "demo"
    init(demo)
    private = build(demo / "machine-A", "private")
    gateway = build(demo / "hub", "gateway")
    shared = build(demo / "hub", "shared")
    assistant = json.loads((demo / "machine-A" / "secrets.json").read_text("utf-8"))["assistant"]["token"]
    viewer = json.loads((demo / "viewer" / "secrets.json").read_text("utf-8"))["viewer"]["token"]
    write = json.dumps({
        "key": "tue-1000",
        "body": {"text": secret, "day": "tue", "start": "10:00", "end": "12:00", "busy": True},
    }, ensure_ascii=False).encode("utf-8")

    def dispatch(node, method: str, path: str, token: str, raw: bytes):
        return node.dispatch(method, path, f"Bearer {token}", lambda: raw, len(raw))

    status, _wrote = dispatch(private, "POST", "/v1/private/write", assistant, write)
    assert status == 200
    stored = (demo / "machine-A" / "private-A" / "store.json").read_text("utf-8")
    assert secret in stored
    status, state = dispatch(gateway, "GET", "/v1/state", viewer, b"")
    assert status == 200
    status, shared_read = dispatch(shared, "POST", "/v1/shared/read", viewer, b"{}")
    assert status == 200
    blob = json.dumps({"state": state, "shared": shared_read}, ensure_ascii=False)
    assert blob.count(secret) == 0
    assert blob.count(viewer) == 0
    assert blob.count(assistant) == 0
    for name in ("hub", "machine-A", "machine-B", "owner-A", "owner-B", "viewer"):
        secrets = json.loads((demo / name / "secrets.json").read_text("utf-8"))

        def walk(value: object) -> None:
            if isinstance(value, dict):
                for key, item in value.items():
                    if key in {"token", "sign_key", "intent_key", "approval_key"} and isinstance(item, str):
                        assert blob.count(item) == 0
                    else:
                        walk(item)

        walk(secrets)


def test_A3_P2_missing_bundle_is_404_and_replay_unchanged():
    proc, url = _start_mesh(_child_env(None))
    try:
        with pytest.raises(HTTPError) as error:
            urlopen(url + "/api/live-state", timeout=2)
        assert error.value.code == 404
        with urlopen(url + "/api/state", timeout=2) as response:
            assert response.read() == (MESH / "fixtures" / "m2-state.json").read_bytes()
        with urlopen(url + "/memory_map.js", timeout=2) as response:
            assert response.read() == (MESH / "static" / "memory_map.js").read_bytes()
        with urlopen(url + "/?live=1", timeout=2) as response:
            assert response.read() == (MESH / "static" / "index.html").read_bytes()
    finally:
        _stop(proc)

    with _chat().make_server(0) as httpd:
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        host, port = httpd.server_address
        chat = f"http://{host}:{port}"
        try:
            with pytest.raises(HTTPError) as error:
                urlopen(chat + "/api/live-state", timeout=2)
            assert error.value.code == 404
            assert json.load(error.value) == {"error": "not found"}
            with urlopen(chat + "/mesh/?live=1", timeout=2) as response:
                assert response.read() == (MESH / "static" / "index.html").read_bytes()
            with urlopen(chat + "/api/state", timeout=2) as response:
                assert response.read() == (MESH / "fixtures" / "m2-state.json").read_bytes()
        finally:
            httpd.shutdown()
            thread.join(timeout=5)


def test_A3_P3_same_records_same_state_with_injected_clock(tmp_path: Path):
    gateway, shared = _payloads()
    bundle = tmp_path / "bundle"
    _bundle(bundle, 9, 9)
    send = _transport(gateway, shared)
    documents = []
    for stamp in (24681357, 13572468):
        sleeps: list[float] = []

        def clock(stamp: int = stamp) -> float:
            return float(stamp)

        def sleep(seconds: float, poller: mesh_live.LivePoller) -> None:
            sleeps.append(seconds)
            poller.stop()

        poller = mesh_live.LivePoller(bundle, clock=clock, sleep=lambda seconds: None, transport=send)
        first = poller.poll_once()
        second = poller.poll_once()
        assert first == second
        poller._sleep = lambda seconds, poller=poller: sleep(seconds, poller)
        poller.start()
        assert poller._thread is not None
        poller._thread.join(timeout=3)
        documents.append(json.loads(poller.http_pair()[1]))
        assert sleeps == [1.0]
        assert str(stamp) not in json.dumps(documents[-1])
    assert documents[0] == documents[1]
    _assert_clean(json.dumps(documents[0], ensure_ascii=False).encode("utf-8"))

    private = _record("private-A", 0, mesh_live.GENESIS, "private.write", "assistant-A", "allow", "ok",
                      key="tue-1000", label={"conf": "L3_PRIVATE", "integ": "HIGH"})
    digest = mesh_live._mesh().chain_hash(private)
    audit_dir = bundle / "machine-A" / "private-A"
    audit_dir.mkdir(parents=True)
    (audit_dir / "audit.jsonl").write_text(
        json.dumps({"fields": private, "record_hash": digest}, ensure_ascii=False) + "\n", encoding="utf-8")
    again = []
    for stamp in (11235813, 97531864):
        poller = mesh_live.LivePoller(
            bundle, clock=lambda stamp=stamp: float(stamp), sleep=lambda _seconds: None, transport=send)
        again.append(poller.poll_once())
    assert again[0] == again[1]
    assert [step["op"] for step in again[0]["steps"]] == ["private.write", "memory.write", "shared.commit"]
    _assert_clean(json.dumps(again[0], ensure_ascii=False).encode("utf-8"))


def test_live_p529_stale_nodes_recover_with_reproducible_responses(tmp_path: Path):
    gateway_routes, shared_routes = _payloads()

    @contextmanager
    def running_node(routes: dict, port: int = 0):
        with _serve(routes, port)[0] as server:
            try:
                yield server
            finally:
                server.shutdown()

    def replay(bundle: Path) -> list[bytes]:
        with running_node(gateway_routes) as gateway:
            with running_node(shared_routes) as shared:
                port = shared.server_port
                _bundle(bundle, gateway.server_port, port)
                poller = mesh_live.LivePoller(bundle)
                poller.poll_once()
                status, healthy = poller.http_pair()
                assert status == 200
                expected = _assert_clean(healthy)
                assert expected.pop("stale_nodes") == []
                last_step = expected["steps"][-1]["step"]
            responses = [healthy]
            for failures in (1, 2):
                poller.poll_once()
                status, raw = poller.http_pair()
                assert status == 200
                document = _assert_clean(raw)
                assert document.pop("stale_nodes") == [
                    {"node": "shared", "failures": failures, "last_step": last_step},
                ]
                assert document == expected
                responses.append(raw)
            with running_node(shared_routes, port):
                poller.poll_once()
                status, recovered = poller.http_pair()
                assert (status, recovered) == (200, healthy)
                responses.append(recovered)
        return responses

    assert replay(tmp_path / "first") == replay(tmp_path / "second")


def test_A3_P4_draw_items_follow_state():
    script = r"""
        const assert = require("node:assert/strict");
        const fs = require("node:fs");
        const { drawItems, liveMotion } = require(process.argv[1]);
        const state = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
        const colors = { allow: "ok", deny: "deny", pending: "pending" };
        const icons = { allow: "✓", deny: "✕", pending: "⏳" };
        const full = drawItems(state, state.steps.length);
        assert.equal(full.arrows.length, state.steps.length);
        assert.equal(full.nodes.length, state.nodes.length);
        assert.equal(full.nodes[0].audit, `감사 ${state.nodes[0].records}건`);
        state.steps.forEach((step, index) => {
            assert.equal(full.arrows[index].step, step.step);
            assert.equal(full.arrows[index].color, colors[step.decision] || "unknown");
            assert.equal(full.arrows[index].status.split(" ")[0], icons[step.decision] || "?");
        });
        const rich = {
            ...state,
            shared_entries: [
                { key: "avail-tue-pm", text: "화요일 오후 가능", declassified_by: "owner-A" },
                { key: "meeting-proposal", text: "회의 제안", author: "assistant-B", version: 4,
                  prev_hash: "sha256:0123456789abcdef" },
            ],
        };
        const drawn = drawItems(rich, rich.steps.length);
        assert.deepEqual(drawn.entries[0].caption, ["주인 A 승인", "기록 없음"]);
        assert.equal(drawn.entries[0].caption.some((item) => item.startsWith("판 ")), false);
        assert.ok(drawn.entries[1].caption.includes("비서 B"));
        assert.ok(drawn.entries[1].caption.includes("판 4"));
        assert.ok(drawn.entries[1].caption.includes("0123456789ab"));
        const hidden = drawItems({
            ...state,
            nodes: state.nodes.map((node, index) => index ? node : {
                ...node, audit_known: false, audit_root: null, records: null,
            }),
        }, state.steps.length);
        assert.equal(hidden.nodes[0].audit, "감사 확인 불가");
        assert.equal(hidden.nodes[0].root, "기록 없음");
        assert.equal(liveMotion(state, state), false);
        assert.equal(liveMotion(null, state), true);
        assert.equal(liveMotion(state, { steps: state.steps.concat([{ step: 99 }]) }), true);
        assert.deepEqual(drawItems({ ...state, steps: [] }, 1), {
            nodes: [], arrows: [], entries: [], checks: [], title: "단계 0/0", reason: "",
        });
    """
    subprocess.run(
        ["node", "-e", script, str(MESH / "static" / "memory_map.js"), str(MESH / "fixtures" / "m2-state.json")],
        check=True,
    )
