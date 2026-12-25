"""LIVE-P687 보고서 검사 명령의 결과를 확인한다."""

import json
import subprocess
import sys
from pathlib import Path

import pytest


SCRIPT = Path(__file__).resolve().parents[2] / "scripts/report_lint.py"
FAKE_SHA = "deadbeefdeadbeefdeadbeefdeadbeefdeadbeef"


@pytest.fixture
def repository(tmp_path):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=tmp_path, text=True).strip()

    git("init", "-q")
    git("-c", "user.name=Report Test", "-c", "user.email=report@example.org",
        "commit", "--allow-empty", "-qm", "기준 커밋")
    (tmp_path / "handoff").mkdir()
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "existing.py").touch()
    return tmp_path, git("rev-parse", "HEAD")


def lint(root, *args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(root), *args],
        capture_output=True, text=True, check=False,
    )


def write_report(root, sha, result=True, path="scripts/existing.py"):
    report = root / "handoff" / "q001-report.md"
    results = "## 시험 결과\n\n통과\n\n" if result else ""
    report.write_text(
        f"# 작업 보고서\n\n## 목표\n\n검사\n\n"
        f"## 변경 파일\n\n- `{path}`\n- [파일](../scripts/existing.py#L1)\n\n"
        f"{results}## 커밋 SHA\n\n- `{sha}`\n",
        encoding="utf-8",
    )


@pytest.mark.parametrize("short", [False, True])
def test_live_p687_valid_report(repository, short):
    root, sha = repository
    write_report(root, sha[:7] if short else sha)

    result = lint(root, "--json")
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == [{"report": "q001-report.md", "issues": []}]
    assert lint(root, "--json").stdout == result.stdout
    assert "q001-report.md | 통과 | -" in lint(root).stdout


@pytest.mark.parametrize("sha", [FAKE_SHA, FAKE_SHA[:7]])
def test_live_p687_missing_fields_and_fake_sha(repository, sha):
    root, _ = repository
    write_report(root, sha, result=False, path="scripts/missing.py")

    result = lint(root, "--json")
    assert result.returncode == 1
    assert json.loads(result.stdout)[0]["issues"] == [
        {"kind": "절", "value": "결과", "reason": None},
        {"kind": "SHA", "value": sha, "reason": None},
        {"kind": "경로", "value": "scripts/missing.py", "reason": None},
    ]

    allow = root / "handoff" / "report-lint-allow.txt"
    allow.write_text(
        f"q001-report.md\t절\t결과\t기존 보고서에 결과 절이 없다.\n"
        f"q001-report.md\tSHA\t{sha}\t기존 커밋 객체를 확인할 수 없다.\n"
        f"q001-report.md\t경로\tscripts/missing.py\t기존 경로가 삭제되었다.\n",
        encoding="utf-8",
    )
    assert lint(root, "--json").returncode == 0
    write_report(root, sha, result=False, path="new-directory/other.py")
    changed = lint(root, "--json")
    assert changed.returncode == 1
    assert [issue for issue in json.loads(changed.stdout)[0]["issues"] if issue["reason"] is None] == [
        {"kind": "경로", "value": "new-directory/other.py", "reason": None},
    ]
