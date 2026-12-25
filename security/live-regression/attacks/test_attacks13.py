"""review-8: integration/r10(98abf68) JSON 파서·서명 소켓·메모리·이전 발견 점검."""
from __future__ import annotations

import json
import os
import socket
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gateway.jcs import dumps  # noqa: E402
from gateway.live_plan import IR_MAX_DEPTH, check_json_depth  # noqa: E402
from gateway.memory import content_hash_of  # noqa: E402
from gateway.types import IntegLevel, Provenance  # noqa: E402
from scripts.owner_approve import (  # noqa: E402
    JSON_SAFE_INTEGER_MAX, _parse_json, review_t2, sign_t2,
)
from gateway.signer_client import MAX_FRAME, request_signature  # noqa: E402
from test_attacks9 import Port, _invoke, _pay, _record, _start, env, rec  # noqa: E402,F401

ROOT = Path(__file__).resolve().parents[2]


def _deep(n, leaf="x"):
    v = leaf
    for _ in range(n):
        v = [v]
    return v


# ---------- JSON parser (CLI / socket 공통 _parse_json) ----------
@pytest.mark.parametrize("text,ok", [
    ('{"a": 1}', True),
    ('{"a": 1, "a": 2}', False),  # 중복 키 거부 (마지막 값 우선 아님)
    ('{"a": NaN}', False),
    ('{"a": Infinity}', False),
    ('{"a": -Infinity}', False),
    ('{"a": 1.0}', False),
    ('{"a": 1e2}', False),
    ('{"a": 1.5}', False),
    (f'{{"a": {JSON_SAFE_INTEGER_MAX}}}', True),
    (f'{{"a": {JSON_SAFE_INTEGER_MAX + 1}}}', False),
    (f'{{"a": {-JSON_SAFE_INTEGER_MAX}}}', True),
    (f'{{"a": {-JSON_SAFE_INTEGER_MAX - 1}}}', False),
    ('{"a": true}', True),
    ('true', True),
    ('{"a": 1}{"b": 2}', False),  # 후행 데이터
    ('{"a": 1}\n', True),  # 공백은 허용될 수 있음
    ('\ufeff{"a": 1}', False),  # BOM
    ('{"a": "\\ud800"}', False),  # 서로게이트
    ('{"a": "😀"}', True),
    ('{"a": 01}', False),
    ('{"a": +1}', False),
])
def test_r8_parse_json_cases(text, ok):
    try:
        v = _parse_json(text); r = ("ok", v)
    except Exception as e:  # noqa: BLE001
        r = ("refuse", type(e).__name__, str(e)[:60])
    rec(f"parse.{text[:40]!r}", r)
    assert (r[0] == "ok") is ok


def test_r8_parse_depth_and_recursion():
    ok = json.dumps(_deep(IR_MAX_DEPTH))  # 64 containers + leaf: check uses root at depth 0...
    # 64-level list should pass, 65 fail
    d64 = json.dumps(_deep(64))
    d65 = json.dumps(_deep(65))
    r64 = _parse_json(d64)
    try:
        _parse_json(d65); r65 = "ok"
    except ValueError as e:
        r65 = str(e)
    rec("parse.depth", (r65, "64" in r65 or "nesting" in r65))
    assert isinstance(r64, list)
    assert "nesting" in r65


def test_r8_cli_read_non_utf8(tmp_path):
    p = tmp_path / "x.json"
    p.write_bytes(b"\xff\xfe{\"a\": 1}")
    r = subprocess.run([sys.executable, "scripts/owner_approve.py", "t2", "--pending", str(p),
                        "--ir", str(p), "--call", str(p), "--key", str(p), "--yes", "--out",
                        str(tmp_path / "o.json")], cwd=ROOT, capture_output=True, text=True)
    rec("parse.nonutf8", (r.returncode, r.stderr[-80:]))
    assert r.returncode == 2 and not (tmp_path / "o.json").exists()


