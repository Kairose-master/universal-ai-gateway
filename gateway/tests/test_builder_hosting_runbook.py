"""(속성 ID 없음) LIVE-P622의 런북 검사 결과를 확인한다."""

from pathlib import Path
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/builder_hosting_runbook_check.py"
RUNBOOK = ROOT / "handoff/builder-hosting-runbook.md"


def check(*arguments):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *arguments],
        capture_output=True,
        text=True,
        timeout=10,
    )


def test_live_p622_runbook_passes():
    result = check()
    assert result.returncode == 0, result.stderr


def test_live_p622_unknown_variable(tmp_path):
    source = RUNBOOK.read_text(encoding="utf-8")
    old = "| `BUILDER_PORT` |"
    number = next(i for i, line in enumerate(source.splitlines(), 1) if line.startswith(old))
    document = tmp_path / "unknown.md"
    document.write_text(source.replace(old, "| `BUILDER_UNKNOWN_SETTING` |", 1), encoding="utf-8")

    result = check(str(document))
    assert result.returncode == 1
    assert result.stderr == f"{number}: 템플릿에 없는 환경 변수 또는 잘못된 표 행이다.\n"


@pytest.mark.parametrize(
    "credential",
    [
        "sk-" + "Aa0" * 8,
        "Authorization: Bearer " + "Aa0" * 8,
        "`API_KEY` = `" + "Aa0" * 8 + "`",
        "-----BEGIN PRIVATE KEY-----",
        '"owner-A": "' + "Aa0" * 8 + '"',
    ],
)
def test_live_p622_key_shape(tmp_path, credential):
    source = RUNBOOK.read_text(encoding="utf-8")
    document = tmp_path / "credential.md"
    document.write_text(source + credential + "\n", encoding="utf-8")

    result = check(str(document))
    assert result.returncode == 1
    assert result.stderr == f"{len(source.splitlines()) + 1}: 키 또는 토큰 형태의 값이 있다.\n"
    assert credential not in result.stdout + result.stderr


def test_live_p622_pending_table_required(tmp_path):
    source = RUNBOOK.read_text(encoding="utf-8")
    before, heading, _ = source.partition("## 사용자 확인 대기")
    assert heading
    document = tmp_path / "missing-table.md"
    document.write_text(before + heading + "\n", encoding="utf-8")

    result = check(str(document))
    assert result.returncode == 1
    assert result.stderr == f"{len(before.splitlines()) + 1}: 사용자 확인 대기 표의 데이터 행이 없다.\n"
