import json
import subprocess
import sys

from deploy.smoke_local import ROOT


def test_live_p538_smoke_local_json():
    def run(*options, fail=False):
        command = [sys.executable, "-B", "deploy/smoke_local.py", *options]
        if fail:
            command = [sys.executable, "-B", "-c", """
import runpy
from deploy import endpoint_check

check_endpoints = endpoint_check.check_endpoints

def fail_demo_health(client, surface):
    checks = check_endpoints(client, surface)
    if surface == "demo":
        next(check for check in checks if check["path"] == "/demo/health")["ok"] = False
    return checks

endpoint_check.check_endpoints = fail_demo_health
runpy.run_path("deploy/smoke_local.py", run_name="__main__")
""", *options]
        return subprocess.run(command, cwd=ROOT, capture_output=True, timeout=90)

    default = run()
    first = run("--json")
    second = run("--json")
    assert default.returncode == first.returncode == second.returncode == 0
    assert first.stderr == second.stderr == b""
    assert first.stdout == second.stdout

    report = json.loads(first.stdout)
    checks = report["checks"]
    assert [check["name"] for check in checks] == ["mcp", "S1", "S2", "S3", "interleaved"]
    assert [check["reason"] for check in checks] == default.stdout.decode().splitlines()
    assert all(check["ok"] is True for check in checks)
    assert report["ok"] is True
    assert list(report)[-1] == "summary"
    assert report["summary"] == {"passed": len(checks), "failed": 0}
    for surface in ("mcp", "demo"):
        assert report["surfaces"][surface]
        assert all(check["ok"] is True for check in report["surfaces"][surface])

    failed = run("--json", fail=True)
    assert failed.returncode == run(fail=True).returncode == 1
    assert failed.stderr == b""
    failure = json.loads(failed.stdout)
    assert failure["ok"] is False
    assert failure["summary"] == {"passed": 1, "failed": 1}
    assert failure["checks"][:-1] == checks[:1]
    demo = failure["checks"][-1]
    assert demo["name"] == "demo"
    assert demo["ok"] is False
    assert demo["reason"].startswith("demo endpoint_check GET /demo/health")
    assert len(demo["reason"].splitlines()) == 1
    assert [check["name"] for check in failure["surfaces"]["demo"] if not check["ok"]] == [
        "GET /demo/health (200)",
    ]
