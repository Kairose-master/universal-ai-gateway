import json
from pathlib import Path
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "proposal_marks.py"


def test_live_p495_counts_marks_by_file(tmp_path):
    (tmp_path / "scripts").mkdir()
    script = shutil.copy2(SCRIPT, tmp_path / "scripts")
    proposal = tmp_path / "proposal"
    proposal.mkdir()
    (proposal / "nested").mkdir()
    (proposal / "nested" / "ignored.md").write_text("[근거 필요]", encoding="utf-8")
    (proposal / "ignored.txt").write_text("[근거 필요]", encoding="utf-8")
    (proposal / "empty.md").write_text("", encoding="utf-8")
    (proposal / "draft.md").write_text(
        "(운영 환경에서 확인) (기록 시점 값, 2026-12-01) (기록 시점 값, 2026-12-04)\n"
        "(기록 시점 값, 미정) [근거 필요]\n",
        encoding="utf-8",
    )
    (tmp_path / "README.md").write_text(
        "(제출 시 외부 근거 필요) [근거 필요] [근거 필요]\n", encoding="utf-8"
    )

    result = subprocess.run(
        [sys.executable, script, "--json"], cwd=ROOT, capture_output=True, check=True
    )
    assert json.loads(result.stdout) == {
        "README.md": {
            "(제출 시 외부 근거 필요)": 1,
            "(운영 환경에서 확인)": 0,
            "(기록 시점 값, 날짜)": 0,
            "[근거 필요]": 2,
        },
        "proposal/draft.md": {
            "(제출 시 외부 근거 필요)": 0,
            "(운영 환경에서 확인)": 1,
            "(기록 시점 값, 날짜)": 2,
            "[근거 필요]": 1,
        },
        "proposal/empty.md": {
            "(제출 시 외부 근거 필요)": 0,
            "(운영 환경에서 확인)": 0,
            "(기록 시점 값, 날짜)": 0,
            "[근거 필요]": 0,
        },
    }


def test_live_p495_repository_table():
    result = subprocess.run(
        [sys.executable, str(SCRIPT)], cwd=ROOT, capture_output=True, encoding="utf-8"
    )
    assert result.returncode == 0
    assert result.stdout.strip()
    assert "| README.md |" in result.stdout
    assert "| proposal/" in result.stdout

    report = subprocess.run(
        [sys.executable, str(SCRIPT), "--json"], cwd=ROOT, capture_output=True, check=True
    )
    counts = json.loads(report.stdout)
    columns = result.stdout.splitlines()[0].strip("|").split("|")
    marks = [column.strip() for column in columns[1:]]
    rows = {}
    for line in result.stdout.splitlines()[2:]:
        name, *values = (cell.strip() for cell in line.strip("|").split("|"))
        rows[name] = dict(zip(marks, map(int, values), strict=True))
    assert rows == counts
