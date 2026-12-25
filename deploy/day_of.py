"""빌더 배포 당일 점검을 순서대로 실행한다."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
USAGE = "Usage: python deploy/day_of.py --base URL [--json] [--skip NAME] [--list]"


def extra_steps() -> list[tuple[str, list[str]]]:
    """파일이 있을 때만 healthcheck를 선택 단계로 붙인다."""
    path = ROOT / "deploy" / "healthcheck.py"
    if not path.is_file():
        return []
    return [("healthcheck", [sys.executable, "-B", str(path)])]


def commands(base: str) -> list[tuple[str, list[str]]]:
    py = sys.executable
    deploy = ROOT / "deploy"
    steps = [
        ("env", [py, "-B", str(deploy / "env_check.py"), "--strict"]),
        ("startup", [py, "-B", str(deploy / "startup_check.py"), "--strict"]),
        (
            "endpoint",
            [
                py, "-B", str(deploy / "endpoint_check.py"),
                "--base", base, "--surface", "mcp", "--json", "--extra",
            ],
        ),
        ("smoke", [py, "-B", str(deploy / "smoke_local.py"), "--json"]),
    ]
    return steps + extra_steps()


def run_command(argv: list[str]) -> int:
    """하위 명령을 실행하고 종료 코드만 반환한다."""
    try:
        completed = subprocess.run(
            argv,
            cwd=ROOT,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    except OSError:
        return 127
    return completed.returncode


def format_table(rows: list[dict]) -> str:
    lines = [f"{'name':<12}{'exit_code':<11}result"]
    for row in rows:
        lines.append(f"{row['name']:<12}{row['exit_code']:<11}{row['result']}")
    return "\n".join(lines) + "\n"


def format_json(rows: list[dict]) -> str:
    return json.dumps({"steps": rows}, ensure_ascii=True, separators=(",", ":")) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(add_help=False, usage=USAGE)
    parser.add_argument("--base", default="")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--skip", action="append")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("-h", "--help", action="store_true")
    args = parser.parse_args(argv)

    if args.help:
        names = " ".join(name for name, _command in commands(""))
        print(USAGE)
        print(f"단계: {names}")
        print("환경 점검, 기동 점검, 엔드포인트 점검, 로컬 스모크를 순서대로 실행한다.")
        return 0

    steps = commands(args.base)
    known = [name for name, _command in steps]
    skipped = list(dict.fromkeys(args.skip or []))
    unknown = [name for name in skipped if name not in known]
    if unknown:
        print(f"모르는 단계: {' '.join(unknown)}", file=sys.stderr)
        print(f"알려진 단계: {' '.join(known)}", file=sys.stderr)
        return 2

    if args.list:
        print("\n".join(known))
        return 0

    if not args.base:
        print(USAGE, file=sys.stderr)
        return 2

    skip = set(skipped)
    rows = []
    for name, command in steps:
        if name in skip:
            continue
        code = run_command(command)
        rows.append({
            "name": name,
            "exit_code": code,
            "result": "PASS" if code == 0 else "FAIL",
        })

    sys.stdout.write(format_json(rows) if args.json else format_table(rows))
    return 1 if any(row["result"] == "FAIL" for row in rows) else 0


if __name__ == "__main__":
    raise SystemExit(main())
