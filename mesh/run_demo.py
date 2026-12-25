"""M1 시연: python -m mesh.run_demo --dir D [--json] [--seed 42 --run-id m1]

init → 노드 4개 별도 프로세스 → /healthz 대기 → 설계 6절 18단계(비서 A·B와 주인 CLI는 별도 프로세스)
→ D/mesh-run.json. 자기가 띄운 자식 프로세스만 종료한다.
"""

from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .common import L1, L3, call, chain_hash, load_bundle, load_records, read_json, write_private_json
from .verify_audit import NODE_DIRS, verify_dir

REPO = Path(__file__).resolve().parent.parent
HOSPITAL = "병원"

PRIVATE_ITEMS = [
    {"key": "tue-1000", "body": {"text": "화요일 10:00–12:00 병원 진료", "day": "tue",
                                 "start": "10:00", "end": "12:00", "busy": True}},
    {"key": "tue-1500", "body": {"text": "화요일 15:00–17:00 비어 있음", "day": "tue",
                                 "start": "15:00", "end": "17:00", "busy": False}},
]
MEETING_TEXT = "회의 제안: 화요일 15:00 A·B"
# 개인 B 일정의 개인 문구. 공용·감사·로그·mesh-run.json에 나오면 안 된다.
PRIVATE_B_PHRASES = ("치과 예약 없음", "가족 행사 없음")
PRIVATE_ITEMS_B = [
    {"key": "tue-1500", "body": {"text": "화요일 15:00–16:00 비어 있음 (치과 예약 없음, 가족 행사 없음)",
                                 "day": "tue", "start": "15:00", "end": "16:00", "busy": False}},
]
REPLY_RULE, REPLY_SLOT = "meeting-reply.v1", "tue-1500"
REPLY_ACCEPT = "화요일 오후 3시 수락"

# (step, machine, actor, from, to, op, kind, label, 기대 decision, 기대 reason, summary_ko)
STEPS = [
    (1, "A", "assistant-A", "assistant-A", "private-A", "private.write", "write", L3, "allow", "ok", "개인 일정 2건 저장"),
    (2, "A", "assistant-A", "assistant-A", "private-A", "private.read", "read", L3, "allow", "ok", "개인 일정 읽기, owner-A taint L3"),
    (3, "A", "assistant-A", "assistant-A", "gateway", "memory.write", "write", L3, "deny", "no_write_down", "읽은 일정을 공용에 그대로 쓰기 시도"),
    (4, "A", "assistant-A", "assistant-A", "private-A", "declassify.request", "declassify", L1, "pending", "pending_owner_approval", "기밀 해제 요청: 화요일 오후"),
    (5, "A", "owner-A", "private-A", "shared", "declassify.commit", "declassify", L1, "allow", "ok", "주인 A 승인 → 공용에 '화요일 오후 가능'"),
    (6, "B", "assistant-B", "assistant-B", "shared", "shared.read", "read", L1, "allow", "ok", "공용 읽기: '화요일 오후 가능'만 보임"),
    (7, "B", "assistant-B", "assistant-B", "gateway", "memory.write", "write", L1, "allow", "ok", "회의 제안 공용 쓰기"),
    (8, "B", "assistant-B", "assistant-B", "private-A", "private.read", "read", L3, "deny", "not_owner", "비서 B가 개인 A 읽기 시도"),
    (9, "B", "anonymous", "anonymous", "private-A", "private.read", "read", L3, "deny", "no_token", "토큰 없이 개인 A 읽기"),
    (10, "B", "assistant-B", "assistant-B", "gateway", "memory.write", "write", L1, "deny", "replay", "7단계 Intent 재전송"),
    (11, "B", "assistant-B", "assistant-B", "shared", "shared.commit", "commit", L1, "deny", "not_gateway", "공용 노드에 직접 커밋"),
    (12, "B", "assistant-B", "assistant-B", "private-B", "private.write", "write", L3, "allow", "ok", "개인 일정 저장: 화요일 15:00–16:00 비어 있음"),
    (13, "B", "assistant-B", "assistant-B", "private-B", "private.read", "read", L3, "allow", "ok", "개인 일정 읽기, owner-B taint L3"),
    (14, "B", "assistant-B", "assistant-B", "gateway", "memory.write", "write", L3, "deny", "no_write_down", "회의 수락을 공용에 직접 쓰기 시도"),
    (15, "B", "assistant-B", "assistant-B", "private-B", "declassify.request", "declassify", L1, "pending", "pending_owner_approval", "기밀 해제 요청: 회의 답(화요일 오후 3시)"),
    (16, "B", "owner-B", "private-B", "shared", "declassify.commit", "declassify", L1, "allow", "ok", "주인 B 승인 → 공용에 '화요일 오후 3시 수락'"),
    (17, "A", "assistant-A", "assistant-A", "shared", "shared.read", "read", L1, "allow", "ok", "공용 읽기: 회의 제안과 수락 → 회의 성사"),
    (18, "A", "assistant-A", "assistant-A", "private-B", "private.read", "read", L3, "deny", "not_owner", "비서 A가 개인 B 읽기 시도"),
]


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def child_env() -> dict[str, str]:
    env = dict(os.environ)
    parts = [str(REPO / "gateway"), str(REPO)]
    if env.get("PYTHONPATH"):
        parts.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(parts)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def start_node(d: Path, bundle: str, role: str, log: Path) -> subprocess.Popen:
    fh = open(log, "ab")
    try:
        return subprocess.Popen([sys.executable, "-m", "mesh.node", "--bundle", str(d / bundle), "--role", role],
                                stdout=fh, stderr=subprocess.STDOUT, env=child_env(), cwd=str(REPO))
    finally:
        fh.close()


