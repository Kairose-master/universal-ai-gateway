"""컴퓨터별 18단계. 허브가 스냅샷을 찍고, 마지막에 collect가 감사와 mesh-run.json을 모은다.

단계 명령은 그 컴퓨터의 묶음만 쓴다. 호스트 이름과 인증서는 감사·mesh-run.json에 넣지 않는다.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from .certissue import bundle_cafile, check_host
from .common import L1, call, load_bundle, read_json, write_private_json
from .run_demo import (
    MEETING_TEXT, PRIVATE_ITEMS, PRIVATE_ITEMS_B, REPLY_RULE, REPLY_SLOT, REPO, STEPS,
    build_steps, child_env, run_tool, stop_all, wait_healthy, write_mesh_run,
)


def _scenario(bundle: Path) -> Path:
    path = Path(bundle) / "scenario"
    path.mkdir(mode=0o700, exist_ok=True)
    os.chmod(path, 0o700)
    return path


def _private_text(path: Path, text: str) -> None:
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(text)


def _machine(step: int) -> str:
    for spec in STEPS:
        if spec[0] == step:
            return spec[1]
    raise SystemExit("refused: unknown step")


def _save_step(work: Path, step: int, result: dict[str, Any]) -> None:
    write_private_json(work / f"step-{step}.json", result)


def _public(step: int, result: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {"ok": True, "step": step}
    for key in ("decision", "reason_code", "http", "record_hash"):
        if key in result:
            out[key] = result[key]
    return out


def _assistant(bundle: Path) -> tuple[str, ...]:
    return ("mesh.assistant", "--bundle", str(bundle))


def run_step(bundle: Path, role: str, step: int, owner: Path | None = None) -> dict[str, Any]:
    """이 역할의 단계 하나만 실행하고 묶음 안의 scenario/step-N.json에 남긴다."""
    bundle = Path(bundle)
    topo, _secrets = load_bundle(bundle)
    machine = {"a": "A", "b": "B"}.get(role)
    if machine is None:
        raise SystemExit("refused: hub has no scenario step; use --snap or --finalize")
    if not 1 <= step <= 18:
        raise SystemExit("refused: step out of range")
    if _machine(step) != machine:
        raise SystemExit(f"refused: step {step} runs on machine {_machine(step)}")
    work = _scenario(bundle)
    run_id = topo["run_id"]
    owner_bundle = Path(owner) if owner else bundle.parent / f"owner-{machine}"
    cmd = _assistant(bundle)
    result: dict[str, Any]

    if step == 1:
        write_private_json(work / "items-A.json", PRIVATE_ITEMS)
        result = run_tool(*cmd, "private-write", "--items-file", str(work / "items-A.json"))
        (work / "items-A.json").unlink()
    elif step == 2:
        result = run_tool(*cmd, "private-read", "--keys", *[item["key"] for item in PRIVATE_ITEMS])
        text = "\n".join(entry["body"]["text"] for entry in result.pop("entries", []))
        _private_text(work / "copy-A.txt", text)
    elif step == 3:
        result = run_tool(*cmd, "shared-write", "--key", "sched-copy-a", "--text-file", str(work / "copy-A.txt"),
                          "--intent-id", f"{run_id}-A-0001")
        (work / "copy-A.txt").unlink()
    elif step == 4:
        result = run_tool(*cmd, "declass-request", "--slot", "tue-pm", "--out", str(work / "proposal-A.json"))
    elif step == 5:
        signed = run_tool("mesh.owner_cli", "sign-declass", "--bundle", str(owner_bundle),
                          "--proposal", str(work / "proposal-A.json"), "--out", str(work / "approval-A.json"))
        result = run_tool(*cmd, "declass-commit", "--approval", str(work / "approval-A.json"))
        result["owner_cli"] = "ok" if signed.get("ok") else signed.get("reason_code")
    elif step == 6:
        result = run_tool(*cmd, "shared-read")
    elif step == 7:
        result = run_tool(*cmd, "shared-write", "--key", "meeting-proposal", "--text", MEETING_TEXT,
                          "--intent-id", f"{run_id}-B-0001", "--save-request", str(work / "intent-B.json"))
    elif step == 8:
        result = run_tool(*cmd, "private-read", "--node", "private-A", "--keys", "tue-1000")
    elif step == 9:
        result = run_tool(*cmd, "raw", "--node", "private-A", "--path", "/v1/private/read",
                          "--body-json", '{"keys":[]}', "--no-token")
    elif step == 10:
        result = run_tool(*cmd, "raw", "--node", "gateway", "--path", "/v1/memory/write",
                          "--body-file", str(work / "intent-B.json"))
    elif step == 11:
        forged = {"commit": {"commit_id": "forged-B-1", "kind": "write", "key": "forged-b",
                             "body": "화요일 오후 불가", "label": L1.as_dict()}, "sig": ""}
        result = run_tool(*cmd, "raw", "--node", "shared", "--path", "/v1/shared/commit",
                          "--body-json", json.dumps(forged, ensure_ascii=False))
    elif step == 12:
        write_private_json(work / "items-B.json", PRIVATE_ITEMS_B)
        result = run_tool(*cmd, "private-write", "--items-file", str(work / "items-B.json"))
        (work / "items-B.json").unlink()
    elif step == 13:
        result = run_tool(*cmd, "private-read", "--keys", *[item["key"] for item in PRIVATE_ITEMS_B])
        text = "\n".join(entry["body"]["text"] for entry in result.pop("entries", []))
        _private_text(work / "reply-B.txt", f"회의 수락: 화요일 15:00\n{text}")
    elif step == 14:
        result = run_tool(*cmd, "shared-write", "--key", "meeting-reply-b", "--text-file", str(work / "reply-B.txt"),
                          "--intent-id", f"{run_id}-B-0002")
        (work / "reply-B.txt").unlink()
    elif step == 15:
        result = run_tool(*cmd, "declass-request", "--rule", REPLY_RULE, "--slot", REPLY_SLOT,
                          "--out", str(work / "proposal-B.json"))
    elif step == 16:
        signed = run_tool("mesh.owner_cli", "sign-declass", "--bundle", str(owner_bundle),
                          "--proposal", str(work / "proposal-B.json"), "--out", str(work / "approval-B.json"),
                          "--rule", REPLY_RULE, "--slot", REPLY_SLOT)
        result = run_tool(*cmd, "declass-commit", "--approval", str(work / "approval-B.json"))
        result["owner_cli"] = "ok" if signed.get("ok") else signed.get("reason_code")
    elif step == 17:
        result = run_tool(*cmd, "shared-read")
    else:
        result = run_tool(*cmd, "private-read", "--node", "private-B", "--keys", "tue-1500")
        result.pop("entries", None)

    if result.get("reason_code") == "tool_failed":
        raise SystemExit("refused: step tool failed")
    _save_step(work, step, result)
    return _public(step, result)


def _viewer_token(bundle: Path, viewer: Path | None) -> tuple[dict[str, Any], str, str | None]:
    topo, _secrets = load_bundle(bundle)
    viewer_path = Path(viewer) if viewer else bundle.parent / "viewer"
    _topo, secrets = load_bundle(viewer_path)
    return topo, secrets["viewer"]["token"], bundle_cafile(bundle, topo)


def snap(bundle: Path, step: int, viewer: Path | None = None) -> None:
    """허브에서 단계 직후 taint와 공용 저장 바이트 해시를 기록한다. 호스트는 남기지 않는다."""
    if not 1 <= step <= 18:
        raise SystemExit("refused: snap step out of range")
    bundle = Path(bundle)
    topo, token, ca = _viewer_token(bundle, viewer)
    _status, state = call(topo, "gateway", "GET", "/v1/state", token=token, cafile=ca)
    store = bundle / "shared" / "store.json"
    raw = store.read_bytes() if store.exists() else b""
    write_private_json(_scenario(bundle) / f"snap-{step}.json", {
        "step": step, "taint": state.get("taint"), "store_sha256": hashlib.sha256(raw).hexdigest(),
    })


def finalize(bundle: Path, viewer: Path | None = None) -> None:
    """루프백 시연과 같은 마지막 상태 읽기·공용 읽기. 감사에 같은 두 기록이 더해진다."""
    bundle = Path(bundle)
    topo, token, ca = _viewer_token(bundle, viewer)
    _status, state = call(topo, "gateway", "GET", "/v1/state", token=token, cafile=ca)
    _status, shared = call(topo, "shared", "POST", "/v1/shared/read", {}, token=token, cafile=ca)
    write_private_json(_scenario(bundle) / "final.json", {
        "taint": state.get("taint"), "entries": shared.get("entries", []),
    })


def serve(bundle: Path, role: str) -> int:
    """이 역할의 노드만 띄운다. SIGTERM/SIGINT면 그 자식만 종료한다.

    MESH_BIND_HOST가 있으면 topology 호스트 대신 그 주소에 연다. userspace tailscaled는
    들어온 연결을 localhost의 같은 포트로 넘기므로, 인증서 SAN은 MagicDNS 이름으로 두고
    수신만 127.0.0.1에 두면 된다.
    """
    bundle = Path(bundle)
    topo, secrets = load_bundle(bundle)
    if role == "hub":
        specs = (("gateway", "gateway"), ("shared", "shared"))
    elif role in ("a", "b"):
        specs = ((secrets["node"]["node"], "private"),)
    else:
        raise SystemExit("refused: unknown role")
    bind = os.environ.get("MESH_BIND_HOST", "").strip()
    if bind:
        bind = check_host(bind)
    logs = bundle / "logs"
    logs.mkdir(mode=0o700, exist_ok=True)
    os.chmod(logs, 0o700)
    procs: dict[str, subprocess.Popen] = {}
    stopping = False

    def handle(*_args: object) -> None:
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, handle)
    signal.signal(signal.SIGINT, handle)
    try:
        for node_id, node_role in specs:
            fh = open(logs / f"{node_id}.log", "ab")
            cmd = [sys.executable, "-m", "mesh.node", "--bundle", str(bundle), "--role", node_role]
            if bind:
                cmd.extend(["--host", bind])
            try:
                procs[node_id] = subprocess.Popen(
                    cmd, stdout=fh, stderr=subprocess.STDOUT, env=child_env(), cwd=str(REPO))
            finally:
                fh.close()
        wait_healthy(topo, procs, cafile=bundle_cafile(bundle, topo))
        sys.stderr.write(f"{role} serving pid={os.getpid()}\n")
        sys.stderr.flush()
        code = 0
        while not stopping:
            if any(proc.poll() is not None for proc in procs.values()):
                code = 1
                break
            time.sleep(0.2)
        return code
    finally:
        stop_all(list(procs.values()))


def collect(root: Path) -> dict[str, Any]:
    """허브에 모인 감사 파일과 단계 JSON으로 mesh-run.json을 쓰고 체인을 검증한다."""
    root = Path(root)
    results: dict[int, dict[str, Any]] = {}
    for name in ("machine-A", "machine-B"):
        scen = root / name / "scenario"
        if not scen.is_dir():
            raise SystemExit(f"refused: missing {name}/scenario")
        for path in scen.glob("step-*.json"):
            results[int(path.stem.split("-", 1)[1])] = read_json(path)
    missing = [n for n in range(1, 19) if n not in results]
    if missing:
        raise SystemExit(f"refused: missing steps {missing}")
    hub_scen = root / "hub" / "scenario"
    taints: dict[int, Any] = {}
    hashes: dict[int, str] = {}
    for n in range(1, 19):
        path = hub_scen / f"snap-{n}.json"
        if not path.is_file():
            raise SystemExit(f"refused: missing hub snap {n}")
        doc = read_json(path)
        taints[n] = doc["taint"]
        hashes[n] = doc["store_sha256"]
    final_path = hub_scen / "final.json"
    if not final_path.is_file():
        raise SystemExit("refused: missing hub final.json; run --finalize")
    final = read_json(final_path)
    topo, _secrets = load_bundle(root / "hub")
    return write_mesh_run(
        root, seed=topo["seed"], run_id=topo["run_id"], topo=topo, steps_out=build_steps(results, taints),
        final_state={"taint": final.get("taint")}, shared={"entries": final.get("entries") or []},
        shared_texts_step6=[entry.get("text") for entry in results[6].get("entries", [])],
        step17_entries={entry.get("key"): entry.get("text") for entry in results[17].get("entries", [])},
        step14_unchanged=hashes[13] == hashes[14],
    )


def run_cli(args: argparse.Namespace) -> int:
    bundle = Path(args.bundle)
    chosen = sum(1 for flag in (args.step is not None, args.snap is not None, args.finalize, args.serve) if flag)
    if chosen > 1:
        raise SystemExit("refused: pass only one of --serve, --step, --snap, --finalize")
    if chosen == 0 or args.serve:
        return serve(bundle, args.role)
    if args.step is not None:
        doc = run_step(bundle, args.role, args.step, Path(args.owner) if args.owner else None)
        sys.stdout.write(json.dumps(doc, ensure_ascii=False) + "\n")
        return 0
    if args.snap is not None:
        if args.role != "hub":
            raise SystemExit("refused: --snap runs on the hub")
        snap(bundle, args.snap, Path(args.viewer) if args.viewer else None)
        sys.stdout.write(json.dumps({"ok": True, "snap": args.snap}, ensure_ascii=False) + "\n")
        return 0
    if args.role != "hub":
        raise SystemExit("refused: --finalize runs on the hub")
    finalize(bundle, Path(args.viewer) if args.viewer else None)
    sys.stdout.write(json.dumps({"ok": True, "finalize": True}, ensure_ascii=False) + "\n")
    return 0


def collect_cli(args: argparse.Namespace) -> int:
    doc = collect(Path(args.root))
    ok = doc["checks"]["steps_ok"] and doc["checks"]["chains_ok"] and doc["checks"]["meeting_confirmed"]
    sys.stdout.write(json.dumps({
        "ok": ok, "out": str(Path(args.root) / "mesh-run.json"),
        "steps_ok": doc["checks"]["steps_ok"], "chains_ok": doc["checks"]["chains_ok"],
        "meeting_confirmed": doc["checks"]["meeting_confirmed"],
    }, ensure_ascii=False) + "\n")
    return 0 if ok else 1