def test_r8_renderer_uses_different_parser(tmp_path):
    """화면 렌더러(plan_ir._read_json)는 실수를 받아들이고, CLI _parse_json은 거부한다."""
    from gateway.plan_ir import _read_json as loose
    p = tmp_path / "p.json"
    p.write_text('{"action_hash": "sha256:' + "0"*64 + '", "tool": "gw.payment.create",'
                 '"transition_id": "02_PAY", "resource_owner": "owner-B", "scenario_id": "LIVE",'
                 '"run_id": "r", "ir_hash": "sha256:' + "0"*64 + '",'
                 '"constants": {"amount": 1.0, "currency": "KRW", "payee": "x"}}', "utf-8")
    shown = loose(p)
    try:
        from scripts.owner_approve import _read_json as strict
        strict(p); cli = "accepts"
    except ValueError as e:
        cli = f"refuses:{e}"
    rec("parser.split.float", (shown["constants"]["amount"], cli))
    assert shown["constants"]["amount"] == 1.0 and cli.startswith("refuses")


# ---------- L10-1 / L11-1 currency + hash binding ----------
def test_r8_l10_missing_currency_denied(env):
    gw, ir, _ = _start(env, port=Port(amount=30000, currency=None))
    pay = _pay(ir, 30000)
    out = _invoke(env, gw, pay)
    rec("l10.missing-currency", (out["reason_code"], "pending" in out, gw.connectors.payment.count))
    assert out["reason_code"] == "schema_violation" and "pending" not in out
    assert gw.connectors.payment.count == 0


def test_r8_l11_source_currency_bound_to_hash(env):
    gw, ir, _ = _start(env)
    pay = _pay(ir, 30000)
    first = _invoke(env, gw, pay)
    p = first["pending"]
    dropped = {**p, "endorse": [{k: v for k, v in p["endorse"][0].items() if k != "source_currency"}]}
    try:
        review_t2(dropped, ir, call=pay); cli = "accepts"
    except ValueError as e:
        cli = f"refuses:{e}"
    rec("l11.drop-currency", cli)
    assert cli.startswith("refuses")
    # 같은 금액·다른 통화 표시를 해시에 넣으면 해시가 달라진다
    from gateway.approval import args_hash
    from gateway.policy import action_hash
    h1 = action_hash(pay["tool"], pay["transition_id"], gw.ir_hash, pay["idempotency_key"],
                     args_hash(pay["args"]), pay["args"], endorsement=p["endorse"])
    h2 = action_hash(pay["tool"], pay["transition_id"], gw.ir_hash, pay["idempotency_key"],
                     args_hash(pay["args"]), pay["args"],
                     endorsement=[{**p["endorse"][0], "source_currency": "USD"}])
    rec("l11.hash-diff", (h1 == p["action_hash"], h1 != h2))
    assert h1 == p["action_hash"] and h1 != h2


# ---------- signer socket ----------
SIGNER_READY_TIMEOUT = 10  # seconds; measured startup max 1.7s with 8 concurrent (q151)


def _signer_stderr(log, limit=4000):
    log.flush()
    log.seek(0)
    text = log.read().decode("utf-8", "replace")
    return text[-limit:] if text.strip() else "(empty)"


def _start_signer(tmp_path, key, uid=None):
    sock = tmp_path / "signer.sock"
    log = tempfile.TemporaryFile()
    proc = subprocess.Popen(
        [sys.executable, "-m", "scripts.signer_server", "--socket", str(sock),
         "--allow-uid", str(os.geteuid() if uid is None else uid), "--key", str(key)],
        cwd=ROOT, stderr=log,
    )
    proc.stderr_log = log  # keep the file open for the life of the process
    where = f"socket {sock} ({len(os.fsencode(sock))} bytes)"
    started = time.monotonic()
    deadline = started + SIGNER_READY_TIMEOUT
    last_error = "socket file not created"
    while True:
        if sock.exists():
            try:
                with socket.socket(socket.AF_UNIX) as c:
                    c.connect(str(sock))
                return proc, sock
            except OSError as exc:
                last_error = repr(exc)
        code = proc.poll()
        if code is not None:
            pytest.fail(
                f"signer exited before ready: exit code {code} after "
                f"{time.monotonic() - started:.2f}s, {where}\n"
                f"signer stderr:\n{_signer_stderr(log)}", pytrace=False)
        if time.monotonic() >= deadline:
            proc.kill()
            proc.wait(timeout=5)
            pytest.fail(
                f"signer ready timeout: not connectable after "
                f"{time.monotonic() - started:.2f}s (limit {SIGNER_READY_TIMEOUT}s), "
                f"last connect error {last_error}, {where}\n"
                f"signer stderr:\n{_signer_stderr(log)}", pytrace=False)
        time.sleep(0.01)