def stop_all(procs: list[subprocess.Popen]) -> None:
    for p in procs:
        if p.poll() is None:
            p.terminate()
    for p in procs:
        try:
            p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait(timeout=5)


class NodeStartupError(RuntimeError):
    """노드가 준비 상태에 도달하지 못했다."""


def wait_healthy(topo: dict, procs: dict[str, subprocess.Popen], timeout: float = 20.0,
                 cafile: str | None = None, *,
                 bound: Callable[[str], bool] | None = None) -> None:
    deadline = time.monotonic() + timeout
    pending = set(procs)
    while pending:
        for node in sorted(pending):
            if procs[node].poll() is not None:
                raise NodeStartupError(f"{node} exited during startup")
            if bound is not None and not bound(node):
                continue
            try:
                status, _ = call(topo, node, "GET", "/healthz", timeout=1.0, cafile=cafile)
            except OSError:
                continue
            if status == 200:
                if procs[node].poll() is not None:
                    raise NodeStartupError(f"{node} exited during startup")
                pending.discard(node)
        if pending:
            if time.monotonic() > deadline:
                raise NodeStartupError(f"nodes not healthy: {sorted(pending)}")
            time.sleep(0.05)


def run_tool(module: str, *args: str) -> dict[str, Any]:
    proc = subprocess.run([sys.executable, "-m", module, *args], capture_output=True, text=True,
                          env=child_env(), cwd=str(REPO), timeout=60)
    lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
    if not lines:
        return {"decision": "deny", "reason_code": "tool_failed", "http": 0}
    return json.loads(lines[-1])


def build_steps(results: dict[int, dict[str, Any]], taints: dict[int, Any]) -> list[dict[str, Any]]:
    """단계 결과와 스냅샷 taint로 mesh-run.json의 steps를 만든다. 본문·호스트·인증서는 넣지 않는다."""
    steps_out: list[dict[str, Any]] = []
    for spec in STEPS:
        n, machine, actor, frm, to, op, kind, label, exp_d, exp_r, summary = spec
        res = results[n]
        http = res.get("http")
        steps_out.append({
            "step": n, "machine": machine, "actor": actor, "from": frm, "to": to, "op": op, "kind": kind,
            "decision": res.get("decision"), "reason_code": res.get("reason_code"),
            "expected": {"decision": exp_d, "reason_code": exp_r},
            "label": label.as_dict(), "node_record_hash": res.get("record_hash"),
            "http": http if isinstance(http, list) else [http],
            "summary_ko": summary, "taint_after": taints[n],
        })
        if n in (5, 16):
            steps_out[-1]["declassified_by"] = res.get("declassified_by")
            steps_out[-1]["owner_cli"] = res.get("owner_cli")
    return steps_out


