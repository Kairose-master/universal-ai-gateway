"""LIVE-P570: 배포 당일 점검 실행기."""

import json
import os
import socket
import subprocess
import sys
from pathlib import Path

from deploy.day_of import ROOT, commands, extra_steps, main
from deploy.local_support import write_token_table

PY = sys.executable
SENTINEL_OUT = b"SENTINEL_CHILD_BODY"
SENTINEL_ERR = b"SENTINEL_CHILD_ERR"
NAMES = ["env", "startup", "endpoint", "smoke"]
EXTRA = [name for name, _command in extra_steps()]
ALL_NAMES = [*NAMES, *EXTRA]


def _run(*args, env=None):
    return subprocess.run(
        [PY, "-B", "deploy/day_of.py", *args],
        cwd=ROOT, env=env, capture_output=True, timeout=60,
    )


def test_live_p570_day_of_runner(capsys, monkeypatch):
    listed = _run("--list")
    assert listed.returncode == 0
    assert listed.stderr == b""
    assert listed.stdout.decode().splitlines() == ALL_NAMES
    assert EXTRA in ([], ["healthcheck"])

    help_run = _run("--help")
    assert help_run.returncode == 0
    assert b"Usage" in help_run.stdout
    assert help_run.stderr == b""

    unknown = _run("--skip", "no-such-step")
    assert unknown.returncode == 2
    assert unknown.stdout == b""
    stderr = unknown.stderr.decode()
    assert "모르는 단계: no-such-step" in stderr
    assert "알려진 단계: " + " ".join(ALL_NAMES) in stderr

    monkeypatch.setattr("deploy.day_of.extra_steps", lambda: [])
    calls = []
    codes = {"endpoint_check.py": 1}

    def fake_run(argv, **kwargs):
        calls.append(list(argv))
        name = Path(argv[2]).name
        return subprocess.CompletedProcess(
            argv, codes.get(name, 0), stdout=SENTINEL_OUT, stderr=SENTINEL_ERR,
        )

    monkeypatch.setattr("deploy.day_of.subprocess.run", fake_run)
    base = "http://127.0.0.1:9"

    text_code = main(["--base", base])
    text = capsys.readouterr()
    assert text_code == 1
    assert text.err == ""
    assert SENTINEL_OUT.decode() not in text.out
    assert SENTINEL_ERR.decode() not in text.out
    assert [Path(argv[2]).name for argv in calls] == [
        "env_check.py", "startup_check.py", "endpoint_check.py", "smoke_local.py",
    ]
    assert calls[0][1] == "-B" and calls[0][-1] == "--strict"
    assert calls[1][-1] == "--strict"
    endpoint = calls[2]
    assert endpoint[endpoint.index("--base") + 1] == base
    assert "--json" in endpoint and "--extra" in endpoint
    assert endpoint[endpoint.index("--surface") + 1] == "mcp"
    assert calls[3][-1] == "--json" and "--only" not in calls[3]
    assert "name" in text.out.splitlines()[0]
    assert "exit_code" in text.out.splitlines()[0]
    assert "result" in text.out.splitlines()[0]
    body = text.out.splitlines()[1:]
    assert body == [
        f"{'env':<12}{0:<11}PASS",
        f"{'startup':<12}{0:<11}PASS",
        f"{'endpoint':<12}{1:<11}FAIL",
        f"{'smoke':<12}{0:<11}PASS",
    ]

    calls.clear()
    first = main(["--base", base, "--json"])
    first_out = capsys.readouterr()
    second = main(["--base", base, "--json"])
    second_out = capsys.readouterr()
    assert first == second == 1
    assert first_out.out == second_out.out
    assert first_out.err == second_out.err == ""
    assert SENTINEL_OUT.decode() not in first_out.out
    report = json.loads(first_out.out)
    assert report == {"steps": [
        {"name": "env", "exit_code": 0, "result": "PASS"},
        {"name": "startup", "exit_code": 0, "result": "PASS"},
        {"name": "endpoint", "exit_code": 1, "result": "FAIL"},
        {"name": "smoke", "exit_code": 0, "result": "PASS"},
    ]}
    assert len(calls) == 8

    calls.clear()
    skipped = main(["--base", base, "--skip", "endpoint", "--json"])
    skipped_out = capsys.readouterr()
    assert skipped == 0
    assert [Path(argv[2]).name for argv in calls] == [
        "env_check.py", "startup_check.py", "smoke_local.py",
    ]
    assert json.loads(skipped_out.out)["steps"] == [
        {"name": "env", "exit_code": 0, "result": "PASS"},
        {"name": "startup", "exit_code": 0, "result": "PASS"},
        {"name": "smoke", "exit_code": 0, "result": "PASS"},
    ]

    calls.clear()
    listed_code = main(["--list"])
    listed_out = capsys.readouterr()
    assert listed_code == 0
    assert listed_out.out.splitlines() == NAMES
    assert calls == []

    bad_code = main(["--skip", "missing"])
    bad_out = capsys.readouterr()
    assert bad_code == 2
    assert bad_out.out == ""
    assert "알려진 단계: env startup endpoint smoke" in bad_out.err
    assert calls == []

    missing = main(["--json"])
    missing_out = capsys.readouterr()
    assert missing == 2
    assert "Usage" in missing_out.err
    assert calls == []

    def fake_extra():
        return [("healthcheck", [PY, "-B", str(ROOT / "deploy" / "healthcheck.py")])]

    monkeypatch.setattr("deploy.day_of.extra_steps", fake_extra)
    codes["healthcheck.py"] = 5
    calls.clear()
    health = main(["--base", base, "--json"])
    health_out = capsys.readouterr()
    assert health == 1
    assert [Path(argv[2]).name for argv in calls][-1] == "healthcheck.py"
    assert json.loads(health_out.out)["steps"][-1] == {
        "name": "healthcheck", "exit_code": 5, "result": "FAIL",
    }
    calls.clear()
    health_skip = main(["--base", base, "--skip", "healthcheck", "--skip", "endpoint"])
    capsys.readouterr()
    assert health_skip == 0
    assert "healthcheck.py" not in [Path(argv[2]).name for argv in calls]
    assert [name for name, _command in commands(base)] == [*NAMES, "healthcheck"]


