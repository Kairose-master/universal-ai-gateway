#!/usr/bin/env python3
"""저장소의 시연 결과 요약과 감사 핀을 모은다."""

import argparse
import hashlib
import json
import re
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "manifest.json"
EVIDENCE = {
    "m1-recording.json",
    "official-recording.json",
    "scenario-list.json",
    "scenario-roots.json",
    "tree-pin.json",
}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def json_bytes(document):
    return (json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def evidence():
    scenario_check = runpy.run_path(str(ROOT / "scripts/ci_scenario_roots.py"))
    official = runpy.run_path(str(ROOT / "scripts/ci_audit_roots.py"))["EXPECTED"]
    pins = read_json(ROOT / "scripts/scenario_roots.json")
    if pins.keys() != set(scenario_check["RUN_NAMES"]):
        raise ValueError("scenario_roots.json과 점검 런 목록이 다르다.")

    m1 = read_json(ROOT / "mesh/fixtures/m1-state.sample.json")
    recording = {
        "run_id": m1["run_id"],
        "seed": m1["seed"],
        "nodes": [{key: node[key] for key in ("id", "audit_root", "records")}
                  for node in sorted(m1["nodes"], key=lambda node: node["id"])],
        "steps": [{key: step[key] for key in ("step", "decision", "reason_code")}
                  for step in m1["steps"]],
    }
    scenarios = {"M1": "mesh.run_demo"}
    scenarios.update({name: "gateway.demo" for name in official})
    scenarios.update({name: "scripts.scenario_b3_copurchase"
                      for name in scenario_check["PAYMENT_RUNS"]})
    for name, module in scenario_check["MESH_RUNS"].items():
        scenarios[name] = f"mesh.scenarios.{module}"
    for name, (base, _) in scenario_check["MESH_VARIANTS"].items():
        scenarios[name] = scenarios[base]

    workflow = (ROOT / ".github/workflows/live-p23.yml").read_text(encoding="utf-8")
    tree_pins = re.findall(r"^\s*expected_tree=([0-9a-f]{40})[ \t]*$", workflow, re.MULTILINE)
    if len(tree_pins) != 1:
        raise ValueError("live-p23.yml에 gateway 트리 핀 한 개가 필요하다.")

    return {
        "m1-recording.json": recording,
        "official-recording.json": {
            name: {"audit_root": root, "pass": True, "steps_auto": auto, "steps_held": held}
            for name, (root, auto, held) in official.items()
        },
        "scenario-list.json": {"runs": scenarios, "seed": int(scenario_check["SEED"])},
        "scenario-roots.json": pins,
        "tree-pin.json": {"gateway": tree_pins[0]},
    }


def entry(name, data):
    return {"name": name, "size": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def generate(directory):
    directory.mkdir(parents=True, exist_ok=True)
    if directory.is_symlink() or any(directory.iterdir()):
        print("출력 디렉터리가 비어 있어야 한다.", file=sys.stderr)
        return 2

    documents = evidence()
    files = {name: json_bytes(documents[name]) for name in sorted(EVIDENCE)}
    manifest = {"files": [entry(name, data) for name, data in files.items()]}
    files[MANIFEST] = json_bytes(manifest)
    try:
        for name, data in files.items():
            with (directory / name).open("xb") as output:
                output.write(data)
    except FileExistsError:
        print("출력 디렉터리가 비어 있어야 한다.", file=sys.stderr)
        return 2
    print("묶음을 생성했다.")
    return 0


def verify(directory):
    manifest_path = directory / MANIFEST
    try:
        if directory.is_symlink() or manifest_path.is_symlink() or not manifest_path.is_file():
            raise ValueError
        manifest = read_json(manifest_path)
        if not isinstance(manifest, dict) or manifest.keys() != {"files"}:
            raise ValueError
        records = manifest["files"]
        names = [record["name"] for record in records]
        if names != sorted(EVIDENCE):
            raise ValueError
        actual_names = {path.name for path in directory.iterdir()}
    except (OSError, ValueError, KeyError, TypeError):
        print(f"불일치 {MANIFEST}", file=sys.stderr)
        return 1

    mismatches = actual_names - EVIDENCE - {MANIFEST}
    for record in records:
        name = record["name"]
        path = directory / name
        try:
            if path.is_symlink() or not path.is_file() or entry(name, path.read_bytes()) != record:
                mismatches.add(name)
        except OSError:
            mismatches.add(name)

    for name in sorted(mismatches):
        print(f"불일치 {name}", file=sys.stderr)
    if mismatches:
        return 1
    print("검증 일치")
    return 0


def main():
    parser = argparse.ArgumentParser(
        usage="python scripts/demo_bundle.py (--out DIR | --verify DIR)",
        description=__doc__,
        formatter_class=UsageFormatter,
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", metavar="DIR", type=Path, help="새 묶음을 생성한다.")
    mode.add_argument("--verify", metavar="DIR", type=Path, help="묶음의 무결성을 검사한다.")
    args = parser.parse_args()
    if args.out is not None and args.out.exists() and not args.out.is_dir():
        print("출력 디렉터리가 필요하다.", file=sys.stderr)
        return 2
    try:
        return generate(args.out) if args.out is not None else verify(args.verify)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"묶음 처리 실패 ({error})", file=sys.stderr)
        return 1


class UsageFormatter(argparse.HelpFormatter):
    def add_usage(self, usage, actions, groups, prefix=None):
        super().add_usage(usage, actions, groups, prefix="Usage: ")


if __name__ == "__main__":
    sys.exit(main())
