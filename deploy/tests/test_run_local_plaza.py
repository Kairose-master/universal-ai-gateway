"""(속성 ID 없음) LIVE-P596에 연결된 로컬 광장 기동을 확인한다."""

import json
import os
import shlex
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import ProxyHandler, build_opener

from deploy.local_support import ACTORS

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "deploy" / "run_local.sh"
USAGE = b"usage: deploy/run_local.sh [plaza] [--port PORT]\n"
INSPECT = (
    "import json,os,stat; from pathlib import Path; "
    "p=Path(os.environ['GATEWAY_CONNECTION_TOKEN']); "
    "mode=stat.S_IMODE(p.stat().st_mode); "
    "keys=','.join(sorted(json.loads(p.read_text(encoding='utf-8')))); "
    "open(os.environ['Q748_MARKER'],'a',encoding='utf-8').write("
    "'token_mode:%04o\\ntoken_actors:%s\\n' % (mode, keys))"
)


def _env(**extra):
    env = {
        "PATH": os.environ["PATH"],
        "HOME": os.environ.get("HOME", "/tmp"),
        "LANG": "C.UTF-8",
        "PYTHON": sys.executable,
        "PYTHONPATH": f"{ROOT / 'gateway'}{os.pathsep}{ROOT}",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUNBUFFERED": "1",
    }
    env.update(extra)
    return env


def _run(args, env, timeout=10):
    return subprocess.run(
        ["bash", str(SCRIPT), *args],
        cwd=ROOT,
        env=env,
        capture_output=True,
        timeout=timeout,
    )


def _free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _children(pid):
    path = Path(f"/proc/{pid}/task/{pid}/children")
    if not path.exists():
        return []
    kids = [int(item) for item in path.read_text(encoding="utf-8").split()]
    nested = []
    for kid in kids:
        nested.extend(_children(kid))
    return kids + nested


def _child_env(pid):
    for kid in _children(pid):
        try:
            raw = Path(f"/proc/{kid}/environ").read_bytes()
        except OSError:
            continue
        env = {}
        for item in raw.split(b"\0"):
            if b"=" in item:
                key, value = item.split(b"=", 1)
                env[key.decode()] = value.decode(errors="replace")
        token = env.get("GATEWAY_CONNECTION_TOKEN")
        if token and Path(token).is_file():
            return env
    return None


def _assert_secrets_absent(blob, values):
    present = [len(value) for value in values if value and value.encode() in blob]
    assert present == []


def _stop(proc):
    if proc.poll() is not None:
        return
    kids = _children(proc.pid)
    proc.send_signal(signal.SIGTERM)
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        proc.kill()
        for kid in kids:
            try:
                os.kill(kid, signal.SIGKILL)
            except OSError:
                pass
        proc.wait(timeout=5)


def _write_stub(path, marker, code):
    path.write_text(
        "#!/bin/sh\n"
        "set -eu\n"
        "if [ \"$1\" = \"-B\" ] && [ \"$2\" = \"-c\" ]; then\n"
        f"  exec {shlex.quote(sys.executable)} \"$@\"\n"
        "fi\n"
        "{\n"
        "  printf '%s\\n' \"argv:$*\"\n"
        "  printf '%s\\n' \"surface:${BUILDER_SURFACE-}\"\n"
        "  printf '%s\\n' \"port:${BUILDER_PORT-}\"\n"
        "  printf '%s\\n' \"scenario:${GATEWAY_SCENARIO-}\"\n"
        "  printf '%s\\n' \"demo:${DEMO_MODE-}\"\n"
        "  printf '%s\\n' \"host:${GATEWAY_MCP_HTTP_HOST-}\"\n"
        "  if [ -n \"${GATEWAY_OWNER_PUBKEYS+x}\" ]; then printf '%s\\n' pubkeys:set; "
        "else printf '%s\\n' pubkeys:unset; fi\n"
        "  if [ -n \"${GATEWAY_EXTERNAL_TOOLS+x}\" ]; then printf '%s\\n' tools:set; "
        "else printf '%s\\n' tools:unset; fi\n"
        "} > " + shlex.quote(str(marker)) + "\n"
        f"{shlex.quote(sys.executable)} -B -c {shlex.quote(INSPECT)}\n"
        f"exit {code}\n",
        encoding="utf-8",
    )
    path.chmod(0o755)


def test_live_p596_usage_and_unknown_mode():
    env = _env()
    unknown = (
        ["nosuch"],
        ["plaza", "extra"],
        ["plaza", "plaza"],
        ["--port", "9"],
        ["plaza", "--port"],
        ["plaza", "--port", "0"],
        ["plaza", "--port", "65536"],
        ["plaza", "--port", "08"],
        ["plaza", "--port", "abc"],
        ["--help", "plaza"],
        ["plaza", "--help"],
        ["-h", "extra"],
    )
    outputs = []
    for args in unknown:
        result = _run(args, env)
        assert result.returncode == 2
        assert result.stdout == USAGE
        assert result.stderr == b""
        outputs.append(result.stdout)
    assert outputs == [USAGE] * len(unknown)
    again = _run(["nosuch"], env)
    assert again.returncode == 2 and again.stdout == USAGE and again.stderr == b""
    for args in (["-h"], ["--help"]):
        result = _run(args, env)
        assert result.returncode == 0
        assert result.stdout == USAGE
        assert result.stderr == b""


