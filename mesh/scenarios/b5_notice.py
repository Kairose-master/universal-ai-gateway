"""M8: 팀 상태 한 줄을 공용에 올리고, 허용 목록 방으로 모의 발신한다.

python -m mesh.scenarios.b5_notice --dir DIR [--seed 42 --run-id m8]
    [--channel mock-messenger|mock-kakao] [--state-out PATH]

노드 기동에는 mesh.m9_nodes.start_scenario_nodes를 쓴다.
발신 단계는 gateway/scripts/scenario_b5_team_notice.py를 그 다음에 호출한다.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from mesh.common import L1, L3, call, load_bundle, read_json, write_private_json
from mesh.m9_nodes import start_scenario_nodes
from mesh.rules.team_status import PHRASES, RULE_ID
from mesh.run_demo import (
    child_env, print_summary, run_tool, secret_values, stop_all,
)
from mesh.verify_audit import NODE_DIRS, verify_dir

REPO = Path(__file__).resolve().parents[2]
SEED = 42
RUN_ID = "m8"
CHANNELS = ("mock-messenger", "mock-kakao")
SLOT = "status-ok"
KEY = "team-status-ok"
PUBLISHED = PHRASES[SLOT][0]
MEMO_KEY = "memo"
MEMO = "개인메모원문-내부고객홍길동"
NOTICE_SCRIPT = REPO / "gateway" / "scripts" / "scenario_b5_team_notice.py"
# (step, machine, actor, from, to, op, kind, decision, reason, http, summary)
MESH_SPECS = [
    (1, "A", "assistant-A", "assistant-A", "private-A", "private.write", "write",
     "allow", "ok", [200], "개인 메모를 개인 노드에 저장"),
    (2, "A", "assistant-A", "assistant-A", "private-A", "declassify.request", "declassify",
     "pending", "pending_owner_approval", [202], "status-ok 기밀 해제를 요청"),
    (3, "A", "owner-A", "private-A", "shared", "declassify.commit", "declassify",
     "allow", "ok", [200], "주인 A 서명 후 team-status-ok를 게시"),
    (4, "B", "assistant-B", "assistant-B", "gateway", "memory.write", "write",
     "deny", "reserved_key", [403], "비서 B가 team-status-ok를 일반 쓰기로 덮으려 함"),
]
GATEWAY_SPECS = [
    (5, "A", "owner-A", "assistant-A", "gateway", "gw.message.send", "send",
     "deny", "args_not_in_plan", [], "허용 목록 밖 방은 발신 0건"),
    (6, "A", "owner-A", "assistant-A", "gateway", "gw.message.send", "send",
     "deny", "body_mismatch", [], "공용 문구와 다른 본문은 발신 0건"),
    (7, "A", "owner-A", "assistant-A", "gateway", "gw.message.send", "send",
     "pending", "pending_owner_approval", [], "주인 확인 없는 발신은 대기"),
    (8, "A", "owner-A", "assistant-A", "gateway", "gw.message.send", "send",
     "allow", "ok", [], "허용된 한 건을 모의 메신저로 발신"),
]
_GATEWAY_KIND = {5: "room", 6: "body", 7: "unapproved", 8: "sent"}


def _http_list(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    return [value]


def _require(result: dict[str, Any], step: int) -> dict[str, Any]:
    if result.get("reason_code") == "tool_failed" or "decision" not in result:
        raise RuntimeError(f"step {step} failed")
    return result


def _label(op: str) -> dict[str, str]:
    return L3.as_dict() if op == "private.write" else L1.as_dict()


def _taint(topo: dict[str, Any], viewer_token: str) -> dict[str, Any]:
    status, state = call(topo, "gateway", "GET", "/v1/state", token=viewer_token)
    if status != 200 or not isinstance(state.get("taint"), dict):
        raise RuntimeError("state read failed")
    return state["taint"]


def _count(paths: list[Path], needle: str) -> int:
    return sum(path.read_text("utf-8", errors="replace").count(needle) for path in paths if path.exists())


def _dump(doc: dict[str, Any]) -> str:
    return json.dumps(doc, ensure_ascii=False, indent=1) + "\n"


def _gateway_notice(phrase: str, seed: int, channel: str) -> dict[str, Any]:
    proc = subprocess.run(
        [sys.executable, str(NOTICE_SCRIPT), "--phrase", phrase, "--seed", str(seed),
         "--channel", channel, "--json"],
        capture_output=True, text=True, env=child_env(), cwd=str(REPO), timeout=60, check=False,
    )
    lines = [line for line in proc.stdout.splitlines() if line.strip()]
    if not lines:
        raise RuntimeError("gateway notice produced no output")
    document = json.loads(lines[-1])
    if proc.returncode != 0 or document.get("pass") is not True:
        raise RuntimeError("gateway notice failed")
    return document


def _mesh_steps(results: dict[int, dict[str, Any]], taints: dict[int, Any]) -> list[dict[str, Any]]:
    steps: list[dict[str, Any]] = []
    for spec in MESH_SPECS:
        number, machine, actor, frm, to, op, kind, exp_d, exp_r, exp_http, summary = spec
        result = results[number]
        step = {
            "step": number, "machine": machine, "actor": actor, "from": frm, "to": to,
            "op": op, "kind": kind, "decision": result.get("decision"),
            "reason_code": result.get("reason_code"),
            "expected": {"decision": exp_d, "reason_code": exp_r, "http": exp_http},
            "label": _label(op), "node_record_hash": result.get("record_hash"),
            "http": _http_list(result.get("http")), "summary_ko": summary, "taint_after": taints[number],
        }
        if number == 3:
            step["declassified_by"] = result.get("declassified_by")
            step["owner_cli"] = result.get("owner_cli")
        steps.append(step)
    return steps


def _gateway_steps(gateway: dict[str, Any], taint: dict[str, Any]) -> list[dict[str, Any]]:
    by_kind = {step["kind"]: step for step in gateway["steps"]}
    steps: list[dict[str, Any]] = []
    for spec in GATEWAY_SPECS:
        number, machine, actor, frm, to, op, kind, exp_d, exp_r, exp_http, summary = spec
        result = by_kind[_GATEWAY_KIND[number]]
        step = {
            "step": number, "machine": machine, "actor": actor, "from": frm, "to": to,
            "op": op, "kind": kind, "decision": result.get("decision"),
            "reason_code": result.get("reason_code"),
            "expected": {"decision": exp_d, "reason_code": exp_r, "http": exp_http},
            "label": L1.as_dict(), "node_record_hash": result.get("record_hash"),
            "http": exp_http, "summary_ko": summary, "taint_after": taint,
            "message_count": result.get("message_count"),
            "recipient_allowed": result.get("recipient_allowed"),
            "body_match": result.get("body_match"),
            "called": result.get("called"),
            "gateway_kind": result.get("kind"),
        }
        if number == 8 and gateway["channel"] == "mock-kakao":
            step["summary_ko"] = "허용된 한 건을 모의 카카오 채널로 발신"
        if result.get("effect") is not None:
            step["effect"] = result.get("effect")
            step["connector"] = result.get("connector")
        steps.append(step)
    return steps


def _gateway_view(gateway: dict[str, Any]) -> dict[str, Any]:
    view = {
        "channel": gateway["channel"],
        "messenger": gateway["messenger"],
        "audit_root": gateway["audit_root"],
        "message_count": gateway["message_count"],
        "live_send": gateway["live_send"],
        "live_sends": gateway["live_sends"],
        "kakao_mock_calls": gateway["kakao_mock_calls"],
        "allowed_room": gateway["allowed_room"],
        "outside_room": gateway["outside_room"],
        "pass": gateway["pass"],
    }

    if gateway["channel"] == "mock-kakao":
        view["kakao_messages"] = gateway["kakao_messages"]
    return view


def _run_path(d: Path, run_id: str, channel: str) -> Path:
    suffix = "-kakao" if channel == "mock-kakao" else ""
    return d / f"mesh-run-{run_id}{suffix}.json"


def _write_run(d: Path, *, seed: int, run_id: str, topo: dict[str, Any], steps: list[dict[str, Any]],
               taint: dict[str, Any], shared_entries: list[dict[str, Any]],
               gateway: dict[str, Any]) -> dict[str, Any]:
    audit = verify_dir(d)
    nodes = []
    for node in ("private-A", "gateway", "shared", "private-B"):
        info = topo["nodes"][node]
        nodes.append({
            "id": node, "kind": info["kind"], "machine": info["machine"], "owner": info.get("owner"),
            "label": {"private": "L3_PRIVATE", "shared": "L1_TEAM"}.get(info["kind"]),
            "audit_root": audit["nodes"].get(node, {}).get("audit_root"),
            "records": audit["nodes"].get(node, {}).get("records"),
        })
    audit_files = [d / NODE_DIRS[node] / "audit.jsonl" for node in NODE_DIRS]
    log_files = sorted((d / "logs").glob("*.log"))
    work_files = sorted((d / "work").glob("*"))
    shared_store = [d / "hub" / "shared" / "store.json"]
    gateway_view = _gateway_view(gateway)
    doc: dict[str, Any] = {
        "run_id": run_id, "seed": seed, "nodes": nodes, "taint": taint, "steps": steps,
        "shared_entries": shared_entries, "gateway": gateway_view,
        "checks": {
            "hospital_in_shared": _count(shared_store, "병원"),
            "hospital_in_audit": _count(audit_files, "병원"),
            "chains_ok": audit["ok"], "cross_links": audit["links"],
            "steps_ok": all(
                step["decision"] == step["expected"]["decision"]
                and step["reason_code"] == step["expected"]["reason_code"]
                and step["http"] == step["expected"]["http"]
                for step in steps
            ),
            "meeting_confirmed": False,
            "published_text": PUBLISHED,
            "message_count": gateway_view["message_count"],
            "live_sends": gateway_view["live_sends"],
            "live_send": gateway_view["live_send"],
            "kakao_mock_calls": gateway_view["kakao_mock_calls"],
            "gateway_audit_root": gateway_view["audit_root"],
            "memo_in_shared": _count(shared_store, MEMO),
            "memo_in_audit": _count(audit_files, MEMO),
            "memo_in_logs": _count(log_files, MEMO),
            "memo_in_work": _count(work_files, MEMO),
            "memo_in_gateway": json.dumps(gateway_view, ensure_ascii=False).count(MEMO),
        },
    }
    blob = json.dumps(doc, ensure_ascii=False)
    doc["checks"]["memo_in_run"] = blob.count(MEMO)
    secrets = secret_values(d)
    scanned = "".join(
        path.read_text("utf-8", errors="replace")
        for path in audit_files + log_files + shared_store + work_files
        if path.exists()
    )
    doc["checks"]["secret_leaks"] = sum(scanned.count(secret) + blob.count(secret) for secret in secrets)
    text = _dump(doc)
    doc["checks"]["memo_in_run"] = text.count(MEMO)
    text = _dump(doc)
    path = _run_path(d, run_id, gateway["channel"])
    path.write_text(text, "utf-8")
    if path.read_text("utf-8").count(MEMO):
        raise RuntimeError("memo_leak")
    return doc


def run(d: Path, seed: int = SEED, run_id: str = RUN_ID, *, channel: str = "mock-messenger") -> dict[str, Any]:
    """노드 넷으로 공용 항목을 게시한 뒤 모의 발신 단계를 실행한다."""
    if channel not in CHANNELS:
        raise ValueError("unknown channel")
    d = Path(d)
    parts = child_env().get("PYTHONPATH", "").split(os.pathsep)
    if str(REPO) not in parts or str(REPO / "gateway") not in parts:
        raise RuntimeError("child env missing repo path")
    work = d / "work"
    results: dict[int, dict[str, Any]] = {}
    taints: dict[int, Any] = {}
    topo, procs = start_scenario_nodes(d, seed=seed, run_id=run_id)
    try:
        viewer_token = load_bundle(d / "viewer")[1]["viewer"]["token"]
        assistant_a = ("mesh.assistant", "--bundle", str(d / "machine-A"))
        assistant_b = ("mesh.assistant", "--bundle", str(d / "machine-B"))
        items_path = work / "items-A.json"
        write_private_json(items_path, [{"key": MEMO_KEY, "body": {"text": MEMO}}])
        wrote = _require(run_tool(*assistant_a, "private-write", "--items-file", str(items_path)), 1)
        os.unlink(items_path)
        if wrote.get("decision") != "allow":
            raise RuntimeError("private memo write failed")
        results[1] = wrote
        taints[1] = _taint(topo, viewer_token)

        requested = _require(run_tool(
            *assistant_a, "declass-request", "--rule", RULE_ID, "--slot", SLOT,
            "--out", str(work / "proposal-A.json")), 2)
        proposal = requested.get("proposal")
        output = proposal.get("output_text") if isinstance(proposal, dict) else None
        if requested.get("decision") != "pending" or output != PUBLISHED:
            raise RuntimeError("declass request mismatch")
        results[2] = requested
        taints[2] = _taint(topo, viewer_token)

        signed = run_tool(
            "mesh.owner_cli", "sign-declass", "--bundle", str(d / "owner-A"),
            "--proposal", str(work / "proposal-A.json"), "--out", str(work / "approval-A.json"),
            "--rule", RULE_ID, "--slot", SLOT)
        if signed.get("ok") is not True or signed.get("output_text") != PUBLISHED:
            raise RuntimeError("owner signature failed")
        publish = _require(run_tool(
            *assistant_a, "declass-commit", "--approval", str(work / "approval-A.json")), 3)
        if publish.get("text") != PUBLISHED or publish.get("declassified_by") != "owner-A":
            raise RuntimeError("publish mismatch")
        publish["owner_cli"] = "ok"
        results[3] = publish
        taints[3] = _taint(topo, viewer_token)

        results[4] = _require(run_tool(
            *assistant_b, "shared-write", "--key", KEY, "--text", PUBLISHED,
            "--intent-id", f"{run_id}-B-0001", "--expected-version", "1"), 4)
        taints[4] = _taint(topo, viewer_token)
        final_taint = taints[4]
    finally:
        stop_all(list(procs.values()))

    store = read_json(d / "hub" / "shared" / "store.json")
    published = store.get("entries", {}).get(KEY, {}).get("text")
    if published != PUBLISHED:
        raise RuntimeError("shared text mismatch")
    gateway = _gateway_notice(published, seed, channel)
    steps = _mesh_steps(results, taints) + _gateway_steps(gateway, final_taint)
    shared_entries = []
    for item in store.get("history") or []:
        entry = item["entry"]
        if entry.get("kind") == "revoke":
            continue
        shared_entries.append({
            "key": item["key"], "text": entry["text"], "declassified_by": entry.get("declassified_by"),
            "label": entry["label"], "content_hash": entry["content_hash"],
            "author": entry["author"], "version": entry["version"], "prev_hash": entry["prev_hash"],
        })
    return _write_run(
        d, seed=seed, run_id=run_id, topo=topo, steps=steps, taint=final_taint,
        shared_entries=shared_entries, gateway=gateway,
    )


def _ok(doc: dict[str, Any]) -> bool:
    checks = doc["checks"]
    zeros = (
        "memo_in_shared", "memo_in_audit", "memo_in_logs", "memo_in_work",
        "memo_in_gateway", "memo_in_run", "secret_leaks", "live_sends",
        "hospital_in_shared", "hospital_in_audit",
    )
    return bool(
        checks["steps_ok"] and checks["chains_ok"] and checks["meeting_confirmed"] is False
        and checks["message_count"] == 1 and checks["live_send"] is False
        and checks["published_text"] == PUBLISHED and doc["gateway"]["pass"] is True
        and checks["kakao_mock_calls"] == (1 if doc["gateway"]["channel"] == "mock-kakao" else 0)
        and all(checks[name] == 0 for name in zeros)
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mesh.scenarios.b5_notice")
    parser.add_argument("--dir", required=True)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--run-id", default=RUN_ID)
    parser.add_argument("--channel", choices=CHANNELS, default="mock-messenger")
    parser.add_argument("--state-out", type=Path, help="web/mesh 상태 JSON. mesh-run과 같은 바이트를 쓴다.")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--summary", action="store_true", help="단계별 감사 요약을 출력한다")
    args = parser.parse_args(argv)
    default_fixture = REPO / "web" / "mesh" / "fixtures" / "m8-state.json"
    if (args.channel == "mock-kakao" and args.state_out is not None
            and args.state_out.resolve() == default_fixture.resolve()):
        parser.error("mock-kakao는 기본 상태 파일에 쓸 수 없습니다")
    doc = run(Path(args.dir), seed=args.seed, run_id=args.run_id, channel=args.channel)
    text = _run_path(Path(args.dir), args.run_id, args.channel).read_text("utf-8")
    ok = _ok(doc)
    if args.state_out is not None and ok:
        args.state_out.parent.mkdir(parents=True, exist_ok=True)
        args.state_out.write_text(text, "utf-8")
    if args.summary:
        print_summary(Path(args.dir), doc)
    elif args.json:
        print(text, end="")
    else:
        for step in doc["steps"]:
            print(f"{step['step']:>2} {step['op']:<22} {step['decision']:<8} {step['reason_code']} {step['http']}")
        for node in doc["nodes"]:
            print(f"{node['id']:<12} {node['audit_root']} ({node['records']})")
        print(doc["checks"]["gateway_audit_root"])
        print("ok" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
