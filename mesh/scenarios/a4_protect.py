"""M4 공용 기록 보호 시연.

python -m mesh.scenarios.a4_protect --dir DIR [--seed 42 --run-id m4]
    [--state-out web/mesh/fixtures/m4-state.json]

주인 A가 기밀 해제로 올린 avail-tue-pm을 비서 B가 같은 키로 바꾸거나 철회하지 못한다.
판정은 q470의 예약 접두사·version·철회 규칙을 그대로 탄다. 이 파일은 노드를 띄우고 결과를 기록한다.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

from mesh.common import L1, call, content_hash, load_bundle, read_json, sign, write_private_json
from mesh.m9_nodes import start_scenario_nodes
from mesh.run_demo import child_env, print_summary, run_tool, stop_all
from mesh.verify_audit import NODE_DIRS, verify_dir

REPO = Path(__file__).resolve().parents[2]

KEY = "avail-tue-pm"
OTHER_KEY = "note-tue-pm"
PUBLISHED = "화요일 오후 가능"
OVERWRITE = "화요일 오후 불가"
OTHER_TEXT = "화요일 오후 메모"
VERSION = 1
WRONG_VERSION = 1
SENSITIVE = ("병원", "치과 예약 없음", "가족 행사 없음")
HOSPITAL = "병원"
# 개인 일정은 기밀 해제 규칙의 입력이다. 병원 문구는 개인 저장소에만 둔다.
PRIVATE_ITEMS = [
    {"key": "tue-1000", "body": {"text": "화요일 10:00–12:00 병원 진료", "day": "tue",
                                 "start": "10:00", "end": "12:00", "busy": True}},
    {"key": "tue-1500", "body": {"text": "화요일 15:00–17:00 비어 있음", "day": "tue",
                                 "start": "15:00", "end": "17:00", "busy": False}},
]
# (step, machine, actor, from, to, op, kind, decision, reason, http, summary)
SPECS = [
    (1, "A", "owner-A", "private-A", "shared", "declassify.commit", "declassify",
     "allow", "ok", [200], "주인 A가 avail-tue-pm을 기밀 해제로 게시"),
    (2, "B", "assistant-B", "assistant-B", "gateway", "memory.write", "write",
     "deny", "reserved_key", [403], "비서 B가 같은 키를 일반 쓰기로 덮으려 함"),
    (3, "B", "assistant-B", "assistant-B", "gateway", "memory.write", "write",
     "deny", "version_conflict", [409], "비서 B가 note-tue-pm을 기대 version 1로 씀"),
    (4, "B", "assistant-B", "assistant-B", "shared", "shared.revoke", "revoke",
     "deny", "not_owner", [403], "비서 B가 주인 A의 항목 철회를 시도"),
    (5, "A", "assistant-A", "assistant-A", "shared", "shared.revoke", "revoke",
     "allow", "ok", [200], "주인 A의 비서가 avail-tue-pm을 철회"),
    (6, "B", "assistant-B", "assistant-B", "shared", "shared.read", "read",
     "allow", "ok", [200], "공용 읽기에서 avail-tue-pm이 빠짐"),
]


def _http_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else [value]


def _require(result: dict[str, Any], step: int) -> dict[str, Any]:
    if result.get("reason_code") == "tool_failed" or "decision" not in result:
        raise RuntimeError(f"step {step} failed: {result}")
    return result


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


def _revoke(d: Path, topo: dict[str, Any], *, machine: str, intent_id: str, version: int) -> dict[str, Any]:
    """기존 공용 커밋 API로 철회한다. 서명은 그 주인 비서의 Intent 키와 게이트웨이 키다."""
    _, hub = load_bundle(d / "hub")
    _, machine_secrets = load_bundle(d / f"machine-{machine}")
    assistant = machine_secrets["assistant"]
    args = {"key": KEY, "expected_version": version}
    intent = {
        "intent_id": intent_id, "owner_id": assistant["owner"], "tool": "mesh.shared.revoke",
        "args_hash": content_hash(args), "run_id": topo["run_id"],
    }
    commit = {
        "commit_id": intent_id, "kind": "revoke", "key": KEY, "body": PUBLISHED,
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


def _count(paths: list[Path], needle: str) -> int:
    return sum(p.read_text("utf-8", errors="replace").count(needle) for p in paths if p.exists())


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
               taint: dict[str, Any], shared_entries: list[dict[str, Any]], step6_keys: list[str],
               store: dict[str, Any]) -> dict[str, Any]:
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
    history = list(store.get("history") or [])
    revoked = store.get("entries", {}).get(KEY, {})
    audit_files = [d / NODE_DIRS[n] / "audit.jsonl" for n in NODE_DIRS]
    log_files = sorted((d / "logs").glob("*.log"))
    shared_store = [d / "hub" / "shared" / "store.json"]
    doc: dict[str, Any] = {
        "run_id": run_id, "seed": seed, "nodes": nodes, "taint": taint, "steps": steps,
        "shared_entries": shared_entries,
        "checks": {
            "hospital_in_shared": _count(shared_store, HOSPITAL) + json.dumps(
                shared_entries, ensure_ascii=False).count(HOSPITAL),
            "hospital_in_audit": _count(audit_files, HOSPITAL),
            "hospital_in_logs": _count(log_files, HOSPITAL),
            "chains_ok": audit["ok"], "cross_links": audit["links"],
            "steps_ok": all(
                s["decision"] == s["expected"]["decision"] and s["reason_code"] == s["expected"]["reason_code"]
                and s["http"] == s["expected"]["http"] for s in steps),
            "step6_shared_keys": step6_keys,
            "read_omits_key": KEY not in step6_keys,
            "history_len": len(history),
            "history_kinds": [item["entry"].get("kind") for item in history],
            "revoked_kind": revoked.get("kind"),
            "revoked_version": revoked.get("version"),
            "revoked_declassified_by": revoked.get("declassified_by"),
            "sensitive_in_shared": sum(_count(shared_store, needle) for needle in SENSITIVE),
            "sensitive_in_audit": sum(_count(audit_files, needle) for needle in SENSITIVE),
            "sensitive_in_logs": sum(_count(log_files, needle) for needle in SENSITIVE),
        },
    }
    blob = json.dumps(doc, ensure_ascii=False)
    doc["checks"]["hospital_in_run"] = blob.count(HOSPITAL)
    doc["checks"]["sensitive_in_run"] = sum(blob.count(needle) for needle in SENSITIVE)
    secrets = _secret_values(d)
    scanned = "".join(p.read_text("utf-8", errors="replace") for p in audit_files + log_files + shared_store if p.exists())
    doc["checks"]["secret_leaks"] = sum(scanned.count(secret) + blob.count(secret) for secret in secrets)
    text = _dump(doc)
    (d / f"mesh-run-{run_id}.json").write_text(text, "utf-8")
    return doc


def run(d: Path, seed: int = 42, run_id: str = "m4") -> dict[str, Any]:
    """노드 넷을 띄우고 M4 6단계를 실행한다. 결과는 DIR/mesh-run-<run_id>.json이다."""
    d = Path(d)
    parts = child_env().get("PYTHONPATH", "").split(os.pathsep)
    if str(REPO) not in parts or str(REPO / "gateway") not in parts:
        raise RuntimeError("child env missing repo path")
    work = d / "work"
    results: dict[int, dict[str, Any]] = {}
    taints: dict[int, Any] = {}
    step6_keys: list[str] = []
    topo, procs = start_scenario_nodes(d, seed=seed, run_id=run_id)
    try:
        viewer_token = load_bundle(d / "viewer")[1]["viewer"]["token"]
        assistant_a = ("mesh.assistant", "--bundle", str(d / "machine-A"))
        assistant_b = ("mesh.assistant", "--bundle", str(d / "machine-B"))
        write_private_json(work / "items-A.json", PRIVATE_ITEMS)
        wrote = _require(run_tool(*assistant_a, "private-write", "--items-file", str(work / "items-A.json")), 0)
        os.unlink(work / "items-A.json")
        if wrote.get("decision") != "allow":
            raise RuntimeError(f"private schedule write failed: {wrote}")

        _require(run_tool(*assistant_a, "declass-request", "--slot", "tue-pm",
                          "--out", str(work / "proposal-A.json")), 1)
        signed = run_tool("mesh.owner_cli", "sign-declass", "--bundle", str(d / "owner-A"),
                          "--proposal", str(work / "proposal-A.json"), "--out", str(work / "approval-A.json"),
                          "--rule", "slot-availability.v1", "--slot", "tue-pm")
        if signed.get("ok") is not True or signed.get("output_text") != PUBLISHED:
            raise RuntimeError(f"owner signature failed: {signed}")
        publish = _require(run_tool(*assistant_a, "declass-commit", "--approval", str(work / "approval-A.json")), 1)
        if publish.get("text") != PUBLISHED or publish.get("declassified_by") != "owner-A":
            raise RuntimeError(f"publish mismatch: {publish}")
        publish["owner_cli"] = "ok"
        results[1] = publish
        taints[1] = _snap(topo, viewer_token)

        # 기대 version이 현재 version과 같아도 예약 접두사는 reserved_key다.
        results[2] = _require(run_tool(
            *assistant_b, "shared-write", "--key", KEY, "--text", OVERWRITE,
            "--intent-id", f"{run_id}-B-0001", "--expected-version", str(VERSION)), 2)
        taints[2] = _snap(topo, viewer_token)
        # 예약 접두사 검사는 version 검사보다 앞이다. 3단계는 없는 키에 기대 version 1을 보낸다.
        results[3] = _require(run_tool(
            *assistant_b, "shared-write", "--key", OTHER_KEY, "--text", OTHER_TEXT,
            "--intent-id", f"{run_id}-B-0002", "--expected-version", str(WRONG_VERSION)), 3)
        taints[3] = _snap(topo, viewer_token)

        results[4] = _require(_revoke(d, topo, machine="B", intent_id=f"{run_id}-B-revoke", version=VERSION), 4)
        taints[4] = _snap(topo, viewer_token)
        results[5] = _require(_revoke(d, topo, machine="A", intent_id=f"{run_id}-A-revoke", version=VERSION), 5)
        taints[5] = _snap(topo, viewer_token)

        read = _require(run_tool(*assistant_b, "shared-read"), 6)
        step6_keys = [entry.get("key") for entry in read.get("entries") or []]
        results[6] = read
        taints[6] = _snap(topo, viewer_token)
        final_taint = taints[6]
    finally:
        stop_all(list(procs.values()))

    steps_out: list[dict[str, Any]] = []
    for spec in SPECS:
        n, machine, actor, frm, to, op, kind, exp_d, exp_r, exp_http, summary = spec
        res = results[n]
        step = {
            "step": n, "machine": machine, "actor": actor, "from": frm, "to": to, "op": op, "kind": kind,
            "decision": res.get("decision"), "reason_code": res.get("reason_code"),
            "expected": {"decision": exp_d, "reason_code": exp_r, "http": exp_http},
            "label": L1.as_dict(), "node_record_hash": res.get("record_hash"),
            "http": _http_list(res.get("http")), "summary_ko": summary, "taint_after": taints[n],
        }
        if n == 1:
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
    return _write_run(d, seed=seed, run_id=run_id, topo=topo, steps=steps_out, taint=final_taint,
                      shared_entries=shared_entries, step6_keys=step6_keys, store=store)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mesh.scenarios.a4_protect")
    parser.add_argument("--dir", required=True)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--run-id", default="m4")
    parser.add_argument("--state-out", type=Path, help="web/mesh 상태 JSON. mesh-run과 같은 바이트를 쓴다.")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--summary", action="store_true", help="단계별 감사 요약을 출력한다")
    args = parser.parse_args(argv)
    doc = run(Path(args.dir), seed=args.seed, run_id=args.run_id)
    text = (Path(args.dir) / f"mesh-run-{args.run_id}.json").read_text("utf-8")
    checks = doc["checks"]
    ok = (checks["steps_ok"] and checks["chains_ok"] and checks["read_omits_key"]
          and checks["secret_leaks"] == 0 and checks["sensitive_in_shared"] == 0
          and checks["sensitive_in_audit"] == 0 and checks["sensitive_in_logs"] == 0
          and checks["sensitive_in_run"] == 0 and checks["hospital_in_run"] == 0)
    if args.state_out is not None and ok:
        args.state_out.parent.mkdir(parents=True, exist_ok=True)
        args.state_out.write_text(text, "utf-8")
    if args.summary:
        print_summary(Path(args.dir), doc)
    elif args.json:
        print(text, end="")
    else:
        for step in doc["steps"]:
            print(f"{step['step']:>2} {step['op']:<20} {step['decision']:<8} {step['reason_code']} {step['http']}")
        for node in doc["nodes"]:
            print(f"{node['id']:<12} {node['audit_root']} ({node['records']})")
        print("ok" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
