"""(속성 ID 없음) 게이트 재현 도구의 격리 계약을 검사한다."""

import json
import os
import shlex
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/ci_env_parity.sh"
DEFAULTS = [
    "gateway/tests/test_rec_day_check.py",
    "gateway/tests/test_harness_browser_smoke.py",
    "web/harness/tests",
    "mesh/tests/test_harness_plaza.py",
]


def run(*args, **overrides):
    return subprocess.run(
        [str(SCRIPT), *args],
        cwd=ROOT,
        env={**os.environ, **overrides},
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=10,
    )


def test_live_p624_list():
    result = run("--list")
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == DEFAULTS
    result = run("--list", "--json", "--tests", "test one.py", "test_two.py")
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == ["test one.py", "test_two.py"]


@pytest.mark.parametrize("args", [("--unknown",), ("--tests",), ("--tests", "--json")])
def test_live_p624_usage_error(args):
    result = run(*args)
    assert result.returncode == 2
    assert "--help" in result.stderr


@pytest.mark.parametrize("keep", [False, True])
def test_live_p624_temp_folder(tmp_path, keep):
    existing = tmp_path / "existing"
    existing.mkdir()
    args = ["--keep"] if keep else []
    result = run("--json", "--dry-run", *args, TMPDIR=str(tmp_path))
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    venv = Path(shlex.split(result.stderr.splitlines()[0])[-1])
    assert venv.parent.parent == tmp_path
    assert not venv.exists()
    if keep:
        assert report["workdir"] == str(venv.parent)
        assert venv.parent.is_dir()
    else:
        assert report["workdir"] is None
        assert set(tmp_path.iterdir()) == {existing}
    assert existing.is_dir()


def test_live_p624_clean_environment(tmp_path):
    box_path = "/home/box/gate-venv-t"
    result = run(
        "--dry-run", "--tests", "test example.py",
        TMPDIR=str(tmp_path), PATH=f"{box_path}/bin:/usr/bin",
        PY=f"{box_path}/bin/python", PYTHONPATH=box_path, PYTHONHOME=box_path,
    )
    assert result.returncode == 0, result.stderr
    create, install, test, browser_check = result.stdout.splitlines()
    for line in (create, install, test, browser_check):
        args = shlex.split(line)
        assert args[:2] == ["env", "-i"]
        assert [arg.split("=", 1)[0] for arg in args[2:5]] == ["HOME", "PATH", "TMPDIR"]
        assert box_path not in line
    assert shlex.split(install)[6:] == ["-m", "pip", "install", "-e", "gateway[dev]", "pytest-xdist"]
    assert shlex.split(test)[-2:] == ["--", "test example.py"]
