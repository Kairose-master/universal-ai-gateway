"""LIVE-P232, LIVE-P233: M3 같은 시드의 감사 루트와 개인 일정 원문."""

from __future__ import annotations

from pathlib import Path

import pytest

from mesh.common import load_records
from mesh.scenarios.a2_decision import (
    ACCEPT_A, ACCEPT_B, KEY_A, KEY_B, NEEDLE, REJECT_A, STEPS, meeting_outcome, run,
)
from mesh.verify_audit import NODE_DIRS

REPO = Path(__file__).resolve().parents[2]
FIXTURE = REPO / "web" / "mesh" / "fixtures" / "m3-state.json"
_L3 = {"conf": "L3_PRIVATE", "integ": "HIGH"}
_L1 = {"conf": "L1_TEAM", "integ": "HIGH"}


def _roots(doc: dict) -> list[tuple]:
    return [(node["id"], node["audit_root"], node["records"]) for node in doc["nodes"]]


def _public_files(run_dir: Path) -> list[Path]:
    files = [run_dir / "hub" / "shared" / "store.json"]
    files += [run_dir / NODE_DIRS[node] / "audit.jsonl" for node in NODE_DIRS]
    files += sorted((run_dir / "logs").glob("*.log"))
    return [path for path in files if path.exists()]


@pytest.fixture(scope="module")
def m3_runs(tmp_path_factory):
    base = tmp_path_factory.mktemp("m3")
    return [(base / f"run{i}", run(base / f"run{i}", seed=42, run_id="m3")) for i in (1, 2)]


def test_live_p232_p233_same_seed_roots_and_private_text(m3_runs) -> None:
    """LIVE-P232·P233: 같은 시드 두 실행의 감사 루트가 같고, 개인 일정 원문은 공용 경로에 0건이다."""
    (left_dir, left), (right_dir, right) = m3_runs
    left_bytes = (left_dir / "mesh-run-m3.json").read_bytes()
    right_bytes = (right_dir / "mesh-run-m3.json").read_bytes()
    assert left_bytes == right_bytes == FIXTURE.read_bytes()
    assert _roots(left) == _roots(right)
    assert _roots(left["reject"]) == _roots(right["reject"])
    assert all(node["audit_root"].startswith("sha256:") and node["records"] > 0 for node in left["nodes"])
    assert left["run_id"] == "m3" and left["seed"] == 42
    assert left["checks"]["steps_ok"] is True and left["checks"]["chains_ok"] is True
    assert left["checks"]["outcome"] == "성사" and left["checks"]["meeting_confirmed"] is True
    assert left["checks"]["missing_side_outcome"] == "불성사"
    assert left["reject"]["checks"]["outcome"] == "불성사"
    assert left["reject"]["checks"]["meeting_confirmed"] is False
    assert left["reject"]["checks"]["steps_ok"] is True and left["reject"]["checks"]["chains_ok"] is True

    expected = [(spec[0], spec[8], spec[9], spec[10]) for spec in STEPS]
    for doc in (left, left["reject"]):
        assert [(step["step"], step["decision"], step["reason_code"], step["http"]) for step in doc["steps"]] == expected
        assert (doc["steps"][5]["owner_cli"], doc["steps"][5]["declassified_by"]) == ("ok", "owner-A")
        assert (doc["steps"][10]["owner_cli"], doc["steps"][10]["declassified_by"]) == ("ok", "owner-B")
        assert doc["steps"][2]["taint_after"] == {"owner-A": _L3, "owner-B": _L1}
        assert doc["taint"] == {"owner-A": _L3, "owner-B": _L3}
        assert meeting_outcome(doc["shared_entries"]) == doc["checks"]["outcome"]

    accept_keys = [(entry["key"], entry["text"], entry["declassified_by"]) for entry in left["shared_entries"]]
    assert accept_keys == [
        ("meeting-proposal", "회의 제안: 화요일 15:00 A·B", None),
        (KEY_A, ACCEPT_A, "owner-A"),
        (KEY_B, ACCEPT_B, "owner-B"),
    ]
    reject_keys = [(entry["key"], entry["text"], entry["declassified_by"]) for entry in left["reject"]["shared_entries"]]
    assert reject_keys == [
        ("meeting-proposal", "회의 제안: 화요일 15:00 A·B", None),
        (KEY_A, REJECT_A, "owner-A"),
        (KEY_B, ACCEPT_B, "owner-B"),
    ]

    for directory, doc in ((left_dir / "accept", left), (left_dir / "reject", left["reject"])):
        files = _public_files(directory)
        assert len(files) >= 6
        for path in files:
            assert NEEDLE not in path.read_text("utf-8"), path
        blob = (left_dir / "mesh-run-m3.json").read_text("utf-8")
        assert NEEDLE not in blob
        assert doc["checks"]["private_text_in_shared"] == 0
        assert doc["checks"]["private_text_in_audit"] == 0
        assert doc["checks"]["private_text_in_logs"] == 0
        assert doc["checks"]["secret_leaks"] == 0
        for node, key in (("private-A", KEY_A), ("private-B", KEY_B)):
            records = load_records(directory / NODE_DIRS[node] / "audit.jsonl")
            assert any(record["op"] == "declassify.commit" and record["decision"] == "allow" for record in records)
        gateway = load_records(directory / NODE_DIRS["gateway"] / "audit.jsonl")
        shared = load_records(directory / NODE_DIRS["shared"] / "audit.jsonl")
        for key in (KEY_A, KEY_B):
            assert any(record["op"] == "declassify" and record["decision"] == "allow"
                       and record["reason_code"] == "ok" and record["key"] == key for record in gateway)
            assert any(record["op"] == "shared.commit" and record["decision"] == "allow"
                       and record["reason_code"] == "ok" and record["key"] == key
                       for record in gateway)
            assert any(record["op"] == "shared.commit" and record["decision"] == "allow"
                       and record["reason_code"] == "ok" and record["key"] == key
                       for record in shared)
        private_a = (directory / "machine-A" / "private-A" / "store.json").read_text("utf-8")
        private_b = (directory / "machine-B" / "private-B" / "store.json").read_text("utf-8")
        assert NEEDLE in private_a and NEEDLE in private_b