def test_live_p570_day_of_child_output(tmp_path):
    token_path = tmp_path / "tokens.json"
    write_token_table(token_path)
    with socket.socket() as held, socket.socket() as closed:
        held.bind(("127.0.0.1", 0))
        held.listen(1)
        closed.bind(("127.0.0.1", 0))
        busy = held.getsockname()[1]
        down = closed.getsockname()[1]
        env = {
            "PATH": os.environ.get("PATH", os.defpath),
            "HOME": str(tmp_path),
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONIOENCODING": "utf-8",
            "DEMO_MODE": "1",
            "GATEWAY_CONNECTION_TOKEN": str(token_path),
            "GATEWAY_SQLITE_PATH": str(tmp_path / "gateway.sqlite3"),
            "BUILDER_PORT": str(busy),
        }
        base = f"http://127.0.0.1:{down}"

        def run(*args):
            skips = [flag for name in ("smoke", *EXTRA) for flag in ("--skip", name)]
            return _run(*args, *skips, env=env)

        text = run("--base", base)
        first = run("--base", base, "--json")
        second = run("--base", base, "--json")

    assert text.returncode == first.returncode == second.returncode == 1
    assert first.stdout == second.stdout
    assert first.stderr == second.stderr == b""
    blob = text.stdout + text.stderr + first.stdout + first.stderr
    for marker in (
        b"OK python", b"FAIL port", b"Address already in use",
        b"expected_status", b"SENTINEL", str(token_path).encode(),
    ):
        assert marker not in blob
    assert b"{" not in text.stdout
    report = json.loads(first.stdout)
    assert [step["name"] for step in report["steps"]] == ["env", "startup", "endpoint"]
    assert report["steps"][0] == {"name": "env", "exit_code": 0, "result": "PASS"}
    assert report["steps"][1]["result"] == "FAIL"
    assert report["steps"][1]["exit_code"] != 0
    assert report["steps"][2] == {"name": "endpoint", "exit_code": 1, "result": "FAIL"}
    assert b'"ok"' not in first.stdout
    assert b"checks" not in first.stdout