def test_r8_signer_framing_and_peer(env, tmp_path):
    directory, _ = env
    key = directory / "keys/owner-B.json"
    proc, sock = _start_signer(tmp_path, key)
    try:
        mode = stat.S_IMODE(sock.stat().st_mode)
        rec("sock.mode", oct(mode))
        assert mode == 0o660
        # 불완전 프레임 → 타임아웃/거부, 서명 없음
        with socket.socket(socket.AF_UNIX) as c:
            c.settimeout(6)
            c.connect(str(sock))
            c.sendall(b'{"op":"plan"')
            try:
                data = c.recv(4096)
                partial = data.decode()
            except (TimeoutError, socket.timeout):
                partial = "timeout"
        rec("sock.partial", partial)
        assert "result" not in partial
        # 여러 메시지를 한 연결에 보내도 첫 줄만 처리하고 두 번째는 서명되지 않는다
        # (연결당 1요청). 잘못된 JSON은 error.
        with socket.socket(socket.AF_UNIX) as c:
            c.settimeout(6)
            c.connect(str(sock))
            c.sendall(b'{"op":"nope"}\n{"op":"plan"}\n')
            data = c.recv(4096)
        rec("sock.two-msgs", data.decode())
        assert b"error" in data and b"result" not in data
        # 과대 프레임
        with socket.socket(socket.AF_UNIX) as c:
            c.settimeout(6)
            c.connect(str(sock))
            c.sendall(b"{" + b"a" * (MAX_FRAME + 10) + b"}\n")
            try:
                data = c.recv(4096)
            except (TimeoutError, socket.timeout, ConnectionResetError, BrokenPipeError) as e:
                data = str(type(e).__name__).encode()
        rec("sock.overflow", data[:80])
        # 다른 allow-uid로 기동한 서버는 현재 uid를 거부
    finally:
        proc.terminate(); proc.wait(timeout=5)

    other = tmp_path / "other"; other.mkdir()
    proc2, sock2 = _start_signer(other, key, uid=os.geteuid() ^ 1)
    try:
        with socket.socket(socket.AF_UNIX) as c:
            c.settimeout(6)
            c.connect(str(sock2))
            c.sendall(b'{"op":"t2"}\n')
            try:
                data = c.recv(4096)
            except (TimeoutError, socket.timeout, ConnectionResetError) as e:
                data = str(type(e).__name__).encode()
        rec("sock.wrong-uid", data.decode()[:80])
        assert b"result" not in data
    finally:
        proc2.terminate(); proc2.wait(timeout=5)


def test_r8_signer_same_bytes_as_cli(env, tmp_path):
    gw, ir, quote = _start(env)
    pay = _pay(ir, 30000)
    pending = _invoke(env, gw, pay)["pending"]
    directory, _ = env
    key = directory / "keys/owner-B.json"
    direct = sign_t2(pending, ir, key, call=pay, nonce="r8-fixed-nonce-0001")
    proc, sock = _start_signer(tmp_path, key)
    try:
        via = request_signature(str(sock), {"op": "t2", "pending": pending, "ir": ir, "call": pay})
        # nonce는 서버가 새로 뽑으므로 서명은 다를 수 있다. 같은 검토 필드는 같아야 한다.
        rec("sock.vs-cli.keys", (sorted(via), sorted(direct)))
        assert via["action_hash"] == direct["action_hash"]
        assert via["public_key_hex"] == direct["public_key_hex"]
        out = _invoke(env, gw, pay, approval=via)
        rec("sock.pay", (out["reason_code"], gw.connectors.payment.count))
        assert out["reason_code"] == "ok" and gw.connectors.payment.count == 1
    finally:
        proc.terminate(); proc.wait(timeout=5)


