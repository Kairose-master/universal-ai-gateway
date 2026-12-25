"""(속성 ID 없음) LIVE-P682 인수인계 색인의 링크, 최신 상태와 키 형태를 확인한다."""

import json
import os
import re
import signal
import runpy
import subprocess
import sys
from html import unescape
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[2]
HANDOFF = ROOT / "handoff"
INDEX = HANDOFF / "index.md"
GENERATOR = ROOT / "scripts/handoff_index.py"
LINK = re.compile(r"\[[^\]\n]+\]\(([^)\s]+)\)")


def test_live_p682_links():
    """(속성 ID 없음) 문서별 표 링크와 먼저 읽을 문서 링크가 모두 존재한다."""
    text = INDEX.read_text(encoding="utf-8")
    destinations = []
    for target in LINK.findall(text):
        url = urlsplit(target)
        assert not (url.scheme or url.netloc or url.query or url.fragment)
        path = (HANDOFF / unquote(url.path)).resolve()
        assert path.parent == HANDOFF and path.is_file()
        destinations.append(path)

    first_reads = destinations[:5]
    table_links = destinations[5:]
    assert len(set(first_reads)) == 5
    assert set(first_reads) <= set(table_links)
    assert len(table_links) == len(set(table_links))
    assert set(table_links) == set(HANDOFF.glob("*.md")) - {INDEX}


def test_live_p682_current():
    """(속성 ID 없음) 색인 검사는 저장된 색인을 그대로 두고 성공한다."""
    original = INDEX.read_bytes()
    result = subprocess.run(
        [sys.executable, str(GENERATOR), "--check"],
        cwd=ROOT,
        capture_output=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr.decode("utf-8")
    assert INDEX.read_bytes() == original


def test_live_p682_unknown_option():
    """(속성 ID 없음) 등록하지 않은 옵션은 종료 코드 2를 반환한다."""
    result = subprocess.run(
        [sys.executable, str(GENERATOR), "--unknown"],
        cwd=ROOT,
        capture_output=True,
        timeout=10,
    )
    assert result.returncode == 2


def test_live_p682_no_key_shapes():
    """(속성 ID 없음) 색인에 운영 런북 검사기의 키 형태가 없다."""
    checker = ROOT / "scripts/builder_hosting_runbook_check.py"
    key_shape = runpy.run_path(str(checker))["KEY_SHAPE"]
    for number, line in enumerate(INDEX.read_text(encoding="utf-8").splitlines(), 1):
        if key_shape.search(line) or key_shape.search(unescape(line)):
            pytest.fail(f"색인 {number}행에 키 형태 문자열이 있다.", pytrace=False)


def test_same_seed_same_plaza_audit_root(tmp_path):
    """(속성 ID 없음) 시드 42의 실제 광장 실행 두 회는 노드별 감사 루트가 같다."""
    transcripts = []
    roots = []
    for name in ("first", "second"):
        command = [
            sys.executable, "-m", "mesh.harness_plaza",
            "--dir", str(tmp_path / name), "--seed", "42", "--auto", "--json",
        ]
        with subprocess.Popen(
            command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            start_new_session=True,
        ) as process:
            try:
                stdout, stderr = process.communicate(timeout=90)
            finally:
                try:
                    os.killpg(process.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
        assert process.returncode == 0, stderr.decode("utf-8")
        result = json.loads(stdout)
        assert result["ok"] and result["state"]["done"] and result["audit"]["ok"]
        assert len(result["audit"]["nodes"]) == 5
        roots.append({node: record["audit_root"] for node, record in result["audit"]["nodes"].items()})
        transcripts.append(stdout)

    assert roots[0] == roots[1]
    assert transcripts[0] == transcripts[1]
