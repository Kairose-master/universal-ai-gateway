#!/usr/bin/env python3
"""시드 42의 시나리오 감사 루트를 다시 실행해 핀과 대조한다.

인자로 런 이름(예: M9)을 주면 그 런만 두 번 실행해 대조한다. 인자가 없으면 전체 목록을 돈다.
--list는 핀에 정의된 런 이름을 출력한다. --json은 실행 결과와 요약을 출력한다.
"""

import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
PINS = ROOT / "scripts/scenario_roots.json"
SEED = "42"
MESH_RUNS = {
    "M3": "a2_decision",
    "M4": "a4_protect",
    "M5": "b1_handoff",
    "M6": "b2_deal",
    "M7": "b4_care",
    "M8": "b5_notice",
    "M9": "m9_plaza",
    "M10": "m10_message",
}
MESH_VARIANTS = {
    "M8-kakao": ("M8", ("--channel", "mock-kakao")),
    "M9-2owner": ("M9", ("--owners", "2")),
}
PAYMENT_RUNS = {
    "B3": ("--payment", "mock"),
    "B3-x402": ("--payment", "x402"),
    "B3-x402-v1": ("--payment", "x402", "--x402-version", "1", "--x402-network", "eip155:84532"),
    "B3-x402-sepolia": ("--payment", "x402", "--x402-version", "2", "--x402-network", "eip155:84532"),
}
RUN_NAMES = (*MESH_RUNS, *MESH_VARIANTS, *PAYMENT_RUNS)


def _run_module(module, cwd, *args):
    return subprocess.check_output(
        [sys.executable, "-m", module, "--seed", SEED, *args],
        cwd=cwd, encoding="utf-8",
    )


def _node_roots(document):
    return {node["id"]: node["audit_root"] for node in document["nodes"]}


def run_roots(name):
    if name in PAYMENT_RUNS:
        document = json.loads(_run_module(
            "scripts.scenario_b3_copurchase", ROOT / "gateway",
            *PAYMENT_RUNS[name], "--json",
        ))
        return {"gateway": document["audit_root"]}

    base, options = MESH_VARIANTS.get(name, (name, ()))
    # M8의 채널은 모듈이 파일명에 붙인다. M9 축소판의 런 ID는 직접 넘긴다.
    run_id = base.lower() if base == "M8" else name.lower()
    with TemporaryDirectory(prefix=f"q484-{run_id}-") as directory:
        _run_module(
            f"mesh.scenarios.{MESH_RUNS[base]}", ROOT,
            "--dir", directory, "--run-id", run_id, *options,
        )
        document = json.loads(
            (Path(directory) / f"mesh-run-{name.lower()}.json").read_text(encoding="utf-8")
        )

    roots = _node_roots(document)
    if name == "M3":
        roots.update({f"reject/{node}": root for node, root in _node_roots(document["reject"]).items()})
    if base == "M8":
        roots["gateway-send"] = document["checks"]["gateway_audit_root"]
    return roots


def _root_prefixes(roots):
    if not isinstance(roots, dict):
        return None
    return {node: root[:16] for node, root in sorted(roots.items()) if isinstance(root, str)}


def main(argv=None):
    names = list(sys.argv[1:] if argv is None else argv)
    if names in (["-h"], ["--help"]):
        print("Usage: python scripts/ci_scenario_roots.py [런 이름 ...]")
        print("런 이름: " + " ".join(RUN_NAMES))
        return 0
    list_runs = "--list" in names
    json_output = "--json" in names
    names = [name for name in names if name not in ("--list", "--json")]
    unknown = [name for name in names if name not in RUN_NAMES]
    if unknown:
        print(f"모르는 런 이름: {' '.join(unknown)}", file=sys.stderr)
        return 2
    try:
        pins = json.loads(PINS.read_text(encoding="utf-8"))
        if not isinstance(pins, dict):
            raise ValueError("런별 JSON 객체가 필요하다.")
    except (OSError, ValueError) as error:
        print(f"{PINS.name} 읽기 실패 ({error})", file=sys.stderr)
        return 1

    if list_runs:
        for name in sorted(pins):
            print(name)
        return 0

    extra = pins.keys() - set(RUN_NAMES)
    for name in sorted(extra):
        print(f"{name} 실행 목록에 없는 핀", file=sys.stderr)

    failed = bool(extra)
    results = []
    for name in names or RUN_NAMES:
        samples = []
        for attempt in (1, 2):
            try:
                samples.append(run_roots(name))
            except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
                print(f"{name} {attempt}차 실행 실패 ({error})", file=sys.stderr)
        expected = pins.get(name)
        matched = len(samples) == 2 and samples[0] == samples[1] == expected
        failed |= not matched
        if json_output:
            results.append({
                "name": name,
                "expected": _root_prefixes(expected),
                "actual": _root_prefixes(samples[0]) if samples else None,
                "matched": matched,
            })
        if matched:
            if not json_output:
                print(f"{name} 감사 루트 일치")
        elif len(samples) == 2:
            first, second = samples
            print(f"{name} 감사 루트 불일치", file=sys.stderr)
            print(f"  1차 {first}\n  2차 {second}\n  핀 {expected}", file=sys.stderr)

    if json_output:
        matched_count = sum(result["matched"] for result in results)
        print(json.dumps({
            "runs": results,
            "summary": {"matched": matched_count, "mismatched": len(results) - matched_count},
        }))
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
