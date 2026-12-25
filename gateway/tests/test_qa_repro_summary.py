"""Contract checks for the offline QA summary CLI."""

import json
from pathlib import Path
import subprocess
import sys


SCRIPT = Path(__file__).resolve().parents[2] / "qa" / "scripts" / "repro_summary.py"


def test_s3_p16_repro_summary_renders_scenarios_without_changing_input(tmp_path):
    verdict_hash = "sha256:" + "a" * 64
    result_hash = "sha256:" + "b" * 64
    audit_root = "sha256:" + "c" * 64
    second_root = "sha256:" + "d" * 64
    source = tmp_path / "summary.json"
    original = json.dumps(
        {
            "scenarios": {
                "S2": {
                    "ten_identical": False,
                    "result_hash": [verdict_hash, result_hash],
                    "audit_root": [audit_root, second_root],
                },
                "S1": {
                    "ten_identical": True,
                    "verdict_hash": verdict_hash,
                    "audit_root": audit_root,
                },
                "S3": {
                    "ten_identical": False,
                    "verdict_hash": None,
                    "audit_root": None,
                },
            }
        },
        indent=2,
    ).encode("utf-8") + b"\n"
    source.write_bytes(original)
    before = source.stat()

    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(source)],
        cwd=tmp_path,
        capture_output=True,
        encoding="utf-8",
        check=True,
    )

    assert result.stdout.splitlines() == [
        "| 시나리오 | 10회 일치 | result_hash | audit_root |",
        "| --- | --- | --- | --- |",
        f"| S1 | 10/10 | {verdict_hash} | {audit_root} |",
        f"| S2 | 미확인 | {verdict_hash}, {result_hash} | {audit_root}, {second_root} |",
        "| S3 | 미확인 | — | — |",
    ]
    assert result.stderr == ""
    assert source.read_bytes() == original
    assert source.stat().st_mtime_ns == before.st_mtime_ns
    assert list(tmp_path.iterdir()) == [source]