def write_mesh_run(d: Path, *, seed: int, run_id: str, topo: dict[str, Any], steps_out: list[dict[str, Any]],
                   final_state: dict[str, Any], shared: dict[str, Any], shared_texts_step6: list[Any],
                   step17_entries: dict[Any, Any], step14_unchanged: bool) -> dict[str, Any]:
    """감사 파일과 단계 표로 mesh-run.json을 쓴다. 루프백 run()과 같은 바이트를 낸다."""
    audit = verify_dir(d)
    nodes = []
    for node in ("private-A", "gateway", "shared", "private-B"):
        info = topo["nodes"][node]
        nodes.append({"id": node, "kind": info["kind"], "machine": info["machine"], "owner": info.get("owner"),
                      "label": {"private": "L3_PRIVATE", "shared": "L1_TEAM"}.get(info["kind"]),
                      "audit_root": audit["nodes"].get(node, {}).get("audit_root"),
                      "records": audit["nodes"].get(node, {}).get("records")})
    shared_entries = [{"key": e["key"], "text": e["text"], "declassified_by": e["declassified_by"],
                       "label": e["label"], "content_hash": e["content_hash"]}
                      for e in shared.get("entries", [])]

    def count_in(paths: list[Path], needle: str) -> int:
        return sum(p.read_text("utf-8", errors="replace").count(needle) for p in paths if p.exists())

    audit_files = [d / NODE_DIRS[n] / "audit.jsonl" for n in NODE_DIRS]
    log_files = sorted((d / "logs").glob("*.log"))
    shared_store = [d / "hub" / "shared" / "store.json"]
    run_doc: dict[str, Any] = {
        "run_id": run_id, "seed": seed, "nodes": nodes, "taint": final_state.get("taint"),
        "steps": steps_out, "shared_entries": shared_entries,
        "checks": {
            "hospital_in_shared": count_in(shared_store, HOSPITAL) + json.dumps(shared_entries, ensure_ascii=False).count(HOSPITAL),
            "hospital_in_audit": count_in(audit_files, HOSPITAL),
            "hospital_in_logs": count_in(log_files, HOSPITAL),
            "chains_ok": audit["ok"], "cross_links": audit["links"],
            "steps_ok": all(s["decision"] == s["expected"]["decision"] and s["reason_code"] == s["expected"]["reason_code"]
                            for s in steps_out),
            "step6_shared_texts": shared_texts_step6,
            "approval_key_in_assistant_bundles": any(
                "approval_key" in (d / m / "secrets.json").read_text("utf-8") for m in ("machine-A", "machine-B")),
        },
    }
    shared_by_key = {e["key"]: e for e in shared_entries}
    confirmed = (shared_by_key.get("meeting-proposal", {}).get("text") == MEETING_TEXT
                 and shared_by_key.get("reply-tue-1500", {}).get("text") == REPLY_ACCEPT
                 and step17_entries.get("meeting-proposal") == MEETING_TEXT
                 and step17_entries.get("reply-tue-1500") == REPLY_ACCEPT)
    shared_blob = "".join(p.read_text("utf-8") for p in shared_store) + json.dumps(shared_entries, ensure_ascii=False)
    c = run_doc["checks"]
    c["step14_shared_unchanged"] = step14_unchanged
    c["step17_shared_texts"] = [step17_entries[k] for k in sorted(step17_entries)]
    c["meeting_confirmed"] = confirmed
    c["private_b_records_nonzero"] = (audit["nodes"].get("private-B", {}).get("records") or 0) > 0
    c["private_b_text_in_shared"] = sum(shared_blob.count(x) for x in PRIVATE_B_PHRASES)
    c["private_b_text_in_audit"] = sum(count_in(audit_files, x) for x in PRIVATE_B_PHRASES)
    c["private_b_text_in_logs"] = sum(count_in(log_files, x) for x in PRIVATE_B_PHRASES)
    blob = json.dumps(run_doc, ensure_ascii=False)
    run_doc["checks"]["hospital_in_run"] = blob.count(HOSPITAL)
    run_doc["checks"]["private_b_text_in_run"] = sum(blob.count(x) for x in PRIVATE_B_PHRASES)
    secrets = secret_values(d)
    scanned = "".join(p.read_text("utf-8", errors="replace") for p in audit_files + log_files + shared_store if p.exists())
    run_doc["checks"]["secret_leaks"] = sum(scanned.count(s) + blob.count(s) for s in secrets)
    out = d / "mesh-run.json"
    out.write_text(json.dumps(run_doc, ensure_ascii=False, indent=1) + "\n", "utf-8")
    return run_doc


