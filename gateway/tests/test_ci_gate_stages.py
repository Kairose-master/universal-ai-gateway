"""LIVE-P503 게이트의 단계 선택과 실패 감지를 임시 저장소에서 확인한다."""

import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest


_ROOT = Path(__file__).resolve().parents[2]
_STAGES = ("pytest", "mutants", "roots", "gitleaks", "p23", "rerecord", "diffcheck")


@pytest.fixture
def gate_repo(tmp_path):
    script = Path("scripts/ci_gate.sh")
    (tmp_path / script.parent).mkdir()
    shutil.copyfile(_ROOT / script, tmp_path / script)
    helper = Path("scripts/check_p23_origin.sh")
    shutil.copyfile(_ROOT / helper, tmp_path / helper)
    env = {
        "PATH": os.environ["PATH"],
        "LC_ALL": "C",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GATE_PYTHON": sys.executable,
        "GATE_OUT": str(tmp_path / "gate-output"),
    }
    return tmp_path, env


def _run(repo, *command, check=False, **overrides):
    path, env = repo
    return subprocess.run(
        command, cwd=path, env={**env, **overrides},
        capture_output=True, text=True, timeout=3, check=check,
    )


def _git(repo, *args):
    return _run(repo, "git", *args, check=True).stdout.strip()


def _commit(repo):
    _git(repo, "add", "--all")
    _git(repo, "-c", "user.name=Gate Test", "-c", "user.email=gate@example.invalid",
         "commit", "-qm", "게이트 시험 자료")
    return _git(repo, "rev-parse", "HEAD")


@pytest.fixture
def committed_repo(gate_repo):
    root, _ = gate_repo
    _git(gate_repo, "init", "-q")
    (root / "gateway").mkdir()
    (root / "gateway" / "sample.txt").write_text("base\n", encoding="utf-8")
    baseline = _commit(gate_repo)
    return gate_repo, baseline


def _gate(repo, *args, **overrides):
    return _run(repo, "bash", "scripts/ci_gate.sh", *args, **overrides)


def _assert_results(repo, result, *, code, **selected):
    assert result.returncode == code, result.stdout + result.stderr
    expected = {stage: selected.get(stage, "SKIP") for stage in _STAGES}
    rows = [line.split("|", 2) for line in result.stdout.splitlines() if "|" in line]
    results = {
        stage.strip(): status.strip()
        for stage, status, *_ in rows if stage.strip() in _STAGES
    }
    assert results == expected, result.stdout
    assert f"OVERALL: {'FAIL' if code else 'PASS'}" in result.stdout.splitlines()
    logs = Path(repo[1]["GATE_OUT"]).glob("*.log")
    assert {log.stem for log in logs} == set(selected)


def test_live_p503_list(gate_repo):
    result = _gate(gate_repo, "--list")
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == list(_STAGES)
    assert not Path(gate_repo[1]["GATE_OUT"]).exists()


@pytest.mark.parametrize(
    ("line", "status", "code"),
    [("clean\n", "PASS", 0), ("trailing \n", "FAIL", 1)],
    ids=["clean", "trailing-whitespace"],
)
def test_live_p503_diffcheck(committed_repo, line, status, code):
    repo, baseline = committed_repo
    (repo[0] / "gateway" / "sample.txt").write_text(line, encoding="utf-8")
    _commit(repo)
    result = _gate(repo, "--only", "diffcheck", GATE_DIFF_BASE=baseline)
    _assert_results(repo, result, code=code, diffcheck=status)
    if code:
        assert "gateway/sample.txt:1: trailing whitespace." in result.stdout


_PUBLIC = "https://github.com/Kairose-master/universal-ai-gateway"
_LEGACY = "https://github.com/Kairose-master/kakao-ai-gateway"


@pytest.mark.parametrize(
    ("origin", "matches", "status", "code"),
    [
        (_PUBLIC, True, "PASS", 0),
        (_PUBLIC + ".git", True, "PASS", 0),
        (_LEGACY, True, "PASS", 0),
        (_LEGACY + ".git", True, "PASS", 0),
        (_PUBLIC, False, "FAIL", 1),
        ("https://github.com/someone/other.git", True, "FAIL", 1),
        (_PUBLIC + ".git.extra", True, "FAIL", 1),
        (None, True, "FAIL", 1),
    ],
)
def test_live_p503_p23(committed_repo, origin, matches, status, code):
    repo, _ = committed_repo
    if origin:
        # 원격 설정을 바꾸지 않고 URL 조회만 대체한다.
        root, env = repo
        git = root / "git"
        git.write_text(
            '#!/bin/sh\n'
            'if [ "$*" = "remote get-url origin" ]; then echo "$TEST_ORIGIN"; exit 0; fi\n'
            'exec "$REAL_GIT" "$@"\n',
            encoding="utf-8",
        )
        git.chmod(0o755)
        env.update(TEST_ORIGIN=origin, REAL_GIT=shutil.which("git"), PATH=f"{root}:{env['PATH']}")
    origin_check = _run(repo, "bash", "scripts/check_p23_origin.sh")
    assert origin_check.returncode == (code if matches else 0), origin_check.stderr
    tree = _git(repo, "rev-parse", "HEAD:gateway")
    expected = tree if matches else "0" * len(tree)
    workflow = repo[0] / ".github/workflows/live-p23.yml"
    workflow.parent.mkdir(parents=True)
    workflow.write_text(f"      run: expected_tree={expected}\n", encoding="utf-8")
    _commit(repo)
    result = _gate(repo, "--only", "p23")
    _assert_results(repo, result, code=code, p23=status)
    if matches and code:
        assert "invalid P23 origin" in result.stdout
    if not matches:
        assert "tree mismatch" in result.stdout
        assert f"expected={expected}\nactual={tree}" in result.stdout


def test_live_p503_skip(gate_repo):
    result = _gate(
        gate_repo, "--skip", "pytest,roots,gitleaks,rerecord",
        "--skip-mutants", "--skip", "p23,diffcheck",
    )
    _assert_results(gate_repo, result, code=0)


@pytest.mark.parametrize("option", ["--only", "--skip"])
def test_live_p503_unknown_stage(gate_repo, option):
    result = _gate(gate_repo, option, "unknown")
    assert result.returncode == 2, result.stdout + result.stderr
    assert "Unknown stage: unknown" in result.stderr
    assert not Path(gate_repo[1]["GATE_OUT"]).exists()
