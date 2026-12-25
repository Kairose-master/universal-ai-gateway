import errno
import os
from pathlib import Path
import socket
import subprocess
import sys

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "startup_check.py"
AUDITED_RUN = """
import atexit
import runpy
import sys

script, expected_port = sys.argv[1:]
binds = []

def audit(event, args):
    if event in {
        "socket.connect", "socket.getaddrinfo", "socket.gethostbyname",
        "socket.gethostbyname_ex", "socket.gethostbyaddr", "socket.getnameinfo",
        "socket.sendto", "socket.sendmsg",
    }:
        print(f"unexpected network operation: {event}", file=sys.stderr)
        raise AssertionError(event)
    if event == "socket.bind":
        binds.append(args[1])
        if args[1] != ("127.0.0.1", int(expected_port)):
            print(f"unexpected bind: {args[1]}", file=sys.stderr)
            raise AssertionError(args[1])

def report_binds():
    print(f"bind attempts: {binds}", file=sys.stderr)

sys.addaudithook(audit)
atexit.register(report_binds)
runpy.run_path(script, run_name="__main__")
"""


def run_startup_check(tmp_path, port):
    return subprocess.run(
        [sys.executable, "-B", "-c", AUDITED_RUN, str(SCRIPT), str(port)],
        env={
            **os.environ,
            "BUILDER_PORT": str(port),
            "GATEWAY_SQLITE_PATH": str(tmp_path / "gateway.sqlite3"),
        },
        capture_output=True,
        text=True,
        timeout=30,
    )


@pytest.mark.parametrize(
    ("occupied", "expected_code"),
    [(False, 0), (True, 1)],
    ids=["Q401-01-free-port", "Q401-02-occupied-port"],
)
def test_startup_loopback_bind_only_and_zero_external_connections(
    tmp_path, occupied, expected_code
):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
        if occupied:
            reservation.listen()
        else:
            reservation.close()

        result = run_startup_check(tmp_path, port)

    assert result.returncode == expected_code, (result.stdout, result.stderr)
    assert result.stderr == f"bind attempts: [('127.0.0.1', {port})]\n"
    *prerequisites, port_check = result.stdout.splitlines()
    assert prerequisites == ["OK python", "OK imports", "OK data_directory"]
    if occupied:
        assert port_check.startswith(f"FAIL port: 127.0.0.1:{port}: ")
    else:
        assert port_check == "OK port"
    assert list(tmp_path.iterdir()) == []


def test_startup_rejects_active_listener_with_reuseaddr(tmp_path):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        port = listener.getsockname()[1]

        result = run_startup_check(tmp_path, port)

    assert result.returncode == 1, (result.stdout, result.stderr)
    assert result.stdout.splitlines()[-1].startswith(f"FAIL port: 127.0.0.1:{port}: ")


def test_startup_accepts_port_in_time_wait(tmp_path):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client:
        client.settimeout(5)
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            listener.settimeout(5)
            address = listener.getsockname()
            client.connect(address)
            connection, _ = listener.accept()
            connection.close()
            assert client.recv(1) == b""

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        with pytest.raises(OSError) as error:
            probe.bind(address)
        assert error.value.errno == errno.EADDRINUSE

    result = run_startup_check(tmp_path, address[1])

    assert result.returncode == 0, (result.stdout, result.stderr)
    assert result.stdout.splitlines()[-1] == "OK port"
