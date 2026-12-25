#!/usr/bin/env python3
import argparse
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile

# Recorded v3 roots in handoff/q94-report.md and gateway/scripts/repro_10x.sh.
EXPECTED = {
    "S1": ("sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996", 7, 1),
    "S2": ("sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177", 2, 0),
    "S3": ("sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0", 1, 2),
}
FIELDS = ("pass", "audit_root", "steps_auto", "steps_held")
RUN_ONE = """
import json
import sys
from gateway.demo import run

response, _ = run(sys.argv[1], 42)
print(json.dumps({key: response[key] for key in ("pass", "audit_root", "steps_auto", "steps_held")}))
"""


def main():
    argparse.ArgumentParser(description="Check the three recorded demo audit roots.").parse_args()
    matched = 0
    with tempfile.TemporaryDirectory(prefix="ci-audit-roots-") as directory:
        tokens = Path(directory) / "tokens.json"
        tokens.write_text(json.dumps({
            owner: "tok_test_" + secrets.token_hex(16)
            for owner in ("owner-A", "owner-B", "owner-C", "orchestrator")
        }), encoding="utf-8")
        env = dict(os.environ, DEMO_MODE="1", GATEWAY_CONNECTION_TOKEN=str(tokens))
        for name in ("GATEWAY_SERVER_SECRET", "GATEWAY_SQLITE_PATH"):
            env.pop(name, None)

        for scenario, values in EXPECTED.items():
            expected = dict(zip(FIELDS, (True, *values)))
            result = subprocess.run(
                [sys.executable, "-B", "-c", RUN_ONE, scenario],
                env=env, stdout=subprocess.PIPE, text=True,
            )
            try:
                actual = json.loads(result.stdout)
            except ValueError:
                actual = result.stdout
            ok = result.returncode == 0 and actual == expected and actual["pass"] is True
            matched += ok
            fields = actual if isinstance(actual, dict) else {}
            print(f"{scenario} {'OK' if ok else 'FAIL'} "
                  f"root={fields.get('audit_root', '-')} "
                  f"auto={fields.get('steps_auto', '-')} held={fields.get('steps_held', '-')}")
            if not ok:
                print(f"{scenario} expected={expected!r} actual={actual!r} "
                      f"exit={result.returncode}", file=sys.stderr)

    print(f"ROOTS {matched}/{len(EXPECTED)} match")
    return int(matched != len(EXPECTED))


if __name__ == "__main__":
    sys.exit(main())
