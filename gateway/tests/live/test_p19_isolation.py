"""LIVE-P19 launch, peer authentication and owner signing contract."""

import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest

from adapters.mcp_server import prepare_unbound_gateway
from adapters.mcp_tools import dispatch
from scripts.judge_setup import create_setup
from gateway.approval import args_hash
from gateway.policy import action_hash
from gateway.types import DEMO_TOKENS
from scripts.owner_approve import sign_plan, sign_t2
from scripts import signer_server
from scripts.signer_server import require_peer_uid
from tests.live.test_generic_path_p0 import live_p

ROOT = Path(__file__).resolve().parents[2]
pytestmark = pytest.mark.skipif(not hasattr(socket, "SO_PEERCRED"), reason="Linux peer credentials")
# Linux sun_path holds 108 bytes including the terminating NUL.
SUN_PATH_MAX = 108
WAIT_TIMEOUT = 30
POLL_INTERVAL = 0.05


@pytest.fixture
def socket_path():
    """Unix socket path in a fresh short directory under /tmp.

    pytest tmp_path can exceed the sun_path limit when TMPDIR or the xdist
    worker directory is long, so the socket does not live there.
    """
    directory = Path(tempfile.mkdtemp(prefix="p19s-", dir="/tmp"))
    try:
        yield directory / "s.sock"
    finally:
        shutil.rmtree(directory, ignore_errors=True)


@live_p("LIVE-P19")
def test_p19_proposer_exec_environment(monkeypatch, tmp_path):
    key_path = tmp_path / "owner.json"
    monkeypatch.setenv("GATEWAY_OWNER_KEY_PATH", str(key_path))
    monkeypatch.setenv("GATEWAY_CONNECTION_TOKEN", DEMO_TOKENS["orchestrator"])
    monkeypatch.setenv("GATEWAY_STDIO_TOKEN", DEMO_TOKENS["owner-A"])
    monkeypatch.setenv("DEMO_MODE", "1")
    with key_path.open("w") as handle:
        probe = (
            "import os, pathlib; "
            "assert not os.path.exists('/proc/self/fd/' + __import__('sys').argv[1]); "
            "print(pathlib.Path('/proc/self/environ').read_bytes().hex())"
        )
        result = subprocess.check_output(
            [sys.executable, "-I", "scripts/run_proposer.py", "--", sys.executable, "-c", probe,
             str(handle.fileno())], cwd=ROOT, pass_fds=(handle.fileno(),), timeout=WAIT_TIMEOUT,
        )
    assert set(bytes.fromhex(result.decode()).split(b"\0")) == {
        b"", b"PATH=" + os.fsencode(os.defpath), b"DEMO_MODE=0",
    }


@live_p("LIVE-P19")
def test_p19_signer_peer_uid():
    peer, signer = socket.socketpair()
    with peer, signer:
        uid = os.geteuid()
        require_peer_uid(signer, uid)
        with pytest.raises(PermissionError, match="peer UID denied"):
            require_peer_uid(signer, uid ^ 1)


@live_p("LIVE-P19")
def test_p19_signer_preserves_owner_signatures(monkeypatch, tmp_path, socket_path):
    setup = create_setup(tmp_path / "test-secrets", ("B",))
    key = setup / "keys/owner-B.json"
    monkeypatch.setenv("DEMO_MODE", "0")
    monkeypatch.setenv("GATEWAY_OWNER_PUBKEYS", str(setup / "owner_pubkeys.json"))
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(setup / "live.sqlite3"))
    gw = prepare_unbound_gateway("LIVE", 42, demo_mode=False)
    ir_path = ROOT / "docs/examples/live-quote-pay-notify.json"
    ir = json.loads(ir_path.read_text())
    prepare = dispatch(gw, DEMO_TOKENS["orchestrator"], "gw.plan.prepare", {"ir": ir})
    prepare_path = tmp_path / "prepare.json"
    prepare_path.write_text(json.dumps(prepare))
    path = socket_path
    with subprocess.Popen(
        [sys.executable, "-m", "scripts.signer_server", "--socket", str(path),
         "--allow-uid", str(os.geteuid()), "--key", str(key)], cwd=ROOT,
    ) as server:
        try:
            _wait_for_signer(path, server)
            out = tmp_path / "signed.json"
            subprocess.run(
                [sys.executable, "scripts/owner_approve.py", "plan", "--socket", str(path),
                 "--prepare", str(prepare_path), "--ir", str(ir_path), "--out", str(out), "--yes"],
                cwd=ROOT, check=True, timeout=WAIT_TIMEOUT,
            )
            signed = json.loads(out.read_text())
            envelope = signed["envelope"]
            assert signed == sign_plan(prepare, ir, key, nonce=envelope["nonce"],
                                       now=envelope["not_after"] - 600)
            payment = next(node for node in ir["nodes"] if node["id"] == "02_PAY")
            tool, transition, constants = payment["tool"], payment["id"], payment["args"]
            ir_hash = prepare["ir_hash"]
            idem = "p19-payment"
            call = {"tool": tool, "transition_id": transition, "args": constants,
                    "idempotency_key": idem}
            pending = {
                "tool": tool, "transition_id": transition, "constants": constants,
                "resource_owner": "owner-B", "scenario_id": "LIVE", "run_id": "p19-run",
                "ir_hash": ir_hash,
                "action_hash": action_hash(tool, transition, ir_hash, idem, args_hash(constants), constants),
            }
            pending_path, call_path = tmp_path / "pending.json", tmp_path / "call.json"
            pending_path.write_text(json.dumps(pending))
            call_path.write_text(json.dumps(call))
            subprocess.run(
                [sys.executable, "scripts/owner_approve.py", "t2", "--socket", str(path),
                 "--pending", str(pending_path), "--call", str(call_path), "--ir", str(ir_path),
                 "--out", str(out), "--yes"], cwd=ROOT, check=True, timeout=WAIT_TIMEOUT,
            )
            approval = json.loads(out.read_text())
            assert approval == sign_t2(pending, ir, key, call=call, nonce=approval["nonce"])
        finally:
            server.terminate()
            server.wait(timeout=WAIT_TIMEOUT)


