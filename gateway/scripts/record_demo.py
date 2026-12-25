#!/usr/bin/env python3
"""Record the official demo with DEMO_MODE=1 and GATEWAY_CONNECTION_TOKEN.

From the package root, run `python -m scripts.record_demo` to write the
terminal payload to stdout.
"""

import sys

from gateway.demo import require_startup_env, run
from scripts.demo_flow import render


def main() -> None:
    if sys.argv[1:] in (["-h"], ["--help"]):
        print("Usage: python -m scripts.record_demo")
        print("공식 데모를 표준 출력에 기록한다.")
        return

    if require_startup_env() != "1":
        raise SystemExit("The demo recording requires DEMO_MODE=1")

    response, _ = run("S1", seed=42)
    output = sys.stdout.buffer
    output.write(render(response["trace"]))
    output.write(b"\nscenario pass steps_auto steps_held audit_root\n")
    for scenario in ("S1", "S2", "S3"):
        response, _ = run(scenario, seed=42)
        passed = str(response["pass"]).lower()
        row = (
            f"{response['scenario']} {passed} {response['steps_auto']} "
            f"{response['steps_held']} {response['audit_root']}\n"
        )
        output.write(row.encode("utf-8"))


if __name__ == "__main__":
    main()
