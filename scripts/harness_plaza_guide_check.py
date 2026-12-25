"""하네스+광장 운영자 안내서의 스크립트 명령을 확인한다."""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_GUIDE = ROOT / "handoff" / "harness-plaza-operator-guide.md"
USAGE = (
    "Usage: python scripts/harness_plaza_guide_check.py [GUIDE]\n"
    "안내서의 백틱 명령 중 `python scripts/`나 `bash scripts/`로 시작하는 것의 파일 존재와 --help 종료 코드 0을 확인한다.\n"
    "GUIDE를 생략하면 handoff/harness-plaza-operator-guide.md를 읽는다. 어긋나면 줄 번호와 함께 출력하고 종료 코드 1이다."
)
SPAN = re.compile(r"`([^`\n]+)`")
PREFIXES = {"python": "python scripts/", "bash": "bash scripts/"}
TIMEOUT = 30


def commands(text: str) -> list[tuple[int, str, str, str]]:
    """(줄 번호, 명령, 해석기, 스크립트 경로)를 안내서 순서대로 낸다."""
    found = []
    for number, line in enumerate(text.splitlines(), 1):
        for span in SPAN.findall(line):
            command = span.strip()
            for interpreter, prefix in PREFIXES.items():
                if command.startswith(prefix):
                    found.append((number, command, interpreter, command.split()[1]))
    return found


def problem(interpreter: str, script: str) -> str | None:
    path = (ROOT / script).resolve()
    if not path.is_relative_to(ROOT / "scripts") or not path.is_file():
        return "파일이 없다"
    program = [sys.executable] if interpreter == "python" else ["bash"]
    try:
        result = subprocess.run(
            [*program, str(path), "--help"], cwd=ROOT, stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return f"--help가 {TIMEOUT}초 안에 끝나지 않았다"
    if result.returncode != 0:
        return f"--help 종료 코드 {result.returncode}"
    return None


def main(argv: list[str]) -> int:
    if argv and argv[0] in {"-h", "--help"}:
        print(USAGE)
        return 0
    if len(argv) > 1 or (argv and argv[0].startswith("-")):
        print(USAGE, file=sys.stderr)
        return 2
    guide = Path(argv[0]) if argv else DEFAULT_GUIDE
    try:
        text = guide.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        print("안내서를 읽지 못했다.", file=sys.stderr)
        return 2
    found = commands(text)
    failures = []
    for number, command, interpreter, script in found:
        reason = problem(interpreter, script)
        if reason is not None:
            failures.append(f"{number}: {command}: {reason}")
    for line in failures:
        print(line)
    if failures:
        return 1
    print(f"harness-plaza guide OK {len(found)} commands")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
