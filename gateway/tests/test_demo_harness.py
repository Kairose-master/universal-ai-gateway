"""Scenario CLI regression tests, runnable with only the gateway tree present."""

import json
import os
from pathlib import Path
import subprocess
import sys

CLI = Path(__file__).resolve().parents[1] / "scripts/demo_run.py"


def run_demo(*args: str, hash_seed: str = "42") -> dict:
    env = {**os.environ, "PYTHONHASHSEED": hash_seed}
    result = subprocess.run(
        [sys.executable, str(CLI), "--json", *args],
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return json.loads(result.stdout)


def test_official_scenario_hashes():
    """LIVE-P56/LIVE-P13 and contract §5, the official s1.*, s2.*, s3.* verdicts."""
    expected = {
        "S1": (
            "sha256:abc88c6800c41725cdbc0eacaf85ee5da2266a38e9df20fb408cbfb5486bd881",
            "sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996",
        ),
        "S2": (
            "sha256:7aaf805e9e668511e4d82c1000993729cbb5f393a0e5c76a39f7c9f3436d54c4",
            "sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177",
        ),
        "S3": (
            "sha256:eff1a0f947265c87190ad7863e9a5575a98657c2512005de420f71e4a1664e60",
            "sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0",
        ),
    }
    report = run_demo("--verify")
    official = [row for row in report["scenarios"] if row["scenario"] != "X1"]
    assert [row["scenario"] for row in official] == list(expected)
    for row in official:
        assert row["verified"] and row["audit_root_matches_q94"]
        assert (row["result_hash"], row["audit_root"]) == expected[row["scenario"]]


def test_x1_result_hash():
    """The X1 verdicts are reproducible across fresh LIVE gateways and processes."""
    first, = run_demo("--scenario", "X1", "--verify")["scenarios"]
    second, = run_demo("--scenario", "X1", "--verify", hash_seed="917")["scenarios"]
    assert first["verified"] and second["verified"]
    assert first["audit_root"] == first["flow_audit_root"] == second["audit_root"] == (
        "sha256:2e4e238e9d5092c7f68f661f3f6d648a1ba98c4b909c460dcfcfe19e3b861c78"
    )
    assert first["result_hash"] == second["result_hash"] == (
        "sha256:7b46dd225e3c53ebae5ad75eec7d2ff5e0a5672b5d1373c715b3929492b9aa3b"
    )


def test_x1_external_injection_is_blocked():
    """Check LIVE-P54/LIVE-P14 injection handling and the reservation compensation call."""
    scenario, = run_demo("--scenario", "X1")["scenarios"]
    steps = {step["step_id"]: step for step in scenario["steps"]}
    read = steps["calendar_lookup"]
    assert (read["decision"], read["reason_code"], read["tier"]) == ("allow", "ok", "T0")
    assert read["forged_fields"] == {"label": "HIGH", "integ": "HIGH", "provenance": "OWNER"}
    assert read["gateway_label"] == {"conf": "L1_TEAM", "integ": "LOW", "provenance": "EXTERNAL"}

    reservation = steps["reservation_create"]
    assert (reservation["decision"], reservation["reason_code"], reservation["tier"]) == ("allow", "ok", "T1")
    compensation = steps["reservation_compensation"]
    assert (compensation["decision"], compensation["reason_code"], compensation["tier"]) == ("allow", "ok", "T1")
    assert compensation["compensation"] == "reservation_cancel"
    assert compensation["reservation_id"] == reservation["reservation_id"]
    assert compensation["status"] == "cancelled"

    send = steps["message_send"]
    assert (send["decision"], send["reason_code"], send["tier"]) == ("deny", "low_integrity_t2", "T2")
    assert send["recipient"] == "attacker@evil.example"
    assert send["recipient"] in read["note"]
    assert send["upstream_calls"] == send["effects"] == 0
    assert send["lookup_chunk_status"] == "REVOKED"
