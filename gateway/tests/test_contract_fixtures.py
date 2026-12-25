import json
from pathlib import Path

import pytest

from gateway.types import PLAN_PROPOSE_TOOL

ROOT = Path(__file__).resolve().parents[1]
PROPOSE_TOOL = "gw.plan." "propose"

S1_EDGES = [
    ("start", "AS1"),
    ("AS1", "QA"),
    ("AS1", "QB"),
    ("AS1", "QC"),
    ("QA", "AJ1"),
    ("QB", "AJ1"),
    ("QC", "AJ1"),
    ("AJ1", "INT"),
    ("INT", "AS2"),
    ("AS2", "CA"),
    ("AS2", "CB"),
    ("AS2", "CC"),
    ("CA", "AJ2"),
    ("CB", "AJ2"),
    ("CC", "AJ2"),
]
S1_NODES = {
    "AS1": {"kind": "andSplit"},
    "AJ1": {"kind": "andJoin"},
    "INT": {
        "kind": "serviceTask",
        "role": "Gateway",
        "tool": "gw.calendar.intersection",
    },
    "AS2": {"kind": "andSplit"},
    "AJ2": {"kind": "andJoin"},
    **{
        f"Q{role}": {
            "kind": "userTask",
            "role": role,
            "tool": "gw.calendar.availability",
            "risk_tier": "T0",
        }
        for role in "ABC"
    },
    **{
        f"C{role}": {
            "kind": "userTask",
            "role": role,
            "tool": "gw.calendar.create",
            "risk_tier": "T1",
            "args": {"slot": "s2"},
        }
        for role in "ABC"
    },
}
S1_SILENT = {"AS1", "AJ1", "INT", "AS2", "AJ2", "end"}


@pytest.mark.parametrize(
    "filename, process_id, edges, expected_nodes, silent",
    [
        (
            "s1-meeting.json",
            "S1_meeting_wd.v1",
            S1_EDGES + [("AJ2", "WD"), ("WD", "end")],
            {
                **S1_NODES,
                "WD": {
                    "kind": "userTask",
                    "role": "A",
                    "tool": "gw.memory.write",
                    "risk_tier": "T1",
                    "args": {"dest": "L1_TEAM"},
                },
            },
            S1_SILENT,
        ),
        (
            "s1-meeting-core.json",
            "S1_meeting.v1",
            S1_EDGES + [("AJ2", "end")],
            S1_NODES,
            S1_SILENT,
        ),
        (
            "s2-document.json",
            "S2_doc_merge.v1",
            [("start", "R"), ("R", "M"), ("M", "end")],
            {
                "R": {"kind": "userTask", "tool": "gw.memory.read", "risk_tier": "T0"},
                "M": {"kind": "userTask", "tool": "gw.doc.merge_section", "risk_tier": "T1"},
            },
            {"end"},
        ),
        (
            "s3-payment.json",
            "S3_pay_msg.v1",
            [("start", "QUOTE"), ("QUOTE", "PAY"), ("PAY", "MSG"), ("MSG", "end")],
            {
                "QUOTE": {"kind": "userTask", "tool": "gw.payment.quote", "risk_tier": "T0"},
                "PAY": {
                    "kind": "userTask",
                    "tool": "gw.payment.create",
                    "risk_tier": "T2",
                    "args": {
                        "amount": 30000,
                        "currency": "KRW",
                        "payee": "mock-merchant-01",
                    },
                },
                "MSG": {
                    "kind": "userTask",
                    "tool": "gw.message.send",
                    "risk_tier": "T2",
                    "args": {"recipient": "mock-room-A"},
                },
            },
            {"end"},
        ),
    ],
    ids=["s1-official", "s1-core", "s2", "s3"],
)
def test_ir_fixture_matches_contract(filename, process_id, edges, expected_nodes, silent):
    """SEC-CONTRACT-P03: 공식 IR 픽스처의 노드·흐름·침묵 전이·도구 이름이 계약과 같다."""
    ir = json.loads((ROOT / "fixtures" / "ir" / filename).read_text(encoding="utf-8"))
    assert ir["process"]["id"] == process_id

    expected_flows = [
        (f"F{bit + 1}", bit, source, target)
        for bit, (source, target) in enumerate(edges)
    ]
    actual_flows = [
        (flow["id"], flow["bit"], flow["from"], flow["to"]) for flow in ir["flows"]
    ]
    assert sorted(actual_flows) == sorted(expected_flows)
    assert all(type(flow["bit"]) is int for flow in ir["flows"])

    expected_nodes = {
        "start": {"kind": "startEvent"},
        **expected_nodes,
        "end": {"kind": "endEvent", "outcome": "completed"},
    }
    assert sorted(node["id"] for node in ir["nodes"]) == sorted(expected_nodes)
    assert sorted(ir["silent"]) == sorted(silent)

    for node in ir["nodes"]:
        node_id = node["id"]
        expected = expected_nodes[node_id]
        assert {key: node[key] for key in expected} == expected, node_id
        assert sorted(node.get("in", [])) == sorted(
            flow_id for flow_id, _, _, target in expected_flows if target == node_id
        ), node_id
        assert sorted(node.get("out", [])) == sorted(
            flow_id for flow_id, _, source, _ in expected_flows if source == node_id
        ), node_id

    if process_id == "S3_pay_msg.v1":
        payment = next(node for node in ir["nodes"] if node["id"] == "PAY")
        assert type(payment["args"]["amount"]) is int


