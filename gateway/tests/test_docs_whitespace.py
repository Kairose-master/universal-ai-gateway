"""LIVE-P519 추적 마크다운의 공백과 파일 끝 개행을 확인한다."""

import os
from pathlib import Path
import re
import subprocess


_ROOT = Path(__file__).resolve().parents[2]
_MIN_DOCS = 350
_MIXED_INDENT = re.compile(rb"^[ \t]*(?: \t|\t )")
KNOWN = {
    (
        "gateway/docs/reviews/codex-review-1.md",
        3,
        "작성일 2026-12-01 (Asia/Seoul)  ".encode("utf-8"),
    ): "리뷰의 작성일과 기준 커밋 사이에 강제 줄바꿈을 유지한다.",
}


def test_live_p519_docs_whitespace():
    tracked = subprocess.check_output(
        ["git", "ls-files", "-z", "--", "*.md"], cwd=_ROOT
    )
    docs = [
        os.fsdecode(path)
        for path in tracked.split(b"\0")
        if path and not path.startswith(b"handoff/queue/")
    ]
    assert len(docs) >= _MIN_DOCS, f"검사 대상 {len(docs)}개, 하한 {_MIN_DOCS}개"

    violations = []
    for path in docs:
        data = (_ROOT / path).read_bytes()
        if not data.endswith(b"\n"):
            violations.append(f"{path}: 파일 끝 개행 누락")
        for number, raw_line in enumerate(data.split(b"\n"), 1):
            line = raw_line.removesuffix(b"\r")
            if line.endswith((b" ", b"\t")) and (path, number, line) not in KNOWN:
                violations.append(f"{path}:{number}: 줄 끝 공백")
            if _MIXED_INDENT.match(line):
                violations.append(f"{path}:{number}: 들여쓰기에 탭과 공백 혼용")

    assert not violations, "\n".join(violations)
