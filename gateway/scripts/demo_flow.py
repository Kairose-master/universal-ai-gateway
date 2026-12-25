#!/usr/bin/env python3
"""Render the official S1 trace from the repository root.

With GATEWAY_CONNECTION_TOKEN configured as for other official runs, use
`DEMO_MODE=1 python -m scripts.demo_flow`. The official runner loads its token
configuration internally.
"""

import argparse
import sys
from typing import Any

from gateway.demo import run


# Select records by tool and transition, including the repeated CA attempt.
OPENING_ROWS = (
    ("검증", "gw.plan.load", None, 0),
    ("서명", "gw.intent.verify", "CA", 0),
    ("실행", "gw.calendar.create", "CA", 0),
)
FULL_ROWS = (
    ("", "gw.memory.write", "WD", 0),
    ("", "gw.calendar.create", "CA", 1),
)


def short_hash(digest: str) -> str:
    return f"{digest[:len('sha256:') + 12]}…"


def render(trace: dict[str, Any], *, full: bool = False) -> bytes:
    lines = [
        "\x1b[1;36m제안 → 검증 → 서명 → 실행\x1b[0m",
        f"IR {short_hash(trace['ir_hash'])}",
        f"\x1b[1;36m제안\x1b[0m  ir_hash {short_hash(trace['ir_hash'])}",
    ]
    for stage, tool, transition_id, occurrence in OPENING_ROWS + (FULL_ROWS if full else ()):
        matches = [
            row for row in trace["records"]
            if (row["tool"], row["transition_id"]) == (tool, transition_id)
        ]
        row = matches[occurrence]
        stage_label = f"\x1b[1;36m{stage}\x1b[0m  " if stage else ""
        transition = f" {row['transition_id']}" if row["transition_id"] else ""
        before = row["marking_before"] or "—"
        lines.extend((
            f"{stage_label}{row['tool']}{transition}  {row['verdict']} / {row['reason']}",
            f"      {before} → {row['marking_after']}  record {short_hash(row['record_hash'])}",
        ))
    return ("\n".join(lines) + "\n").encode("utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="include the pending and denied attempts")
    args = parser.parse_args()
    response, _ = run("S1", seed=42)
    sys.stdout.buffer.write(render(response["trace"], full=args.full))