def test_live_p596_default_mode_output(tmp_path):
    def launch(marker, **extra):
        stub = tmp_path / f"python-{marker.name}"
        _write_stub(stub, marker, 41)
        env = _env(
            PYTHON=str(stub),
            Q748_MARKER=str(marker),
            GATEWAY_OWNER_PUBKEYS="sentinel-pub",
            GATEWAY_EXTERNAL_TOOLS="sentinel-tools",
            **extra,
        )
        result = _run([], env, timeout=20)
        assert result.returncode == 41
        assert result.stdout == b""
        assert result.stderr == b""
        return marker.read_text(encoding="utf-8")

    first = launch(tmp_path / "default-a.txt")
    second = launch(tmp_path / "default-b.txt")
    assert first == second
    assert first.splitlines() == [
        "argv:-B -m deploy.builder_app",
        "surface:mcp",
        "port:",
        "scenario:S1",
        "demo:1",
        "host:127.0.0.1",
        "pubkeys:unset",
        "tools:unset",
        "token_mode:0600",
        "token_actors:" + ",".join(sorted(ACTORS)),
    ]
    forwarded = launch(
        tmp_path / "forward.txt",
        BUILDER_SURFACE="demo",
        BUILDER_PORT="18080",
        GATEWAY_SCENARIO="S3",
    )
    lines = dict(item.split(":", 1) for item in forwarded.splitlines())
    assert lines["argv"] == "-B -m deploy.builder_app"
    assert lines["surface"] == "demo"
    assert lines["port"] == "18080"
    assert lines["scenario"] == "S3"
    assert lines["token_mode"] == "0600"
    assert lines["token_actors"] == ",".join(sorted(ACTORS))


def test_live_p596_plaza_address_and_tokens(tmp_path):
    port = _free_port()
    other = _free_port()
    env = _env(BUILDER_SURFACE="mcp", BUILDER_PORT=str(other))
    out_path = tmp_path / "stdout.txt"
    err_path = tmp_path / "stderr.txt"
    ready = f"builder-ready mode=demo port={port} endpoints=5"
    address = f"http://127.0.0.1:{port}/plaza/"
    with out_path.open("w", encoding="utf-8") as stdout, err_path.open("w", encoding="utf-8") as stderr:
        proc = subprocess.Popen(
            ["bash", str(SCRIPT), "plaza", "--port", str(port)],
            cwd=ROOT,
            env=env,
            stdout=stdout,
            stderr=stderr,
        )
        try:
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline:
                text = out_path.read_text(encoding="utf-8", errors="replace")
                if ready in text and address in text:
                    break
                assert proc.poll() is None, err_path.read_text(encoding="utf-8", errors="replace")
                time.sleep(0.05)
            else:
                raise AssertionError(err_path.read_text(encoding="utf-8", errors="replace"))
            assert text.splitlines() == [ready, address]
            child = _child_env(proc.pid)
            assert child is not None
            assert child["BUILDER_SURFACE"] == "demo"
            assert child["BUILDER_PORT"] == str(port)
            token_path = Path(child["GATEWAY_CONNECTION_TOKEN"])
            assert (token_path.stat().st_mode & 0o777) == 0o600
            payload = json.loads(token_path.read_text(encoding="utf-8"))
            assert sorted(payload) == sorted(ACTORS)
            opener = build_opener(ProxyHandler({}))
            bodies = []
            for _ in range(2):
                with opener.open(f"http://127.0.0.1:{port}/plaza/api/state", timeout=5) as response:
                    body = response.read()
                    assert response.status == 200
                    assert response.headers.get("Content-Type", "").startswith("application/json")
                    bodies.append(body)
            assert bodies[0] == bodies[1]
            state = json.loads(bodies[0])
            assert state["seed"] == 42 and state["done"] is False
            blob = (
                out_path.read_text(encoding="utf-8", errors="replace")
                + err_path.read_text(encoding="utf-8", errors="replace")
                + bodies[0].decode()
            ).encode()
            _assert_secrets_absent(blob, list(payload.values()))
            assert str(token_path) not in blob.decode()
            assert child["GATEWAY_SQLITE_PATH"] not in blob.decode()
        finally:
            _stop(proc)
    assert proc.returncode == 143
    assert out_path.read_text(encoding="utf-8").splitlines() == [ready, address, "builder-stop"]
    final_blob = out_path.read_bytes() + err_path.read_bytes()
    _assert_secrets_absent(final_blob, list(payload.values()))
