"""Print the recorded demo step counts and audit roots."""

import json
from pathlib import Path


def main() -> None:
    traces = Path(__file__).resolve().with_name("traces")
    print("| Trace | Steps | Auto | Held | audit_root |")
    print("| --- | ---: | ---: | ---: | --- |")
    for path in sorted(traces.glob("*.json")):
        if path.name == "schema.json":
            continue
        run = json.loads(path.read_text(encoding="utf-8"))["run"]
        auto = run["steps_auto"]
        held = run["steps_held"]
        print(f"| {path.name} | {auto + held} | {auto} | {held} | {run['audit_root']} |")


if __name__ == "__main__":
    main()
