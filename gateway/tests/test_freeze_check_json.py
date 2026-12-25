"""(속성 ID 없음) LIVE-P547에 연결된 동결 점검 JSON을 검사한다."""

import json
import re
import subprocess
from pathlib import Path

from .test_freeze_check_script import git, repo

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/freeze_check.sh"
ITEM = re.compile(r"^(PASS|FAIL|SKIP) \(([^)]+)\) (.*)$")
TIME_KEYS = {"elapsed", "duration", "timestamp", "started_at", "finished_at", "time"}


def run(root, *args):
    return subprocess.run(
        [str(SCRIPT), *args],
        cwd=root.parent,
        capture_output=True,
        timeout=30,
    )


def text_items(stdout):
    lines = stdout.decode().splitlines()
    assert lines[-1].startswith("OVERALL: ")
    parsed = []
    for line in lines[:-1]:
        match = ITEM.fullmatch(line)
        assert match, line
        parsed.append(match.groups())
    return parsed, lines[-1]


def assert_report(text, first, second):
    assert first.returncode == second.returncode == text.returncode
    assert first.stderr == second.stderr == text.stderr == b""
    assert first.stdout == second.stdout
    assert first.stdout.endswith(b"\n") and first.stdout.count(b"\n") == 1

    items, overall = text_items(text.stdout)
    assert overall == ("OVERALL: FAIL" if text.returncode else "OVERALL: PASS")
    report = json.loads(first.stdout)
    checks = report["checks"]
    summary = report["summary"]
    assert set(report) == {"checks", "summary"}
    assert set(summary) == {"passed", "failed", "skipped"}
    assert {check["name"] for check in checks} == {name for _status, name, _detail in items}
    assert [check["name"] for check in checks] == [name for _status, name, _detail in items]
    for check, (status, name, detail) in zip(checks, items):
        assert set(check) == {"name", "pass", "status", "detail"}
        assert check["name"] == name
        assert check["status"] == status
        assert check["detail"] == detail
        assert check["pass"] is (status == "PASS")
        assert TIME_KEYS.isdisjoint(check)
    assert TIME_KEYS.isdisjoint(report)
    assert TIME_KEYS.isdisjoint(summary)
    assert summary["passed"] == sum(check["pass"] for check in checks)
    assert summary["failed"] == sum(check["status"] == "FAIL" for check in checks)
    assert summary["skipped"] == sum(check["status"] == "SKIP" for check in checks)
    assert summary["passed"] + summary["failed"] + summary["skipped"] == len(checks)


def test_live_p547_freeze_check_json(repo):
    root, base_kind = repo
    base = {
        "base-commit": "716bcf8..HEAD",
        "empty-tree": "기준 커밋 716bcf8이 없어 빈 트리부터 HEAD까지",
        "public-root": "기준 커밋 716bcf8이 없어 공개본 루트 07b0437..HEAD",
    }[base_kind]
    text = run(root, "--root", str(root))
    first = run(root, "--json", "--root", str(root))
    second = run(root, "--root", str(root), "--json")
    assert text.returncode == 0
    assert_report(text, first, second)
    assert json.loads(first.stdout)["summary"]["skipped"] == 1
    assert json.loads(first.stdout)["summary"]["failed"] == 0

    check = json.loads(first.stdout)["checks"][4]
    assert (check["name"], check["status"]) == ("e", "PASS")
    assert base in check["detail"]

    (root / "note.txt").write_text("note \n")
    dirty_text = run(root, "--root", str(root))
    dirty_first = run(root, "--json", "--root", str(root))
    dirty_second = run(root, "--root", str(root), "--json")
    assert dirty_text.returncode == 1
    assert_report(dirty_text, dirty_first, dirty_second)
    dirty = json.loads(dirty_first.stdout)
    assert dirty["summary"]["failed"] == 1
    assert dirty["checks"][0] == {
        "name": "a",
        "pass": False,
        "status": "FAIL",
        "detail": "작업 트리에 변경이 있거나 상태를 읽지 못했다.",
    }

    git(root, "add", "note.txt")
    git(root, "commit", "-qm", "whitespace")
    whitespace = run(root, "--root", str(root))
    first = run(root, "--json", "--root", str(root))
    second = run(root, "--root", str(root), "--json")
    assert whitespace.returncode == 1
    assert_report(whitespace, first, second)
    report = json.loads(first.stdout)
    assert report["summary"] == {"passed": 4, "failed": 1, "skipped": 1}
    check = report["checks"][4]
    assert (check["name"], check["status"]) == ("e", "FAIL")
    assert base in check["detail"]

    help_result = run(root, "--help")
    assert help_result.returncode == 0
    help_text = help_result.stdout.decode()
    assert "Usage:" in help_text
    assert "--json" in help_text
    assert "--root PATH" in help_text
    assert "--help" in help_text
