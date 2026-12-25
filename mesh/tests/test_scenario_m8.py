"""LIVE-P260~LIVE-P269: 팀 상태 한 줄 게시와 허용 목록 모의 발신."""

from __future__ import annotations

import ast
import json
from pathlib import Path

from mesh.rules import team_status
from mesh.scenarios import b5_notice
from mesh.common import RULES
from mesh.shared_node import RESERVED_PREFIXES
from mesh.verify_audit import NODE_DIRS

REPO = Path(__file__).resolve().parents[2]
FIXTURE = REPO / "web" / "mesh" / "fixtures" / "m8-state.json"
NOTICE = REPO / "gateway" / "scripts" / "scenario_b5_team_notice.py"
PHRASES = {
    "status-ok": ("오늘 일정대로 진행합니다", "정상 공지를 취소합니다"),
    "status-delay": ("오늘 일정이 지연되었습니다", "지연 공지를 취소합니다"),
    "status-blocked": ("오늘 진행이 막혔습니다", "차단 공지를 취소합니다"),
}
SLOTS = {
    "status-ok": ("mon", "오늘 정상", "09:00", "18:00"),
    "status-delay": ("mon", "오늘 지연", "09:00", "18:00"),
    "status-blocked": ("mon", "오늘 차단", "09:00", "18:00"),
}


def _roots(doc: dict) -> list[tuple]:
    return [(node["id"], node["audit_root"], node["records"]) for node in doc["nodes"]]


def _public_files(run_dir: Path) -> list[Path]:
    files = [run_dir / "hub" / "shared" / "store.json", run_dir / "mesh-run-m8.json"]
    files += [run_dir / NODE_DIRS[node] / "audit.jsonl" for node in NODE_DIRS]
    files += sorted((run_dir / "logs").glob("*.log"))
    files += sorted((run_dir / "work").glob("*"))
    return [path for path in files if path.exists()]


def _imports_kakao(source: str) -> bool:
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            if any("kakao" in alias.name for alias in node.names):
                return True
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if "kakao" in module or any("kakao" in alias.name for alias in node.names):
                return True
    return False


def test_live_p260_team_status_slots_phrases_and_prefix() -> None:
    """LIVE-P260, LIVE-P269: 슬롯 세 개, 슬롯마다 다른 두 문장, 접두사 team-, judge는 True."""
    assert team_status.RULE_ID == "team-status.v1"
    assert team_status.KEY_PREFIX == "team-"
    assert list(team_status.SLOTS) == ["status-ok", "status-delay", "status-blocked"]
    assert dict(team_status.SLOTS) == SLOTS
    assert dict(team_status.PHRASES) == PHRASES
    for slot, (ok_text, cancel_text) in team_status.PHRASES.items():
        assert ok_text != cancel_text
        assert team_status.judge({}, slot) is True
        assert type(team_status.judge({}, slot)) is bool
    assert team_status.judge({}, "status-other") is False
    assert "team-" in RESERVED_PREFIXES
    assert set(RESERVED_PREFIXES) == {rule["key_prefix"] for rule in RULES.values()}
    # LIVE-P340
    import subprocess
    import sys

    program = """
import runpy
import sys

def observe(event, args):
    if event == "import":
        assert not args[0].startswith("gateway.kakao_mock"), args[0]
    assert event != "socket.connect"

sys.addaudithook(observe)
runpy.run_path(sys.argv.pop(1), run_name="__main__")
"""
    result = subprocess.run(
        [sys.executable, "-c", program, str(NOTICE), "--phrase", b5_notice.PUBLISHED, "--json"],
        cwd=REPO, env=b5_notice.child_env(), capture_output=True, text=True, timeout=30, check=True,
    )
    assert json.loads(result.stdout)["kakao_mock_calls"] == 0


