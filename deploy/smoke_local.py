"""Start the builder on loopback and verify the fixed demo over HTTP."""

import argparse
import hashlib
import json
import os
import runpy
import socket
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from functools import partial
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
if not __package__:
    sys.path.insert(0, str(ROOT))

from deploy import endpoint_check
from deploy.local_support import write_token_table

EXPECTED_V3 = runpy.run_path(str(ROOT / "gateway/scripts/endpoint_watch.py"))["EXPECTED_V3"]
DEMO_STAGES = (*EXPECTED_V3, "interleaved")
STAGES = ("mcp", *DEMO_STAGES)


def expect_status(response: httpx.Response, status: int) -> None:
    if response.status_code != status:
        path = response.request.url.path
        raise RuntimeError(f"{path}: expected HTTP {status}, got {response.status_code}")


def wait_for_health(client: httpx.Client, process: subprocess.Popen) -> None:
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"builder exited during startup: {process.returncode}")
        try:
            response = client.get("/healthz")
        except httpx.TransportError:
            time.sleep(0.1)
            continue
        expect_status(response, 200)
        if response.json() != {"ok": True, "mode": "demo-fixed"}:
            raise RuntimeError("/healthz: unexpected response")
        head = client.head("/healthz")
        expect_status(head, 200)
        if head.content:
            raise RuntimeError("/healthz: HEAD returned a body")
        return
    raise RuntimeError("builder startup timed out")


class SmokeReport:
    def __init__(self) -> None:
        self.stage = "setup"
        self.checks: list[dict] = []
        self.surfaces: dict[str, list[dict]] = {}

    def record(self, reason: str, *, ok: bool = True) -> None:
        self.checks.append({"name": self.stage, "ok": ok, "reason": " ".join(reason.splitlines())})

    def finish(self) -> int:
        passed = sum(check["ok"] for check in self.checks)
        failed = len(self.checks) - passed
        print(json.dumps({
            "ok": failed == 0,
            "checks": self.checks,
            "surfaces": self.surfaces,
            "summary": {"passed": passed, "failed": failed},
        }, separators=(",", ":")))
        return int(failed != 0)


def check_surface(client: httpx.Client, surface: str, report: SmokeReport | None) -> None:
    checks = endpoint_check.check_endpoints(client, surface=surface)
    if report is not None:
        report.surfaces[surface] = [
            {
                "name": f"{check['method']} {check['path']} ({check['expected_status']})",
                **{field: check[field] for field in ("method", "path", "expected_status", "status", "ok")},
            }
            for check in checks
        ]
    for result in checks:
        if not result["ok"]:
            raise RuntimeError(
                f'{surface} endpoint_check {result["method"]} {result["path"]}: '
                f'예상 상태 {result["expected_status"]}, 실제 상태 {result["status"]}, '
                f'응답 길이 {result["length"]}'
            )

def check_demo(
    client: httpx.Client,
    report: SmokeReport | None = None,
    stages: tuple[str, ...] = DEMO_STAGES,
) -> None:
    check_surface(client, "demo", report)
    emit = print if report is None else report.record
    for scenario, expected in EXPECTED_V3.items():
        if scenario not in stages:
            continue
        if report is not None:
            report.stage = scenario
        bodies = []
        for _ in range(3):
            response = client.post("/demo/run", json={"scenario": scenario, "seed": 42})
            expect_status(response, 200)
            bodies.append(response.content)
        body = response.json()
        if len(set(bodies)) != 1 or body.get("pass") is not True or body.get("audit_root") != expected:
            raise RuntimeError(f"{scenario}: reproducibility, pass or audit_root check failed")
        emit(f"{scenario} body_sha256={hashlib.sha256(bodies[0]).hexdigest()} audit_root={expected}")

    if "interleaved" not in stages:
        return

    if report is not None:
        report.stage = "interleaved"
    first: dict[str, bytes] = {}
    for scenario in ("S1", "S2", "S3", "S1", "S3", "S2"):
        response = client.post("/demo/run", json={"scenario": scenario, "seed": 42})
        expect_status(response, 200)
        state = client.get("/demo/state")
        expect_status(state, 200)
        if response.content != first.setdefault(scenario, response.content) \
                or state.json() != response.json().get("state"):
            raise RuntimeError(f"{scenario}: interleaved replay or state snapshot check failed")
    reason = "PASS interleaved=S1,S2,S3,S1,S3,S2 bytes_equal state_snapshot=last_run"
    if report is None:
        emit(reason)

    expect_status(client.post("/mcp", json={}), 404)
    expect_status(client.get("/health"), 404)
    if report is not None:
        emit(reason)


