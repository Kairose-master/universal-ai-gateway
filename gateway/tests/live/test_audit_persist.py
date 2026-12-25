"""C6 audit persistence properties."""

import os
import socket
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from adapters.mcp_tools import dispatch
from gateway.audit import AuditLog
from gateway.audit_file import AuditFile, read_audit
from gateway.demo import S1_IR, S1_SIG
from gateway.enforce import Gateway
from gateway.jcs import dumps, loads_line
from gateway.types import DEMO_TOKENS
from scripts import signer_server
from tests.live.test_generic_path_p0 import live_p

pytestmark = pytest.mark.skipif(not hasattr(socket, "SO_PEERCRED"), reason="Linux P19 audit sink")
GATEWAY_ROOT = Path(__file__).resolve().parents[2]


def configure(monkeypatch, tmp_path, every=100):
    key = Ed25519PrivateKey.generate()
    path = tmp_path / "audit.jsonl"
    sock = tmp_path / "signer.sock"
    public_hex = key.public_key().public_bytes_raw().hex()
    monkeypatch.setenv("GATEWAY_AUDIT_PATH", str(path))
    monkeypatch.setenv("GATEWAY_AUDIT_SIGNER_SOCKET", str(sock))
    monkeypatch.setenv("GATEWAY_AUDIT_PUBLIC_KEY_HEX", public_hex)
    monkeypatch.setenv("GATEWAY_AUDIT_CHECKPOINT_EVERY", str(every))
    monkeypatch.delenv("GATEWAY_AUDIT_FAIL_CLOSED", raising=False)
    return key, path, sock, public_hex


def verify(path, public_hex, root, every=100):
    args = [sys.executable, "-m", "scripts.replay_audit_root", "verify", str(path),
            "--public-key-hex", public_hex, "--checkpoint-every", str(every), "--expected-root", root]
    return subprocess.run(args, cwd=GATEWAY_ROOT, capture_output=True, text=True, timeout=10)


@live_p("LIVE-P67")
def test_live_p67_restart_restores_records_root_and_next_sequence(monkeypatch, tmp_path):
    _, path, _, public = configure(monkeypatch, tmp_path)
    gw = Gateway("S1", demo_mode=True, sqlite_path=tmp_path / "first.sqlite")
    token = DEMO_TOKENS["owner-A"]
    gw.call(token, "gw.calendar.availability")
    root = gw.audit.audit_root
    assert path.read_bytes() == dumps(gw.audit.records[0]) + b"\n"
    replay = verify(path, public, root=root)
    assert (replay.returncode, replay.stdout.strip()) == (0, root)

    restarted_process = subprocess.run(
        [sys.executable, "-c",
         "import sys; from gateway.enforce import Gateway; "
         "print(Gateway('S1', demo_mode=True, sqlite_path=sys.argv[1]).audit.audit_root)",
         str(tmp_path / "second.sqlite")],
        cwd=GATEWAY_ROOT, check=True, capture_output=True, text=True, timeout=10,
    )
    assert restarted_process.stdout.strip() == root
    restarted = Gateway("S1", demo_mode=True, sqlite_path=tmp_path / "second.sqlite")
    assert restarted.audit.audit_root == root
    record = restarted.call(token, "gw.calendar.availability").record
    assert (record["seq"], record["prev_hash"]) == (1, root)
    assert verify(path, public, restarted.audit.audit_root).stdout.strip() == restarted.audit.audit_root


@live_p("LIVE-P68")
def test_live_p68_offline_rejects_changed_chain(monkeypatch, tmp_path):
    for change in ("modify", "modify_last", "delete", "reorder", "tail"):
        case = tmp_path / change
        case.mkdir()
        _, path, _, public = configure(monkeypatch, case)
        log = AuditLog("LIVE", 42, sink=AuditFile.from_env())
        for tool in ("one", "two", "three"):
            log.append(tool=tool)
        first, middle, last = path.read_bytes().splitlines(keepends=True)
        lines = {"modify": first + middle.replace(b'"two"', b'"six"') + last,
                 "modify_last": first + middle + last.replace(b'"three"', b'"seven"'),
                 "delete": first + last, "reorder": middle + first + last,
                 "tail": first + middle}
        path.write_bytes(lines[change])
        assert verify(path, public, log.audit_root).returncode == 1, change


@live_p("LIVE-P69")
def test_live_p69_checkpoint_uses_p19_and_rejects_forgery(monkeypatch, tmp_path):
    key, path, sock, public = configure(monkeypatch, tmp_path, every=2)
    monkeypatch.setattr(signer_server, "load_key", lambda _: ("owner-A", key))
    log = AuditLog("LIVE", 42, sink=AuditFile.from_env())

    with pytest.raises(ValueError, match="invalid audit signer operation"):
        signer_server._sign({"op": "t2", "pending": {}, "ir": {}, "call": {}},
                            tmp_path / "unused", audit_only=True)
    with pytest.raises(ValueError, match="invalid signer operation"):
        signer_server._sign({"op": "audit_checkpoint", "root": "sha256:" + "0" * 64, "count": 2},
                            tmp_path / "unused")

    def sign_once(listener):
        peer, _ = listener.accept()
        with peer:
            signer_server._serve_connection(peer, tmp_path / "unused", os.geteuid(), audit_only=True)

    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as listener:
        listener.bind(str(sock))
        listener.listen()
        listener.settimeout(10)
        with ThreadPoolExecutor(max_workers=1) as pool:
            result = pool.submit(sign_once, listener)
            log.append(tool="one")
            log.append(tool="two")
            result.result(timeout=10)

    with path.open("rb") as stream:
        assert read_audit(stream, 2, key.public_key()) == (log.records, log.audit_root)
    assert verify(path, public, log.audit_root, every=2).stdout.strip() == log.audit_root
    first, second, checkpoint = path.read_bytes().splitlines(keepends=True)
    row = loads_line(checkpoint)
    row["signature_hex"] = (b"\0" * 64).hex()
    path.write_bytes(first + second + dumps(row) + b"\n")
    assert verify(path, public, log.audit_root, every=2).returncode == 1
    path.write_bytes(first + second)
    assert verify(path, public, log.audit_root, every=2).returncode == 1


@live_p("LIVE-P69")
def test_live_p69_write_failure_policy_precedes_effect(monkeypatch, tmp_path):
    _, path, _, _ = configure(monkeypatch, tmp_path)
    monkeypatch.setenv("GATEWAY_AUDIT_FAIL_CLOSED", "false")
    gw = Gateway("S1", demo_mode=True, sqlite_path=tmp_path / "live.sqlite")
    gw.load_calendar()
    token = DEMO_TOKENS["owner-A"]
    assert gw.load_plan(token, S1_IR, S1_SIG).reason.value == "ok"
    before = gw.marking, gw.audit.audit_root
    persisted = path.read_bytes()

    def fail_sync(_):
        raise OSError("simulated disk failure")

    monkeypatch.setattr("gateway.audit_file.os.fsync", fail_sync)
    out = dispatch(gw, token, "gw.calendar.availability", {"transition_id": "QA"})
    assert path.read_bytes() == persisted
    assert (out["decision"], out["reason_code"]) == ("deny", "audit_sink_failed")
    assert (gw.marking, gw.audit.audit_root) == before
    assert not gw.availability
