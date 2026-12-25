"""(속성 ID 없음) LIVE-P602의 지도 상태 변환과 재현성을 확인한다."""

import json
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
CONVERTER = ROOT / "scripts/harness_to_mesh_state.py"
SERVER = ROOT / "web/mesh/server.py"

# 첫 주인 확인을 기다리는 실제 /plaza/api/export 응답이다.
SAVED_EXPORT = r"""
{
  "seed": 42,
  "audit": {
    "summary": {"links": 0, "nodes": {"gateway": "sha256:916972288", "private-A": "sha256:f590782e3", "private-B": "sha256:000000000", "private-C": "sha256:000000000", "shared": "sha256:000000000"}, "ok": true, "rows": 4},
    "rows": [
      {"actor": "viewer", "decision": "allow", "hash8": "0ab59d14", "n": 1, "node": "gateway", "op": "state.read", "peer8": null, "reason": "ok", "seq": 0},
      {"actor": "viewer", "decision": "allow", "hash8": "91697228", "n": 1, "node": "gateway", "op": "state.read", "peer8": null, "reason": "ok", "seq": 1},
      {"actor": "assistant-A", "decision": "allow", "hash8": "c46b063c", "n": 3, "node": "private-A", "op": "private.write", "peer8": null, "reason": "ok", "seq": 0},
      {"actor": "assistant-A", "decision": "pending", "hash8": "f590782e", "n": 3, "node": "private-A", "op": "declassify.request", "peer8": null, "reason": "pending_owner_approval", "seq": 1}
    ]
  },
  "state": {
    "run_id": "m9",
    "seed": 42,
    "owners": ["owner-A", "owner-B", "owner-C"],
    "attached": {
      "owner-A": {"adapter": "openai", "adapter_class": "OpenAIAdapter", "attach_hash": "146977ebbde6878e829ab5e6830acc1e72571d0d29b61ca60912e8e6b80b0ac3", "owner": "owner-A"},
      "owner-B": {"adapter": "anthropic", "adapter_class": "AnthropicAdapter", "attach_hash": "10a9e388f40592284920e0d41d5be6b21fe24f5a3540495b32d932b4e8068282", "owner": "owner-B"},
      "owner-C": {"adapter": "mcp", "adapter_class": "McpAdapter", "attach_hash": "92b500b1c13df1475eda0a0efa518b9d3bcc67f5ac70f13e988cb153f5e4861c", "owner": "owner-C"}
    },
    "done": false,
    "next": 3,
    "steps": [
      {"confirm_by": null, "kind": "write", "label": "주인 A 관심 원문을 개인 노드에 저장", "n": 1, "status": "done"},
      {"confirm_by": null, "kind": "declassify", "label": "plaza-board-game 기밀 해제 요청", "n": 2, "status": "done"},
      {"confirm_by": "owner-A", "kind": "declassify", "label": "주인 A 서명 → 공용에 '보드게임 관심 있음'", "n": 3, "status": "waiting_confirm"},
      {"confirm_by": null, "kind": "write", "label": "주인 B 관심 원문을 개인 노드에 저장", "n": 4, "status": "blocked"},
      {"confirm_by": null, "kind": "declassify", "label": "plaza-hiking 기밀 해제 요청", "n": 5, "status": "blocked"},
      {"confirm_by": null, "kind": "declassify", "label": "주인 B 서명 → 공용에 '산책 관심 있음'", "n": 6, "status": "blocked"},
      {"confirm_by": null, "kind": "write", "label": "주인 C 관심 원문을 개인 노드에 저장", "n": 7, "status": "blocked"},
      {"confirm_by": null, "kind": "declassify", "label": "plaza-coffee 기밀 해제 요청", "n": 8, "status": "blocked"},
      {"confirm_by": null, "kind": "declassify", "label": "주인 C 서명 → 공용에 '커피 관심 있음'", "n": 9, "status": "blocked"},
      {"confirm_by": null, "kind": "read", "label": "비서 A가 광장 프로필 세 건 확인", "n": 10, "status": "blocked"},
      {"confirm_by": null, "kind": "read", "label": "비서 B가 광장 프로필 세 건 확인", "n": 11, "status": "blocked"},
      {"confirm_by": null, "kind": "read", "label": "비서 C가 광장 프로필 세 건 확인", "n": 12, "status": "blocked"},
      {"confirm_by": null, "kind": "declassify", "label": "주인 A·B·C 서명 → 공용에 '토요일 오후 3시 모임 제안'", "n": 13, "status": "blocked"},
      {"confirm_by": null, "kind": "read", "label": "비서 C가 모임 제안 확인 → 모임 성사", "n": 14, "status": "blocked"},
      {"confirm_by": null, "kind": "declassify", "label": "주인 C 서명을 뺀 일요일 모임 제안 → 거부", "n": 15, "status": "blocked"},
      {"confirm_by": null, "kind": "read", "label": "비서 A가 개인 항목 읽기, owner-A taint L3", "n": 16, "status": "blocked"},
      {"confirm_by": null, "kind": "write", "label": "개인 항목을 읽은 비서 A가 광장 키에 쓰기 시도", "n": 17, "status": "blocked"},
      {"confirm_by": null, "kind": "declassify", "label": "개인 항목을 읽은 비서 A가 전원 서명 모임 제안 시도", "n": 18, "status": "blocked"},
      {"confirm_by": null, "kind": "revoke", "label": "비서 B가 주인 A의 공용 항목 철회를 시도", "n": 19, "status": "blocked"}
    ]
  }
}
"""


def invoke(source, output):
    return subprocess.run(
        [sys.executable, str(CONVERTER), "--in", str(source), "--out", str(output)],
        cwd=ROOT, capture_output=True, text=True, timeout=15,
    )


