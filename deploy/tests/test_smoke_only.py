import json
import subprocess
import sys

from deploy.smoke_local import ROOT


def test_live_p544_smoke_only():
    def run(*options):
        return subprocess.run(
            [sys.executable, "-B", "deploy/smoke_local.py", *options],
            cwd=ROOT, capture_output=True, timeout=90,
        )

    stages = ["mcp", "S1", "S2", "S3", "interleaved"]
    listed = run("--list")
    assert listed.returncode == 0
    assert listed.stdout.decode().splitlines() == stages
    assert listed.stderr == b""

    single = run("--only", "S2")
    assert single.returncode == 0
    assert single.stderr == b""
    assert len(single.stdout.splitlines()) == 1
    assert single.stdout.startswith(b"S2 ")

    options = ("--only", "S3", "--only", "S1", "--json")
    first = run(*options)
    second = run(*options)
    assert first.returncode == second.returncode == 0
    assert first.stderr == second.stderr == b""
    assert first.stdout == second.stdout
    report = json.loads(first.stdout)
    assert [check["name"] for check in report["checks"]] == ["S1", "S3"]
    assert report["summary"] == {"passed": 2, "failed": 0}
    assert list(report["surfaces"]) == ["demo"]

    unknown = run("--only", "mcp", "--only", "unknown")
    assert unknown.returncode == 2
    assert unknown.stdout == b""
    assert b"'unknown'" in unknown.stderr
    choices = ", ".join(stages).encode()
    assert choices in unknown.stderr.replace(b"'", b"")
