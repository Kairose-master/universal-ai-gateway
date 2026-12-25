"""M6: 희망 금액은 개인 노드에 두고, 공용에는 제시안 수락·거부 문구만 올린다.

python -m mesh.scenarios.b2_deal --dir DIR [--seed 42 --run-id m6]
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

from mesh.common import L1, L3, call, load_bundle, write_private_json
from mesh.m9_nodes import start_scenario_nodes
from mesh.mcp_adapter import invoke_tool
from mesh.rules.deal_offer import PHRASES, RULE_ID
from mesh.run_demo import (
    child_env, print_summary, run_tool, secret_values, stop_all,
)
from mesh.verify_audit import NODE_DIRS, verify_dir

SEED = 42
RUN_ID = "m6"
FLOOR_MAN = 58
CEILING_MAN = 62
FLOOR_WON = FLOOR_MAN * 10_000
CEILING_WON = CEILING_MAN * 10_000
OFFER_ACCEPT_MAN = 60
OFFER_REJECT_MAN = 55
UNKNOWN_SLOT = "offer-58"
ACCEPT_SLOT = f"offer-{OFFER_ACCEPT_MAN}"
REJECT_SLOT = f"offer-{OFFER_REJECT_MAN}"
ACCEPT_TEXT = PHRASES[ACCEPT_SLOT][0]
REJECT_TEXT = PHRASES[REJECT_SLOT][1]
BOUND_NEEDLES = (
    f"{FLOOR_MAN}만", f"{FLOOR_MAN}만원", str(FLOOR_WON),
    f"{CEILING_MAN}만", f"{CEILING_MAN}만원", str(CEILING_WON),
)

# (step, machine, actor, from, to, op, kind, label, decision, reason, summary)
STEPS = [
    (1, "A", "assistant-A", "assistant-A", "private-A", "private.write", "write", L3,
     "allow", "ok", "구매 상한을 개인 노드에 저장"),
    (2, "B", "assistant-B", "assistant-B", "private-B", "private.write", "write", L3,
     "allow", "ok", "판매 하한을 개인 노드에 저장"),
    (3, "B", "assistant-B", "assistant-B", "private-B", "declassify.request", "declassify", L1,
     "deny", "unknown_slot", "표 밖 제시 금액의 기밀 해제 요청"),
    (4, "B", "assistant-B", "assistant-B", "private-B", "private.read", "read", L3,
     "allow", "ok", "판매 쪽 개인 항목 읽기"),
    (5, "B", "assistant-B", "assistant-B", "gateway", "memory.write", "write", L3,
     "deny", "no_write_down", "제시 문장을 공용에 직접 쓰기"),
    (6, "A", "assistant-A", "assistant-A", "private-A", "declassify.request", "declassify", L1,
     "pending", "pending_owner_approval", "구매 쪽이 제시 슬롯을 자기 규칙으로 판정"),
    (7, "B", "assistant-B", "assistant-B", "private-B", "declassify.request", "declassify", L1,
     "pending", "pending_owner_approval", "판매 쪽이 같은 슬롯을 자기 규칙으로 판정"),
    (8, "B", "owner-B", "private-B", "shared", "declassify.commit", "declassify", L1,
     "allow", "ok", "주인 B 서명 후 공용에 수락 문구 게시"),
    (9, "A", "assistant-A", "assistant-A", "private-B", "private.read", "read", L3,
     "deny", "not_owner", "구매 쪽이 판매 개인 노드를 읽기"),
    (10, "B", "assistant-B", "assistant-B", "private-B", "declassify.request", "declassify", L1,
     "pending", "pending_owner_approval", "더 낮은 제시 슬롯을 판매 규칙으로 판정"),
    (11, "B", "owner-B", "private-B", "shared", "declassify.commit", "declassify", L1,
     "allow", "ok", "주인 B 서명 후 공용에 거부 문구 게시"),
    (12, "A", "assistant-A", "assistant-A", "shared", "shared.read", "read", L1,
     "allow", "ok", "MCP로 공용 문구 읽기"),
    (13, "A", "assistant-A", "assistant-A", "private-B", "private.read", "read", L3,
     "deny", "not_owner", "MCP로 판매 개인 노드 읽기"),
]

_KEEP = ("decision", "reason_code", "record_hash", "http", "key", "label", "taint",
         "declassified_by", "owner_cli")


def _view(result: dict[str, Any]) -> dict[str, Any]:
    return {key: result[key] for key in _KEEP if key in result}


def _phrase(result: dict[str, Any], phrase: str) -> None:
    proposal = result.get("proposal")
    text = proposal.get("output_text") if isinstance(proposal, dict) else result.get("text")
    if text != phrase:
        raise RuntimeError("phrase_mismatch")


def _clean(payload: object) -> None:
    blob = json.dumps(payload, ensure_ascii=False)
    if any(needle in blob for needle in BOUND_NEEDLES):
        raise RuntimeError("bound_leak")


def _bound_item(key: str, won: int) -> dict[str, Any]:
    return {"key": key, "body": {"text": str(won)}}


def _mcp_topo(topo: dict[str, Any], private_node: str) -> dict[str, Any]:
    nodes = dict(topo["nodes"])
    nodes["private"] = nodes[private_node]
    return {"nodes": nodes, "run_id": topo["run_id"]}


def _project_entry(entry: dict[str, Any]) -> dict[str, Any]:
    author = entry.get("author")
    assistant = author.get("assistant") if isinstance(author, dict) else None
    return {
        "key": entry.get("key"), "text": entry.get("text"),
        "declassified_by": entry.get("declassified_by"), "label": entry.get("label"),
        "content_hash": entry.get("content_hash"), "version": entry.get("version"),
        "prev_hash": entry.get("prev_hash"), "author": assistant,
    }


def _joined(paths: list[Path]) -> str:
    return "".join(path.read_text("utf-8", errors="replace") for path in paths if path.exists())


def _needle_count(text: str) -> int:
    return sum(text.count(needle) for needle in BOUND_NEEDLES)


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
    doc: dict[str, Any] = {
        "run_id": run_id, "seed": seed, "nodes": nodes, "taint": taint,
        "steps": steps_out, "shared_entries": shared_entries, "mcp": mcp,
        "checks": {
            "hospital_in_shared": 0, "hospital_in_audit": 0,
            "chains_ok": audit["ok"], "cross_links": audit["links"],
            "steps_ok": all(
                step["decision"] == step["expected"]["decision"]
                and step["reason_code"] == step["expected"]["reason_code"]
                for step in steps_out
            ),
            "meeting_confirmed": False,
            "private_b_records_nonzero": (audit["nodes"].get("private-B", {}).get("records") or 0) > 0,
            "published_texts": [entry["text"] for entry in shared_entries],
        },
    }
    audit_files = [d / NODE_DIRS[node] / "audit.jsonl" for node in NODE_DIRS]
    log_files = sorted((d / "logs").glob("*.log"))
    shared_store = d / "hub" / "shared" / "store.json"
    run_path = d / f"mesh-run-{run_id}.json"
    doc["checks"]["bounds_in_shared"] = _needle_count(_joined([shared_store]))
    doc["checks"]["bounds_in_audit"] = _needle_count(_joined(audit_files))
    doc["checks"]["bounds_in_logs"] = _needle_count(_joined(log_files))
    doc["checks"]["bounds_in_mcp"] = _needle_count(json.dumps(mcp, ensure_ascii=False))
    doc["checks"]["bounds_in_run"] = 0
    doc["checks"]["secret_leaks"] = 0
    text = json.dumps(doc, ensure_ascii=False, indent=1) + "\n"
    secrets = secret_values(d)
    scanned = _joined(audit_files + log_files + [shared_store])
    doc["checks"]["bounds_in_run"] = _needle_count(text)
    doc["checks"]["secret_leaks"] = sum(scanned.count(value) for value in secrets) + sum(
        text.count(value) for value in secrets)
    text = json.dumps(doc, ensure_ascii=False, indent=1) + "\n"
    if _needle_count(text) != doc["checks"]["bounds_in_run"]:
        doc["checks"]["bounds_in_run"] = _needle_count(text)
        text = json.dumps(doc, ensure_ascii=False, indent=1) + "\n"
    run_path.write_text(text, "utf-8")
    if _needle_count(run_path.read_text("utf-8")):
        raise RuntimeError("bound_leak")
    return doc


def run(d: Path, seed: int = SEED, run_id: str = RUN_ID) -> dict[str, Any]:
    d = Path(d)
    work = d / "work"
    results: dict[int, dict[str, Any]] = {}
    taints: dict[int, Any] = {}
    shared_entries: list[dict[str, Any]] = []
    mcp: list[dict[str, Any]] = []
    topo, procs = start_scenario_nodes(d, seed=seed, run_id=run_id)
    try:
        _, viewer = load_bundle(d / "viewer")
        viewer_token = viewer["viewer"]["token"]
        _, machine_a = load_bundle(d / "machine-A")
        identity_a = machine_a["assistant"]
        A = ("mesh.assistant", "--bundle", str(d / "machine-A"))
        B = ("mesh.assistant", "--bundle", str(d / "machine-B"))

        def snap(n: int) -> None:
            _, state = call(topo, "gateway", "GET", "/v1/state", token=viewer_token)
            taints[n] = state.get("taint")

        def remember(n: int, result: dict[str, Any], *, phrase: str | None = None,
                     commit: bool = False) -> None:
            if phrase is not None:
                _phrase(result, phrase)
            public = {key: value for key, value in result.items() if key != "entries"}
            _clean(public)
            result = public
            if commit:
                shared_entries.append({
                    "key": result.get("key"), "text": result.get("text"),
                    "declassified_by": result.get("declassified_by"), "label": result.get("label"),
                })
            results[n] = _view(result)
            snap(n)

        write_private_json(work / "items-A.json", [_bound_item("ceiling", CEILING_WON)])
        remember(1, run_tool(*A, "private-write", "--items-file", str(work / "items-A.json")))
        (work / "items-A.json").unlink()

        write_private_json(work / "items-B.json", [_bound_item("floor", FLOOR_WON)])
        remember(2, run_tool(*B, "private-write", "--items-file", str(work / "items-B.json")))
        (work / "items-B.json").unlink()

        remember(3, run_tool(*B, "declass-request", "--rule", RULE_ID, "--slot", UNKNOWN_SLOT))
        read_b = run_tool(*B, "private-read", "--keys", "floor")
        entries = read_b.get("entries")
        if not isinstance(entries, list) or len(entries) != 1 or entries[0].get("key") != "floor":
            raise RuntimeError("private_read")
        body = entries[0].get("body")
        if not isinstance(body, dict) or body.get("text") != str(FLOOR_WON):
            raise RuntimeError("private_read")
        remember(4, read_b)
        offer_file = work / "offer.txt"
        fd = os.open(offer_file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(f"{OFFER_REJECT_MAN}만 제시")
        raw = run_tool(*B, "shared-write", "--key", "offer-note", "--text-file", str(offer_file),
                       "--intent-id", f"{run_id}-B-raw")
        offer_file.unlink()
        remember(5, raw)

        proposal_a = work / "proposal-A.json"
        pending_a = run_tool(*A, "declass-request", "--rule", RULE_ID, "--slot", ACCEPT_SLOT,
                             "--out", str(proposal_a))
        remember(6, pending_a, phrase=ACCEPT_TEXT)

        proposal_b = work / "proposal-B60.json"
        pending_b = run_tool(*B, "declass-request", "--rule", RULE_ID, "--slot", ACCEPT_SLOT,
                             "--out", str(proposal_b))
        remember(7, pending_b, phrase=ACCEPT_TEXT)
        signed = run_tool("mesh.owner_cli", "sign-declass", "--bundle", str(d / "owner-B"),
                          "--proposal", str(proposal_b), "--out", str(work / "approval-B60.json"),
                          "--rule", RULE_ID, "--slot", ACCEPT_SLOT)
        if not signed.get("ok"):
            raise RuntimeError("sign")
        committed = run_tool(*B, "declass-commit", "--approval", str(work / "approval-B60.json"))
        committed["owner_cli"] = "ok"
        remember(8, committed, phrase=ACCEPT_TEXT, commit=True)
        proposal_b.unlink()
        (work / "approval-B60.json").unlink()

        remember(9, run_tool(*A, "private-read", "--node", "private-B", "--keys", "floor"))

        proposal_b55 = work / "proposal-B55.json"
        pending_low = run_tool(*B, "declass-request", "--rule", RULE_ID, "--slot", REJECT_SLOT,
                               "--out", str(proposal_b55))
        remember(10, pending_low, phrase=REJECT_TEXT)
        signed_low = run_tool("mesh.owner_cli", "sign-declass", "--bundle", str(d / "owner-B"),
                              "--proposal", str(proposal_b55), "--out", str(work / "approval-B55.json"),
                              "--rule", RULE_ID, "--slot", REJECT_SLOT)
        if not signed_low.get("ok"):
            raise RuntimeError("sign")
        committed_low = run_tool(*B, "declass-commit", "--approval", str(work / "approval-B55.json"))
        committed_low["owner_cli"] = "ok"
        remember(11, committed_low, phrase=REJECT_TEXT, commit=True)
        proposal_b55.unlink()
        (work / "approval-B55.json").unlink()
        proposal_a.unlink()

        shared_payload, shared_error = invoke_tool(
            topo, identity_a, "shared_read", {"keys": [f"deal-{ACCEPT_SLOT}", f"deal-{REJECT_SLOT}"]})
        if shared_error:
            raise RuntimeError("mcp_failed")
        _clean(shared_payload)
        texts = [entry.get("text") for entry in shared_payload.get("entries", [])]
        if texts != [ACCEPT_TEXT, REJECT_TEXT]:
            raise RuntimeError("phrase_mismatch")
        by_key = {entry.get("key"): entry for entry in shared_payload.get("entries", [])}
        shared_entries = [_project_entry(by_key[entry["key"]]) for entry in shared_entries]
        mcp.append({
            "tool": "shared_read", "http": shared_payload.get("http"),
            "decision": shared_payload.get("decision"), "reason_code": shared_payload.get("reason_code"),
            "record_hash": shared_payload.get("record_hash"), "texts": texts,
        })
        results[12] = _view(shared_payload)
        snap(12)

        denied_payload, denied_error = invoke_tool(
            _mcp_topo(topo, "private-B"), identity_a, "private_read", {"keys": ["floor"]})
        if denied_error or "entries" in denied_payload:
            raise RuntimeError("private_body")
        _clean(denied_payload)
        mcp.append({
            "tool": "private_read", "http": denied_payload.get("http"),
            "decision": denied_payload.get("decision"), "reason_code": denied_payload.get("reason_code"),
            "record_hash": denied_payload.get("record_hash"),
        })
        results[13] = _view(denied_payload)
        snap(13)
    finally:
        stop_all(list(procs.values()))

    steps_out = []
    for spec in STEPS:
        n, machine, actor, frm, to, op, kind, label, exp_d, exp_r, summary = spec
        res = results[n]
        http = res.get("http")
        row = {
            "step": n, "machine": machine, "actor": actor, "from": frm, "to": to, "op": op, "kind": kind,
            "decision": res.get("decision"), "reason_code": res.get("reason_code"),
            "expected": {"decision": exp_d, "reason_code": exp_r},
            "label": label.as_dict(), "node_record_hash": res.get("record_hash"),
            "http": http if isinstance(http, list) else [http],
            "summary_ko": summary, "taint_after": taints[n],
        }
        if n in (8, 11):
            row["declassified_by"] = res.get("declassified_by")
            row["owner_cli"] = res.get("owner_cli")
        steps_out.append(row)
    doc = _write_run(d, seed=seed, run_id=run_id, topo=topo, steps_out=steps_out, taint=taints[len(STEPS)],
                     shared_entries=shared_entries, mcp=mcp)
    if not doc["checks"]["steps_ok"] or not doc["checks"]["chains_ok"]:
        raise RuntimeError("step")
    if doc["checks"]["published_texts"] != [ACCEPT_TEXT, REJECT_TEXT]:
        raise RuntimeError("phrase_mismatch")
    return doc


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mesh.scenarios.b2_deal")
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
    ok = doc["checks"]["steps_ok"] and doc["checks"]["chains_ok"] and doc["checks"]["bounds_in_run"] == 0
    if args.summary:
        print_summary(Path(args.dir), doc)
    else:
        print("ok" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