@pytest.fixture
def signer_process(tmp_path, socket_path):
    path = socket_path
    code = (
        "from scripts import signer_server as s; "
        "s.load_key = lambda key: None; "
        "s._sign = lambda request, key, *, audit_only=False: request; "
        "s.main()"
    )
    processes = []

    def start():
        process = subprocess.Popen(
            [sys.executable, "-c", code, "--socket", str(path),
             "--allow-uid", str(os.geteuid()), "--key", str(tmp_path / "unused")], cwd=ROOT,
        )
        processes.append(process)
        return process

    try:
        yield path, start
    finally:
        for process in reversed(processes):
            if process.poll() is None:
                process.terminate()
            try:
                process.wait(timeout=WAIT_TIMEOUT)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=WAIT_TIMEOUT)


def _wait_for_signer(path, process):
    deadline = time.monotonic() + WAIT_TIMEOUT
    while True:
        assert process.poll() is None, f"서명기가 연결 준비 전에 종료됐다. 종료 코드 {process.returncode}"
        if path.is_socket():
            with socket.socket(socket.AF_UNIX) as probe:
                probe.setblocking(False)
                try:
                    probe.connect(str(path))
                    return
                except (FileNotFoundError, ConnectionRefusedError, BlockingIOError):
                    pass
        remaining = deadline - time.monotonic()
        assert remaining > 0, f"{path}에 {WAIT_TIMEOUT}초 안에 연결할 수 없다."
        time.sleep(min(POLL_INTERVAL, remaining))


@live_p("LIVE-P19")
def test_p19_signer_socket_path_fits_sun_path(signer_process, tmp_path):
    path, _ = signer_process
    assert len(os.fsencode(str(path))) < SUN_PATH_MAX
    assert tmp_path not in path.parents
    with socket.socket(socket.AF_UNIX) as listener:
        listener.bind(str(path))
    path.unlink()


@live_p("LIVE-P19")
def test_p19_signer_recovers_stale_socket_and_preserves_live_listener(signer_process):
    path, start = signer_process
    original = start()
    _wait_for_signer(path, original)
    original.kill()
    original.wait(timeout=WAIT_TIMEOUT)
    assert path.is_socket()

    restarted = start()
    _wait_for_signer(path, restarted)
    duplicate = start()
    assert duplicate.wait(timeout=WAIT_TIMEOUT) != 0
    assert signer_server.request_signature(str(path), {"op": "probe"}) == {"op": "probe"}
    restarted.terminate()
    assert restarted.wait(timeout=WAIT_TIMEOUT) == 0
    assert not path.exists()


@live_p("LIVE-P19")
@pytest.mark.parametrize("kind", ["file", "symlink"])
def test_p19_signer_preserves_non_socket_paths(signer_process, kind):
    path, start = signer_process
    target = path.with_name("target")
    target.write_text("keep")
    if kind == "symlink":
        path.symlink_to(target)
    else:
        path.write_text("keep")

    assert start().wait(timeout=WAIT_TIMEOUT) != 0
    assert path.is_symlink() == (kind == "symlink")
    assert path.read_text() == "keep"


@live_p("LIVE-P19")
def test_p19_signer_frame_has_absolute_deadline(monkeypatch):
    elapsed = 0.0

    class TimedReads:
        def settimeout(self, timeout):
            self.timeout = timeout

        def recv(self, size):
            nonlocal elapsed
            duration = signer_server.TIMEOUT * 0.6
            if duration > self.timeout:
                elapsed += self.timeout
                raise TimeoutError
            elapsed += duration
            return next(self.chunks)

    conn = TimedReads()
    conn.chunks = iter((b'{', b'}\n'))
    monkeypatch.setattr(time, "monotonic", lambda: elapsed)
    with pytest.raises(TimeoutError):
        signer_server._receive(conn)
    assert elapsed == pytest.approx(signer_server.TIMEOUT)


@live_p("LIVE-P19")
def test_p19_signer_serves_next_connection_before_incomplete_frame(signer_process):
    path, start = signer_process
    _wait_for_signer(path, start())
    with socket.socket(socket.AF_UNIX) as incomplete, socket.socket(socket.AF_UNIX) as complete:
        incomplete.connect(str(path))
        incomplete.sendall(b'{')
        complete.settimeout(signer_server.TIMEOUT / 2)
        complete.connect(str(path))
        complete.sendall(b'{}\n')
        with complete.makefile("rb") as stream:
            assert json.loads(stream.readline()) == {"result": {}}