def assert_converted(source, output):
    result = invoke(source, output)
    assert result.returncode == 0, result.stderr
    return output.read_bytes()


def test_live_p602_projection(tmp_path):
    export = json.loads(SAVED_EXPORT)
    export["state"]["private_text"] = "개인 원문 검사값"
    export["audit"]["rows"][2]["approval_sig"] = "signature-test-value"
    export["audit"]["summary"]["observed_at"] = "2026-12-04T03:30:00Z"
    source = tmp_path / "export.json"
    source.write_text(json.dumps(export, ensure_ascii=False), encoding="utf-8")
    output = tmp_path / "state.json"
    data = assert_converted(source, output)
    assert data == assert_converted(source, tmp_path / "repeat.json")
    state = json.loads(data)
    assert data == (json.dumps(state, sort_keys=True, ensure_ascii=False, indent=2) + "\n").encode()
    assert state.keys() == {"steps", "nodes", "shared_entries", "checks", "taint", "seed", "owners", "run_id"}
    assert (state["run_id"], state["seed"], state["owners"]) == ("m9", 42, ["owner-A", "owner-B", "owner-C"])
    for key, value in (("private_text", "개인 원문 검사값"), ("approval_sig", "signature-test-value"),
                       ("observed_at", "2026-12-04T03:30:00Z"), ("attach_hash", "OpenAIAdapter")):
        assert key.encode() not in data and value.encode() not in data

    assert state["taint"] == {} and state["shared_entries"] == []
    assert state["checks"] == {
        "chains_ok": True, "links": 0, "private_b_records_nonzero": False,
        "hospital_in_shared": "미확인", "hospital_in_audit": "미확인",
    }
    assert [node["id"] for node in state["nodes"]] == ["private-A", "gateway", "shared", "private-B", "private-C"]
    assert state["nodes"][0] == {
        "id": "private-A", "kind": "private", "machine": "A", "owner": "owner-A",
        "label": "L3_PRIVATE", "audit_known": True, "audit_root": "sha256:f590782e3", "records": 2,
    }
    assert state["steps"] == [
        {"step": 1, "kind": "write", "machine": "A", "actor": "assistant-A",
         "from": "assistant-A", "to": "private-A", "op": "private.write",
         "decision": "allow", "reason_code": "ok", "node_record_hash": "sha256:c46b063c",
         "summary_ko": "주인 A 관심 원문을 개인 노드에 저장"},
        {"step": 2, "kind": "declassify", "machine": "A", "actor": "assistant-A",
         "from": "assistant-A", "to": "private-A", "op": "declassify.request",
         "decision": "pending", "reason_code": "pending_owner_approval", "node_record_hash": "sha256:f590782e",
         "summary_ko": "plaza-board-game 기밀 해제 요청"},
    ]
    checked = subprocess.run(
        [sys.executable, str(SERVER), "--state", str(output), "--check"],
        cwd=ROOT, capture_output=True, text=True, timeout=15,
    )
    assert checked.returncode == 0, checked.stdout + checked.stderr
    assert f"GET /api/state 200 {len(data)}" in checked.stdout

    export["audit"]["summary"]["ok"] = False
    source.write_text(json.dumps(export), encoding="utf-8")
    failed_audit = json.loads(assert_converted(source, tmp_path / "failed-audit.json"))
    assert failed_audit["checks"]["chains_ok"] is False


@pytest.mark.parametrize("bad_input", [
    "{", "{}", SAVED_EXPORT.replace('"seed": 42', '"seed": true', 1),
    SAVED_EXPORT.replace('"seed": 42', '"seed": NaN', 1),
])
def test_live_p602_rejects_invalid_input(tmp_path, bad_input):
    source = tmp_path / "export.json"
    output = tmp_path / "state.json"
    source.write_text(bad_input, encoding="utf-8")
    result = invoke(source, output)
    assert result.returncode == 2 and not result.stdout
    cause, action = result.stderr.splitlines()
    assert cause.endswith(".") and action == "광장 API에서 실행을 다시 내보낸다."
    assert not output.exists()


def test_live_p602_preserves_existing_output(tmp_path):
    source = tmp_path / "export.json"
    source.write_text(SAVED_EXPORT, encoding="utf-8")
    output = tmp_path / "state.json"
    output.write_bytes(b"existing")
    result = invoke(source, output)
    assert result.returncode == 2 and not result.stdout
    assert result.stderr.splitlines() == ["출력 파일이 이미 있다.", "새 출력 경로를 지정한다."]
    assert output.read_bytes() == b"existing"


def test_live_p602_full_run_reproducibility(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT))
    from mesh.scenarios.m9_plaza import PRIVATE_TEXTS
    from web.harness.tests.test_export import _run

    conversions = []
    audit_roots = []
    for index in range(2):
        _, complete, decisions, roots = _run(tmp_path / f"run-{index}")
        source = tmp_path / f"export-{index}.json"
        source.write_bytes(complete)
        data = assert_converted(source, tmp_path / f"state-{index}.json")
        assert all(text.encode() not in data for text in PRIVATE_TEXTS.values())
        state = json.loads(data)
        assert [(step["step"], step["decision"], step["reason_code"]) for step in state["steps"]] == [
            (step["n"], step["decision"], step["reason_code"]) for step in decisions
        ]
        assert {node["id"]: node["audit_root"] for node in state["nodes"]} == {
            name: node["audit_root"][:16] for name, node in roots.items()
        }
        conversions.append(data)
        audit_roots.append(roots)
    assert conversions[0] == conversions[1]
    assert audit_roots[0] == audit_roots[1]
