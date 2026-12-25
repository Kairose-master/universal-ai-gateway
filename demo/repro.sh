#!/usr/bin/env bash
# Run each scenario ten times in fresh processes under mixed locale and timezone settings.
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ -n "${DEMO_PYTHON:-}" ]]; then
    interpreter="$DEMO_PYTHON"
elif [[ -x "$root/.venv/bin/python" ]]; then
    interpreter="$root/.venv/bin/python"
elif [[ -x "$root/gateway/.venv/bin/python" ]]; then
    interpreter="$root/gateway/.venv/bin/python"
else
    interpreter=python3
fi
exec "$interpreter" - "$root" <<'PY'
import json
import os
from pathlib import Path
import subprocess
import sys

root = Path(sys.argv[1])
scripts = [root / "demo/run_scenarios.py", root / "demo/demo_run.py"]
settings = [(seed, zone) for seed in ("1", "2") for zone in ("Asia/Seoul", "America/Los_Angeles")]
baseline = None
for index in range(10):
    seed, zone = settings[index % len(settings)]
    env = dict(os.environ, PYTHONHASHSEED=seed, TZ=zone, LC_ALL="C", PYTHONUTF8="1")
    current = {}
    for script in scripts:
        process = subprocess.run([sys.executable, str(script), "--json"], env=env,
                                 capture_output=True, text=True, encoding="utf-8", timeout=90)
        if process.returncode:
            print(process.stdout + process.stderr, file=sys.stderr)
            sys.exit(1)
        result = json.loads(process.stdout)
        if not result["pass"]:
            sys.exit(1)
        for row in result["scenarios"]:
            current[row["scenario"]] = tuple(
                row.get(key, "–") for key in ("result_hash", "audit_root", "flow_audit_root")
            )
    if baseline is None:
        baseline = current
    elif current != baseline:
        for scenario in sorted(current.keys() | baseline.keys()):
            if current.get(scenario) != baseline.get(scenario):
                print(f"Run {index + 1} ({seed}, {zone}): {scenario} hash mismatch", file=sys.stderr)
                print(f"Expected {baseline.get(scenario)}\nActual   {current.get(scenario)}", file=sys.stderr)
        sys.exit(1)

print("Scenario | Matches | result_hash | audit_root | flow_audit_root")
for scenario, hashes in baseline.items():
    print(f"{scenario} | 10/10 | " + " | ".join(hashes))
PY
