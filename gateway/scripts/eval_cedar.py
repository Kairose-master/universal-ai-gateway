"""Evaluate the gateway's Cedar fixtures locally."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "policies/schema.cedarschema"
POLICIES = ROOT / "policies/gateway.cedar"
TUPLES = ROOT / "fixtures/tuples/project-members.json"
REQUESTS = ROOT / "fixtures/cedar/requests.json"
REPETITIONS = 10


def load_requests():
    return json.loads(REQUESTS.read_text(encoding="utf-8"))


def cedar_cli(cli, request, entities):
    # Anonymous descriptors supply the CLI's JSON inputs on Linux.
    with (
        os.fdopen(os.memfd_create("cedar-request"), "w", encoding="utf-8") as req,
        os.fdopen(os.memfd_create("cedar-entities"), "w", encoding="utf-8") as store,
    ):
        json.dump(request, req)
        json.dump(entities, store)
        req.flush()
        store.flush()
        result = subprocess.run(
            [cli, "authorize", "--schema", str(SCHEMA), "--policies", str(POLICIES),
             "--request-json", f"/proc/self/fd/{req.fileno()}",
             "--entities", f"/proc/self/fd/{store.fileno()}"],
            pass_fds=(req.fileno(), store.fileno()),
            capture_output=True, text=True, timeout=30,
        )
    decision = result.stdout.strip()
    if (result.returncode, decision) not in {(0, "ALLOW"), (2, "DENY")}:
        raise RuntimeError(f"Cedar CLI evaluation failed: {result.stdout}{result.stderr}")
    return decision.lower()


def evaluate_request(case):
    from gateway.cedar_runtime import case_inputs, evaluate, load_relations

    request, entities = case_inputs(case, load_relations(TUPLES))
    cli = shutil.which("cedar")
    if cli:
        return cedar_cli(cli, request, entities)
    return evaluate(request, entities)


def evaluate_repeated(case):
    return [evaluate_request(case) for _ in range(REPETITIONS)]


def main():
    if sys.argv[1:] in (["-h"], ["--help"]):
        print("Usage: python gateway/scripts/eval_cedar.py")
        print("Cedar 판정을 로컬 픽스처와 대조한다.")
        return 0

    from importlib.util import find_spec

    sys.path.insert(0, str(ROOT))
    if find_spec("cedarpy") is None:
        interpreter = ROOT / ".venv/bin/python"
        if interpreter.is_file() and Path(sys.executable) != interpreter:
            os.execv(interpreter, [str(interpreter), "-B", str(Path(__file__).resolve())])
        sys.exit("Install cedarpy in .venv.")

    passed = True
    for case in load_requests():
        decisions = evaluate_repeated(case)
        stable = len(set(decisions)) == 1
        matched = stable and decisions[0] == case["expected"]
        passed &= matched
        print(f'{case["property_id"]} {"PASS" if matched else "FAIL"} '
              f'expected={case["expected"]} actual={",".join(dict.fromkeys(decisions))} '
              f'stable={stable} runs={len(decisions)}')
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
