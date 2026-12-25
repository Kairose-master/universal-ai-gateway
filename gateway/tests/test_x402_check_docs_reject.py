"""(속성 ID 없음) x402 점검 문서의 현재 v1 거부 문장을 스크립트 출력과 비교한다."""

import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "gateway/scripts/scenario_b3_copurchase.py"
OLD = "x402 v1 requires eip155:84532; mock:test has no v1 name"
ERROR_QUOTE = re.compile(r"`(scenario_b3_copurchase\.py: error: [^`]+)`")
CURRENT = (
    "handoff/x402-decision-inputs-check.md",
    "handoff/x402-demo-script-check.md",
    "handoff/x402-variants-run.md",
)
DATED = "handoff/rehearsal-rerun-1204.md"
OPTIONS = ["--seed", "42", "--payment", "x402", "--x402-version", "1", "--json"]


def _run(work: Path, extra: list[str]) -> subprocess.CompletedProcess[str]:
    work.mkdir(parents=True, exist_ok=True)
    return subprocess.run(
        [sys.executable, str(SCRIPT), *OPTIONS, *extra],
        cwd=work,
        env={
            **os.environ,
            "PYTHONPATH": os.pathsep.join((str(ROOT / "gateway"), str(ROOT))),
        },
        capture_output=True,
        encoding="utf-8",
        timeout=30,
    )


def test_live_p747_check_docs_reject(tmp_path):
    """LIVE-P747. 네 문서의 현재 거부 문장이 시드 42 실행의 표준 오류 마지막 줄과 같다."""
    first = _run(tmp_path / "once", [])
    second = _run(tmp_path / "twice", [])
    explicit = _run(tmp_path / "network", ["--x402-network", "mock:test"])
    assert first.returncode == 2
    assert second.returncode == 2
    assert explicit.returncode == 2
    assert first.stdout == ""
    assert second.stdout == ""
    assert explicit.stdout == ""
    last = first.stderr.splitlines()[-1]
    assert second.stderr.splitlines()[-1] == last
    assert explicit.stderr.splitlines()[-1] == last
    assert OLD not in last
    assert list((tmp_path / "once").iterdir()) == []

    for relative in CURRENT:
        text = (ROOT / relative).read_text(encoding="utf-8")
        assert OLD not in text, relative
        quotes = ERROR_QUOTE.findall(text)
        assert quotes, relative
        assert quotes == [last] * len(quotes), relative

    dated = (ROOT / DATED).read_text(encoding="utf-8")
    historical, marker, current = dated.partition("## 현재 출력")
    assert marker == "## 현재 출력"
    assert OLD in historical
    assert last not in historical
    assert ERROR_QUOTE.findall(current) == [last]
