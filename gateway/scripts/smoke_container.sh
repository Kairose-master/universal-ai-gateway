#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
python_bin="${PYTHON:-python3}"
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT

export DEMO_MODE=1
export GATEWAY_CONNECTION_TOKEN="$work/tokens.json"
unset GATEWAY_SERVER_SECRET GATEWAY_SQLITE_PATH GATEWAY_TEST_FIXTURES

"$python_bin" - <<'PY'
import json
import os
import secrets

from gateway.types import REQUIRED_TOKEN_ACTORS

tokens = {actor: secrets.token_urlsafe(32) for actor in REQUIRED_TOKEN_ACTORS}
with open(os.environ["GATEWAY_CONNECTION_TOKEN"], "w",
          opener=lambda path, flags: os.open(path, flags, 0o600)) as file:
    json.dump(tokens, file)
PY

"$python_bin" scripts/mcp_http_smoke.py

"$python_bin" - <<'PY'
from scripts.endpoint_watch import EXPECTED_V3, SEED
from gateway.demo import run

for scenario, expected in EXPECTED_V3.items():
    result, _ = run(scenario, SEED)
    root = result["audit_root"]
    if result["pass"] is not True or root != expected:
        raise SystemExit(
            f"{scenario}: pass={result['pass']} audit_root={root}, expected {expected}"
        )
    print(f"{scenario}: pass=true audit_root={root}")
PY
