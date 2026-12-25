"""끝난 시험이 남긴 mesh.node 프로세스를 보고한다.

프로세스 목록은 `ps -ww -eo pid,ppid,etimes,pcpu,args`다. `-ww`는 인자 잘림을 막는다.
`scripts/ci_gate.sh`와 `scripts/final4.sh`는 pytest로 mesh 시험을 돌리고, 그 시험이
`python -m mesh.node --bundle <경로> --role gateway|shared|private`로 노드를 띄운다.
인자 열을 공백으로 나누어 `mesh.node` 토큰과 `--bundle` 경로를 읽는다.
`--bundle=<경로>`와 `--role=<역할>`도 같은 값으로 본다.

기본 실행은 총 개수, 번들별 개수, 오래된 순 상위 N, CPU 합만 출력한다.
`--kill`은 번들 경로가 없고 현재 인자도 같은 프로세스만 SIGTERM으로 종료한다.
신호를 보내기 전에 대상 PID를 출력한다. 번들 경로가 있으면 종료하지 않는다.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import signal
import subprocess
import sys
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

PS_COMMAND = ("ps", "-ww", "-eo", "pid,ppid,etimes,pcpu,args")
LINE = re.compile(
    r"^\s*(?P<pid>[0-9]+)\s+(?P<ppid>[0-9]+)\s+(?P<age>[0-9]+)\s+"
    r"(?P<cpu>[0-9]+(?:\.[0-9]+)?)\s+(?P<args>\S.*)$"
)
DEFAULT_TOP = 20


@dataclass(frozen=True)
class NodeProcess:
    pid: int
    ppid: int
    age: int
    cpu: Decimal
    bundle: str
    role: str
    exists: bool

    def as_dict(self) -> dict:
        return {
            "age": self.age,
            "bundle": self.bundle,
            "cpu": format_cpu(self.cpu),
            "exists": self.exists,
            "pid": self.pid,
            "ppid": self.ppid,
            "role": self.role,
        }


def format_cpu(value: Decimal) -> str:
    return f"{value:.1f}"


def parse_invocation(args: str) -> tuple[str, str] | None:
    tokens = args.split()
    if "mesh.node" not in tokens:
        return None
    bundle = None
    role = ""
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token == "--bundle" and index + 1 < len(tokens):
            bundle = tokens[index + 1]
            index += 2
            continue
        if token.startswith("--bundle=") and token != "--bundle=":
            bundle = token.split("=", 1)[1]
            index += 1
            continue
        if token == "--role" and index + 1 < len(tokens):
            role = tokens[index + 1]
            index += 2
            continue
        if token.startswith("--role=") and token != "--role=":
            role = token.split("=", 1)[1]
            index += 1
            continue
        index += 1
    if not bundle:
        return None
    return bundle, role


def parse_ps(text: str) -> list[NodeProcess]:
    found = {}
    for line in text.splitlines():
        match = LINE.fullmatch(line.rstrip())
        if match is None:
            continue
        parsed = parse_invocation(match["args"])
        if parsed is None:
            continue
        bundle, role = parsed
        pid = int(match["pid"])
        if pid in found:
            continue
        found[pid] = NodeProcess(
            pid=pid,
            ppid=int(match["ppid"]),
            age=int(match["age"]),
            cpu=Decimal(match["cpu"]),
            bundle=bundle,
            role=role,
            exists=Path(bundle).exists(),
        )
    return [found[pid] for pid in sorted(found)]


def select_processes(processes: list[NodeProcess], min_age: int) -> list[NodeProcess]:
    chosen = [item for item in processes if item.age >= min_age]
    chosen.sort(key=lambda item: (-item.age, item.pid, item.bundle))
    return chosen


def bundle_rows(processes: list[NodeProcess]) -> list[dict]:
    grouped = defaultdict(list)
    for item in processes:
        grouped[item.bundle].append(item)
    rows = []
    for bundle in sorted(grouped):
        items = grouped[bundle]
        rows.append({
            "bundle": bundle,
            "count": len(items),
            "cpu_sum": format_cpu(sum((item.cpu for item in items), Decimal(0))),
            "exists": items[0].exists,
        })
    return rows


def report_payload(processes: list[NodeProcess], min_age: int, top: int,
                   kill_pids: list[int]) -> dict:
    return {
        "bundles": bundle_rows(processes),
        "count": len(processes),
        "cpu_sum": format_cpu(sum((item.cpu for item in processes), Decimal(0))),
        "kill_pids": kill_pids,
        "min_age": min_age,
        "oldest": [item.as_dict() for item in processes[:top]],
        "top": top,
    }


def render_text(payload: dict, announce: bool) -> str:
    lines = []
    if announce:
        lines.extend(f"SIGTERM {pid}" for pid in payload["kill_pids"])
    lines.append(f"총 개수: {payload['count']}")
    lines.append(f"CPU 합: {payload['cpu_sum']}")
    lines.append("번들별 개수:")
    for row in payload["bundles"]:
        lines.append(f"{row['bundle']} {row['count']}")
    lines.append("오래된 순:")
    for item in payload["oldest"]:
        state = "있음" if item["exists"] else "없음"
        role = item["role"] or "-"
        lines.append(
            f"{item['age']} {item['pid']} {item['ppid']} {item['cpu']} "
            f"{item['bundle']} {role} {state}"
        )
    return "\n".join(lines) + "\n"


def cmdline(pid: int) -> str | None:
    try:
        raw = Path(f"/proc/{pid}/cmdline").read_bytes()
    except OSError:
        return None
    return " ".join(part.decode("utf-8", "replace") for part in raw.split(b"\0") if part)


def still_target(pid: int, bundle: str) -> bool:
    # PID가 재사용되면 다른 프로세스에 신호가 가지 않도록 현재 인자를 다시 읽는다.
    if pid <= 1 or pid == os.getpid() or Path(bundle).exists():
        return False
    text = cmdline(pid)
    if text is None:
        return False
    tokens = text.split()
    if "mesh.node" not in tokens:
        return False
    return bundle in tokens or f"--bundle={bundle}" in tokens


def confirmed_targets(processes: list[NodeProcess]) -> list[NodeProcess]:
    return [
        item for item in processes
        if not item.exists and still_target(item.pid, item.bundle)
    ]


def read_ps(path: Path | None) -> str:
    if path is not None:
        return path.read_text(encoding="utf-8")
    env = dict(os.environ)
    env["LC_ALL"] = "C"
    result = subprocess.run(PS_COMMAND, check=False, capture_output=True, text=True, env=env)
    if result.returncode != 0:
        raise OSError(result.stderr.strip() or "ps 실패")
    return result.stdout


def emit_signals(targets: list[NodeProcess]) -> None:
    for item in targets:
        if not still_target(item.pid, item.bundle):
            continue
        try:
            os.kill(item.pid, signal.SIGTERM)
        except ProcessLookupError:
            continue


def nonnegative_int(value: str) -> int:
    if not re.fullmatch(r"[0-9]+", value):
        raise argparse.ArgumentTypeError("0 이상의 정수가 필요하다.")
    return int(value)


def positive_int(value: str) -> int:
    if not re.fullmatch(r"[0-9]+", value) or int(value) < 1:
        raise argparse.ArgumentTypeError("1 이상의 정수가 필요하다.")
    return int(value)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--min-age", type=nonnegative_int, default=0, metavar="SEC",
                        help="이 초 미만인 프로세스는 보고와 종료에서 뺀다")
    parser.add_argument("--top", type=positive_int, default=DEFAULT_TOP, metavar="N",
                        help="오래된 순으로 표시할 개수")
    parser.add_argument("--json", action="store_true", help="JSON으로 출력한다")
    parser.add_argument("--kill", action="store_true",
                        help="번들 경로가 없는 프로세스만 SIGTERM으로 종료한다")
    parser.add_argument("--ps-file", type=Path, default=None, metavar="FILE",
                        help="ps 출력 파일. 생략하면 현재 프로세스 목록을 읽는다")
    args = parser.parse_args(argv)
    try:
        text = read_ps(args.ps_file)
    except (OSError, UnicodeError) as exc:
        parser.error(str(exc))
    selected = select_processes(parse_ps(text), args.min_age)
    targets = confirmed_targets(selected) if args.kill else []
    payload = report_payload(selected, args.min_age, args.top, [item.pid for item in targets])
    if args.json:
        if targets:
            sys.stderr.write("".join(f"SIGTERM {item.pid}\n" for item in targets))
            sys.stderr.flush()
        sys.stdout.write(json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n")
        sys.stdout.flush()
    else:
        sys.stdout.write(render_text(payload, announce=bool(targets)))
        sys.stdout.flush()
    emit_signals(targets)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
