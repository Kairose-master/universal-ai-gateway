"""(속성 ID 없음) LIVE-P674 심사 질의응답의 질문 수, 답 길이, 경로, 키 형태와 감사 루트를 확인한다."""

import json
import os
import re
import runpy
import signal
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[2]
DOCUMENT = ROOT / "handoff/judge-qa-ui-additions.md"
MARKDOWN_LINK = re.compile(r"\[[^\]\n]+\]\(([^)\s]+)\)")
BACKTICK = re.compile(r"`([^`\n]+)`")
REPO_PATH = re.compile(r"[A-Za-z0-9_./-]+\.[A-Za-z0-9]+")
QUESTION = re.compile(r"^\| \d+ \|")
BOUNDS = re.compile(r"답은 (\d+)자 이상 (\d+)자 이하다")


def text():
    return DOCUMENT.read_text(encoding="utf-8")


def questions():
    rows = []
    for line in text().splitlines():
        if QUESTION.match(line):
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            assert len(cells) == 6
            rows.append(cells)
    return rows


def bounds():
    found = BOUNDS.search(text())
    assert found, "답 길이 선언을 확인한다."
    low, high = (int(found[1]), int(found[2]))
    assert low == 40 and high == 180
    return low, high


def test_live_p674_question_count():
    """(속성 ID 없음) 질문 행은 15개 이상이다."""
    assert len(questions()) >= 15


def test_live_p674_answer_length():
    """(속성 ID 없음) 각 답은 선언한 길이 안에 있다."""
    low, high = bounds()
    for cells in questions():
        assert low <= len(cells[3]) <= high


def test_live_p674_cited_paths():
    """(속성 ID 없음) 로컬 링크와 백틱 경로는 저장소 안의 파일이다."""
    links = []
    for destination in MARKDOWN_LINK.findall(text()):
        url = urlsplit(destination)
        assert not url.scheme and not url.netloc
        path = (DOCUMENT.parent / unquote(url.path)).resolve()
        links.append(path)
        assert path.is_relative_to(ROOT) and path.is_file()
    assert links
    cited = []
    for inner in BACKTICK.findall(text()):
        for token in REPO_PATH.findall(inner):
            if "/" not in token:
                continue
            path = (ROOT / token).resolve()
            cited.append(path)
            assert path.is_relative_to(ROOT) and path.is_file(), token
    assert cited


def test_live_p674_no_key_shapes():
    """(속성 ID 없음) 문서에 키 또는 토큰 형태가 없다."""
    key_shape = runpy.run_path(str(ROOT / "scripts/builder_hosting_runbook_check.py"))["KEY_SHAPE"]
    for number, line in enumerate(text().splitlines(), 1):
        if key_shape.search(line):
            pytest.fail(f"질의응답 {number}행에 키 형태 문자열이 있다.", pytrace=False)


def _auto_run(directory: Path) -> dict:
    """광장 CLI를 새 세션에서 실행하고, 시간 초과 시 그 세션만 종료한다."""
    proc = subprocess.Popen(
        [
            sys.executable, "-m", "mesh.harness_plaza", "--dir", str(directory),
            "--seed", "42", "--auto", "--json",
        ],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    try:
        stdout, stderr = proc.communicate(timeout=180)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGTERM)
        try:
            stdout, stderr = proc.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            stdout, stderr = proc.communicate()
        raise AssertionError("광장 자동 실행이 180초 안에 끝나지 않았다.") from None
    assert proc.returncode == 0, stderr
    return json.loads(stdout)


def test_live_p674_same_seed_same_audit_root(tmp_path):
    """(속성 ID 없음) 시드 42 자동 실행 두 회의 노드별 감사 루트는 같다."""
    runs = [_auto_run(tmp_path / name) for name in ("first", "second")]
    roots = []
    for run in runs:
        assert run["ok"] and run["state"]["done"]
        roots.append({
            node: audit["audit_root"] for node, audit in run["audit"]["nodes"].items()
        })
    assert len(roots[0]) == 5
    assert roots[0] == roots[1]


@pytest.fixture(scope="module")
def chat_accessibility_output():
    result = subprocess.run(
        [sys.executable, "scripts/ui_a11y_check.py", "--screen", "chat"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    if result.returncode not in (0, 1) or "| PASS |" not in result.stdout:
        pytest.fail("채팅 접근성 검사 결과를 읽을 수 없다.")
    return result.stdout


@pytest.mark.parametrize(
    "finding",
    [
        pytest.param(
            "#jump-latest 이름 누락",
            marks=pytest.mark.xfail(
                strict=True, raises=AssertionError, reason="채팅 아래로 이동 버튼의 접근 가능한 이름이 없다."
            ),
            id="jump-latest",
        ),
        pytest.param(
            "첫 제목 → h2",
            marks=pytest.mark.xfail(
                strict=True, raises=AssertionError, reason="채팅 화면의 첫 제목이 h2다."
            ),
            id="first-heading",
        ),
    ],
)
def test_live_p674_chat_accessibility_finding(chat_accessibility_output, finding):
    """(속성 ID 없음) 심사 답변에 기록된 채팅 접근성 실패 두 줄을 개별 확인한다."""
    assert not any(
        finding in row and "| FAIL |" in row for row in chat_accessibility_output.splitlines()
    ), finding
