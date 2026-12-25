#!/usr/bin/env python3
"""Run W1–W3 and write or verify their chat replay fixtures."""

import argparse
from importlib.machinery import ModuleSpec
from importlib.util import module_from_spec
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "gateway"))

# Keep workflow-relative imports inside gateway/scripts, without resolving the
# shared top-level "scripts" namespace.
scripts_spec = ModuleSpec("_gateway_demo_scripts", loader=None, is_package=True)
scripts_spec.submodule_search_locations = [str(ROOT / "gateway/scripts")]
sys.modules[scripts_spec.name] = module_from_spec(scripts_spec)

from _gateway_demo_scripts.demo_run import print_text
from _gateway_demo_scripts.replay import json_bytes
from _gateway_demo_scripts.workflows import run_workflows

TRACES = ROOT / "demo/traces"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write-traces", action="store_true")
    mode.add_argument("--check-traces", action="store_true")
    args = parser.parse_args()

    runs = run_workflows()
    results = [result for result, _ in runs]
    passed = all(result["pass"] for result in results)
    if args.write_traces and passed:
        TRACES.mkdir(parents=True, exist_ok=True)
    if args.write_traces or args.check_traces:
        artifacts = {f"{screen['id'].lower()}.json": json_bytes(screen) for _, screen in runs}
        artifacts["schema.json"] = (ROOT / "gateway/scripts/replay.schema.json").read_bytes()
        for name, content in artifacts.items():
            path = TRACES / name
            if args.write_traces and passed:
                path.write_bytes(content)
            elif args.check_traces and (not path.is_file() or path.read_bytes() != content):
                passed = False
                print(f"Trace mismatch: {path.name}", file=sys.stderr)
    if args.json:
        sys.stdout.buffer.write(json_bytes({"pass": passed, "scenarios": results}))
    else:
        for result in results:
            print_text(result)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
