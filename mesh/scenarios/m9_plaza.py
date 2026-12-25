"""M9 광장: 주인 A·B·C 프로필 게시, 프로필 확인, 다중 서명 모임 제안, 서명 누락 거부, No Write Down.

python -m mesh.scenarios.m9_plaza --dir DIR [--seed 42 --run-id m9] [--owners {2,3}] [--default-ports]
    [--state-out web/mesh/fixtures/m9-state.json] [--json]

묶음 초기화와 노드 기동에는 `mesh.m9_nodes.start_scenario_nodes`를 쓴다. 비서·주인 동작은 run_tool로 별도 프로세스에서 한다.
결과는 DIR/mesh-run-<run_id>.json이다. 주인 2명에서 m9는 m9-2owner로 실행한다. 공용에는 문구표의 닫힌 문구만 오른다.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from mesh.common import L1, L3, call, chain_hash, load_bundle, load_records, read_json, rule_key, verify_chain, write_private_json
from mesh.launch import DEFAULT_PORTS, OWNER_C_PORTS, bundles_for, init
from mesh.m9_nodes import start_scenario_nodes
from mesh.meetup import MISSING_SIGNATURE, meetup_phrase
from mesh.rules.meetup_propose import RULE_ID as MEETUP_RULE_ID
from mesh.rules.plaza_profile import PHRASES as PLAZA_PHRASES, RULE_ID as PLAZA_RULE_ID
from mesh.run_demo import print_summary, run_tool, start_node, stop_all

SEED = 42
RUN_ID = "m9"
TWO_OWNER_RUN_ID = "m9-2owner"
OWNERS = ("owner-A", "owner-B", "owner-C")
MACHINES = ("A", "B", "C")
# 주인마다 다른 관심 슬롯을 고른다. 공용 키는 plaza-<slot>이라 주인마다 다르다.
PROFILE_SLOTS = {"A": "board-game", "B": "hiking", "C": "coffee"}
# 개인 원문. 개인 노드에만 있고 공용·감사·로그·작업 파일·결과 JSON에는 0건이어야 한다.
PRIVATE_TEXTS = {
    "A": "보드게임 동호회 원문-A7f3 목요일 저녁 모임",
    "B": "산책 코스 원문-B9c2 한강 북단 5km",
    "C": "커피 취향 원문-C4d1 산미 강한 원두",
}
MEETUP_SLOT = "sat-1500"
REJECT_SLOT = "sun-1400"
MEETUP_TEXT = meetup_phrase(MEETUP_SLOT)
REJECT_TEXT = meetup_phrase(REJECT_SLOT)
NODE_ORDER = ("private-A", "gateway", "shared", "private-B", "private-C")
NODE_DIRS = {"gateway": "hub/gateway", "shared": "hub/shared", "private-A": "machine-A/private-A",
             "private-B": "machine-B/private-B", "private-C": "machine-C/private-C"}
PROFILE_KEYS = tuple(rule_key(PLAZA_RULE_ID, PROFILE_SLOTS[m]) for m in MACHINES)
PROFILE_TEXTS = tuple(PLAZA_PHRASES[PROFILE_SLOTS[m]][0] for m in MACHINES)

# (step, machine, actor, from, to, op, kind, 기대 decision, 기대 reason, 기대 http, summary_ko)
STEPS = [
    (1, "A", "assistant-A", "assistant-A", "private-A", "private.write", "write", "allow", "ok", [200], "주인 A 관심 원문을 개인 노드에 저장"),
    (2, "A", "assistant-A", "assistant-A", "private-A", "declassify.request", "declassify", "pending", "pending_owner_approval", [202], "plaza-board-game 기밀 해제 요청"),
    (3, "A", "owner-A", "private-A", "shared", "declassify.commit", "declassify", "allow", "ok", [200], "주인 A 서명 → 공용에 '보드게임 관심 있음'"),
    (4, "B", "assistant-B", "assistant-B", "private-B", "private.write", "write", "allow", "ok", [200], "주인 B 관심 원문을 개인 노드에 저장"),
    (5, "B", "assistant-B", "assistant-B", "private-B", "declassify.request", "declassify", "pending", "pending_owner_approval", [202], "plaza-hiking 기밀 해제 요청"),
    (6, "B", "owner-B", "private-B", "shared", "declassify.commit", "declassify", "allow", "ok", [200], "주인 B 서명 → 공용에 '산책 관심 있음'"),
    (7, "C", "assistant-C", "assistant-C", "private-C", "private.write", "write", "allow", "ok", [200], "주인 C 관심 원문을 개인 노드에 저장"),
    (8, "C", "assistant-C", "assistant-C", "private-C", "declassify.request", "declassify", "pending", "pending_owner_approval", [202], "plaza-coffee 기밀 해제 요청"),
    (9, "C", "owner-C", "private-C", "shared", "declassify.commit", "declassify", "allow", "ok", [200], "주인 C 서명 → 공용에 '커피 관심 있음'"),
    (10, "A", "assistant-A", "assistant-A", "shared", "shared.read", "read", "allow", "ok", [200], "비서 A가 광장 프로필 세 건 확인"),
    (11, "B", "assistant-B", "assistant-B", "shared", "shared.read", "read", "allow", "ok", [200], "비서 B가 광장 프로필 세 건 확인"),
    (12, "C", "assistant-C", "assistant-C", "shared", "shared.read", "read", "allow", "ok", [200], "비서 C가 광장 프로필 세 건 확인"),
    (13, "A", "assistant-A", "assistant-A", "shared", "meetup.propose", "declassify", "allow", "ok", [200], "주인 A·B·C 서명 → 공용에 '토요일 오후 3시 모임 제안'"),
    (14, "C", "assistant-C", "assistant-C", "shared", "shared.read", "read", "allow", "ok", [200], "비서 C가 모임 제안 확인 → 모임 성사"),
    (15, "A", "assistant-A", "assistant-A", "shared", "meetup.propose", "declassify", "deny", MISSING_SIGNATURE, [403], "주인 C 서명을 뺀 일요일 모임 제안 → 거부"),
    (16, "A", "assistant-A", "assistant-A", "private-A", "private.read", "read", "allow", "ok", [200], "비서 A가 개인 항목 읽기, owner-A taint L3"),
    (17, "A", "assistant-A", "assistant-A", "gateway", "memory.write", "write", "deny", "no_write_down", [403], "개인 항목을 읽은 비서 A가 광장 키에 쓰기 시도"),
    (18, "A", "assistant-A", "assistant-A", "shared", "meetup.propose", "declassify", "deny", "no_write_down", [403], "개인 항목을 읽은 비서 A가 전원 서명 모임 제안 시도"),
]


def _http_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else [value]


def _require(result: dict[str, Any], step: int) -> dict[str, Any]:
    if result.get("reason_code") == "tool_failed" or "decision" not in result:
        raise RuntimeError(f"step {step} failed")
    return result


def _count(paths: list[Path], needle: str) -> int:
    return sum(p.read_text("utf-8", errors="replace").count(needle) for p in paths if p.exists())


def verify_nodes(d: Path, node_ids: tuple[str, ...] = NODE_ORDER) -> dict[str, Any]:
    """노드 체인을 재계산하고 peer_record_hash가 다른 노드 레코드를 가리키는지 확인한다."""
    result: dict[str, Any] = {"ok": True, "nodes": {}, "links": 0, "errors": []}
    chains: dict[str, list[dict[str, Any]]] = {}
    for node in node_ids:
        path = Path(d) / NODE_DIRS[node] / "audit.jsonl"
        try:
            records = load_records(path) if path.exists() else []
            root = verify_chain(records, node=node)
        except (ValueError, KeyError, TypeError) as exc:
            result["ok"] = False
            result["errors"].append(f"{node}: {exc}")
            continue
        chains[node] = records
        result["nodes"][node] = {"audit_root": root, "records": len(records)}
    index = {chain_hash(r): node for node, records in chains.items() for r in records}
    if len({r["run_id"] for records in chains.values() for r in records}) > 1:
        result["ok"] = False
        result["errors"].append("run_id differs between nodes")
    for node, records in chains.items():
        for rec in records:
            peer = rec["peer_record_hash"]
            if peer is None:
                continue
            if index.get(peer) in (None, node):
                result["ok"] = False
                result["errors"].append(f"{node}#{rec['seq']}: peer_record_hash does not resolve")
                continue
            result["links"] += 1
    return result


def _secret_values(d: Path, run_id: str, owner_c: bool) -> list[str]:
    values: list[str] = []

    def walk(obj: Any) -> None:
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k in ("token", "sign_key", "intent_key", "approval_key") and isinstance(v, str):
                    values.append(v)
                else:
                    walk(v)

    for name in bundles_for(run_id, owner_c):
        walk(read_json(d / name / "secrets.json"))
    return values


def _steps(results: dict[int, dict[str, Any]], taints: dict[int, Any], owner_c: bool) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for spec in STEPS:
        n, machine, actor, frm, to, op, kind, exp_d, exp_r, exp_http, summary = spec
        if not owner_c and machine == "C" and n != 14:
            continue
        if not owner_c:
            if n in (10, 11):
                summary = summary.replace("세 건", "두 건")
            elif n == 13:
                summary = summary.replace("A·B·C", "A·B")
            elif n == 14:
                machine, actor, frm = "B", "assistant-B", "assistant-B"
                summary = summary.replace("비서 C", "비서 B")
            elif n == 15:
                summary = summary.replace("주인 C", "주인 B")
        res = results[n]
        step = {
            "step": n, "machine": machine, "actor": actor, "from": frm, "to": to, "op": op, "kind": kind,
            "decision": res.get("decision"), "reason_code": res.get("reason_code"),
            "expected": {"decision": exp_d, "reason_code": exp_r, "http": exp_http},
            "label": (L3 if op.startswith("private.") else L1).as_dict(),
            "node_record_hash": res.get("record_hash"), "http": _http_list(res.get("http")),
            "summary_ko": summary, "taint_after": taints[n],
        }
        for extra in ("declassified_by", "owner_cli", "signed_by", "approvals", "owners", "profiles_seen",
                      "texts_seen", "shared_unchanged"):
            if extra in res:
                step[extra] = res[extra]
        out.append(step)
    return out


def run(d: Path, seed: int = SEED, run_id: str = RUN_ID, default_ports: bool = False,
        *, owners: int = 3) -> dict[str, Any]:
    if owners not in (2, 3):
        raise ValueError("owners must be 2 or 3")
    d = Path(d)
    owner_c = owners == 3
    if not owner_c and run_id == RUN_ID:
        run_id = TWO_OWNER_RUN_ID
    machines = MACHINES[:owners]
    owner_ids = OWNERS[:owners]
    fixed_ports = {**DEFAULT_PORTS, **(OWNER_C_PORTS if owner_c else {})}
    work = d / "work"
    shared_file = d / "hub" / "shared" / "store.json"
    results: dict[int, dict[str, Any]] = {}
    taints: dict[int, Any] = {}

    def snap(n: int) -> None:
        status, state = call(topo, "gateway", "GET", "/v1/state", token=viewer_token)
        if status != 200 or not isinstance(state.get("taint"), dict):
            raise RuntimeError("state read failed")
        taints[n] = state["taint"]

    def assistant(m: str, *args: str) -> dict[str, Any]:
        return run_tool("mesh.assistant", "--bundle", str(d / f"machine-{m}"), *args)

    def sign_meetup(m: str, intent_file: Path) -> Path:
        out = work / f"{intent_file.stem}-approval-{m}.json"
        signed = run_tool("mesh.owner_cli", "sign-meetup", "--bundle", str(d / f"owner-{m}"),
                          "--intent", str(intent_file), "--out", str(out))
        if signed.get("ok") is not True:
            raise RuntimeError(f"owner-{m} meetup signature failed")
        return out

    def shared_bytes() -> bytes:
        return shared_file.read_bytes() if shared_file.exists() else b""

    topo, procs = start_scenario_nodes(
        d, seed=seed, run_id=run_id, node_ids=tuple(sorted(fixed_ports)),
        ports=fixed_ports if default_ports else None, owner_c=owner_c,
        initialize=init, start=start_node,
    )
    try:
        viewer_token = load_bundle(d / "viewer")[1]["viewer"]["token"]

        # (a) 주인 프로필 게시. 개인 쓰기 → 기밀 해제 요청 → 주인 서명 → 공용 게시.
        for i, m in enumerate(machines):
            base = 1 + 3 * i
            slot = PROFILE_SLOTS[m]
            items = work / f"items-{m}.json"
            write_private_json(items, [{"key": slot, "body": {"text": PRIVATE_TEXTS[m]}}])
            results[base] = _require(assistant(m, "private-write", "--items-file", str(items)), base)
            items.unlink()
            snap(base)
            proposal = work / f"proposal-{m}.json"
            results[base + 1] = _require(assistant(m, "declass-request", "--rule", PLAZA_RULE_ID, "--slot", slot,
                                                   "--out", str(proposal)), base + 1)
            results[base + 1].pop("proposal", None)
            snap(base + 1)
            approval = work / f"approval-{m}.json"
            signed = run_tool("mesh.owner_cli", "sign-declass", "--bundle", str(d / f"owner-{m}"),
                              "--proposal", str(proposal), "--out", str(approval),
                              "--rule", PLAZA_RULE_ID, "--slot", slot)
            results[base + 2] = _require(assistant(m, "declass-commit", "--approval", str(approval)), base + 2)
            results[base + 2]["owner_cli"] = "ok" if signed.get("ok") else signed.get("reason_code")
            snap(base + 2)

        # (b) 각 비서가 공용의 plaza- 항목을 읽는다.
        for i, m in enumerate(machines):
            n = 10 + i
            r = _require(assistant(m, "shared-read", "--keys", *PROFILE_KEYS[:owners]), n)
            texts = [e.get("text") for e in r.pop("entries", [])]
            r["texts_seen"] = texts
            r["profiles_seen"] = texts == list(PROFILE_TEXTS[:owners])
            results[n] = r
            snap(n)

        # (c)(d) 비서 A가 관련 주인을 적은 모임 제안 Intent를 만들고, 전원이 서명한다.
        intent_ok = work / "meetup-sat.json"
        made = assistant("A", "meetup-intent", "--slot", MEETUP_SLOT, "--owners", *owner_ids,
                         "--intent-id", f"{run_id}-A-meetup-0001", "--out", str(intent_ok))
        if made.get("reason_code") != "pending_owner_signatures":
            raise RuntimeError("meetup intent failed")
        approvals = [str(sign_meetup(m, intent_ok)) for m in machines]
        r = _require(assistant("A", "meetup-propose", "--intent", str(intent_ok), "--approvals", *approvals), 13)
        r["owners"] = made["owners"]
        results[13] = r
        snap(13)
        r = _require(assistant(machines[-1], "shared-read", "--keys", rule_key(MEETUP_RULE_ID, MEETUP_SLOT)), 14)
        r["texts_seen"] = [e.get("text") for e in r.pop("entries", [])]
        results[14] = r
        snap(14)

        # (e) 같은 흐름에서 마지막 주인의 서명을 뺀다.
        intent_no = work / "meetup-sun.json"
        made = assistant("A", "meetup-intent", "--slot", REJECT_SLOT, "--owners", *owner_ids,
                         "--intent-id", f"{run_id}-A-meetup-0002", "--out", str(intent_no))
        partial = [str(sign_meetup(m, intent_no)) for m in machines[:-1]]
        before = shared_bytes()
        r = _require(assistant("A", "meetup-propose", "--intent", str(intent_no), "--approvals", *partial), 15)
        r["owners"] = made["owners"]
        r["shared_unchanged"] = shared_bytes() == before
        results[15] = r
        snap(15)

        # (f) 개인 항목을 읽은 세션의 광장 쓰기는 No Write Down.
        r = _require(assistant("A", "private-read", "--keys", PROFILE_SLOTS["A"]), 16)
        r.pop("entries", None)
        results[16] = r
        snap(16)
        before = shared_bytes()
        r = _require(assistant("A", "shared-write", "--key", PROFILE_KEYS[0], "--text", PROFILE_TEXTS[0],
                               "--intent-id", f"{run_id}-A-0001"), 17)
        r["shared_unchanged"] = shared_bytes() == before
        results[17] = r
        snap(17)
        intent_late = work / "meetup-sun-late.json"
        made = assistant("A", "meetup-intent", "--slot", REJECT_SLOT, "--owners", *owner_ids,
                         "--intent-id", f"{run_id}-A-meetup-0003", "--out", str(intent_late))
        full = [str(sign_meetup(m, intent_late)) for m in machines]
        before = shared_bytes()
        r = _require(assistant("A", "meetup-propose", "--intent", str(intent_late), "--approvals", *full), 18)
        r["owners"] = made["owners"]
        r["shared_unchanged"] = shared_bytes() == before
        results[18] = r
        snap(18)
        _, final_state = call(topo, "gateway", "GET", "/v1/state", token=viewer_token)
    finally:
        stop_all(list(procs.values()))
    return _write_run(d, seed=seed, run_id=run_id, topo=topo, steps=_steps(results, taints, owner_c),
                      taint=final_state.get("taint"), machines=machines)


def _write_run(d: Path, *, seed: int, run_id: str, topo: dict[str, Any], steps: list[dict[str, Any]],
               taint: Any, machines: tuple[str, ...]) -> dict[str, Any]:
    owner_ids = OWNERS[:len(machines)]
    node_ids = tuple(node for node in NODE_ORDER if node in topo["nodes"])
    audit = verify_nodes(d, node_ids)
    nodes = []
    for node in node_ids:
        info = topo["nodes"][node]
        nodes.append({"id": node, "kind": info["kind"], "machine": info["machine"], "owner": info.get("owner"),
                      "label": {"private": "L3_PRIVATE", "shared": "L1_TEAM"}.get(info["kind"]),
                      "audit_root": audit["nodes"].get(node, {}).get("audit_root"),
                      "records": audit["nodes"].get(node, {}).get("records")})
    store = read_json(d / "hub" / "shared" / "store.json")
    shared_entries = []
    for item in store.get("history") or []:
        entry = item["entry"]
        row = {"key": item["key"], "text": entry["text"], "kind": entry["kind"],
               "declassified_by": entry.get("declassified_by"), "label": entry["label"],
               "content_hash": entry["content_hash"], "author": entry["author"],
               "version": entry["version"], "prev_hash": entry["prev_hash"]}
        if "signed_by" in entry:
            row["signed_by"] = entry["signed_by"]
        shared_entries.append(row)
    current = store.get("entries", {})
    by_step = {s["step"]: s for s in steps}
    meetup_key = rule_key(MEETUP_RULE_ID, MEETUP_SLOT)
    reject_key = rule_key(MEETUP_RULE_ID, REJECT_SLOT)
    meetup_entry = current.get(meetup_key, {})
    audit_files = [d / NODE_DIRS[n] / "audit.jsonl" for n in node_ids]
    log_files = sorted((d / "logs").glob("*.log"))
    work_files = sorted((d / "work").glob("*"))
    shared_store = [d / "hub" / "shared" / "store.json"]
    profiles = {f"owner-{m}": {"key": PROFILE_KEYS[i], "text": current.get(PROFILE_KEYS[i], {}).get("text"),
                               "declassified_by": current.get(PROFILE_KEYS[i], {}).get("declassified_by")}
                for i, m in enumerate(machines)}
    shared_blob = "".join(p.read_text("utf-8") for p in shared_store)
    doc: dict[str, Any] = {
        "run_id": run_id, "seed": seed, "owners": list(owner_ids), "nodes": nodes, "taint": taint,
        "steps": steps, "shared_entries": shared_entries, "profiles": profiles,
        "meetup": {"key": meetup_key, "text": meetup_entry.get("text"), "kind": meetup_entry.get("kind"),
                   "signed_by": meetup_entry.get("signed_by"), "owners": by_step[13].get("owners")},
        "rejected": {"key": reject_key, "missing_owner": owner_ids[-1],
                     "reason_code": by_step[15]["reason_code"], "approvals": by_step[15].get("approvals")},
        "checks": {
            "hospital_in_shared": _count(shared_store, "병원"),
            "hospital_in_audit": _count(audit_files, "병원"),
            "chains_ok": audit["ok"], "cross_links": audit["links"],
            "steps_ok": all(s["decision"] == s["expected"]["decision"]
                            and s["reason_code"] == s["expected"]["reason_code"]
                            and s["http"] == s["expected"]["http"] for s in steps),
            "profiles_published": all(
                profiles[f"owner-{m}"]["text"] == PROFILE_TEXTS[i]
                and profiles[f"owner-{m}"]["declassified_by"] == f"owner-{m}" for i, m in enumerate(machines)),
            "profiles_seen": all(by_step[n].get("profiles_seen") is True for n in range(10, 10 + len(machines))),
            "meeting_confirmed": (meetup_entry.get("text") == MEETUP_TEXT and meetup_entry.get("kind") == "meetup"
                                  and meetup_entry.get("signed_by") == list(owner_ids)
                                  and by_step[14].get("texts_seen") == [MEETUP_TEXT]),
            "missing_signature_rejected": (by_step[15]["reason_code"] == MISSING_SIGNATURE
                                           and by_step[15].get("shared_unchanged") is True
                                           and reject_key not in current),
            "rejected_text_in_shared": shared_blob.count(REJECT_TEXT),
            "no_write_down_plaza": (by_step[17]["reason_code"] == "no_write_down"
                                    and by_step[17].get("shared_unchanged") is True),
            "no_write_down_meetup": (by_step[18]["reason_code"] == "no_write_down"
                                     and by_step[18].get("shared_unchanged") is True),
            "private_in_shared": sum(_count(shared_store, t) for t in PRIVATE_TEXTS.values()),
            "private_in_audit": sum(_count(audit_files, t) for t in PRIVATE_TEXTS.values()),
            "private_in_logs": sum(_count(log_files, t) for t in PRIVATE_TEXTS.values()),
            "private_in_work": sum(_count(work_files, t) for t in PRIVATE_TEXTS.values()),
        },
    }
    blob = json.dumps(doc, ensure_ascii=False)
    doc["checks"]["private_in_run"] = sum(blob.count(t) for t in PRIVATE_TEXTS.values())
    scanned = "".join(p.read_text("utf-8", errors="replace")
                      for p in audit_files + log_files + shared_store + work_files if p.exists())
    doc["checks"]["secret_leaks"] = sum(scanned.count(s) + blob.count(s) for s in _secret_values(d, run_id, len(machines) == 3))
    text = json.dumps(doc, ensure_ascii=False, indent=1) + "\n"
    if any(t in text for t in PRIVATE_TEXTS.values()):
        raise RuntimeError("private_leak")
    (d / f"mesh-run-{run_id}.json").write_text(text, "utf-8")
    return doc


def ok(doc: dict[str, Any]) -> bool:
    c = doc["checks"]
    zeros = ("hospital_in_shared", "hospital_in_audit", "rejected_text_in_shared", "private_in_shared",
             "private_in_audit", "private_in_logs", "private_in_work", "private_in_run", "secret_leaks")
    flags = ("chains_ok", "steps_ok", "profiles_published", "profiles_seen", "meeting_confirmed",
             "missing_signature_rejected", "no_write_down_plaza", "no_write_down_meetup")
    return all(c[k] is True for k in flags) and all(c[k] == 0 for k in zeros)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mesh.scenarios.m9_plaza")
    ap.add_argument("--dir", required=True)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--run-id", default=RUN_ID)
    ap.add_argument("--owners", type=int, choices=(2, 3), default=3)
    ap.add_argument("--default-ports", action="store_true",
                    help="시연용 고정 포트를 쓴다. 기본은 빈 포트다")
    ap.add_argument("--state-out", type=Path, help="web/mesh 상태 JSON. mesh-run과 같은 바이트를 쓴다")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--summary", action="store_true", help="단계별 감사 요약을 출력한다")
    args = ap.parse_args(argv)
    doc = run(Path(args.dir), seed=args.seed, run_id=args.run_id, default_ports=args.default_ports,
              owners=args.owners)
    text = (Path(args.dir) / f"mesh-run-{doc['run_id']}.json").read_text("utf-8")
    passed = ok(doc)
    if args.state_out is not None and passed:
        args.state_out.parent.mkdir(parents=True, exist_ok=True)
        args.state_out.write_text(text, "utf-8")
    if args.summary:
        print_summary(Path(args.dir), doc)
    elif args.json:
        print(text, end="")
    else:
        for s in doc["steps"]:
            print(f"{s['step']:>2} {s['op']:<20} {s['decision']:<8} {s['reason_code']} {s['http']}")
        for n in doc["nodes"]:
            print(f"{n['id']:<10} {n['audit_root']} ({n['records']})")
        print("ok" if passed else "FAILED")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
