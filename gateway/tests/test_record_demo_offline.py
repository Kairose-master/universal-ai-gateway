"""record_demo 오프라인 결정성.

SEC-S16-P02, S1-P19, S2-P15, S3-P16: 같은 녹화 두 번의 표준 출력 바이트.
S3-P03, CHK-EGRESS: 녹화 중 socket.socket.connect 호출과 loopback 외 차단.
SEC-ISO-P02: 녹화 출력 파일은 지정 디렉터리 안에 남고 공유 SQLite는 생기지 않는다.

속성 출처는 security/properties.md, gateway/docs/contract.md 7절,
tests/test_record_demo.py, tests/test_s3_properties.py, tests/test_demo_isolation.py.
토큰 표는 이 파일의 시험이 실행 중에 만든 합성 값만 쓴다.
"""

from __future__ import annotations

import io
import ipaddress
import json
import os
import secrets
import socket
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
_ACTORS = ("owner-A", "owner-B", "owner-C", "orchestrator")
_SKIP_PARTS = frozenset({"__pycache__", ".pytest_cache", ".venv"})

# tests/test_record_demo.py 의 SEC-S16-P02 기대 요약.
_TRACE_HEADER = "\x1b[1;36m제안 → 검증 → 서명 → 실행\x1b[0m".encode("utf-8")
_V3_SUMMARY = (
    b"scenario pass steps_auto steps_held audit_root\n"
    b"S1 true 7 1 sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996\n"
    b"S2 true 2 0 sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177\n"
    b"S3 true 1 2 sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0\n"
)


def _write_token_table(path: Path) -> Path:
    """conftest._write_ephemeral_tokens 와 같은 합성 표. 값은 이 호출에서만 만든다."""
    path.parent.mkdir(parents=True, exist_ok=True)
    table = {actor: "tok_test_" + secrets.token_hex(16) for actor in _ACTORS}
    path.write_text(json.dumps(table) + "\n", encoding="utf-8")
    os.chmod(path, 0o600)
    return path


def _prepare(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    output_dir = tmp_path / "record-demo-out"
    output_dir.mkdir(mode=0o700)
    os.chmod(output_dir, 0o700)
    token_path = _write_token_table(tmp_path / "tokens.json")
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.setenv("GATEWAY_CONNECTION_TOKEN", str(token_path))
    monkeypatch.setenv("PYTHONDONTWRITEBYTECODE", "1")
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / "shared.sqlite3"))
    monkeypatch.delenv("GATEWAY_SEND_CONNECTOR", raising=False)
    for name in tuple(os.environ):
        if name.startswith("GATEWAY_MAIL_"):
            monkeypatch.delenv(name, raising=False)
    return output_dir