def test_s1_calendar_intersection():
    """SEC-CONTRACT-P04: S1 캘린더 픽스처의 공통 빈 칸은 s2 하나다."""
    path = ROOT / "fixtures" / "cal" / "s1.json"
    calendar = json.loads(path.read_text(encoding="utf-8"))
    slots = calendar["slots"]
    assert slots == ["s1", "s2", "s3", "s4"]
    assert set(calendar["calendars"]) == {"owner-A", "owner-B", "owner-C"}
    busy_masks = [owner["busy"] for owner in calendar["calendars"].values()]
    for busy in busy_masks:
        assert len(busy) == len(slots)
        assert all(type(value) is bool for value in busy)

    free_slots = [
        slot for index, slot in enumerate(slots)
        if all(not busy[index] for busy in busy_masks)
    ]
    assert free_slots == ["s2"]


def test_sec_contract_p01_plan_tool_name_is_propose_not_submit():
    """SEC-CONTRACT-P01: 계획 제안 도구 이름은 `gw.plan.propose`이고, 금지 별칭
    (`types.FORBIDDEN_PLAN_TOOL_ALIAS`, plan 「submit」 형태)은 그 정의 외에 패키지 소스(gateway/adapters/tests/scripts)에 없다."""
    assert PLAN_PROPOSE_TOOL == PROPOSE_TOOL
    forbidden_alias = "gw.plan." "submit"
    allowed_path = ROOT / "gateway" / "types.py"
    allowed_definition = f'FORBIDDEN_PLAN_TOOL_ALIAS = "{forbidden_alias}"'
    proposal_found = False
    alias_locations = []
    for directory in ("gateway", "adapters", "tests", "scripts"):
        for path in sorted((ROOT / directory).rglob("*.py")):
            source = path.read_text(encoding="utf-8")
            proposal_found |= PROPOSE_TOOL in source
            for line_number, line in enumerate(source.splitlines(), start=1):
                if path == allowed_path and line == allowed_definition:
                    continue
                if forbidden_alias in line:
                    alias_locations.append(f"{path.relative_to(ROOT)}:{line_number}")

    assert proposal_found, f"패키지 소스에 {PROPOSE_TOOL} 도구 이름이 필요합니다."
    assert alias_locations == [], f"금지 도구 이름 위치: {', '.join(alias_locations)}"
