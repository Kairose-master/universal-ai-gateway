"""(속성 ID 없음) LIVE-P645 12/7 빌더 예행 연습의 목록, 옵션, 달력 요일을 확인한다."""

import subprocess
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/builder_rehearsal_1207.sh"
DOC = ROOT / "handoff/builder-rehearsal-1207.md"
WEEKDAYS = "월화수목금토일"
NAMES = (
    "agent-guide",
    "open-guide",
    "hosting-runbook",
    "git-build-root",
    "git-build-deploy",
    "prep-check",
    "mcp-smoke",
    "mcp-conformance",
    "tools-list",
    "run-mimic",
    "demo-link-tools",
    "demo-link-mimic",
    "demo-link-audit",
)
PENDING = ("비밀번호 설정", "로그인", "배포 단추", "키 등록", "운영자 질문")


def _run(*args):
    return subprocess.run(
        ["bash", str(SCRIPT), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )


def test_live_p645_list():
    """(속성 ID 없음) --list는 고정 순서를 두 번 같게 출력한다."""
    first = _run("--list")
    second = _run("--list")
    assert first.returncode == 0
    assert second.returncode == 0
    assert first.stderr == ""
    assert second.stderr == ""
    assert first.stdout == second.stdout
    assert first.stdout.splitlines() == list(NAMES)


def test_live_p645_bad_option():
    """(속성 ID 없음) 알 수 없는 옵션과 겹친 옵션은 종료 코드 2다."""
    unknown = _run("--no-such")
    both = _run("--json", "--list")
    assert unknown.returncode == 2
    assert both.returncode == 2
    assert unknown.stdout == ""
    assert both.stdout == ""
    assert "지원하지 않는 옵션이다." in unknown.stderr
    assert "지원하지 않는 옵션이다." in both.stderr


def test_live_p645_calendar_weekdays():
    """(속성 ID 없음) 2026-12-07부터 2026-12-11의 요일이 실제 요일과 같다."""
    assert date(2026, 12, 7).weekday() == 0
    rows = []
    for line in DOC.read_text(encoding="utf-8").splitlines():
        if not line.startswith("| 2026-12-"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 2 or not cells[1].endswith("요일"):
            continue
        rows.append((cells[0], cells[1][0]))
    expected = [date(2026, 12, day) for day in range(7, 12)]
    assert [iso for iso, _short in rows] == [item.isoformat() for item in expected]
    for item, (iso, short) in zip(expected, rows, strict=True):
        assert iso == item.isoformat()
        assert short == WEEKDAYS[item.weekday()]
    text = DOC.read_text(encoding="utf-8")
    for phrase in PENDING:
        assert phrase in text