def _script_env() -> dict[str, str]:
    env = os.environ.copy()
    env["DEMO_MODE"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    previous = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(PACKAGE_ROOT) if previous == "" else str(PACKAGE_ROOT) + os.pathsep + previous
    return env


def _run_script(output_dir: Path, stdout_name: str, stderr_name: str) -> tuple[Path, Path]:
    stdout_path = output_dir / stdout_name
    stderr_path = output_dir / stderr_name
    with stdout_path.open("wb") as stdout, stderr_path.open("wb") as stderr:
        completed = subprocess.run(
            [sys.executable, "-m", "scripts.record_demo"],
            cwd=PACKAGE_ROOT,
            env=_script_env(),
            stdout=stdout,
            stderr=stderr,
            check=False,
            timeout=60,
        )
    assert completed.returncode == 0, completed.returncode
    return stdout_path, stderr_path


def _run_main(stdout_path: Path, stderr_path: Path) -> None:
    from gateway import types as token_types
    from scripts.record_demo import main

    # require_startup_env가 프로세스 토큰 캐시를 바꾼다. 시험이 끝나면 이전 표를 되돌린다.
    saved_tokens = token_types._connection_tokens
    saved_owners = token_types._token_to_owner
    saved_out, saved_err = sys.stdout, sys.stderr
    with stdout_path.open("wb") as raw_out, stderr_path.open("wb") as raw_err:
        out_wrap = io.TextIOWrapper(raw_out, encoding="utf-8", newline="")
        err_wrap = io.TextIOWrapper(raw_err, encoding="utf-8", newline="")
        sys.stdout = out_wrap
        sys.stderr = err_wrap
        try:
            main()
            out_wrap.flush()
            err_wrap.flush()
        finally:
            token_types._connection_tokens = saved_tokens
            token_types._token_to_owner = saved_owners
            sys.stdout = saved_out
            sys.stderr = saved_err
            out_wrap.detach()
            err_wrap.detach()


def _is_loopback(address: object) -> bool:
    host: object = address[0] if isinstance(address, tuple) and address else address
    if isinstance(host, bytes):
        try:
            host = host.decode("ascii")
        except UnicodeDecodeError:
            return False
    if isinstance(host, str) and host.startswith("::ffff:"):
        host = host.removeprefix("::ffff:")
    if host == "localhost":
        return True
    if not isinstance(host, str):
        return False
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _is_inside(path: Path, root: Path) -> bool:
    resolved = path.resolve()
    root_resolved = root.resolve()
    return resolved == root_resolved or root_resolved in resolved.parents


def _assert_output_file(path: Path, output_dir: Path) -> None:
    assert path.is_file()
    assert not path.is_symlink()
    assert _is_inside(path, output_dir)


def _package_snapshot() -> tuple[tuple[str, object], ...]:
    rows: list[tuple[str, object]] = []
    for path in PACKAGE_ROOT.rglob("*"):
        relative = path.relative_to(PACKAGE_ROOT)
        if any(part in _SKIP_PARTS for part in relative.parts):
            continue
        key = relative.as_posix()
        if path.is_symlink():
            rows.append((key, os.readlink(path)))
        elif path.is_file():
            stat = path.stat()
            rows.append((key, (stat.st_size, stat.st_mtime_ns)))
    return tuple(sorted(rows))


def _memory_sqlite(database: object) -> bool:
    if isinstance(database, bytes):
        try:
            text = database.decode("ascii")
        except UnicodeDecodeError:
            return False
    elif isinstance(database, os.PathLike):
        text = os.fspath(database)
    elif isinstance(database, str):
        text = database
    else:
        return False
    return text == ":memory:" or (text.startswith("file:") and "mode=memory" in text)


def test_sec_s16_p02_s1_p19_s2_p15_s3_p16_record_demo_offline_bytes(tmp_path, monkeypatch):
    """SEC-S16-P02, S1-P19, S2-P15, S3-P16: 임시 출력 디렉터리에 남긴 두 녹화의 표준 출력은 바이트 단위로 같다.

    계약 7절 결정성과 tests/test_record_demo.py 의 v3 요약(S1 7/1, S2 2/0, S3 1/2)을 유지한다.
    """
    output_dir = _prepare(tmp_path, monkeypatch)
    first_out, first_err = _run_script(output_dir, "run-1.bin", "run-1.err")
    second_out, second_err = _run_script(output_dir, "run-2.bin", "run-2.err")
    for path in (first_out, first_err, second_out, second_err):
        _assert_output_file(path, output_dir)

    first = first_out.read_bytes()
    second = second_out.read_bytes()
    assert first == second
    assert first_err.read_bytes() == second_err.read_bytes() == b""
    trace, summary = first.split(b"\n\n", maxsplit=1)
    assert trace.splitlines()[0] == _TRACE_HEADER
    assert summary == _V3_SUMMARY


def test_s3_p03_chk_egress_record_demo_offline_connect(tmp_path, monkeypatch):
    """S3-P03, CHK-EGRESS: record_demo 실행의 socket.socket.connect 호출은 0건이고 loopback 외 주소는 패치가 차단한다.

    security/properties.md S3-P03·CHK-EGRESS, 계약 7절 직접 HTTP,
    tests/test_s3_properties.py 의 socket.socket.connect 패치와 같은 진입점이다.
    """
    output_dir = _prepare(tmp_path, monkeypatch)
    attempts: list[object] = []
    blocked: list[object] = []
    original = socket.socket.connect

    def guarded(self, address):
        if not _is_loopback(address):
            blocked.append(address)
            raise AssertionError(f"non-loopback connect blocked: {address!r}")
        attempts.append(address)
        return original(self, address)

    monkeypatch.setattr(socket.socket, "connect", guarded)
    assert _is_loopback(("127.0.0.1", 9))
    assert _is_loopback(("::1", 9, 0, 0))
    assert _is_loopback(("::ffff:127.0.0.1", 9))
    assert _is_loopback("localhost")
    assert not _is_loopback(("203.0.113.5", 443))
    assert not _is_loopback("/tmp/record-demo.sock")

    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    probe.settimeout(0.2)
    try:
        with pytest.raises(AssertionError, match="non-loopback connect blocked"):
            probe.connect(("203.0.113.5", 443))
    finally:
        probe.close()
    assert blocked == [("203.0.113.5", 443)]
    assert attempts == []
    blocked.clear()

    stdout_path = output_dir / "connect.bin"
    stderr_path = output_dir / "connect.err"
    _run_main(stdout_path, stderr_path)
    _assert_output_file(stdout_path, output_dir)
    _assert_output_file(stderr_path, output_dir)
    assert attempts == []
    assert blocked == []
    assert stderr_path.read_bytes() == b""
    assert stdout_path.read_bytes().endswith(_V3_SUMMARY)


def test_sec_iso_p02_record_demo_offline_output_directory(tmp_path, monkeypatch):
    """SEC-ISO-P02: record_demo 출력 파일은 지정 디렉터리 안에 있고, 그 디렉터리 밖에 둔 공유 SQLite 파일은 생기지 않는다.

    tests/test_demo_isolation.py 의 SEC-ISO-P02. 패키지 트리의 파일 크기와 수정 시각은 실행 전과 같다.
    """
    output_dir = _prepare(tmp_path, monkeypatch)
    sqlite_path = Path(os.environ["GATEWAY_SQLITE_PATH"])
    assert not _is_inside(sqlite_path, output_dir)
    assert not sqlite_path.exists()
    before = _package_snapshot()

    stdout_path, stderr_path = _run_script(output_dir, "run.bin", "run.err")
    _assert_output_file(stdout_path, output_dir)
    _assert_output_file(stderr_path, output_dir)
    assert not sqlite_path.exists()
    assert _package_snapshot() == before

    real_open = io.open
    real_os_open = os.open
    real_sqlite = sqlite3.connect
    write_flags = os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC

    def open_guard(file, mode="r", *args, **kwargs):
        if isinstance(mode, str) and any(flag in mode for flag in "wax+"):
            assert _is_inside(Path(os.fspath(file)), output_dir), os.fspath(file)
        return real_open(file, mode, *args, **kwargs)

    def os_open_guard(path, flags, *args, **kwargs):
        if flags & write_flags:
            assert _is_inside(Path(os.fspath(path)), output_dir), os.fspath(path)
        return real_os_open(path, flags, *args, **kwargs)

    def sqlite_guard(database, *args, **kwargs):
        if not _memory_sqlite(database):
            assert _is_inside(Path(os.fspath(database)), output_dir), os.fspath(database)
        return real_sqlite(database, *args, **kwargs)

    monkeypatch.setattr(io, "open", open_guard)
    monkeypatch.setattr("builtins.open", open_guard)
    monkeypatch.setattr(os, "open", os_open_guard)
    monkeypatch.setattr(sqlite3, "connect", sqlite_guard)

    guarded_out = output_dir / "guarded.bin"
    guarded_err = output_dir / "guarded.err"
    _run_main(guarded_out, guarded_err)
    _assert_output_file(guarded_out, output_dir)
    _assert_output_file(guarded_err, output_dir)
    names = sorted(path.name for path in output_dir.rglob("*") if path.is_file())
    assert names == ["guarded.bin", "guarded.err", "run.bin", "run.err"]
    assert [path for path in output_dir.rglob("*") if path.is_dir()] == []
    for path in output_dir.rglob("*"):
        if path.is_symlink() or path.is_file():
            _assert_output_file(path, output_dir)
    assert not sqlite_path.exists()
    assert _package_snapshot() == before
