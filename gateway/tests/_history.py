"""공개본에서 생략된 이전 커밋 이력을 구분한다."""

import os
import subprocess
from functools import cache
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PUBLIC_ROOT_PREFIX = "07b0437"


def _git(repo, *args, check=True):
    return subprocess.run(
        ["git", *args],
        cwd=repo,
        capture_output=True,
        encoding="utf-8",
        check=check,
        timeout=10,
        env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": ""},
    )


def object_exists(sha: str, repo: Path = ROOT) -> bool:
    return _git(repo, "cat-file", "-e", f"{sha}^{{commit}}", check=False).returncode == 0


@cache
def old_history_absent(repo: Path = ROOT) -> bool:
    roots = _git(repo, "rev-list", "--max-parents=0", "HEAD").stdout.splitlines()
    if len(roots) != 1 or not roots[0].startswith(PUBLIC_ROOT_PREFIX):
        return False
    message = _git(repo, "log", "-1", "--format=%B", roots[0]).stdout
    return "공개본" in message or "이력 없이" in message


def skip_missing_commits(missing: list[str], repo: Path = ROOT) -> None:
    if missing and old_history_absent(repo):
        shas = ", ".join(dict.fromkeys(missing))
        pytest.skip(f"공개본은 이전 커밋 이력 없이 옮겨져 인용한 커밋 {shas}를 확인할 수 없다")


def skip_if_history_absent(sha: str, repo: Path = ROOT) -> None:
    if not object_exists(sha, repo):
        skip_missing_commits([sha], repo)
