"""LIVE-P623 작업 보고서에서 추출한 SHA의 커밋 객체를 확인한다."""

import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SHA = re.compile(r"(?<![0-9a-f])[0-9a-f]{40}(?![0-9a-f])")

KNOWN_MISSING = {
    "q619-report.md": "감사 루트의 일부(40자리 16진수)",
    "q624-report.md": "지갑 주소의 일부(40자리 16진수)",
    "q628-report.md": "감사 루트의 일부(40자리 16진수)",
    "q635-report.md": "감사 루트의 일부(40자리 16진수)",
    "q642-report.md": "감사 루트의 일부(40자리 16진수)",
    "q646-report.md": "감사 루트와 트리 해시(40자리 16진수)",
    "q648-report.md": "트리 해시(40자리 16진수)",
    "q650-report.md": "감사 루트의 일부(40자리 16진수)",
    "q652-report.md": "감사 루트의 일부(40자리 16진수)",
    "q660-report.md": "트리 해시(40자리 16진수)",
    "q664-report.md": "트리 해시와 감사 루트의 일부(40자리 16진수)",
    "q670-report.md": "HTML SHA-256의 일부(40자리 16진수)",
    "q676-report.md": "P23 트리 해시(40자리 16진수)",
    "q119-report.md": "긴 16진수 값의 일부",
    "q121-report.md": "긴 16진수 값의 일부",
    "q124-report.md": "긴 16진수 값의 일부",
    "q470-report.md": "긴 16진수 값의 일부",
    "q472b-report.md": "긴 16진수 값의 일부",
    "q475-report.md": "긴 16진수 값의 일부",
    "q476-report.md": "긴 16진수 값의 일부",
    "q479-report.md": "긴 16진수 값의 일부",
    "q482-report.md": "긴 16진수 값의 일부",
    "q486-report.md": "긴 16진수 값의 일부",
    "q489-report.md": "긴 16진수 값의 일부",
    "q490-report.md": "긴 16진수 값의 일부",
    "q491-report.md": "긴 16진수 값의 일부",
    "q492-report.md": "긴 16진수 값의 일부",
    "q494-report.md": "긴 16진수 값의 일부",
    "q496-report.md": "긴 16진수 값의 일부",
    "q499-report.md": "긴 16진수 값의 일부",
    "q500-report.md": "긴 16진수 값의 일부",
    "q504-report.md": "긴 16진수 값의 일부",
    "q506-report.md": "긴 16진수 값의 일부",
    "q513-report.md": "긴 16진수 값의 일부",
    "q520-report.md": "긴 16진수 값의 일부",
    "q521-report.md": "긴 16진수 값의 일부",
    "q523-report.md": "긴 16진수 값의 일부",
    "q524-report.md": "긴 16진수 값의 일부",
    "q527-report.md": "Git 트리 해시",
    "q539-report.md": "Git 트리 해시",
    "q542-report.md": "긴 16진수 값의 일부",
    "q545-report.md": "긴 16진수 값의 일부, 수취인 주소",
    "q547-report.md": "긴 16진수 값의 일부",
    "q549-report.md": "Git 트리 해시",
    "q550-report.md": "Git 트리 해시",
    "q551-report.md": "긴 16진수 값의 일부",
    "q552-report.md": "Git 트리 해시",
    "q554-report.md": "Git 트리 해시",
    "q555-report.md": "긴 16진수 값의 일부",
    "q558-report.md": "Git 트리 해시",
    "q559-report.md": "긴 16진수 값의 일부",
    "q565-report.md": "긴 16진수 값의 일부",
    "q566-report.md": "수취인 주소",
    "q568-report.md": "긴 16진수 값의 일부",
    "q571-report.md": "Git 트리 해시",
    "q572-report.md": "Git 트리 해시",
    "q573-report.md": "Git 트리 해시",
    "q578-report.md": "긴 16진수 값의 일부",
    "q579-report.md": "Git 트리 해시",
    "q581-report.md": "Git 트리 해시",
    "q585-report.md": "긴 16진수 값의 일부",
    "q597-report.md": "수취인 주소",
    "q599-report.md": "긴 16진수 값의 일부",
    "q600-report.md": "현재 저장소에 없는 과거 커밋",
    "q602-report.md": "긴 16진수 값의 일부, 수취인 주소",
    "q605-report.md": "Git 트리 해시",
    "q607-report.md": "현재 저장소에 없는 과거 커밋",
    "q611-report.md": "Git 트리 해시, 긴 16진수 값의 일부",
    "q613-report.md": "Git 트리 해시",
    "q616-report.md": "Git 트리 해시",
}


def test_live_p623_report_commit_shas():
    """LIVE-P623 누락된 커밋을 보고서의 줄 번호와 함께 출력한다."""
    failures = []
    exists = {}

    for path in sorted((ROOT / "handoff").glob("q*-report.md")):
        if not path.is_file():
            continue
        for line_number, line in enumerate(
            path.read_text(encoding="utf-8").splitlines(), start=1
        ):
            for sha in SHA.findall(line):
                if sha not in exists:
                    result = subprocess.run(
                        ["git", "cat-file", "-e", f"{sha}^{{commit}}"],
                        cwd=ROOT,
                        capture_output=True,
                    )
                    exists[sha] = result.returncode == 0
                if not exists[sha] and path.name not in KNOWN_MISSING:
                    failures.append(f"{path.relative_to(ROOT)}:{line_number} {sha}")

    if failures:
        shallow = subprocess.check_output(
            ["git", "rev-parse", "--is-shallow-repository"], cwd=ROOT, text=True
        ).strip()
        message = ["커밋 객체를 확인할 수 없는 보고서 SHA가 있다."]
        if shallow == "true":
            message.append("git fetch --unshallow 필요")
        pytest.fail("\n".join(message + failures), pytrace=False)
