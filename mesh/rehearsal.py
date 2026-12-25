"""고정 루프백 포트에서 M9 리허설을 실행한다."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from unittest.mock import patch

from . import launch
from .scenarios import m9_plaza

PORTS = {
    "gateway": 19000,
    "shared": 19001,
    "private-A": 19011,
    "private-B": 19012,
    "private-C": 19013,
}


class PortUnavailable(RuntimeError):
    """고정 포트를 사용할 수 없다."""


def _init_fixed(directory: Path, *, seed: int, run_id: str, ports: dict[str, int],
                owner_c: bool) -> dict:
    topo = launch.init(directory, seed=seed, run_id=run_id, owner_c=owner_c,
                       ports={node: PORTS[node] for node in ports})
    reason = launch._preflight_ports(topo["nodes"])
    if reason:
        raise PortUnavailable(reason)
    return topo


def _run(directory: Path, owners: int) -> dict:
    # M9 실행에서 포트 선택만 교체한다. 기동, 서명, 검사와 회수는 시나리오가 맡는다.
    with patch.object(m9_plaza, "init", _init_fixed):
        return m9_plaza.run(directory, owners=owners, default_ports=True)


def _print_table(result: dict) -> None:
    print("| 단계 | 요청 | 판정 | 사유 | HTTP | 결과 |")
    print("| --- | --- | --- | --- | --- | --- |")
    for step in result["steps"]:
        fields = ("decision", "reason_code", "http")
        passed = all(step[key] == step["expected"][key] for key in fields)
        http = ", ".join(map(str, step["http"]))
        print(f"| {step['step']} | {step['actor']} {step['op']} | {step['decision']} | "
              f"{step['reason_code']} | {http} | {'통과' if passed else '실패'} |")
    print("통과" if result["ok"] else f"실패 · {result['error']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", required=True, type=Path, help="새 묶음 작업 디렉터리")
    parser.add_argument("--out", required=True, type=Path, help="결과 JSON 파일")
    parser.add_argument("--owners", type=int, choices=(2, 3), default=3)
    parser.add_argument("--json", action="store_true", help="표준 출력에 결과 JSON 표시")
    args = parser.parse_args(argv)

    directory = args.dir.resolve()
    output_path = args.out.resolve()
    reserved = {*launch.bundles_for(m9_plaza.RUN_ID), "ca", "logs", "work", "topology.json"}
    output_conflict = args.out.exists() or args.out.is_symlink() or (
        output_path.is_relative_to(directory) and (
            output_path.parent != directory or output_path.name in reserved
            or output_path.name.startswith("mesh-run-")
        )
    )
    result = {"owners": list(m9_plaza.OWNERS[:args.owners]), "steps": [], "ok": False}
    try:
        if output_conflict:
            raise FileExistsError
        doc = _run(directory, args.owners)
        passed = m9_plaza.ok(doc)
        result = {**doc, "ok": passed}
        if not passed:
            result["error"] = "단계 또는 감사 검사 실패"
    except FileExistsError:
        result["error"] = "출력 경로가 기존 파일 또는 묶음 경로와 겹친다"
    except PortUnavailable as exc:
        result["error"] = str(exc)
    except SystemExit:
        result["error"] = "묶음 생성 실패"
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError):
        result["error"] = "묶음 생성, 노드 기동 또는 요청 실행 실패"

    payload = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    try:
        if not output_conflict:
            with args.out.open("x", encoding="utf-8") as output:
                output.write(payload)
    except OSError:
        result["ok"] = False
        result["error"] = "결과 파일 생성 실패"
        payload = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    if args.json:
        print(payload, end="")
    else:
        _print_table(result)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
