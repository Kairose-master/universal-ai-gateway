"""빌더의 두 표면을 루프백에서 기동하고 배포 준비를 점검한다."""

import argparse
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
LOOPBACK = "127.0.0.1"
TIMEOUT = 30


class UsageFormatter(argparse.HelpFormatter):
    def add_usage(self, usage, actions, groups, prefix=None):
        super().add_usage(usage, actions, groups, prefix="Usage: ")


class PrepParser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(2, "잘못된 인자다.\n")


def run_module(module, env, *args):
    return subprocess.run(
        [sys.executable, "-B", "-m", module, *args],
        cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        timeout=TIMEOUT,
    ).returncode == 0


def free_port():
    with socket.socket() as probe:
        probe.bind((LOOPBACK, 0))
        return probe.getsockname()[1]


def wait_ready(process, log, surface, port):
    count = 5 if surface == "demo" else 3
    marker = f"builder-ready mode=demo port={port} endpoints={count}".encode()
    deadline = time.monotonic() + TIMEOUT
    while time.monotonic() < deadline and process.poll() is None:
        if marker in log.read_bytes().splitlines():
            return True
        time.sleep(0.05)
    return False


def stop_builder(process, log):
    if process.poll() is not None:
        return False
    process.terminate()
    try:
        status = process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
        return False
    return status == 0 and log.read_bytes().splitlines().count(b"builder-stop") == 1


def demo_replay(client):
    payload = {"scenario": "S1", "seed": 42}
    headers = {"X-Demo-Read-Only": "1"}
    first = client.post("/demo/run", json=payload, headers=headers)
    second = client.post("/demo/run", json=payload, headers=headers)
    if first.status_code != 200 or second.status_code != 200:
        return False
    first_root = first.json().get("audit_root")
    return bool(first_root) and first_root == second.json().get("audit_root")


def mcp_initialize(client, token):
    response = client.post(
        "/mcp",
        headers={"Authorization": f"Bearer {token}",
                 "Accept": "application/json, text/event-stream"},
        json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2025-03-26", "capabilities": {},
            "clientInfo": {"name": "builder-prep-check", "version": "1"},
        }},
    )
    if response.status_code != 200 or not response.headers.get("Mcp-Session-Id"):
        return False
    if response.headers.get("Content-Type", "").startswith("text/event-stream"):
        messages = [json.loads(line[5:]) for line in response.text.splitlines()
                    if line.startswith("data:")]
    else:
        messages = [response.json()]
    return any(
        isinstance(message, dict) and message.get("id") == 1
        and isinstance(message.get("result"), dict)
        and "serverInfo" in message["result"] and "protocolVersion" in message["result"]
        for message in messages
    )


def check_surface(record, directory, common_env, surface, token):
    import httpx

    port = free_port()
    env = {
        **common_env, "BUILDER_SURFACE": surface, "BUILDER_PORT": str(port),
        "GATEWAY_SQLITE_PATH": str(directory / f"{surface}.sqlite3"),
    }
    base = f"http://{LOOPBACK}:{port}"
    log = directory / f"{surface}.log"
    with log.open("wb") as output, subprocess.Popen(
        [sys.executable, "-B", "-m", "deploy.builder_app"],
        cwd=ROOT, env=env, stdin=subprocess.DEVNULL, stdout=output, stderr=output,
    ) as process:
        try:
            ready = wait_ready(process, log, surface, port)
            record(f"{surface}-start", ready)
            record(f"{surface}-health", ready and run_module("deploy.healthcheck", env))
            args = ("--base", base, "--surface", surface, "--extra", "--plaza")
            record(f"{surface}-endpoints", ready and run_module("deploy.endpoint_check", env, *args))
            with httpx.Client(base_url=base, trust_env=False, timeout=5) as client:
                try:
                    if surface == "demo":
                        record("demo-replay", ready and demo_replay(client))
                    else:
                        record("mcp-initialize", ready and mcp_initialize(client, token))
                except (httpx.HTTPError, ValueError, AttributeError):
                    record("demo-replay" if surface == "demo" else "mcp-initialize", False)
        finally:
            record(f"{surface}-stop", stop_builder(process, log))


def run_checks(record):
    sys.path.insert(0, str(ROOT))
    from deploy.local_support import write_token_table

    with tempfile.TemporaryDirectory(prefix="builder-prep-") as temp:
        directory = Path(temp)
        token_table = directory / "tokens.json"
        write_token_table(token_table)
        token = json.loads(token_table.read_text(encoding="utf-8"))["owner-A"]
        env = {
            "PATH": os.defpath, "TMPDIR": temp, "DEMO_MODE": "1",
            "PYTHONPATH": os.pathsep.join(map(str, (ROOT, ROOT / "gateway"))),
            "GATEWAY_CONNECTION_TOKEN": str(token_table),
        }
        record("environment", run_module("deploy.env_check", env))
        # 기동 요건 검사에는 운영 기본 포트 대신 비어 있는 포트를 넘긴다.
        record("startup", run_module("deploy.startup_check", {**env, "BUILDER_PORT": str(free_port())}))
        for surface in ("demo", "mcp"):
            check_surface(record, directory, env, surface, token)


def interrupt(signum, frame):
    raise KeyboardInterrupt


def main():
    parser = PrepParser(
        usage="%(prog)s [--json] [--help]", prog="builder_prep_check.py",
        description=__doc__, formatter_class=UsageFormatter, allow_abbrev=False, add_help=False,
    )
    parser.add_argument("--help", action="help", help="사용법을 출력한다.")
    parser.add_argument("--json", action="store_true", help="점검 결과를 JSON으로 출력한다.")
    args = parser.parse_args()

    checks = []

    def record(name, ok):
        checks.append({"name": name, "ok": ok})

    previous = signal.signal(signal.SIGTERM, interrupt)
    try:
        run_checks(record)
    except (OSError, ImportError, subprocess.TimeoutExpired, KeyboardInterrupt):
        record("local-check", False)
    finally:
        signal.signal(signal.SIGTERM, previous)

    passed = sum(check["ok"] for check in checks)
    failed = len(checks) - passed
    if args.json:
        print(json.dumps({"ok": not failed, "checks": checks,
                          "summary": {"passed": passed, "failed": failed}},
                         separators=(",", ":")))
    else:
        for check in checks:
            print(check["name"], "OK" if check["ok"] else "FAIL")
        print(f"passed={passed} failed={failed}")
    return int(bool(failed))


if __name__ == "__main__":
    sys.exit(main())