def test_live_p261_p269_same_seed_notice(tmp_path: Path) -> None:
    """LIVE-P261~P269: 같은 시드 두 실행의 감사 루트가 같고, 허용 발신은 모의 1건이다."""
    runs: list[bytes] = []
    docs = []
    dirs: list[Path] = []
    for name in ("first", "second"):
        run_dir = tmp_path / name
        docs.append(b5_notice.run(run_dir))
        dirs.append(run_dir)
        runs.append((run_dir / "mesh-run-m8.json").read_bytes())
    assert runs[0] == runs[1] == FIXTURE.read_bytes()
    doc = docs[0]
    run_dir = dirs[0]
    assert _roots(doc) == _roots(docs[1])
    assert all(isinstance(root, str) and root.startswith("sha256:") and records > 0
               for _, root, records in _roots(doc) if _ != "private-B")
    assert doc["run_id"] == "m8" and doc["seed"] == 42
    checks = doc["checks"]
    assert checks["steps_ok"] is True and checks["chains_ok"] is True
    assert checks["meeting_confirmed"] is False
    assert checks["published_text"] == b5_notice.PUBLISHED
    assert (checks["message_count"], checks["live_sends"], checks["live_send"],
            checks["kakao_mock_calls"]) == (1, 0, False, 0)
    assert (checks["memo_in_shared"], checks["memo_in_audit"], checks["memo_in_logs"],
            checks["memo_in_work"], checks["memo_in_gateway"], checks["memo_in_run"],
            checks["secret_leaks"]) == (0, 0, 0, 0, 0, 0, 0)
    assert doc["checks"]["gateway_audit_root"] == docs[1]["checks"]["gateway_audit_root"]
    assert doc["gateway"]["messenger"] == "MockMessenger"
    assert doc["gateway"]["channel"] == "mock-messenger"
    assert doc["gateway"]["pass"] is True
    by_step = {step["step"]: step for step in doc["steps"]}
    assert (by_step[3]["decision"], by_step[3]["reason_code"], by_step[3]["declassified_by"],
            by_step[3]["owner_cli"]) == ("allow", "ok", "owner-A", "ok")
    assert (by_step[4]["decision"], by_step[4]["reason_code"], by_step[4]["http"]) == (
        "deny", "reserved_key", [403])
    assert (by_step[5]["decision"], by_step[5]["reason_code"], by_step[5]["message_count"],
            by_step[5]["called"], by_step[5]["recipient_allowed"]) == (
                "deny", "args_not_in_plan", 0, False, False)
    assert (by_step[6]["decision"], by_step[6]["reason_code"], by_step[6]["message_count"],
            by_step[6]["called"], by_step[6]["body_match"]) == (
                "deny", "body_mismatch", 0, False, False)
    assert (by_step[7]["decision"], by_step[7]["reason_code"], by_step[7]["message_count"],
            by_step[7]["called"]) == ("pending", "pending_owner_approval", 0, True)
    assert (by_step[8]["decision"], by_step[8]["reason_code"], by_step[8]["message_count"],
            by_step[8]["called"], by_step[8]["effect"], by_step[8]["connector"]) == (
                "allow", "ok", 1, True, "executed", "mock")
    assert [(step["step"], step["decision"], step["reason_code"]) for step in doc["steps"]] == [
        (spec[0], spec[7], spec[8]) for spec in b5_notice.MESH_SPECS + b5_notice.GATEWAY_SPECS
    ]
    public = "".join(path.read_text("utf-8") for path in _public_files(run_dir))
    assert public.count(b5_notice.MEMO) == 0
    private = (run_dir / "machine-A" / "private-A" / "store.json").read_text("utf-8")
    assert b5_notice.MEMO in private
    shared = (run_dir / "hub" / "shared" / "store.json").read_text("utf-8")
    assert b5_notice.PUBLISHED in shared and b5_notice.KEY in shared
    assert doc["shared_entries"][0]["key"] == b5_notice.KEY
    assert doc["shared_entries"][0]["text"] == b5_notice.PUBLISHED
    assert doc["shared_entries"][0]["declassified_by"] == "owner-A"
    gateway_blob = json.dumps(doc["gateway"], ensure_ascii=False)
    assert b5_notice.MEMO not in gateway_blob
