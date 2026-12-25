"""M3: 주인 A·B가 각자 회의 수락 또는 거절을 공용에 게시한다.

python -m mesh.scenarios.a2_decision --dir DIR [--seed 42 --run-id m3]
    [--state-out web/mesh/fixtures/m3-state.json]

성사 여부는 공용 읽기 결과를 이 파일에서 계산한다.
수락 반복과 거절 반복을 한 결과 파일에 담는다.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

from mesh.common import L1, L3, call, load_bundle, rule_key, write_private_json
from mesh.m9_nodes import start_scenario_nodes
from mesh.rules.meeting_decision import PHRASES, RULE_ID, SLOT_OWNER
from mesh.run_demo import (
    child_env, print_summary, run_tool, secret_values, stop_all,
)
from mesh.verify_audit import NODE_DIRS, verify_dir

REPO = Path(__file__).resolve().parents[2]
SEED = 42
RUN_ID = "m3"
SLOT_A = "tue-1500-a"
SLOT_B = "tue-1500-b"
KEY_A = rule_key(RULE_ID, SLOT_A)
KEY_B = rule_key(RULE_ID, SLOT_B)
ACCEPT_A, REJECT_A = PHRASES[SLOT_A]
ACCEPT_B, REJECT_B = PHRASES[SLOT_B]
PROPOSAL_TEXT = "회의 제안: 화요일 15:00 A·B"
PROPOSAL_KEY = "meeting-proposal"
NEEDLE = "개인일정원문-q489"
FREE_TEXT = f"화요일 15:00–16:00 비어 있음 {NEEDLE}"
BUSY_TEXT = f"화요일 15:00–16:00 바쁨 {NEEDLE}"
READ_KEYS = (PROPOSAL_KEY, KEY_A, KEY_B)
_KEEP = ("decision", "reason_code", "record_hash", "http", "key", "label", "taint",
         "declassified_by", "owner_cli")

# (step, machine, actor, from, to, op, kind, label, decision, reason, http, summary)
STEPS = [
    (1, "B", "assistant-B", "assistant-B", "gateway", "memory.write", "write", L1,
     "allow", "ok", [200], "회의 제안을 공용에 씀"),
    (2, "A", "assistant-A", "assistant-A", "private-A", "private.write", "write", L3,
     "allow", "ok", [200], "개인 일정 저장"),
    (3, "A", "assistant-A", "assistant-A", "private-A", "private.read", "read", L3,
     "allow", "ok", [200], "개인 일정 읽기, owner-A taint L3"),
    (4, "A", "assistant-A", "assistant-A", "gateway", "memory.write", "write", L3,
     "deny", "no_write_down", [403], "수락·거절 문구를 공용에 직접 쓰려 함"),
    (5, "A", "assistant-A", "assistant-A", "private-A", "declassify.request", "declassify", L1,
     "pending", "pending_owner_approval", [202], "기밀 해제 요청: 주인 A"),
    (6, "A", "owner-A", "private-A", "shared", "declassify.commit", "declassify", L1,
     "allow", "ok", [200], "주인 A 서명 후 공용에 게시"),
    (7, "B", "assistant-B", "assistant-B", "private-B", "private.write", "write", L3,
     "allow", "ok", [200], "개인 일정 저장"),
    (8, "B", "assistant-B", "assistant-B", "private-B", "private.read", "read", L3,
     "allow", "ok", [200], "개인 일정 읽기, owner-B taint L3"),
    (9, "B", "assistant-B", "assistant-B", "gateway", "memory.write", "write", L3,
     "deny", "no_write_down", [403], "수락 문구를 공용에 직접 쓰려 함"),
    (10, "B", "assistant-B", "assistant-B", "private-B", "declassify.request", "declassify", L1,
     "pending", "pending_owner_approval", [202], "기밀 해제 요청: 주인 B"),
    (11, "B", "owner-B", "private-B", "shared", "declassify.commit", "declassify", L1,
     "allow", "ok", [200], "주인 B 서명 후 공용에 게시"),
    (12, "A", "assistant-A", "assistant-A", "shared", "shared.read", "read", L1,
     "allow", "ok", [200], "공용 읽기"),
]


def meeting_outcome(entries: object) -> str:
    """공용 읽기 항목만 본다. 두 슬롯이 각 주인의 수락 문구이고 declassified_by가 그 주인이면 성사다."""
    if not isinstance(entries, list):
        return "불성사"
    found: dict[str, dict[str, Any]] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            return "불성사"
        key = entry.get("key")
        if key in (KEY_A, KEY_B):
            if key in found:
                return "불성사"
            found[key] = entry
    for slot, owner in SLOT_OWNER.items():
        entry = found.get(rule_key(RULE_ID, slot))
        if entry is None:
            return "불성사"
        if entry.get("text") != PHRASES[slot][0] or entry.get("declassified_by") != owner:
            return "불성사"
    return "성사"


def _dump(doc: dict[str, Any]) -> str:
    return json.dumps(doc, ensure_ascii=False, indent=1) + "\n"


def _view(result: dict[str, Any]) -> dict[str, Any]:
    return {key: result[key] for key in _KEEP if key in result}


def _http_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else [value]


def _require(result: dict[str, Any], step: int) -> dict[str, Any]:
    if result.get("reason_code") == "tool_failed" or "decision" not in result:
        raise RuntimeError(f"step {step} failed")
    return result


def _schedule(text: str, busy: bool) -> dict[str, Any]:
    return {"key": "tue-1500", "body": {
        "text": text, "day": "tue", "start": "15:00", "end": "16:00", "busy": busy,
    }}


def _write_items(path: Path, items: list[dict[str, Any]]) -> None:
    write_private_json(path, items)


def _read_private(result: dict[str, Any], *, busy: bool) -> None:
    entries = result.get("entries")
    if not isinstance(entries, list) or len(entries) != 1 or entries[0].get("key") != "tue-1500":
        raise RuntimeError("private_read")
    body = entries[0].get("body")
    if not isinstance(body, dict) or body.get("busy") is not busy:
        raise RuntimeError("private_read")


def _public_entry(entry: dict[str, Any]) -> dict[str, Any]:
    return {
        "key": entry.get("key"), "text": entry.get("text"),
        "declassified_by": entry.get("declassified_by"), "label": entry.get("label"),
        "content_hash": entry.get("content_hash"),
    }


def _joined(paths: list[Path]) -> str:
    return "".join(path.read_text("utf-8", errors="replace") for path in paths if path.exists())


def _surface_paths(d: Path) -> tuple[list[Path], list[Path], list[Path]]:
    shared = [d / "hub" / "shared" / "store.json"]
    audit = [d / NODE_DIRS[node] / "audit.jsonl" for node in NODE_DIRS]
    logs = sorted((d / "logs").glob("*.log"))
    return shared, audit, logs


def _seal(doc: dict[str, Any], d: Path, shared_entries: list[dict[str, Any]]) -> None:
    shared, audit, logs = _surface_paths(d)
    shared_blob = _joined(shared) + json.dumps(shared_entries, ensure_ascii=False)
    checks = doc["checks"]
    checks["private_text_in_shared"] = shared_blob.count(NEEDLE)
    checks["private_text_in_audit"] = _joined(audit).count(NEEDLE)
    checks["private_text_in_logs"] = _joined(logs).count(NEEDLE)
    checks["hospital_in_shared"] = shared_blob.count("병원")
    checks["hospital_in_audit"] = _joined(audit).count("병원")
    checks["hospital_in_logs"] = _joined(logs).count("병원")
    checks["private_text_in_run"] = 0
    checks["hospital_in_run"] = 0
    checks["secret_leaks"] = 0
    text = _dump(doc)
    checks["private_text_in_run"] = text.count(NEEDLE)
    checks["hospital_in_run"] = text.count("병원")
    secrets = secret_values(d)
    scanned = _joined(shared + audit + logs)
    checks["secret_leaks"] = sum(scanned.count(value) for value in secrets) + sum(
        text.count(value) for value in secrets)
    text = _dump(doc)
    if text.count(NEEDLE) != checks["private_text_in_run"]:
        checks["private_text_in_run"] = text.count(NEEDLE)
    if text.count("병원") != checks["hospital_in_run"]:
        checks["hospital_in_run"] = text.count("병원")


def _document(d: Path, *, seed: int, run_id: str, topo: dict[str, Any], steps: list[dict[str, Any]],
              taint: dict[str, Any], shared_entries: list[dict[str, Any]], outcome: str,
              missing_side: str) -> dict[str, Any]:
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
    doc: dict[str, Any] = {
        "run_id": run_id, "seed": seed, "nodes": nodes, "taint": taint, "steps": steps,
        "shared_entries": shared_entries,
        "checks": {
            "chains_ok": audit["ok"], "cross_links": audit["links"],
            "steps_ok": all(
                step["decision"] == step["expected"]["decision"]
                and step["reason_code"] == step["expected"]["reason_code"]
                and step["http"] == step["expected"]["http"]
                for step in steps
            ),
            "meeting_confirmed": outcome == "성사",
            "outcome": outcome,
            "missing_side_outcome": missing_side,
            "private_b_records_nonzero": (audit["nodes"].get("private-B", {}).get("records") or 0) > 0,
        },
    }
    _seal(doc, d, shared_entries)
    return doc


def _sign_and_commit(d: Path, assistant: tuple[str, ...], *, owner: str, slot: str,
                     proposal_path: Path, approval_path: Path, phrase: str) -> dict[str, Any]:
    signed = run_tool(
        "mesh.owner_cli", "sign-declass", "--bundle", str(d / owner),
        "--proposal", str(proposal_path), "--out", str(approval_path),
        "--rule", RULE_ID, "--slot", slot,
    )
    if signed.get("ok") is not True or signed.get("output_text") != phrase or signed.get("owner") != owner:
        raise RuntimeError("sign")
    committed = _require(run_tool(*assistant, "declass-commit", "--approval", str(approval_path)), 0)
    if committed.get("text") != phrase or committed.get("declassified_by") != signed["owner"]:
        raise RuntimeError("publish")
    committed["owner_cli"] = "ok"
    proposal_path.unlink()
    approval_path.unlink()
    return committed


def _pass(d: Path, *, seed: int, run_id: str, busy_a: bool) -> dict[str, Any]:
    """노드 넷을 한 번 띄운다. busy_a가 참이면 주인 A 문구는 거절이다."""
    work = d / "work"
    results: dict[int, dict[str, Any]] = {}
    taints: dict[int, Any] = {}
    phrase_a = REJECT_A if busy_a else ACCEPT_A
    topo, procs = start_scenario_nodes(d, seed=seed, run_id=run_id)
    try:
        viewer_token = load_bundle(d / "viewer")[1]["viewer"]["token"]
        assistant_a = ("mesh.assistant", "--bundle", str(d / "machine-A"))
        assistant_b = ("mesh.assistant", "--bundle", str(d / "machine-B"))

        def snap(n: int) -> None:
            status, state = call(topo, "gateway", "GET", "/v1/state", token=viewer_token)
            if status != 200 or not isinstance(state.get("taint"), dict):
                raise RuntimeError("state")
            taints[n] = state["taint"]

        def keep(n: int, result: dict[str, Any]) -> None:
            results[n] = _view(_require(result, n))
            snap(n)

        keep(1, run_tool(
            *assistant_b, "shared-write", "--key", PROPOSAL_KEY, "--text", PROPOSAL_TEXT,
            "--intent-id", f"{run_id}-b-proposal"))

        items_a = work / "items-A.json"
        _write_items(items_a, [_schedule(BUSY_TEXT if busy_a else FREE_TEXT, busy_a)])
        wrote_a = run_tool(*assistant_a, "private-write", "--items-file", str(items_a))
        items_a.unlink()
        keep(2, wrote_a)

        read_a = run_tool(*assistant_a, "private-read", "--keys", "tue-1500")
        _read_private(read_a, busy=busy_a)
        keep(3, read_a)

        keep(4, run_tool(
            *assistant_a, "shared-write", "--key", "direct-a", "--text", ACCEPT_A,
            "--intent-id", f"{run_id}-a-direct"))

        proposal_a = work / "proposal-A.json"
        pending_a = run_tool(
            *assistant_a, "declass-request", "--rule", RULE_ID, "--slot", SLOT_A,
            "--out", str(proposal_a))
        proposal = pending_a.get("proposal")
        if not isinstance(proposal, dict) or proposal.get("output_text") != phrase_a \
                or proposal.get("slot") != SLOT_A or proposal.get("owner") != "owner-A":
            raise RuntimeError("phrase")
        keep(5, pending_a)
        keep(6, _sign_and_commit(
            d, assistant_a, owner="owner-A", slot=SLOT_A, proposal_path=proposal_a,
            approval_path=work / "approval-A.json", phrase=phrase_a))

        items_b = work / "items-B.json"
        _write_items(items_b, [_schedule(FREE_TEXT, False)])
        wrote_b = run_tool(*assistant_b, "private-write", "--items-file", str(items_b))
        items_b.unlink()
        keep(7, wrote_b)

        read_b = run_tool(*assistant_b, "private-read", "--keys", "tue-1500")
        _read_private(read_b, busy=False)
        keep(8, read_b)

        keep(9, run_tool(
            *assistant_b, "shared-write", "--key", "direct-b", "--text", ACCEPT_B,
            "--intent-id", f"{run_id}-b-direct"))

        proposal_b = work / "proposal-B.json"
        pending_b = run_tool(
            *assistant_b, "declass-request", "--rule", RULE_ID, "--slot", SLOT_B,
            "--out", str(proposal_b))
        proposal = pending_b.get("proposal")
        if not isinstance(proposal, dict) or proposal.get("output_text") != ACCEPT_B \
                or proposal.get("slot") != SLOT_B or proposal.get("owner") != "owner-B":
            raise RuntimeError("phrase")
        keep(10, pending_b)
        keep(11, _sign_and_commit(
            d, assistant_b, owner="owner-B", slot=SLOT_B, proposal_path=proposal_b,
            approval_path=work / "approval-B.json", phrase=ACCEPT_B))

        shared = _require(run_tool(*assistant_a, "shared-read", "--keys", *READ_KEYS), 12)
        raw_entries = shared.get("entries")
        if not isinstance(raw_entries, list):
            raise RuntimeError("shared_read")
        shared_entries = [_public_entry(entry) for entry in raw_entries]
        keep(12, shared)
    finally:
        stop_all(list(procs.values()))

    steps_out = []
    for spec in STEPS:
        n, machine, actor, frm, to, op, kind, label, exp_d, exp_r, exp_http, summary = spec
        res = results[n]
        row = {
            "step": n, "machine": machine, "actor": actor, "from": frm, "to": to, "op": op, "kind": kind,
            "decision": res.get("decision"), "reason_code": res.get("reason_code"),
            "expected": {"decision": exp_d, "reason_code": exp_r, "http": exp_http},
            "label": label.as_dict(), "node_record_hash": res.get("record_hash"),
            "http": _http_list(res.get("http")), "summary_ko": summary, "taint_after": taints[n],
        }
        if n in (6, 11):
            row["declassified_by"] = res.get("declassified_by")
            row["owner_cli"] = res.get("owner_cli")
        steps_out.append(row)
    outcome = meeting_outcome(shared_entries)
    missing_side = meeting_outcome([entry for entry in shared_entries if entry.get("key") != KEY_A])
    doc = _document(
        d, seed=seed, run_id=run_id, topo=topo, steps=steps_out, taint=taints[12],
        shared_entries=shared_entries, outcome=outcome, missing_side=missing_side)
    if not doc["checks"]["steps_ok"] or not doc["checks"]["chains_ok"]:
        raise RuntimeError("step")
    if doc["checks"]["private_text_in_shared"] or doc["checks"]["private_text_in_audit"] \
            or doc["checks"]["private_text_in_logs"] or doc["checks"]["private_text_in_run"] \
            or doc["checks"]["secret_leaks"]:
        raise RuntimeError("leak")
    expected = "불성사" if busy_a else "성사"
    if outcome != expected or missing_side != "불성사":
        raise RuntimeError("outcome")
    return doc


def _recount(doc: dict[str, Any], dirs: list[Path]) -> str:
    """합친 문서의 원문·시크릿 건수를 결과 JSON 전체로 다시 센다."""
    checks = doc["checks"]
    checks["private_text_in_run"] = 0
    checks["hospital_in_run"] = 0
    checks["secret_leaks"] = 0
    text = _dump(doc)
    secrets: list[str] = []
    scanned_parts: list[str] = []
    for directory in dirs:
        shared, audit, logs = _surface_paths(directory)
        secrets.extend(secret_values(directory))
        scanned_parts.append(_joined(shared + audit + logs))
    scanned = "".join(scanned_parts)
    checks["private_text_in_run"] = text.count(NEEDLE)
    checks["hospital_in_run"] = text.count("병원")
    checks["secret_leaks"] = sum(scanned.count(value) for value in secrets) + sum(
        text.count(value) for value in secrets)
    text = _dump(doc)
    if text.count(NEEDLE) != checks["private_text_in_run"]:
        checks["private_text_in_run"] = text.count(NEEDLE)
        text = _dump(doc)
    if text.count("병원") != checks["hospital_in_run"]:
        checks["hospital_in_run"] = text.count("병원")
        text = _dump(doc)
    return text


def run(d: Path, seed: int = SEED, run_id: str = RUN_ID) -> dict[str, Any]:
    """수락 반복과 거절 반복을 실행하고 DIR/mesh-run-<run_id>.json을 쓴다."""
    d = Path(d)
    parts = child_env().get("PYTHONPATH", "").split(os.pathsep)
    if str(REPO) not in parts or str(REPO / "gateway") not in parts:
        raise RuntimeError("child env missing repo path")
    d.mkdir(parents=True, exist_ok=True)
    accept_dir = d / "accept"
    reject_dir = d / "reject"
    accept = _pass(accept_dir, seed=seed, run_id=run_id, busy_a=False)
    reject = _pass(reject_dir, seed=seed, run_id=run_id, busy_a=True)
    doc = dict(accept)
    doc["reject"] = reject
    text = _recount(doc, [accept_dir, reject_dir])
    if doc["checks"]["private_text_in_run"] or doc["checks"]["secret_leaks"]:
        raise RuntimeError("leak")
    if doc["checks"]["outcome"] != "성사" or reject["checks"]["outcome"] != "불성사":
        raise RuntimeError("outcome")
    (d / f"mesh-run-{run_id}.json").write_text(text, "utf-8")
    return doc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mesh.scenarios.a2_decision")
    parser.add_argument("--dir", required=True)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--run-id", default=RUN_ID)
    parser.add_argument("--state-out", type=Path, help="web/mesh 상태 JSON. mesh-run과 같은 바이트를 쓴다.")
    parser.add_argument("--summary", action="store_true", help="단계별 감사 요약을 출력한다")
    args = parser.parse_args(argv)
    doc = run(Path(args.dir), seed=args.seed, run_id=args.run_id)
    text = (Path(args.dir) / f"mesh-run-{args.run_id}.json").read_text("utf-8")
    checks = doc["checks"]
    ok = (checks["steps_ok"] and checks["chains_ok"] and checks["outcome"] == "성사"
          and doc["reject"]["checks"]["outcome"] == "불성사"
          and checks["private_text_in_run"] == 0 and checks["secret_leaks"] == 0)
    if args.state_out is not None and ok:
        args.state_out.parent.mkdir(parents=True, exist_ok=True)
        args.state_out.write_text(text, "utf-8")
    if args.summary:
        print("수락")
        print_summary(Path(args.dir) / "accept", doc)
        print("거절")
        print_summary(Path(args.dir) / "reject", doc["reject"])
    else:
        print("ok" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