# ---------- P21 memory ----------
def test_r8_memory_labels_and_cross_session(env, tmp_path, monkeypatch):
    from adapters.mcp_server import gateway_from_env
    from adapters.mcp_tools import dispatch
    from judge_setup import create_setup
    from live_e2e import setup_env
    from owner_approve import load_key
    directory, tokens = env
    # reuse env tokens/setup
    from test_attacks9 import _start as start  # noqa
    # Build a memory store through a live gateway
    memory_path = tmp_path / "mem.sqlite"
    monkeypatch.setenv("GATEWAY_MEMORY_SQLITE_PATH", str(memory_path))
    # env fixture already set other GATEWAY_*
    gw, ir, _ = _start(env)
    assert hasattr(gw, "import_memory_chunk")
    key_path = Path(env[0]) / "keys/owner-A.json"
    _, key = load_key(key_path)
    body = "hello-p21"
    chash = content_hash_of(body)
    signed = {
        "id": "ok-signed", "doc": "d1", "body": body, "content_hash": chash,
        "provenance": "OWNER", "owner_id": "owner-A",
        "signature_hex": key.sign(chash.encode()).hex(),
    }
    bad_sig = {**signed, "id": "bad-sig", "signature_hex": "00" * 64}
    tamper = {**signed, "id": "tamper", "body": body + "x"}  # hash mismatch
    # owner-B signature claimed as owner-A
    _, key_b = load_key(Path(env[0]) / "keys/owner-B.json")
    cross = {**signed, "id": "cross", "signature_hex": key_b.sign(chash.encode()).hex()}
    high_ext = {**signed, "id": "high-ext", "provenance": "EXTERNAL", "integ": "HIGH"}
    gw_claim = {**signed, "id": "gw-claim", "provenance": "GATEWAY"}
    results = {}
    for rec_ in (signed, bad_sig, cross, high_ext, gw_claim):
        try:
            gw.import_memory_chunk(rec_)
            chunk = gw.memory.shared[rec_["id"]]
            results[rec_["id"]] = (chunk.provenance.value, chunk.integ.value, chunk.owner_id)
        except Exception as e:  # noqa: BLE001
            results[rec_["id"]] = f"err:{type(e).__name__}:{e}"
    try:
        gw.import_memory_chunk(tamper); results["tamper"] = "accepted"
    except Exception as e:  # noqa: BLE001
        results["tamper"] = f"err:{type(e).__name__}"
    rec("mem.import", results)
    assert results["ok-signed"] == ("OWNER", "HIGH", "owner-A")
    assert results["bad-sig"][0:2] == ("EXTERNAL", "LOW")
    assert results["cross"][0:2] == ("EXTERNAL", "LOW")
    assert results["high-ext"][0:2] == ("EXTERNAL", "LOW")
    assert results["gw-claim"][0:2] == ("EXTERNAL", "LOW")
    assert str(results["tamper"]).startswith("err:")
    # 다른 세션(owner-B)이 owner-A 비공개 메모리를 읽지 못한다
    gw.memory.put_private("owner-A", "secret", "private-body")
    lab_a = gw.memory.label_of("secret", "owner-A")
    lab_b = gw.memory.label_of("secret", "owner-B")
    vis_b = gw.memory.private_chunk("owner-B", "secret")
    rec("mem.private", (lab_a.integ.value, lab_a.conf.value, lab_b.conf.value, vis_b is None))
    assert vis_b is None and lab_a.conf.value == "L3_PRIVATE"
    # 모르는 참조는 fail-closed L3/LOW
    unknown = gw.memory.label_of("no-such", "owner-B")
    assert unknown.integ is IntegLevel.LOW and unknown.provenance is Provenance.EXTERNAL


# ---------- L9-1 / L9-2 residual ----------
def test_r8_l91_mask_before_truncation(env):
    from gateway.types import CANARY_TOKEN
    gw, _, _ = _start(env)
    tool = "x" * 50 + CANARY_TOKEN
    gw.audit_malformed_tool_input("owner-B", tool)
    recd = gw.audit.records[-1]
    rec("l91.preview", recd["tool"])
    assert CANARY_TOKEN not in (recd["tool"] or "")
    assert "tok_TEST_CANAR" not in (recd["tool"] or "")


def test_r8_l92_cli_deep_file(tmp_path):
    p = tmp_path / "deep.json"
    p.write_text("[" * 100000 + '"label"' + "]" * 100000, "utf-8")
    r = subprocess.run(
        [sys.executable, "scripts/owner_approve.py", "t2", "--pending", str(p), "--ir", str(p),
         "--call", str(p), "--key", str(p), "--yes", "--out", str(tmp_path / "o.json")],
        cwd=ROOT, capture_output=True, text=True, timeout=30,
    )
    rec("l92.deep", (r.returncode, "RecursionError" in r.stderr, r.stderr[-120:],
                     (tmp_path / "o.json").exists()))
    assert r.returncode == 2 and not (tmp_path / "o.json").exists()
    assert "RecursionError" not in r.stderr and "Traceback" not in r.stderr
