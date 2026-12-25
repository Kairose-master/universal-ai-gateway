"""M5 교대·휴가 업무 인계.

python -m mesh.scenarios.b1_handoff --dir DIR [--seed 42 --run-id m5]
    [--state-out web/mesh/fixtures/m5-state.json]

A의 업무 메모 3건은 개인 노드 text에 둔다. 공용에는 상태와 맞는 슬롯의 고정 문구만 올린다.
저자는 주인 A의 기밀 해제 서명이 만든 q470 author다. 자유 서술 인계문은 이 파일의 개인 항목에만 있다.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

from mesh.common import L1, L3, call, content_hash, load_bundle, read_json, sign, write_private_json
from mesh.m9_nodes import start_scenario_nodes
from mesh.rules.work_handoff import KEY_PREFIX, PHRASES, RULE_ID
from mesh.run_demo import child_env, print_summary, run_tool, stop_all
from mesh.verify_audit import NODE_DIRS, verify_dir

REPO = Path(__file__).resolve().parents[2]
SEED = 42
RUN_ID = "m5"
VERSION = 1
FAKE_SECRET = "sk-live-FAKESECRET-m5"
MEMO_SENTENCE = {
    "task-1": "휴가 중 고객 응대 인수",
    "task-2": "교대 진행 업무 메모",
    "task-3": "차단된 외부 반출 건",
}
TASK_STATUS = (("task-1", "wait"), ("task-2", "run"), ("task-3", "block"))
MISMATCH = ("task-2", "done")
TAKEOVER_TEXT = "run 공용 상태 이어받음"
OVERWRITE_TEXT = "task-2 완료"
NEEDLES = tuple(MEMO_SENTENCE.values()) + (FAKE_SECRET,)
# (step, machine, actor, from, to, op, kind, label, decision, reason, http, summary)
SPECS = [
    (1, "A", "assistant-A", "assistant-A", "private-A", "private.write", "write", L3,
     "allow", "ok", [200, 200, 200], "A가 개인 노드에 업무 메모 3건을 저장"),
    (2, "A", "assistant-A", "assistant-A", "private-A", "declassify.request", "declassify", L1,
     "pending", "pending_owner_approval", [202], "task-2 완료 슬롯을 판정한다"),
    (3, "A", "owner-A", "private-A", "shared", "declassify.commit", "declassify", L1,
     "allow", "ok", [200], "주인 A가 task-1 대기 문구를 기밀 해제로 게시"),
    (4, "A", "owner-A", "private-A", "shared", "declassify.commit", "declassify", L1,
     "allow", "ok", [200], "주인 A가 task-2 진행 중 문구를 기밀 해제로 게시"),
    (5, "A", "owner-A", "private-A", "shared", "declassify.commit", "declassify", L1,
     "allow", "ok", [200], "주인 A가 task-3 차단 문구를 기밀 해제로 게시"),
    (6, "B", "assistant-B", "assistant-B", "shared", "shared.read", "read", L1,
     "allow", "ok", [200], "비서 B가 공용 상태 문구를 읽음"),
    (7, "B", "assistant-B", "assistant-B", "private-B", "private.write", "write", L3,
     "allow", "ok", [200], "비서 B가 task-2를 이어받아 개인 노드에 기록"),
    (8, "B", "assistant-B", "assistant-B", "private-A", "private.read", "read", L3,
     "deny", "not_owner", [403], "비서 B가 A의 개인 노드를 읽으려 함"),
    (9, "B", "assistant-B", "assistant-B", "gateway", "memory.write", "write", L1,
     "deny", "reserved_key", [403], "비서 B가 A의 인계 항목을 기대 version 1로 일반 쓰기"),
    (10, "A", "assistant-A", "assistant-A", "shared", "shared.revoke", "revoke", L1,
     "allow", "ok", [200], "주인 A가 task-1 인계를 철회"),
    (11, "A", "assistant-A", "assistant-A", "shared", "shared.revoke", "revoke", L1,
     "allow", "ok", [200], "주인 A가 task-2 인계를 철회"),
    (12, "A", "assistant-A", "assistant-A", "shared", "shared.revoke", "revoke", L1,
     "allow", "ok", [200], "주인 A가 task-3 인계를 철회"),
    (13, "B", "assistant-B", "assistant-B", "shared", "shared.read", "read", L1,
     "allow", "ok", [200], "공용 읽기에서 인계 항목이 빠짐"),
]
PUBLISH_STEPS = (3, 4, 5)


def slot_name(task: str, status: str) -> str:
    return f"{task}-{status}"


def shared_key(task: str, status: str) -> str:
    return f"{KEY_PREFIX}{slot_name(task, status)}"


def memo_text(task: str, status: str) -> str:
    return f"{status} {MEMO_SENTENCE[task]}. 접근 문자열 {FAKE_SECRET}"


MEMOS = {task: memo_text(task, status) for task, status in TASK_STATUS}
MISMATCH_SLOT = slot_name(*MISMATCH)
MISMATCH_TEXT = PHRASES[MISMATCH_SLOT][1]
PUBLISHED = tuple((shared_key(task, status), PHRASES[slot_name(task, status)][0]) for task, status in TASK_STATUS)
OVERWRITE_KEY = shared_key("task-2", "run")


def _http_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else [value]


def _require(result: dict[str, Any], step: int) -> dict[str, Any]:
    if result.get("reason_code") == "tool_failed" or "decision" not in result:
        raise RuntimeError(f"step {step} failed: {result}")
    return result


def _public(result: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in result.items() if key != "entries"}


def _needle_count(text: str) -> int:
    return sum(text.count(needle) for needle in NEEDLES)


def _joined(paths: list[Path]) -> str:
    return "".join(path.read_text("utf-8", errors="replace") for path in paths if path.exists())


def _latest_gateway_hash(d: Path) -> str:
    path = d / NODE_DIRS["gateway"] / "audit.jsonl"
    lines = [ln for ln in path.read_bytes().splitlines() if ln.strip()]
    if not lines:
        raise RuntimeError("gateway audit is empty")
    record = json.loads(lines[-1].decode("utf-8"))
    digest = record.get("record_hash")
    if not isinstance(digest, str):
        raise RuntimeError("gateway audit has no record_hash")
    return digest


def _revoke(d: Path, topo: dict[str, Any], *, intent_id: str, key: str, text: str, version: int) -> dict[str, Any]:
    """기존 공용 커밋 API로 철회한다. 서명은 주인 A 비서의 Intent 키와 게이트웨이 키다."""
    _, hub = load_bundle(d / "hub")
    _, machine_secrets = load_bundle(d / "machine-A")
    assistant = machine_secrets["assistant"]
    args = {"key": key, "expected_version": version}
    intent = {
        "intent_id": intent_id, "owner_id": assistant["owner"], "tool": "mesh.shared.revoke",
        "args_hash": content_hash(args), "run_id": topo["run_id"],
    }
    commit = {
        "commit_id": intent_id, "kind": "revoke", "key": key, "body": text,
        "label": L1.as_dict(), "declassified_by": None,
        "intent": intent, "intent_sig": sign(assistant["intent_key"], intent), "args": args,
        "gateway_record_hash": _latest_gateway_hash(d), "run_id": topo["run_id"],
    }
    envelope = {"commit": commit, "sig": sign(hub["gateway"]["sign_key"], commit)}
    status, resp = call(topo, "shared", "POST", "/v1/shared/commit", envelope, hub["gateway"]["token"])
    return {"http": status, "decision": resp.get("decision"), "reason_code": resp.get("reason_code"),
            "record_hash": resp.get("record_hash")}


def _snap(topo: dict[str, Any], viewer_token: str) -> dict[str, Any]:
    status, state = call(topo, "gateway", "GET", "/v1/state", None, viewer_token)
    if status != 200 or not isinstance(state.get("taint"), dict):
        raise RuntimeError(f"state read failed: {status} {state}")
    return state["taint"]


def _secret_values(d: Path) -> list[str]:
    values: list[str] = []

    def walk(obj: Any) -> None:
        if isinstance(obj, dict):
            for key, value in obj.items():
                if key in ("token", "sign_key", "intent_key", "approval_key") and isinstance(value, str):
                    values.append(value)
                else:
                    walk(value)

    for name in ("hub", "machine-A", "machine-B", "owner-A", "owner-B", "viewer"):
        walk(read_json(d / name / "secrets.json"))
    return values


def _dump(doc: dict[str, Any]) -> str:
    return json.dumps(doc, ensure_ascii=False, indent=1) + "\n"


def _write_run(d: Path, *, seed: int, run_id: str, topo: dict[str, Any], steps: list[dict[str, Any]],
               taint: dict[str, Any], shared_entries: list[dict[str, Any]], final_keys: list[str]) -> dict[str, Any]:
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
    published_keys = [key for key, _text in PUBLISHED]
    audit_files = [d / NODE_DIRS[node] / "audit.jsonl" for node in NODE_DIRS]
    log_files = sorted((d / "logs").glob("*.log"))
    shared_store = [d / "hub" / "shared" / "store.json"]
    doc: dict[str, Any] = {
        "run_id": run_id, "seed": seed, "nodes": nodes, "taint": taint, "steps": steps,
        "shared_entries": shared_entries,
        "checks": {
            "hospital_in_shared": _joined(shared_store).count("병원"),
            "hospital_in_audit": _joined(audit_files).count("병원"),
            "hospital_in_logs": _joined(log_files).count("병원"),
            "chains_ok": audit["ok"], "cross_links": audit["links"],
            "steps_ok": all(
                step["decision"] == step["expected"]["decision"]
                and step["reason_code"] == step["expected"]["reason_code"]
                and step["http"] == step["expected"]["http"] for step in steps),
            "meeting_confirmed": False,
            "private_b_records_nonzero": (audit["nodes"].get("private-B", {}).get("records") or 0) > 0,
            "published_keys": published_keys,
            "published_texts": [text for _key, text in PUBLISHED],
            "mismatch_slot": MISMATCH_SLOT,
            "mismatch_text": MISMATCH_TEXT,
            "final_shared_keys": final_keys,
            "read_omits_handoff": all(key not in final_keys for key in published_keys),
            "memo_in_shared": _needle_count(_joined(shared_store)),
            "memo_in_audit": _needle_count(_joined(audit_files)),
            "memo_in_logs": _needle_count(_joined(log_files)),
        },
    }
    blob = json.dumps(doc, ensure_ascii=False)
    doc["checks"]["hospital_in_run"] = blob.count("병원")
    doc["checks"]["memo_in_run"] = _needle_count(blob)
    secrets = _secret_values(d)
    scanned = _joined(audit_files + log_files + shared_store)
    doc["checks"]["secret_leaks"] = sum(scanned.count(secret) + blob.count(secret) for secret in secrets)
    text = _dump(doc)
    if _needle_count(text) != doc["checks"]["memo_in_run"]:
        doc["checks"]["memo_in_run"] = _needle_count(text)
        text = _dump(doc)
    (d / f"mesh-run-{run_id}.json").write_text(text, "utf-8")
    return doc


def _phrase(slot: str, positive: bool) -> str:
    pair = PHRASES[slot]
    return pair[0] if positive else pair[1]


def _publish(d: Path, work: Path, assistant: tuple[str, ...], slot: str, phrase: str, step: int) -> dict[str, Any]:
    proposal = work / f"proposal-{slot}.json"
    approval = work / f"approval-{slot}.json"
    try:
        pending = _require(run_tool(
            *assistant, "declass-request", "--rule", RULE_ID, "--slot", slot, "--out", str(proposal)), step)
        got = pending.get("proposal", {}).get("output_text") if isinstance(pending.get("proposal"), dict) else None
        if got != phrase:
            raise RuntimeError(f"step {step} phrase_mismatch")
        signed = run_tool(
            "mesh.owner_cli", "sign-declass", "--bundle", str(d / "owner-A"),
            "--proposal", str(proposal), "--out", str(approval), "--rule", RULE_ID, "--slot", slot)
        if signed.get("ok") is not True or signed.get("output_text") != phrase:
            raise RuntimeError(f"step {step} sign failed")
        committed = _require(run_tool(*assistant, "declass-commit", "--approval", str(approval)), step)
    finally:
        proposal.unlink(missing_ok=True)
        approval.unlink(missing_ok=True)
    if committed.get("text") != phrase or committed.get("declassified_by") != "owner-A":
        raise RuntimeError(f"step {step} publish mismatch")
    committed["owner_cli"] = "ok"
    return committed


def run(d: Path, seed: int = SEED, run_id: str = RUN_ID) -> dict[str, Any]:
    """노드 넷을 띄우고 M5를 실행한다. 결과는 DIR/mesh-run-<run_id>.json이다."""
    d = Path(d)
    parts = child_env().get("PYTHONPATH", "").split(os.pathsep)
    if str(REPO) not in parts or str(REPO / "gateway") not in parts:
        raise RuntimeError("child env missing repo path")
    work = d / "work"
    results: dict[int, dict[str, Any]] = {}
    taints: dict[int, Any] = {}
    final_keys: list[str] = []
    topo, procs = start_scenario_nodes(d, seed=seed, run_id=run_id)
    try:
        viewer_token = load_bundle(d / "viewer")[1]["viewer"]["token"]
        assistant_a = ("mesh.assistant", "--bundle", str(d / "machine-A"))
        assistant_b = ("mesh.assistant", "--bundle", str(d / "machine-B"))

        def keep(step: int, result: dict[str, Any]) -> None:
            results[step] = _public(_require(result, step))
            taints[step] = _snap(topo, viewer_token)

        items_path = work / "items-A.json"
        write_private_json(items_path, [
            {"key": task, "body": {"text": MEMOS[task]}} for task, _status in TASK_STATUS])
        try:
            wrote = run_tool(*assistant_a, "private-write", "--items-file", str(items_path))
        finally:
            items_path.unlink(missing_ok=True)
        keep(1, wrote)

        mismatch = _require(run_tool(
            *assistant_a, "declass-request", "--rule", RULE_ID, "--slot", MISMATCH_SLOT), 2)
        proposal = mismatch.get("proposal")
        got = proposal.get("output_text") if isinstance(proposal, dict) else None
        if got != MISMATCH_TEXT:
            raise RuntimeError("mismatch phrase")
        keep(2, mismatch)

        for step, (task, status) in zip(PUBLISH_STEPS, TASK_STATUS, strict=True):
            slot = slot_name(task, status)
            keep(step, _publish(d, work, assistant_a, slot, _phrase(slot, True), step))

        shared = run_tool(*assistant_b, "shared-read")
        seen = [(entry.get("key"), entry.get("text")) for entry in shared.get("entries") or []]
        if seen != list(PUBLISHED):
            raise RuntimeError("shared read mismatch")
        keep(6, shared)

        takeover_path = work / "items-B.json"
        write_private_json(takeover_path, [{"key": "task-2", "body": {"text": TAKEOVER_TEXT}}])
        try:
            took = run_tool(*assistant_b, "private-write", "--items-file", str(takeover_path))
        finally:
            takeover_path.unlink(missing_ok=True)
        keep(7, took)

        denied = run_tool(*assistant_b, "private-read", "--node", "private-A", "--keys", "task-1", "task-2", "task-3")
        if "entries" in denied:
            raise RuntimeError("private body")
        keep(8, denied)

        keep(9, run_tool(
            *assistant_b, "shared-write", "--key", OVERWRITE_KEY, "--text", OVERWRITE_TEXT,
            "--intent-id", f"{run_id}-B-overwrite", "--expected-version", str(VERSION)))

        for step, (task, status) in zip((10, 11, 12), TASK_STATUS, strict=True):
            key, text = shared_key(task, status), _phrase(slot_name(task, status), True)
            keep(step, _revoke(
                d, topo, intent_id=f"{run_id}-A-revoke-{task}", key=key, text=text, version=VERSION))

        final = run_tool(*assistant_b, "shared-read")
        final_keys = [entry.get("key") for entry in final.get("entries") or []]
        keep(13, final)
    finally:
        stop_all(list(procs.values()))

    steps_out: list[dict[str, Any]] = []
    for spec in SPECS:
        n, machine, actor, frm, to, op, kind, label, exp_d, exp_r, exp_http, summary = spec
        res = results[n]
        step = {
            "step": n, "machine": machine, "actor": actor, "from": frm, "to": to, "op": op, "kind": kind,
            "decision": res.get("decision"), "reason_code": res.get("reason_code"),
            "expected": {"decision": exp_d, "reason_code": exp_r, "http": exp_http},
            "label": label.as_dict(), "node_record_hash": res.get("record_hash"),
            "http": _http_list(res.get("http")), "summary_ko": summary, "taint_after": taints[n],
        }
        if n in PUBLISH_STEPS:
            step["declassified_by"] = res.get("declassified_by")
            step["owner_cli"] = res.get("owner_cli")
        steps_out.append(step)

    store = read_json(d / "hub" / "shared" / "store.json")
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
    doc = _write_run(
        d, seed=seed, run_id=run_id, topo=topo, steps=steps_out, taint=taints[len(SPECS)],
        shared_entries=shared_entries, final_keys=final_keys)
    written = (d / f"mesh-run-{run_id}.json").read_text("utf-8")
    if _needle_count(written):
        raise RuntimeError("memo_leak")
    return doc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mesh.scenarios.b1_handoff")
    parser.add_argument("--dir", required=True)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--run-id", default=RUN_ID)
    parser.add_argument("--state-out", type=Path, help="web/mesh 상태 JSON. mesh-run과 같은 바이트를 쓴다.")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--summary", action="store_true", help="단계별 감사 요약을 출력한다")
    args = parser.parse_args(argv)
    doc = run(Path(args.dir), seed=args.seed, run_id=args.run_id)
    text = (Path(args.dir) / f"mesh-run-{args.run_id}.json").read_text("utf-8")
    checks = doc["checks"]
    ok = (checks["steps_ok"] and checks["chains_ok"] and checks["read_omits_handoff"]
          and checks["secret_leaks"] == 0 and checks["memo_in_shared"] == 0
          and checks["memo_in_audit"] == 0 and checks["memo_in_logs"] == 0
          and checks["memo_in_run"] == 0 and checks["hospital_in_run"] == 0)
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
        print("ok" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
