#!/usr/bin/env python3
"""Render a run_repro.py summary.json as a Markdown table on stdout."""

import argparse
from html import escape
import json
from pathlib import Path


def markdown_cell(value):
    if isinstance(value, list):
        return ", ".join(markdown_cell(item) for item in value)
    if value is None:
        return "—"
    return escape(" ".join(str(value).splitlines())).replace("|", "&#124;")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path, help="Path to the QA summary.json")
    args = parser.parse_args()

    summary = json.loads(args.summary.read_text(encoding="utf-8"))
    rows = [
        "| 시나리오 | 10회 일치 | result_hash | audit_root |",
        "| --- | --- | --- | --- |",
    ]
    for scenario, result in sorted(summary["scenarios"].items()):
        # The producer records unanimity and distinct values, without frequencies.
        matches = "10/10" if result["ten_identical"] else "미확인"
        result_hash = result.get("result_hash", result.get("verdict_hash"))
        cells = (
            markdown_cell(scenario),
            matches,
            markdown_cell(result_hash),
            markdown_cell(result["audit_root"]),
        )
        rows.append("| " + " | ".join(cells) + " |")
    print("\n".join(rows))


if __name__ == "__main__":
    main()