def check_mcp(client: httpx.Client, report: SmokeReport | None = None) -> None:
    emit = print if report is None else report.record
    if report is not None:
        check_surface(client, "mcp", report)
    expect_status(client.post("/mcp", json={}), 401)
    oversized = client.post("/mcp", content=b"x" * 65537)
    expect_status(oversized, 413)
    if oversized.json() != {"error": "body_too_large"}:
        raise RuntimeError("/mcp: unexpected body limit response")
    expect_status(client.get("/unknown"), 404)
    expect_status(client.post("/demo/run", json={"scenario": "S1", "seed": 42}), 404)
    emit("PASS healthz=200 mcp_without_bearer=401 oversized_body=413 unknown_path=404 demo_run=404")


def check_process(port: int, env: dict[str, str], check: Callable[[httpx.Client], None]) -> None:
    with subprocess.Popen(
        [sys.executable, "-B", "-m", "deploy.builder_app"],
        cwd=ROOT,
        env={**env, "BUILDER_PORT": str(port)},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    ) as process:
        try:
            with httpx.Client(base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=5) as client:
                wait_for_health(client, process)
                check(client)
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()


def run_smoke(
    report: SmokeReport | None = None,
    stages: tuple[str, ...] = STAGES,
) -> None:
    with tempfile.TemporaryDirectory(prefix="gateway-builder-smoke-") as directory:
        work_dir = Path(directory)
        token_path = work_dir / "tokens.json"
        write_token_table(token_path)
        with socket.socket() as mcp_listener, socket.socket() as demo_listener:
            mcp_listener.bind(("127.0.0.1", 0))
            demo_listener.bind(("127.0.0.1", 0))
            mcp_port = mcp_listener.getsockname()[1]
            demo_port = demo_listener.getsockname()[1]

        env = {
            "PATH": os.defpath,
            "DEMO_MODE": "1",
            "GATEWAY_SCENARIO": "S1",
            "GATEWAY_CONNECTION_TOKEN": str(token_path),
            "GATEWAY_MCP_HTTP_HOST": "127.0.0.1",
        }
        if "mcp" in stages:
            if report is not None:
                report.stage = "mcp"
            check_process(mcp_port, {**env, "GATEWAY_SQLITE_PATH": str(work_dir / "mcp.sqlite3")},
                          partial(check_mcp, report=report))
        if any(stage in stages for stage in DEMO_STAGES):
            if report is not None:
                report.stage = "demo"
            check_process(demo_port, {
                **env, "BUILDER_SURFACE": "demo", "GATEWAY_SQLITE_PATH": str(work_dir / "demo.sqlite3"),
            }, partial(check_demo, report=report, stages=stages))


def main(argv: list[str] | tuple[str, ...] = ()) -> int | None:
    parser = argparse.ArgumentParser(description="루프백에서 빌더의 HTTP 동작을 확인한다.")
    parser.add_argument("--json", action="store_true", help="결과를 JSON으로 출력한다.")
    parser.add_argument("--list", action="store_true", help="단계 이름을 실행 순서대로 출력한다.")
    parser.add_argument("--only", action="append", metavar="NAME", choices=STAGES,
                        help="지정한 단계만 실행한다. 여러 번 지정할 수 있다.")
    args = parser.parse_args(argv)
    if args.list:
        print(*STAGES, sep="\n")
        return 0

    stages = STAGES if args.only is None else tuple(stage for stage in STAGES if stage in args.only)
    if not args.json:
        run_smoke(stages=stages)
        return None

    report = SmokeReport()
    try:
        run_smoke(report, stages)
    except RuntimeError as exc:
        report.record(str(exc), ok=False)
    except (httpx.HTTPError, ValueError, OSError) as exc:
        report.record(type(exc).__name__, ok=False)
    return report.finish()


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv[1:]))
    except (RuntimeError, httpx.HTTPError, ValueError) as exc:
        raise SystemExit(f"FAIL {exc}") from None
