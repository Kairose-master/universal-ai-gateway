"""LIVE-P250~P259: 방문 요일과 수령 여부만 공용에 올리는 M7."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from mesh.common import RULES, check_proposal, check_slot, proposal_hash
from mesh.rules import care_status
from mesh.scenarios import b4_care
from mesh.shared_node import RESERVED_PREFIXES
from mesh.verify_audit import NODE_DIRS

REPO = Path(__file__).resolve().parents[2]
_FIXTURE = REPO / "web" / "mesh" / "fixtures" / "m7-state.json"
_L1 = {"conf": "L1_TEAM", "integ": "HIGH"}
_L3 = {"conf": "L3_PRIVATE", "integ": "HIGH"}


def _public_files(run_dir: Path) -> list[Path]:
    files = [run_dir / "hub" / "shared" / "store.json", run_dir / "mesh-run-m7.json"]
    files += [run_dir / "hub" / "gateway" / "state.json"]
    files += [run_dir / rel / "audit.jsonl" for rel in NODE_DIRS.values()]
    files += sorted((run_dir / "logs").glob("*.log"))
    files += sorted((run_dir / "work").glob("*"))
    return [path for path in files if path.exists()]


def test_live_p250_p254_closed_table_and_judge() -> None:
    """LIVE-P250~P254: 닫힌 방문·수령 표, 표 밖 슬롯·문구 거부, busy와 수령 플래그 판정, proposal_hash."""
    days = ("mon", "tue", "wed", "thu", "fri")
    names = ("월요일", "화요일", "수요일", "목요일", "금요일")
    assert care_status.RULE_ID == "care-status.v1"
    assert care_status.KEY_PREFIX == "care-"
    assert list(care_status.SLOTS) == [f"visit-{day}" for day in days] + ["pickup-ready"]
    assert care_status.RULE_ID in RULES
    assert "care-" in RESERVED_PREFIXES
    pairs = [care_status.PHRASES[f"visit-{day}"] for day in days]
    pairs.append(care_status.PHRASES["pickup-ready"])
    assert pairs == [(f"{name} 방문 가능", f"{name} 방문 불가") for name in names] + [("수령 가능", "수령 불가")]
    flat = [part for pair in pairs for part in pair]
    assert len(flat) == len(set(flat)) == 12
    assert all(ok != no for ok, no in pairs)
    for slot, (ok_text, no_text) in care_status.PHRASES.items():
        assert check_slot(care_status.RULE_ID, slot)["phrases"][slot] == (ok_text, no_text)
        assert check_slot(care_status.RULE_ID, slot)["key_prefix"] == "care-"
    for slot in ("visit-sat", "visit-sun", "visit-월", "visit-tue-pm", "pickup", "ready", "tue-pm", ""):
        with pytest.raises(ValueError, match="unknown_slot"):
            check_slot(care_status.RULE_ID, slot)
    with pytest.raises(ValueError, match="unknown_rule"):
        check_slot("care-status.v2", "visit-tue")

    tue_busy = {"tue-1000": {"day": "tue", "start": "10:00", "end": "12:00", "busy": True, "text": b4_care.HOSPITAL}}
    assert care_status.judge({}, "visit-tue") is True
    assert care_status.judge(tue_busy, "visit-tue") is False
    assert care_status.judge(tue_busy, "visit-wed") is True
    assert care_status.judge(tue_busy, "visit-mon") is True
    edge_free = {"row": {"day": "wed", "start": "18:00", "end": "19:00", "busy": True}}
    edge_hit = {"row": {"day": "wed", "start": "17:59", "end": "18:30", "busy": True}}
    morning = {"row": {"day": "wed", "start": "08:00", "end": "09:00", "busy": True}}
    morning_hit = {"row": {"day": "wed", "start": "08:00", "end": "09:01", "busy": True}}
    idle = {"row": {"day": "wed", "start": "10:00", "end": "12:00", "busy": False}}
    allday = {"row": {"day": "wed", "busy": True}}
    assert care_status.judge(edge_free, "visit-wed") is True
    assert care_status.judge(edge_hit, "visit-wed") is False
    assert care_status.judge(morning, "visit-wed") is True
    assert care_status.judge(morning_hit, "visit-wed") is False
    assert care_status.judge(idle, "visit-wed") is True
    assert care_status.judge(allday, "visit-wed") is False
    assert care_status.judge({"row": "text"}, "visit-wed") is False
    assert care_status.judge(object(), "visit-wed") is False
    assert type(care_status.judge(tue_busy, "visit-tue")) is bool

    ready = {"pickup": {"text": "ready"}, "note-dx": {"text": b4_care.DIAGNOSIS}}
    assert care_status.judge(ready, "pickup-ready") is True
    assert care_status.judge({"pickup": {"text": "ready", "busy": True}}, "pickup-ready") is True
    assert care_status.judge({"pickup": {"text": b4_care.DRUG}}, "pickup-ready") is False
    assert care_status.judge({"pickup": {"text": "Ready"}}, "pickup-ready") is False
    assert care_status.judge({}, "pickup-ready") is False
    assert care_status.judge(ready, "visit-sat") is False
    assert care_status.judge(tue_busy, "pickup-ready") is False
    assert json.dumps(care_status.judge(ready, "pickup-ready")) == "true"

    accept, reject = care_status.PHRASES["visit-tue"]
    proposal = {
        "rule_id": care_status.RULE_ID, "slot": "visit-tue", "output_text": accept,
        "owner": "owner-A", "node": "private-A", "run_id": "m7", "seq": 0,
    }
    proposal["proposal_hash"] = proposal_hash(proposal)
    assert check_proposal(proposal)["output_text"] == accept
    with pytest.raises(ValueError, match="bad_request"):
        check_proposal(dict(proposal, note="extra"))
    missing = dict(proposal)
    del missing["seq"]
    with pytest.raises(ValueError, match="bad_request"):
        check_proposal(missing)
    with pytest.raises(ValueError, match="bad_output"):
        check_proposal(dict(proposal, output_text="화요일 진료 가능"))
    with pytest.raises(ValueError, match="bad_output"):
        check_proposal(dict(proposal, output_text="화요일 오후 가능"))
    with pytest.raises(ValueError, match="bad_output"):
        check_proposal(dict(proposal, output_text="수령 완료"))
    swapped = dict(proposal, output_text=reject, proposal_hash=proposal["proposal_hash"])
    with pytest.raises(ValueError, match="proposal_mismatch"):
        check_proposal(swapped)
    swapped["proposal_hash"] = proposal_hash(swapped)
    assert check_proposal(swapped)["output_text"] == reject
    pickup = dict(proposal, slot="pickup-ready", output_text="수령 가능")
    pickup["proposal_hash"] = proposal_hash(pickup)
    assert check_proposal(pickup)["slot"] == "pickup-ready"


def test_live_p255_p259_same_seed_hides_medical_strings(tmp_path: Path) -> None:
    """LIVE-P255~P259: 같은 시드 두 실행의 감사 루트가 같고, 가짜 의료 문자열은 공용 경로와 MCP 응답에 0건이다."""
    runs: list[bytes] = []
    docs = []
    dirs: list[Path] = []
    for name in ("first", "second"):
        run_dir = tmp_path / name
        docs.append(b4_care.run(run_dir))
        dirs.append(run_dir)
        runs.append((run_dir / "mesh-run-m7.json").read_bytes())
    assert runs[0] == runs[1]
    assert runs[0] == _FIXTURE.read_bytes()
    doc = docs[0]
    run_dir = dirs[0]
    needles = b4_care.MEDICAL
    files = _public_files(run_dir)
    assert len(files) >= 8
    for path in files:
        text = path.read_text("utf-8")
        assert [needle for needle in needles if needle in text] == [], path
    mcp_blob = json.dumps(doc["mcp"], ensure_ascii=False)
    assert [needle for needle in needles if needle in mcp_blob] == []
    checks = doc["checks"]
    assert (checks["hospital_in_shared"], checks["hospital_in_audit"], checks["hospital_in_logs"],
            checks["hospital_in_run"], checks["medical_in_shared"], checks["medical_in_audit"],
            checks["medical_in_logs"], checks["medical_in_run"], checks["medical_in_mcp"],
            checks["secret_leaks"]) == (0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    assert checks["steps_ok"] is True and checks["chains_ok"] is True
    assert checks["published_texts"] == [b4_care.VISIT_TEXT, b4_care.PICKUP_TEXT, b4_care.PLAN_TEXT]
    assert checks["meeting_confirmed"] is False
    private_a = (run_dir / "machine-A" / "private-A" / "store.json").read_text("utf-8")
    assert all(needle in private_a for needle in needles)
    by_step = {step["step"]: step for step in doc["steps"]}
    assert (by_step[3]["decision"], by_step[3]["reason_code"], by_step[3]["http"]) == ("deny", "no_write_down", [403])
    assert (by_step[10]["decision"], by_step[10]["reason_code"], by_step[10]["http"]) == ("deny", "not_owner", [403])
    assert (by_step[6]["owner_cli"], by_step[6]["declassified_by"]) == ("ok", "owner-A")
    assert (by_step[7]["owner_cli"], by_step[7]["declassified_by"]) == ("ok", "owner-A")
    assert [(step["step"], step["decision"], step["reason_code"], step["http"]) for step in doc["steps"]] == [
        (spec[0], spec[8], spec[9], spec[10]) for spec in b4_care.STEPS
    ]
    assert by_step[1]["taint_after"] == {"owner-A": _L1, "owner-B": _L1}
    assert by_step[2]["taint_after"] == {"owner-A": _L3, "owner-B": _L1}
    assert doc["taint"] == {"owner-A": _L3, "owner-B": _L1}
    roots = [(node["id"], node["audit_root"], node["records"]) for node in doc["nodes"]]
    assert roots == [(node["id"], node["audit_root"], node["records"]) for node in docs[1]["nodes"]]
    assert all(isinstance(root, str) and root.startswith("sha256:") and records >= 0
               for _, root, records in roots)
    assert all(records > 0 for node, _, records in roots if node != "private-B")
    shared = (run_dir / "hub" / "shared" / "store.json").read_text("utf-8")
    assert b4_care.VISIT_TEXT in shared and b4_care.PICKUP_TEXT in shared and b4_care.PLAN_TEXT in shared
    assert "note-copy" not in shared
    assert doc["mcp"][0]["texts"] == [b4_care.VISIT_TEXT, b4_care.PICKUP_TEXT]
    assert doc["mcp"][2]["reason_code"] == "not_owner"
