#!/usr/bin/env python3
"""시드 42의 하네스 광장 전체 실행 결과를 핀과 대조한다."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
PINS = ROOT / "scripts" / "harness_plaza_pin.json"


def run_hash(owners: int) -> str | None:
    with TemporaryDirectory(prefix="harness-plaza-") as directory:
        command = [
            sys.executable, "-m", "mesh.harness_plaza",
            "--dir", directory, "--seed", "42", "--auto", "--json",
        ]
        if owners == 2:
            command.extend(("--owners", "2"))
        result = subprocess.run(command, cwd=ROOT, capture_output=True, encoding="utf-8")

    error_lines = result.stderr.splitlines()
    if (
        owners == 2
        and result.returncode == 2
        and "harness_plaza.py: error: unrecognized arguments: --owners 2" in error_lines
    ):
        return None
    result.check_returncode()
    document = json.loads(result.stdout)
    canonical = json.dumps(document, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return "sha256:" + hashlib.sha256(canonical).hexdigest()


def main(argv=None, *, pin_path: Path = PINS) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    usage = "Usage: python scripts/harness_plaza_pin_check.py [--update]"
    if args in (["-h"], ["--help"]):
        print(usage)
        print(__doc__)
        print("--update는 새 핀 값을 출력한다.")
        return 0
    if args not in ([], ["--update"]):
        print(usage, file=sys.stderr)
        return 2

    actual = {}
    for owners in (3, 2):
        mode = f"owners{owners}"
        try:
            actual[mode] = run_hash(owners)
        except (OSError, ValueError, subprocess.CalledProcessError):
            print(f"harness-plaza pin 실행 실패 {mode}", file=sys.stderr)
            return 1
        if actual[mode] is None:
            print(f"harness-plaza pin 건너뜀 {mode}", file=sys.stderr)

    if args == ["--update"]:
        print(json.dumps(actual, indent=2))
        return 0

    try:
        expected = json.loads(pin_path.read_text(encoding="utf-8"))
        if not isinstance(expected, dict):
            raise ValueError("핀은 JSON 객체여야 한다.")
    except (OSError, ValueError):
        print("harness-plaza pin 읽기 실패 owners3 owners2", file=sys.stderr)
        return 1

    mismatches = [mode for mode, value in actual.items() if mode not in expected or expected[mode] != value]
    if mismatches:
        print("harness-plaza pin 불일치 " + " ".join(mismatches), file=sys.stderr)
        return 1
    if expected.keys() != actual.keys():
        print("harness-plaza pin 형식 오류 owners3 owners2", file=sys.stderr)
        return 1

    checked = [mode for mode, value in actual.items() if value is not None]
    print("harness-plaza pin OK " + " ".join(checked))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
