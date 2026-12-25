"""M10: 비서 A가 비서 B에게 서명된 메시지를 보내고, B가 읽고 수신을 확인한다.

python -m mesh.scenarios.m10_message --dir DIR [--seed 42 --run-id m10] [--json]

노드 기동에는 mesh.m9_nodes.start_scenario_nodes를 쓰고, 모든 요청은 mesh.assistant CLI를 거친다.
결과는 DIR/mesh-run-<런 ID>.json에 쓴다.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from mesh.common import call, chain_hash, load_bundle, load_records, read_json, write_private_json
from mesh.m9_nodes import start_scenario_nodes
from mesh.run_demo import print_summary, run_tool, secret_values, stop_all
from mesh.verify_audit import NODE_DIRS, verify_dir

REPO = Path(__file__).resolve().parents[2]
SEED = 42
RUN_ID = "m10"
THREAD = "weekly-sync"
TEXT = "다음 주 화요일 회의 안건을 보냅니다"
TAMPERED_TEXT = "다음 주 수요일 회의 안건을 보냅니다"
LATE_TEXT = "개인 일정을 읽은 뒤 보내는 메시지"
MEMO_KEY = "memo"
MEMO = "개인메모원문-m10-치과"
RECIPIENT = "assistant-B"
SENDER = "assistant-A"
SEND = "/v1/message/send"

# (step, machine, actor, to, op, decision, reason, http, summary)
STEPS = [
    (1, "A", SENDER, "gateway", "message.send", "allow", "ok", [200], "A가 B에게 메시지를 보냄"),
    (2, "A", SENDER, "gateway", "message.send", "allow", "duplicate", [200],
     "같은 서명 요청을 재전송, 배달 1건 유지"),
    (3, "A", SENDER, "gateway", "message.send", "deny", "args_hash_mismatch", [403],
     "서명은 그대로 두고 본문만 바꾼 요청"),
    (4, "B", RECIPIENT, "gateway", "message.inbox", "allow", "ok", [200], "B가 받은편지함을 읽음, 1건, 서명 확인"),
    (5, "A", SENDER, "gateway", "message.ack", "deny", "unknown_message", [404],
     "A가 B 앞으로 온 메시지를 ack 시도"),
    (6, "B", RECIPIENT, "gateway", "message.ack", "allow", "ok", [200], "B가 수신 확인"),
    (7, "A", SENDER, "gateway", "message.outbox", "allow", "ok", [200], "A가 보낸편지함에서 acked 확인"),
    (8, "A", SENDER, "gateway", "message.send", "deny", "no_write_down", [403],
     "개인 노드 L3를 읽은 뒤 보내려 함"),
]


def _require(result: dict[str, Any], step: int) -> dict[str, Any]:
    if result.get("reason_code") in ("tool_failed", "unreachable") or "decision" not in result:
        raise RuntimeError(f"step {step} failed")
    return result


def _taint(topo: dict[str, Any], viewer_token: str) -> dict[str, Any]:
    status, state = call(topo, "gateway", "GET", "/v1/state", token=viewer_token)
    if status != 200 or not isinstance(state.get("taint"), dict):
        raise RuntimeError("state read failed")
    return state["taint"]


def _count(paths: list[Path], needle: str) -> int:
    return sum(path.read_text("utf-8", errors="replace").count(needle) for path in paths if path.exists())


def _dump(doc: dict[str, Any]) -> str:
    return json.dumps(doc, ensure_ascii=False, indent=1) + "\n"


def _http_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else [value]


def audit_check(d: Path) -> dict[str, Any]:
    """verify_dir 결과에 게이트웨이 안쪽 ack→send 연결을 더해 판정한다.

    verify_dir는 peer_record_hash가 다른 노드를 가리킬 때만 연결로 센다. 설계의 ack 레코드는
    같은 게이트웨이 체인의 앞선 message.send 레코드를 가리킨다. 그 경우만 따로 확인해 허용한다.
    """
    audit = verify_dir(d)
    path = d / NODE_DIRS["gateway"] / "audit.jsonl"
    records = load_records(path) if path.exists() else []
    by_hash = {chain_hash(rec): rec for rec in records}
    inner: list[dict[str, Any]] = []
    allowed: set[str] = set()
    for rec in records:
        if rec["op"] != "message.ack" or rec["peer_record_hash"] is None:
            continue
        target = by_hash.get(rec["peer_record_hash"])
        ok = (target is not None and target["op"] == "message.send" and target["decision"] == "allow"
              and target["seq"] < rec["seq"] and target["key"] == rec["key"]
              and target["content_hash"] == rec["content_hash"])
        inner.append({"ack_seq": rec["seq"], "send_seq": target["seq"] if target else None, "ok": ok})
        if ok:
            allowed.add(f"gateway#{rec['seq']}: peer_record_hash does not resolve")
    errors = [e for e in audit["errors"] if e not in allowed]
    return {"ok": not errors and all(link["ok"] for link in inner), "errors": errors,
            "cross_links": audit["links"], "inner_links": inner, "nodes": audit["nodes"],
            "gateway_records": records}


def _write_run(d: Path, *, seed: int, run_id: str, topo: dict[str, Any], steps: list[dict[str, Any]],
               taint: dict[str, Any], extra: dict[str, Any]) -> dict[str, Any]:
    audit = audit_check(d)
    nodes = []
    for node in ("private-A", "gateway", "shared", "private-B"):
        info = topo["nodes"][node]
        nodes.append({
            "id": node, "kind": info["kind"], "machine": info["machine"], "owner": info.get("owner"),
            "audit_root": audit["nodes"].get(node, {}).get("audit_root"),
            "records": audit["nodes"].get(node, {}).get("records"),
        })
    gw_hashes = {chain_hash(rec): rec for rec in audit["gateway_records"]}
    outbox = extra["outbox"]
    ack_rec = gw_hashes.get(outbox.get("ack_record_hash") or "")
    audit_files = [d / NODE_DIRS[node] / "audit.jsonl" for node in NODE_DIRS]
    log_files = sorted((d / "logs").glob("*.log"))
    work_files = sorted((d / "work").glob("*"))
    state_files = [d / NODE_DIRS["gateway"] / "state.json"]
    doc: dict[str, Any] = {
        "run_id": run_id, "seed": seed, "nodes": nodes, "taint": taint, "steps": steps,
        "messages": {"inbox_B": extra["inbox"], "outbox_A": outbox},
        "checks": {
            "chains_ok": audit["ok"], "audit_errors": audit["errors"],
            "cross_links": audit["cross_links"], "inner_links": audit["inner_links"],
            "steps_ok": all(
                step["decision"] == step["expected"]["decision"]
                and step["reason_code"] == step["expected"]["reason_code"]
                and step["http"] == step["expected"]["http"]
                for step in steps
            ),
            "inbox_count": len(extra["inbox"]),
            "inbox_sig_ok": bool(extra["inbox"]) and all(m.get("sig_ok") is True for m in extra["inbox"]),
            "duplicate_same_msg": extra["outbox_count"] == 1 and [
                (rec["op"], rec["decision"], rec["reason_code"]) for rec in audit["gateway_records"]
                if rec["op"] == "message.send" and rec["decision"] == "allow"
            ] == [("message.send", "allow", "ok"), ("message.send", "allow", "duplicate")],
            "outbox_acked": outbox.get("acked") is True,
            "ack_record_in_gateway": ack_rec is not None and ack_rec["op"] == "message.ack",
            "ack_links_send": ack_rec is not None and ack_rec["peer_record_hash"] == outbox.get("send_record_hash"),
            "recipient_taint_integ": taint.get("owner-B", {}).get("integ"),
            "late_inbox_count": extra["late_inbox_count"],
            "text_in_audit": _count(audit_files, TEXT),
            "memo_in_audit": _count(audit_files, MEMO),
            "memo_in_logs": _count(log_files, MEMO),
            "memo_in_work": _count(work_files, MEMO),
            "memo_in_gateway_state": _count(state_files, MEMO),
        },
    }
    secrets = secret_values(d)
    scanned = "".join(path.read_text("utf-8", errors="replace")
                      for path in audit_files + log_files + work_files if path.exists())
    text = _dump(doc)
    doc["checks"]["secret_leaks"] = sum(scanned.count(s) + text.count(s) for s in secrets)
    doc["checks"]["memo_in_run"] = text.count(MEMO)
    text = _dump(doc)
    (d / f"mesh-run-{run_id}.json").write_text(text, "utf-8")
    return doc


def run(d: Path, seed: int = SEED, run_id: str = RUN_ID) -> dict[str, Any]:
    """노드 넷을 띄우고 메시지 여덟 단계를 비서 CLI로 실행한다."""
    d = Path(d)
    work = d / "work"
    results: dict[int, dict[str, Any]] = {}
    taints: dict[int, Any] = {}
    extra: dict[str, Any] = {}
    topo, procs = start_scenario_nodes(d, seed=seed, run_id=run_id)
    try:
        viewer_token = load_bundle(d / "viewer")[1]["viewer"]["token"]
        cli_a = ("mesh.assistant", "--bundle", str(d / "machine-A"))
        cli_b = ("mesh.assistant", "--bundle", str(d / "machine-B"))
        saved = work / "send-A.json"
        msg_id = f"{run_id}-A-0001"

        results[1] = _require(run_tool(
            *cli_a, "message-send", "--to", RECIPIENT, "--thread", THREAD, "--text", TEXT,
            "--intent-id", msg_id, "--save-request", str(saved)), 1)
        taints[1] = _taint(topo, viewer_token)

        results[2] = _require(run_tool(
            *cli_a, "raw", "--node", "gateway", "--path", SEND, "--body-file", str(saved)), 2)
        taints[2] = _taint(topo, viewer_token)

        tampered = read_json(saved)
        tampered["args"]["text"] = TAMPERED_TEXT
        tampered_path = work / "send-A-tampered.json"
        write_private_json(tampered_path, tampered)
        results[3] = _require(run_tool(
            *cli_a, "raw", "--node", "gateway", "--path", SEND, "--body-file", str(tampered_path)), 3)
        taints[3] = _taint(topo, viewer_token)

        results[4] = _require(run_tool(*cli_b, "message-inbox"), 4)
        extra["inbox"] = results[4].get("messages", [])
        taints[4] = _taint(topo, viewer_token)

        results[5] = _require(run_tool(
            *cli_a, "message-ack", "--msg-id", msg_id, "--intent-id", f"{run_id}-A-0002"), 5)
        taints[5] = _taint(topo, viewer_token)

        results[6] = _require(run_tool(
            *cli_b, "message-ack", "--msg-id", msg_id, "--intent-id", f"{run_id}-B-0001"), 6)
        taints[6] = _taint(topo, viewer_token)

        results[7] = _require(run_tool(*cli_a, "message-outbox"), 7)
        outbox = [m for m in results[7].get("messages", []) if m.get("msg_id") == msg_id]
        extra["outbox"] = outbox[0] if len(outbox) == 1 else {}
        extra["outbox_count"] = len(results[7].get("messages", []))
        taints[7] = _taint(topo, viewer_token)

        items_path = work / "items-A.json"
        write_private_json(items_path, [{"key": MEMO_KEY, "body": {"text": MEMO}}])
        wrote = run_tool(*cli_a, "private-write", "--items-file", str(items_path))
        items_path.unlink()
        read = run_tool(*cli_a, "private-read", "--keys", MEMO_KEY)
        if wrote.get("decision") != "allow" or read.get("decision") != "allow":
            raise RuntimeError("private memo setup failed")
        results[8] = _require(run_tool(
            *cli_a, "message-send", "--to", RECIPIENT, "--thread", THREAD, "--text", LATE_TEXT,
            "--intent-id", f"{run_id}-A-0003"), 8)
        results[8]["pre"] = {"private_write": wrote.get("record_hash"), "private_read": read.get("record_hash")}
        taints[8] = _taint(topo, viewer_token)
        late = run_tool(*cli_b, "message-inbox", "--after-seq", "0")
        extra["late_inbox_count"] = len(late.get("messages", [])) if late.get("decision") == "allow" else None
        final_taint = _taint(topo, viewer_token)
    finally:
        stop_all(list(procs.values()))

    steps = []
    for number, machine, actor, to, op, exp_d, exp_r, exp_http, summary in STEPS:
        result = results[number]
        step = {
            "step": number, "machine": machine, "actor": actor, "from": actor, "to": to, "op": op,
            "kind": op.split(".", 1)[1], "decision": result.get("decision"), "reason_code": result.get("reason_code"),
            "expected": {"decision": exp_d, "reason_code": exp_r, "http": exp_http},
            "label": result.get("label"), "node_record_hash": result.get("record_hash"),
            "http": _http_list(result.get("http")), "summary_ko": summary, "taint_after": taints[number],
        }
        for key in ("msg_id", "seq", "acked", "ack_record_hash", "pre"):
            if key in result:
                step[key] = result[key]
        steps.append(step)
    return _write_run(d, seed=seed, run_id=run_id, topo=topo, steps=steps, taint=final_taint, extra=extra)


def ok(doc: dict[str, Any]) -> bool:
    checks = doc["checks"]
    zeros = ("text_in_audit", "memo_in_audit", "memo_in_logs", "memo_in_work", "memo_in_gateway_state",
             "memo_in_run", "secret_leaks", "late_inbox_count")
    return bool(
        checks["steps_ok"] and checks["chains_ok"] and checks["inbox_count"] == 1 and checks["inbox_sig_ok"]
        and checks["duplicate_same_msg"] and checks["outbox_acked"] and checks["ack_record_in_gateway"]
        and checks["ack_links_send"] and all(checks[name] == 0 for name in zeros)
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mesh.scenarios.m10_message")
    parser.add_argument("--dir", required=True)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--run-id", default=RUN_ID)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--summary", action="store_true", help="단계별 감사 요약을 출력한다")
    args = parser.parse_args(argv)
    doc = run(Path(args.dir), seed=args.seed, run_id=args.run_id)
    passed = ok(doc)
    if args.summary:
        print_summary(Path(args.dir), doc)
    elif args.json:
        print((Path(args.dir) / f"mesh-run-{args.run_id}.json").read_text("utf-8"), end="")
    else:
        for step in doc["steps"]:
            print(f"{step['step']:>2} {step['op']:<15} {step['decision']:<6} {step['reason_code']} {step['http']}")
        for node in doc["nodes"]:
            print(f"{node['id']:<10} {node['audit_root']} ({node['records']})")
        print("ok" if passed else "FAILED")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
