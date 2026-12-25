"""LIVE-P507 동결 점검 결과와 종료 코드를 확인한다."""

import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/freeze_check.sh"


def git(root, *args):
    return subprocess.run(
        ["git", "-C", str(root), *args],
        check=True,
        capture_output=True,
        text=True,
        timeout=3,
    ).stdout.strip()


@pytest.fixture(params=["empty-tree", "base-commit", "public-root"])
def repo(tmp_path, request):
    git(tmp_path, "init", "--quiet")
    git(tmp_path, "config", "user.name", "Freeze Check")
    git(tmp_path, "config", "user.email", "freeze@example.invalid")
    git(tmp_path, "config", "commit.gpgsign", "false")

    if request.param == "public-root":
        # 공개본의 실제 루트를 부모로 두되 임시 저장소에만 새 커밋을 쓴다.
        objects = git(ROOT, "rev-parse", "--path-format=absolute", "--git-path", "objects")
        (tmp_path / ".git/objects/info/alternates").write_text(f"{objects}\n")
        git(tmp_path, "update-ref", "HEAD", "07b04378aeabc0a9c67b733390aad21e6d31e2ef")

    (tmp_path / "gateway").mkdir()
    (tmp_path / "gateway/tracked.txt").write_text("gateway\n")
    (tmp_path / ".github/workflows").mkdir(parents=True)
    (tmp_path / "handoff").mkdir()
    (tmp_path / "scripts").mkdir()
    shutil.copy2(ROOT / "scripts/ci_gate.sh", tmp_path / "scripts/ci_gate.sh")
    git(tmp_path, "add", "gateway")
    gateway_tree = git(tmp_path, "write-tree", "--prefix=gateway/")
    (tmp_path / ".github/workflows/live-p23.yml").write_text(
        f"steps:\n  - run: |\n      expected_tree={gateway_tree}\n"
    )
    (tmp_path / "handoff/security-audit-r22-request.md").write_text(
        f"```text\nexpected={gateway_tree}\nactual={gateway_tree}\n```\n"
    )
    if request.param == "base-commit":
        # 기준 커밋부터 있던 공백은 해당 범위에서 새 오류가 아니다.
        (tmp_path / "existing.txt").write_text("existing \n")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-qm", "동결 점검 시험 기준")
    if request.param == "base-commit":
        git(tmp_path, "tag", "716bcf8")
    return tmp_path, request.param


@pytest.mark.parametrize(
    ("case", "failed_item"),
    [("clean", None), ("pin", "c"), ("whitespace", "e"), ("dirty", "a")],
)
def test_live_p507_freeze_check(repo, case, failed_item):
    repo, base_kind = repo
    if case == "pin":
        (repo / ".github/workflows/live-p23.yml").write_text(
            f"steps:\n  - run: |\n      expected_tree={'0' * 40}\n"
        )
    elif case in {"whitespace", "dirty"}:
        (repo / "note.txt").write_text("note \n" if case == "whitespace" else "note\n")
    if case in {"pin", "whitespace"}:
        git(repo, "add", ".")
        git(repo, "commit", "-qm", case)

    result = subprocess.run(
        [SCRIPT, "--root", repo], cwd=repo.parent, capture_output=True, text=True, timeout=5
    )
    lines = result.stdout.splitlines()
    expected = [
        ("SKIP" if item == "b" else "FAIL" if item == failed_item else "PASS")
        + f" ({item})"
        for item in "abcdef"
    ]
    assert [line.split(") ")[0] + ")" for line in lines[:-1]] == expected, result.stdout
    base = {
        "base-commit": "716bcf8..HEAD",
        "empty-tree": "기준 커밋 716bcf8이 없어 빈 트리부터 HEAD까지",
        "public-root": "기준 커밋 716bcf8이 없어 공개본 루트 07b0437..HEAD",
    }[base_kind]
    assert lines[4].startswith(f"{expected[4]} {base}")
    assert result.returncode == int(failed_item is not None), result.stderr
    assert lines[-1] == ("OVERALL: FAIL" if failed_item else "OVERALL: PASS")


def test_live_p507_freeze_check_help(tmp_path):
    result = subprocess.run(
        [SCRIPT, "--help"], cwd=tmp_path, capture_output=True, text=True, timeout=5
    )
    assert result.returncode == 0, result.stderr
    assert "--root PATH" in result.stdout
    assert "--help" in result.stdout
