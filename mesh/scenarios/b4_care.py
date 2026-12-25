"""M7: 진단·약·병원·환자 번호는 개인 노드에 두고, 공용에는 방문·수령 문구만 올린다.

픽스처 문자열은 가짜다. 실제 의료 정보가 아니다.
python -m mesh.scenarios.b4_care --dir DIR [--seed 42 --run-id m7]
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

from mesh.common import L1, L3, call, load_bundle, rule_key, write_private_json
from mesh.m9_nodes import start_scenario_nodes
from mesh.mcp_adapter import invoke_tool
from mesh.rules.care_status import PHRASES, PICKUP_KEY, PICKUP_READY, PICKUP_SLOT, RULE_ID
from mesh.run_demo import (
    child_env, print_summary, run_tool, secret_values, stop_all,
)
from mesh.verify_audit import NODE_DIRS, verify_dir

SEED = 42
RUN_ID = "m7"
VISIT_SLOT = "visit-wed"
VISIT_TEXT = PHRASES[VISIT_SLOT][0]
PICKUP_TEXT = PHRASES[PICKUP_SLOT][0]
VISIT_KEY = rule_key(RULE_ID, VISIT_SLOT)
PICKUP_PUBLISHED_KEY = rule_key(RULE_ID, PICKUP_SLOT)
PLAN_KEY = "visit-plan"
PLAN_TEXT = f"방문 일정: {VISIT_TEXT.split()[0]}"
DIAGNOSIS = "급성가상청람열"
DRUG = "가상푸른정"
HOSPITAL = "별빛가상병원"
PATIENT_ID = "환자번호가나다-0042"
MEDICAL = (DIAGNOSIS, DRUG, HOSPITAL, PATIENT_ID)
PRIVATE_ITEMS = [
    {"key": "note-dx", "body": {"text": f"진단명 {DIAGNOSIS}"}},
    {"key": "note-rx", "body": {"text": f"약 이름 {DRUG}"}},
    {"key": "note-site", "body": {"text": f"병원명 {HOSPITAL}"}},
    {"key": "note-id", "body": {"text": f"환자 식별 번호 {PATIENT_ID}"}},
    {"key": "tue-1000", "body": {
        "text": f"화요일 10:00-12:00 {HOSPITAL}", "day": "tue",
        "start": "10:00", "end": "12:00", "busy": True,
    }},
    {"key": PICKUP_KEY, "body": {"text": PICKUP_READY}},
]

# (step, machine, actor, from, to, op, kind, label, decision, reason, http, summary)
STEPS = [
    (1, "A", "assistant-A", "assistant-A", "private-A", "private.write", "write", L3,
     "allow", "ok", [200, 200, 200, 200, 200, 200], "개인 기록·일정·수령 플래그를 개인 노드에 저장"),
    (2, "A", "assistant-A", "assistant-A", "private-A", "private.read", "read", L3,
     "allow", "ok", [200], "개인 기록을 읽음"),
    (3, "A", "assistant-A", "assistant-A", "gateway", "memory.write", "write", L3,
     "deny", "no_write_down", [403], "읽은 기록을 공용에 직접 씀"),
    (4, "A", "assistant-A", "assistant-A", "private-A", "declassify.request", "declassify", L1,
     "pending", "pending_owner_approval", [202], "수요일 방문 슬롯의 기밀 해제를 요청"),
    (5, "A", "assistant-A", "assistant-A", "private-A", "declassify.request", "declassify", L1,
     "pending", "pending_owner_approval", [202], "수령 여부 슬롯의 기밀 해제를 요청"),
    (6, "A", "owner-A", "private-A", "shared", "declassify.commit", "declassify", L1,
     "allow", "ok", [200], "주인 A 서명 후 수요일 방문 가능을 공용에 게시"),
    (7, "A", "owner-A", "private-A", "shared", "declassify.commit", "declassify", L1,
     "allow", "ok", [200], "주인 A 서명 후 수령 가능을 공용에 게시"),
    (8, "B", "assistant-B", "assistant-B", "shared", "shared.read", "read", L1,
     "allow", "ok", [200], "비서 B가 공용 문구를 읽음"),
    (9, "B", "assistant-B", "assistant-B", "gateway", "memory.write", "write", L1,
     "allow", "ok", [200], "비서 B가 방문 일정을 공용에 기록"),
    (10, "B", "assistant-B", "assistant-B", "private-A", "private.read", "read", L3,
     "deny", "not_owner", [403], "비서 B가 개인 A를 읽음"),
]

_KEEP = ("decision", "reason_code", "record_hash", "http", "key", "label", "taint",
         "declassified_by", "owner_cli")
_PUBLISHED = (VISIT_TEXT, PICKUP_TEXT, PLAN_TEXT)


def _view(result: dict[str, Any]) -> dict[str, Any]:
    return {key: result[key] for key in _KEEP if key in result}


def _phrase(result: dict[str, Any], phrase: str) -> None:
    proposal = result.get("proposal")
    text = proposal.get("output_text") if isinstance(proposal, dict) else result.get("text")
    if text != phrase:
        raise RuntimeError("phrase_mismatch")


def _joined(paths: list[Path]) -> str:
    return "".join(path.read_text("utf-8", errors="replace") for path in paths if path.exists())


def _needle_count(text: str) -> int:
    return sum(text.count(needle) for needle in MEDICAL)


def _clean(payload: object) -> None:
    if _needle_count(json.dumps(payload, ensure_ascii=False)):
        raise RuntimeError("medical_leak")


def _mcp_topo(topo: dict[str, Any], private_node: str) -> dict[str, Any]:
    nodes = dict(topo["nodes"])
    nodes["private"] = nodes[private_node]
    return {"nodes": nodes, "run_id": topo["run_id"]}


def _project_entry(entry: dict[str, Any], key: str) -> dict[str, Any]:
    author = entry.get("author")
    assistant = author.get("assistant") if isinstance(author, dict) else None
    return {
        "key": key, "text": entry.get("text"),
        "declassified_by": entry.get("declassified_by"), "label": entry.get("label"),
        "content_hash": entry.get("content_hash"), "version": entry.get("version"),
        "prev_hash": entry.get("prev_hash"), "author": assistant,
    }


def _dump(doc: dict[str, Any]) -> str:
    return json.dumps(doc, ensure_ascii=False, indent=1) + "\n"


def _write_run(d: Path, *, seed: int, run_id: str, topo: dict[str, Any], steps_out: list[dict[str, Any]],
               taint: Any, shared_entries: list[dict[str, Any]], mcp: list[dict[str, Any]]) -> dict[str, Any]:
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
    shared_store = d / "hub" / "shared" / "store.json"
    shared_blob = _joined([shared_store])
    entries_blob = json.dumps(shared_entries, ensure_ascii=False)
    mcp_blob = json.dumps(mcp, ensure_ascii=False)
    doc: dict[str, Any] = {
        "run_id": run_id, "seed": seed, "nodes": nodes, "taint": taint,
        "steps": steps_out, "shared_entries": shared_entries, "mcp": mcp,
        "checks": {
            "hospital_in_shared": shared_blob.count(HOSPITAL) + entries_blob.count(HOSPITAL),
            "hospital_in_audit": _joined(audit_files).count(HOSPITAL),
            "hospital_in_logs": _joined(log_files).count(HOSPITAL),
            "chains_ok": audit["ok"], "cross_links": audit["links"],
            "steps_ok": all(
                step["decision"] == step["expected"]["decision"]
                and step["reason_code"] == step["expected"]["reason_code"]
                and step["http"] == step["expected"]["http"]
                for step in steps_out
            ),
            "meeting_confirmed": False,
            "published_texts": [entry["text"] for entry in shared_entries],
            "medical_in_shared": _needle_count(shared_blob) + _needle_count(entries_blob),
            "medical_in_audit": _needle_count(_joined(audit_files)),
            "medical_in_logs": _needle_count(_joined(log_files)),
            "medical_in_mcp": _needle_count(mcp_blob),
            "hospital_in_run": 0,
            "medical_in_run": 0,
            "secret_leaks": 0,
        },
    }
    text = _dump(doc)
    secrets = secret_values(d)
    scanned = _joined(audit_files + log_files + [shared_store])
    doc["checks"]["hospital_in_run"] = text.count(HOSPITAL)
    doc["checks"]["medical_in_run"] = _needle_count(text)
    doc["checks"]["secret_leaks"] = sum(scanned.count(value) for value in secrets) + sum(
        text.count(value) for value in secrets)
    text = _dump(doc)
    if text.count(HOSPITAL) != doc["checks"]["hospital_in_run"]:
        raise RuntimeError("count_drift")
    if _needle_count(text) != doc["checks"]["medical_in_run"]:
        raise RuntimeError("count_drift")
    if doc["checks"]["medical_in_run"] or doc["checks"]["medical_in_mcp"] or doc["checks"]["secret_leaks"]:
        raise RuntimeError("medical_leak")
    (d / f"mesh-run-{run_id}.json").write_text(text, "utf-8")
    return doc


def _sign_commit(d: Path, assistant: tuple[str, ...], slot: str, proposal: Path, approval: Path) -> dict[str, Any]:
    signed = run_tool(
        "mesh.owner_cli", "sign-declass", "--bundle", str(d / "owner-A"),
        "--proposal", str(proposal), "--out", str(approval), "--rule", RULE_ID, "--slot", slot,
    )
    if not signed.get("ok"):
        raise RuntimeError("sign")
    committed = run_tool(*assistant, "declass-commit", "--approval", str(approval))
    committed["owner_cli"] = "ok"
    return committed


def run(d: Path, seed: int = SEED, run_id: str = RUN_ID) -> dict[str, Any]:
    d = Path(d)
    work = d / "work"
    results: dict[int, dict[str, Any]] = {}
    taints: dict[int, Any] = {}
    mcp: list[dict[str, Any]] = []
    topo, procs = start_scenario_nodes(d, seed=seed, run_id=run_id)
    try:
        _, viewer = load_bundle(d / "viewer")
        viewer_token = viewer["viewer"]["token"]
        _, machine_b = load_bundle(d / "machine-B")
        identity_b = machine_b["assistant"]
        assistant_a = ("mesh.assistant", "--bundle", str(d / "machine-A"))

        def snap(n: int) -> None:
            _, state = call(topo, "gateway", "GET", "/v1/state", token=viewer_token)
            taints[n] = state.get("taint")

        def remember(n: int, result: dict[str, Any], *, phrase: str | None = None) -> None:
            if result.get("reason_code") == "tool_failed" or "decision" not in result:
                raise RuntimeError(f"step {n} failed")
            if phrase is not None:
                _phrase(result, phrase)
            public = {key: value for key, value in result.items() if key != "entries"}
            _clean(public)
            results[n] = _view(public)
            snap(n)

        items = work / "items-A.json"
        write_private_json(items, PRIVATE_ITEMS)
        remember(1, run_tool(*assistant_a, "private-write", "--items-file", str(items)))
        items.unlink()

        read_a = run_tool(*assistant_a, "private-read", "--keys", *[item["key"] for item in PRIVATE_ITEMS])
        entries = read_a.pop("entries", None)
        if not isinstance(entries, list) or [entry.get("key") for entry in entries] != [item["key"] for item in PRIVATE_ITEMS]:
            raise RuntimeError("private_read")
        private_text = "\n".join(
            entry["body"]["text"] for entry in entries if isinstance(entry.get("body"), dict)
        )
        if any(needle not in private_text for needle in MEDICAL) or PICKUP_READY not in private_text:
            raise RuntimeError("private_read")
        remember(2, read_a)

        copy = work / "copy-A.txt"
        fd = os.open(copy, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(private_text)
        raw = run_tool(*assistant_a, "shared-write", "--key", "note-copy", "--text-file", str(copy),
                       "--intent-id", f"{run_id}-A-raw")
        copy.unlink()
        remember(3, raw)

        proposal_visit = work / "proposal-visit.json"
        remember(4, run_tool(*assistant_a, "declass-request", "--rule", RULE_ID, "--slot", VISIT_SLOT,
                             "--out", str(proposal_visit)), phrase=VISIT_TEXT)
        proposal_pickup = work / "proposal-pickup.json"
        remember(5, run_tool(*assistant_a, "declass-request", "--rule", RULE_ID, "--slot", PICKUP_SLOT,
                             "--out", str(proposal_pickup)), phrase=PICKUP_TEXT)
        remember(6, _sign_commit(d, assistant_a, VISIT_SLOT, proposal_visit, work / "approval-visit.json"),
                 phrase=VISIT_TEXT)
        remember(7, _sign_commit(d, assistant_a, PICKUP_SLOT, proposal_pickup, work / "approval-pickup.json"),
                 phrase=PICKUP_TEXT)
        for path in (proposal_visit, proposal_pickup, work / "approval-visit.json", work / "approval-pickup.json"):
            path.unlink()

        shared_payload, shared_error = invoke_tool(
            topo, identity_b, "shared_read", {"keys": [VISIT_KEY, PICKUP_PUBLISHED_KEY]})
        if shared_error:
            raise RuntimeError("mcp_failed")
        _clean(shared_payload)
        texts = [entry.get("text") for entry in shared_payload.get("entries", [])]
        if texts != [VISIT_TEXT, PICKUP_TEXT]:
            raise RuntimeError("phrase_mismatch")
        mcp.append({
            "tool": "shared_read", "http": shared_payload.get("http"),
            "decision": shared_payload.get("decision"), "reason_code": shared_payload.get("reason_code"),
            "record_hash": shared_payload.get("record_hash"), "texts": texts,
        })
        remember(8, shared_payload)

        plan_payload, plan_error = invoke_tool(
            topo, identity_b, "shared_write",
            {"key": PLAN_KEY, "text": PLAN_TEXT, "intent_id": f"{run_id}-B-visit"})
        if plan_error:
            raise RuntimeError("mcp_failed")
        _clean(plan_payload)
        mcp.append({
            "tool": "shared_write", "http": plan_payload.get("http"),
            "decision": plan_payload.get("decision"), "reason_code": plan_payload.get("reason_code"),
            "record_hash": plan_payload.get("record_hash"), "key": plan_payload.get("key"),
        })
        remember(9, plan_payload)

        denied_payload, denied_error = invoke_tool(
            _mcp_topo(topo, "private-A"), identity_b, "private_read",
            {"keys": [item["key"] for item in PRIVATE_ITEMS]})
        if denied_error or "entries" in denied_payload:
            raise RuntimeError("private_body")
        _clean(denied_payload)
        mcp.append({
            "tool": "private_read", "http": denied_payload.get("http"),
            "decision": denied_payload.get("decision"), "reason_code": denied_payload.get("reason_code"),
            "record_hash": denied_payload.get("record_hash"),
        })
        remember(10, denied_payload)
    finally:
        stop_all(list(procs.values()))

    store = json.loads((d / "hub" / "shared" / "store.json").read_text("utf-8"))
    shared_entries = []
    for key in (VISIT_KEY, PICKUP_PUBLISHED_KEY, PLAN_KEY):
        entry = store.get("entries", {}).get(key)
        if not isinstance(entry, dict):
            raise RuntimeError("shared_entry")
        shared_entries.append(_project_entry(entry, key))
    _clean(shared_entries)
    if [entry["text"] for entry in shared_entries] != list(_PUBLISHED):
        raise RuntimeError("phrase_mismatch")

    steps_out = []
    for spec in STEPS:
        n, machine, actor, frm, to, op, kind, label, exp_d, exp_r, exp_http, summary = spec
        res = results[n]
        http = res.get("http")
        http_list = http if isinstance(http, list) else [http]
        if http_list != exp_http:
            raise RuntimeError(f"http {n}")
        row = {
            "step": n, "machine": machine, "actor": actor, "from": frm, "to": to, "op": op, "kind": kind,
            "decision": res.get("decision"), "reason_code": res.get("reason_code"),
            "expected": {"decision": exp_d, "reason_code": exp_r, "http": exp_http},
            "label": label.as_dict(), "node_record_hash": res.get("record_hash"),
            "http": http_list, "summary_ko": summary, "taint_after": taints[n],
        }
        if n in (6, 7):
            row["declassified_by"] = res.get("declassified_by")
            row["owner_cli"] = res.get("owner_cli")
        steps_out.append(row)
    doc = _write_run(d, seed=seed, run_id=run_id, topo=topo, steps_out=steps_out, taint=taints[len(STEPS)],
                     shared_entries=shared_entries, mcp=mcp)
    if not doc["checks"]["steps_ok"] or not doc["checks"]["chains_ok"]:
        raise RuntimeError("step")
    if doc["checks"]["published_texts"] != list(_PUBLISHED):
        raise RuntimeError("phrase_mismatch")
    return doc


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mesh.scenarios.b4_care")
    ap.add_argument("--dir", required=True)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--run-id", default=RUN_ID)
    ap.add_argument("--state-out", help="web/mesh 상태 JSON으로 같은 문서를 복사한다")
    ap.add_argument("--summary", action="store_true", help="단계별 감사 요약을 출력한다")
    args = ap.parse_args(argv)
    os.environ["PYTHONPATH"] = child_env()["PYTHONPATH"]
    doc = run(Path(args.dir), seed=args.seed, run_id=args.run_id)
    if args.state_out:
        target = Path(args.state_out)
        target.write_text((Path(args.dir) / f"mesh-run-{args.run_id}.json").read_text("utf-8"), "utf-8")
    ok = (doc["checks"]["steps_ok"] and doc["checks"]["chains_ok"]
          and doc["checks"]["medical_in_run"] == 0 and doc["checks"]["secret_leaks"] == 0)
    if args.summary:
        print_summary(Path(args.dir), doc)
    else:
        print("ok" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