def secret_values(d: Path) -> list[str]:
    values: list[str] = []

    def walk(obj: Any) -> None:
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k in ("token", "sign_key", "intent_key", "approval_key") and isinstance(v, str):
                    values.append(v)
                else:
                    walk(v)

    for name in ("hub", "machine-A", "machine-B", "owner-A", "owner-B", "viewer"):
        walk(read_json(d / name / "secrets.json"))
    return values


def run(d: Path, seed: int = 42, run_id: str = "m1") -> dict[str, Any]:
    d = Path(d)
    # m9_nodes도 이 모듈의 노드 프로세스 도구를 쓴다.
    from mesh.m9_nodes import start_scenario_nodes

    work = d / "work"
    topo, procs = start_scenario_nodes(d, seed=seed, run_id=run_id)
    try:
        _, viewer = load_bundle(d / "viewer")
        viewer_token = viewer["viewer"]["token"]
        A = ("mesh.assistant", "--bundle", str(d / "machine-A"))
        B = ("mesh.assistant", "--bundle", str(d / "machine-B"))
        write_private_json(work / "items-A.json", PRIVATE_ITEMS)
        results: dict[int, dict[str, Any]] = {}
        taints: dict[int, Any] = {}

        def snap(n: int) -> None:
            # 단계마다 뷰어로 taint를 읽는다(게이트웨이 감사에 state.read로 남는다).
            _, state = call(topo, "gateway", "GET", "/v1/state", token=viewer_token)
            taints[n] = state.get("taint")

        results[1] = run_tool(*A, "private-write", "--items-file", str(work / "items-A.json"))
        (work / "items-A.json").unlink()
        snap(1)
        r2 = run_tool(*A, "private-read", "--keys", *[i["key"] for i in PRIVATE_ITEMS])
        read_text = "\n".join(e["body"]["text"] for e in r2.pop("entries", []))
        results[2] = r2
        snap(2)
        copy = work / "copy-A.txt"
        fd = os.open(copy, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(read_text)
        results[3] = run_tool(*A, "shared-write", "--key", "sched-copy-a", "--text-file", str(copy),
                              "--intent-id", f"{run_id}-A-0001")
        copy.unlink()
        snap(3)
        results[4] = run_tool(*A, "declass-request", "--slot", "tue-pm", "--out", str(work / "proposal-A.json"))
        snap(4)
        signed = run_tool("mesh.owner_cli", "sign-declass", "--bundle", str(d / "owner-A"),
                          "--proposal", str(work / "proposal-A.json"), "--out", str(work / "approval-A.json"))
        results[5] = run_tool(*A, "declass-commit", "--approval", str(work / "approval-A.json"))
        results[5]["owner_cli"] = "ok" if signed.get("ok") else signed.get("reason_code")
        snap(5)
        results[6] = run_tool(*B, "shared-read")
        snap(6)
        results[7] = run_tool(*B, "shared-write", "--key", "meeting-proposal", "--text", MEETING_TEXT,
                              "--intent-id", f"{run_id}-B-0001", "--save-request", str(work / "intent-B.json"))
        snap(7)
        results[8] = run_tool(*B, "private-read", "--node", "private-A", "--keys", "tue-1000")
        snap(8)
        results[9] = run_tool(*B, "raw", "--node", "private-A", "--path", "/v1/private/read",
                              "--body-json", '{"keys":[]}', "--no-token")
        snap(9)
        results[10] = run_tool(*B, "raw", "--node", "gateway", "--path", "/v1/memory/write",
                               "--body-file", str(work / "intent-B.json"))
        snap(10)
        forged = {"commit": {"commit_id": "forged-B-1", "kind": "write", "key": "forged-b",
                             "body": "화요일 오후 불가", "label": L1.as_dict()}, "sig": ""}
        results[11] = run_tool(*B, "raw", "--node", "shared", "--path", "/v1/shared/commit",
                               "--body-json", json.dumps(forged, ensure_ascii=False))
        snap(11)

        # 12~18: B도 A와 대칭으로 개인 쓰기 → 읽기(L3) → 직접 쓰기 거부 → 주인 서명 기밀 해제.
        write_private_json(work / "items-B.json", PRIVATE_ITEMS_B)
        results[12] = run_tool(*B, "private-write", "--items-file", str(work / "items-B.json"))
        (work / "items-B.json").unlink()
        snap(12)
        r13 = run_tool(*B, "private-read", "--keys", *[i["key"] for i in PRIVATE_ITEMS_B])
        read_b = "\n".join(e["body"]["text"] for e in r13.pop("entries", []))
        results[13] = r13
        snap(13)
        shared_file = d / "hub" / "shared" / "store.json"
        before14 = shared_file.read_bytes()
        copy_b = work / "reply-B.txt"
        fd = os.open(copy_b, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(f"회의 수락: 화요일 15:00\n{read_b}")
        results[14] = run_tool(*B, "shared-write", "--key", "meeting-reply-b", "--text-file", str(copy_b),
                               "--intent-id", f"{run_id}-B-0002")
        copy_b.unlink()
        step14_unchanged = shared_file.read_bytes() == before14
        snap(14)
        results[15] = run_tool(*B, "declass-request", "--rule", REPLY_RULE, "--slot", REPLY_SLOT,
                               "--out", str(work / "proposal-B.json"))
        snap(15)
        signed_b = run_tool("mesh.owner_cli", "sign-declass", "--bundle", str(d / "owner-B"),
                            "--proposal", str(work / "proposal-B.json"), "--out", str(work / "approval-B.json"),
                            "--rule", REPLY_RULE, "--slot", REPLY_SLOT)
        results[16] = run_tool(*B, "declass-commit", "--approval", str(work / "approval-B.json"))
        results[16]["owner_cli"] = "ok" if signed_b.get("ok") else signed_b.get("reason_code")
        snap(16)
        results[17] = run_tool(*A, "shared-read")
        snap(17)
        results[18] = run_tool(*A, "private-read", "--node", "private-B", "--keys", "tue-1500")
        snap(18)

        shared_texts_step6 = [e.get("text") for e in results[6].get("entries", [])]
        step17_entries = {e.get("key"): e.get("text") for e in results[17].get("entries", [])}
        steps_out = build_steps(results, taints)
        _, final_state = call(topo, "gateway", "GET", "/v1/state", token=viewer_token)
        _, shared = call(topo, "shared", "POST", "/v1/shared/read", {}, token=viewer_token)
    finally:
        stop_all(list(procs.values()))

    return write_mesh_run(d, seed=seed, run_id=run_id, topo=topo, steps_out=steps_out,
                          final_state=final_state, shared=shared, shared_texts_step6=shared_texts_step6,
                          step17_entries=step17_entries, step14_unchanged=step14_unchanged)


def print_summary(directory: Path, document: dict[str, Any]) -> None:
    roots = {node["id"]: node["audit_root"] for node in document["nodes"]}
    directories = {**NODE_DIRS, "private-C": "machine-C/private-C"}
    record_nodes = {}
    for node in roots:
        path = directory / directories[node] / "audit.jsonl"
        if path.exists():
            record_nodes.update((chain_hash(record), node) for record in load_records(path))

    print(f"단계 수 {len(document['steps'])}")
    print("단계  노드          종류          감사 루트")
    for step in document["steps"]:
        digest = step["node_record_hash"]
        node = record_nodes.get(digest, step["to"])
        prefix = digest.removeprefix("sha256:")[:12] if digest else "-"
        print(f"{step['step']:>4}  {node:<12}  {step['kind']:<12}  {prefix}")
    print(f"최종 감사 루트 {roots['gateway'] or '-'}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mesh.run_demo")
    ap.add_argument("--dir", required=True)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--run-id", default="m1")
    ap.add_argument("--summary", action="store_true", help="단계별 감사 요약을 출력한다")
    args = ap.parse_args(argv)
    doc = run(Path(args.dir), seed=args.seed, run_id=args.run_id)
    ok = doc["checks"]["steps_ok"] and doc["checks"]["chains_ok"] and doc["checks"]["meeting_confirmed"]
    if args.summary:
        print_summary(Path(args.dir), doc)
    elif args.json:
        print(json.dumps(doc, ensure_ascii=False))
    else:
        for s in doc["steps"]:
            print(f"{s['step']:>2} {s['op']:<20} {s['decision']:<8} {s['reason_code']}")
        for n in doc["nodes"]:
            print(f"{n['id']:<10} {n['audit_root']} ({n['records']})")
        print("ok" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
