import json
import os
import subprocess
import sys

from deploy.tests.test_endpoint_check import ROOT, builder_url  # noqa: F401


def test_live_p528_endpoint_check_json(builder_url):
    def run(base, *options):
        result = subprocess.run(
            [sys.executable, "-B", "deploy/endpoint_check.py", "--base", base,
             "--surface", "demo", *options],
            cwd=ROOT, capture_output=True, timeout=20, env={"PATH": os.defpath},
        )
        assert result.stderr == b""
        return result

    base = builder_url("demo")
    default = run(base)
    first = run(base, "--json")
    second = run(base, "--json")
    assert default.returncode == first.returncode == second.returncode == 0
    assert first.stdout == second.stdout

    report = json.loads(first.stdout)
    checks = report["checks"]
    default_checks = json.loads(default.stdout)["checks"]
    assert checks and len(checks) == len(default_checks)
    assert len({check["name"] for check in checks}) == len(checks)
    fields = {"method", "path", "expected_status", "status", "ok"}
    for check, default_check in zip(checks, default_checks):
        assert set(check) == fields | {"name"}
        assert {field: check[field] for field in fields} == {
            field: default_check[field] for field in fields
        }
        assert check["ok"] is True
    assert report == {
        "ok": True, "surface": "demo", "checks": checks,
        "summary": {"passed": len(checks), "failed": 0},
    }

    failing_base = builder_url("demo", missing="/demo/health")
    failed = run(failing_base, "--json")
    assert failed.returncode == run(failing_base).returncode == 1
    failure = json.loads(failed.stdout)
    assert failure["ok"] is False
    assert failure["summary"] == {"passed": len(checks) - 1, "failed": 1}
    assert [check for check in failure["checks"] if not check["ok"]] == [
        {
            "name": "GET /demo/health (200)", "method": "GET", "path": "/demo/health",
            "expected_status": 200, "status": 404, "ok": False,
        },
    ]
