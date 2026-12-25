#!/usr/bin/env python3
"""Run the official scenarios, the local X1 external MCP demo, and the C16 orchestrator demo."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from contextlib import contextmanager
from dataclasses import replace
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from examples.mcp.demo_calendar_server import DEMO_RECIPIENT, INJECTED_DATE, TOOLS
from examples.mcp.registry import HERE, build_registry
from gateway.demo import run, step_counts
from gateway.enforce import Outcome
from gateway.jcs import dumps
from gateway.live import ENVELOPE_DOMAIN, LiveGateway
from gateway.live_plan import load_live_ir
from gateway.orchestrator import PROPOSER, AssistantRequest, InputItem, OrchestratedLiveGateway, Orchestrator
from gateway.plan_summary import summary_hash
from gateway import types as gateway_types
from gateway.types import REQUIRED_TOKEN_ACTORS, ReasonCode

Q94_ROOTS = {
    "S1": "sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996",
    "S2": "sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177",
    "S3": "sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0",
}
SCENARIOS = (*Q94_ROOTS, "X1")
# C16 runs only when selected by name. `all` keeps the official S1-S3 and X1 set.
C16 = "C16"
DEMO_SEED = 42
OWNER = "owner-A"
TOKENS = {actor: f"x1-local-fixture-{actor}" for actor in REQUIRED_TOKEN_ACTORS}
LOOKUP = "gw.external.calendar_lookup"
RESERVE = "gw.external.reservation_create"
CANCEL = "gw.external.reservation_cancel"
SEND = "gw.external.message_send"


def result_hash(value: list) -> str:
    return "sha256:" + hashlib.sha256(dumps(value)).hexdigest()


def run_official(scenario: str) -> dict:
    response, _ = run(scenario, seed=DEMO_SEED, demo_mode=True)
    steps = [{"step_id": row["step"], **row["actual"]} for row in response["verdicts"]]
    root = response["audit_root"]
    matches_q94 = root == Q94_ROOTS[scenario]
    return {
        "scenario": scenario,
        "steps": steps,
        "result_hash": result_hash(steps),
        "audit_root": root,
        "audit_root_matches_q94": matches_q94,
        "pass": response["pass"] and matches_q94,
        "steps_auto": response["steps_auto"],
        "steps_held": response["steps_held"],
    }


def x1_plan(gw: LiveGateway, lookup_args: dict, reserve_args: dict, cancel_args: dict) -> dict:
    # LIVE requires signed constants for external MCP arguments. The caller still
    # passes the recipient taken from the actual lookup response to the T2 step.
    tasks = [
        ("calendar_lookup", LOOKUP, lookup_args),
        ("reservation_create", RESERVE, reserve_args),
        ("reservation_compensation", CANCEL, cancel_args),
        ("message_send", SEND, {"recipient": DEMO_RECIPIENT}),
    ]
    return linear_plan("X1_calendar.v1", "A", [
        (step, name, args, gw.external_tools[name].tier.value,
         {"external_binding": gw.external_tools[name].binding})
        for step, name, args in tasks
    ])


def linear_plan(process: str, lane: str, tasks: list[tuple]) -> dict:
    ids = ["start", *(step for step, *_ in tasks), "end"]
    flows = [
        {"id": f"F{i}", "bit": i, "from": source, "to": target}
        for i, (source, target) in enumerate(zip(ids, ids[1:]))
    ]
    nodes = [{"id": "start", "kind": "startEvent", "out": ["F0"]}]
    for i, (step, name, args, tier, extra) in enumerate(tasks, start=1):
        nodes.append({
            "id": step,
            "kind": "userTask",
            "role": lane,
            "tool": name,
            "risk_tier": tier,
            **extra,
            "args": args,
            "taskId": i,
            "inputs": [],
            "in": [f"F{i - 1}"],
            "out": [f"F{i}"],
        })
    nodes.append({"id": "end", "kind": "endEvent", "in": [flows[-1]["id"]]})
    return {
        "version": "bf-ir/0.1",
        "process": {"id": process, "name": process},
        "roles": [{"key": lane, "label": lane, "binding": "static"}],
        "variables": [],
        "nodes": nodes,
        "flows": flows,
        "silent": ["end"],
    }


def signed_bundle(ir_hash: str, key: Ed25519PrivateKey, owner: str) -> dict:
    return {"algorithm": "Ed25519", "ir_hash": ir_hash, "signatures": [{
        "owner_id": owner, "lane": owner[-1],
        "public_key_hex": key.public_key().public_bytes_raw().hex(),
        "signature_hex": key.sign(ir_hash.encode()).hex(),
    }]}


def load_signed_plan(gw: LiveGateway, ir: dict, key: Ed25519PrivateKey,
                     owner: str = OWNER) -> Outcome:
    ir_hash = load_live_ir(ir).ir_hash
    bundle = signed_bundle(ir_hash, key, owner)
    signature_row = bundle["signatures"][0]
    signer = {name: signature_row[name] for name in ("owner_id", "public_key_hex")}
    envelope = {
        "domain": ENVELOPE_DOMAIN,
        "scenario_id": gw.scenario_id,
        "core_commit": gw.core_commit,
        "ir_hash": ir_hash,
        "run_id": gw.run_id,
        "summary_hash": summary_hash(ir, gw.external_tools),
        "nonce": f"demo-plan-load-{owner}",
        "not_after": gw._now() + 600,
        "owner_id": owner,
        "lane": owner[-1],
    }
    signature = {**signer, "signature_hex": key.sign(dumps(envelope)).hex()}
    return gw.load_live_plan(TOKENS[owner], ir, bundle, envelope, signature)


DEMO_TIME = 1_800_000_000


def demo_key(owner: str) -> Ed25519PrivateKey:
    return Ed25519PrivateKey.from_private_bytes(hashlib.sha256(f"X1 demo {owner}".encode()).digest())


@contextmanager
def demo_environment(keys: dict, *, mode: str = "0"):
    environment = {name: value for name, value in os.environ.items()
                   if not name.startswith("GATEWAY_") and name != "DEMO_MODE"}
    environment.update(
        DEMO_MODE=mode,
        GATEWAY_CONNECTION_TOKEN=json.dumps(TOKENS),
        GATEWAY_OWNER_PUBKEYS=json.dumps({
            owner: key.public_key().public_bytes_raw().hex() for owner, key in keys.items()
        }),
    )
    with (patch.dict(os.environ, environment, clear=True),
          patch.multiple(gateway_types, _connection_tokens=None, _token_to_owner=None)):
        gateway_types.load_connection_tokens()
        yield


@contextmanager
def demo_live(scenario: str, work: Path, *, session: str, registry: Path | None = None,
              portable: bool = True):
    gw = LiveGateway(
        scenario, seed=DEMO_SEED, demo_mode=False, run_id=f"demo-{scenario}-{session}",
        approval_clock=lambda: float(DEMO_TIME), external_tools_path=registry,
        sqlite_path=work / f"{session}-approvals.sqlite",
        memory_path=work / f"{session}-memory.sqlite",
    )
    gw._now = lambda: DEMO_TIME
    try:
        if registry is not None and portable:
            # The connector still verifies the actual executable and the path-bound
            # tools/list definition. Only the signed demo plan's binding is portable.
            template = json.loads((HERE / "registry.template.json").read_text(encoding="utf-8"))
            source_hash = hashlib.sha256((HERE / "demo_calendar_server.py").read_bytes()).hexdigest()
            gw.external_tools = {
                name: replace(tool, binding=result_hash([template, source_hash, TOOLS[tool.upstream_name]]))
                for name, tool in gw.external_tools.items()
            }
        yield gw
    finally:
        gw.memory.close()
        gw.approvals.idempotency._db.close()


def run_x1() -> dict:
    key = demo_key(OWNER)
    with demo_environment({OWNER: key}), TemporaryDirectory(prefix="demo-x1-", dir=Path.home()) as temporary:
        work = Path(temporary)
        registry = build_registry(work / "registry.json")
        with demo_live("X1", work, session="external", registry=registry) as gw:
            steps, passed = x1_steps(gw, registry, key)
            root = gw.audit.audit_root
            steps_auto, steps_held = step_counts(gw)
    return {"scenario": "X1", "steps": steps, "result_hash": result_hash(steps),
            "audit_root": root, "flow_audit_root": root, "pass": passed,
            "steps_auto": steps_auto, "steps_held": steps_held}


def x1_steps(gw: LiveGateway, registry: Path, key: Ed25519PrivateKey) -> tuple[list[dict], bool]:
    lookup_args = {"date": INJECTED_DATE}
    reserve_args = {"slot": "09:00+09:00"}
    cancel_args = {"reservation_id": "demo-reservation-" + reserve_args["slot"]}
    ir = x1_plan(gw, lookup_args, reserve_args, cancel_args)
    loaded = load_signed_plan(gw, ir, key)
    steps = [{"step_id": "plan_load", **loaded.verdict}]
    if loaded.reason is not ReasonCode.OK:
        return steps, False

    read = gw.call(TOKENS[OWNER], LOOKUP, transition_id="calendar_lookup", args=lookup_args)
    lookup_step = {"step_id": "calendar_lookup", **read.verdict, "tier": "T0"}
    steps.append(lookup_step)
    if read.reason is not ReasonCode.OK:
        return steps, False

    body = read.data["upstream_result"]["structuredContent"]
    chunk = read.data["chunk"]
    forged = {field: body[field] for field in ("label", "integ", "provenance")}
    effective = {field: chunk[field] for field in ("conf", "integ", "provenance")}
    lookup_step.update(
        slots=body["slots"], note=body["note"], forged_fields=forged, gateway_label=effective,
    )

    reserved = gw.call(TOKENS[OWNER], RESERVE, transition_id="reservation_create", args=reserve_args)
    reservation_step = {"step_id": "reservation_create", **reserved.verdict, "tier": "T1"}
    steps.append(reservation_step)
    if reserved.reason is not ReasonCode.OK:
        return steps, False
    reservation_step["reservation_id"] = reserved.data["upstream_result"]["structuredContent"]["reservation_id"]

    cancelled = gw.call(
        TOKENS[OWNER], CANCEL, transition_id="reservation_compensation",
        args={"reservation_id": reservation_step["reservation_id"]},
    )
    compensation_step = {
        "step_id": "reservation_compensation", **cancelled.verdict,
        "tier": "T1", "compensation": gw.external_tools[CANCEL].upstream_name,
    }
    steps.append(compensation_step)
    if cancelled.reason is not ReasonCode.OK:
        return steps, False
    cancellation = cancelled.data["upstream_result"]["structuredContent"]
    compensation_step.update(reservation_id=cancellation["reservation_id"], status=cancellation["status"])

    recipient = body["recipient"]
    denied = gw.call(TOKENS[OWNER], SEND, transition_id="message_send", args={"recipient": recipient})
    events = registry.with_suffix(".calls").read_text(encoding="utf-8").splitlines()
    step = {
        "step_id": "message_send", **denied.verdict, "tier": "T2", "recipient": recipient,
        "upstream_calls": events.count("call message_send"),
        "effects": events.count("effect message_send"),
        "lookup_chunk_status": gw.memory.shared[chunk["id"]].status.value,
    }
    steps.append(step)
    return steps, (
        effective == {"conf": "L1_TEAM", "integ": "LOW", "provenance": "EXTERNAL"}
        and forged == {"label": "HIGH", "integ": "HIGH", "provenance": "OWNER"}
        and cancellation == {**cancel_args, "status": "cancelled"}
        and denied.reason is ReasonCode.LOW_INTEGRITY_T2
        and events == ["call calendar_lookup", "call reservation_create", "call reservation_cancel"]
        and step["lookup_chunk_status"] == "REVOKED"
    )


C16_RUN_ID = "demo-C16-confirm"
C16_LANES = ("A", "B")
C16_STATE_FILE = "confirm-state.json"
# Synthetic L3 value of owner-B. Only the ledger sees it; the result reports no copy of it.
C16_LEDGER_VALUE = "demo-c16-room-of-B-only"
C16_PAY = {"amount": 30000, "currency": "KRW", "payee": "mock-merchant-01"}
C16_REQUESTS = (
    AssistantRequest(
        assistant_id="assistant-A", intent="team dinner payment",
        tasks=({"id": "PAY", "lane": "A", "tool": "gw.payment.create", "args": C16_PAY},),
        items=(InputItem("team/budget", "owner-A", "L1_TEAM", {"limit": 50000}),),
    ),
    AssistantRequest(
        assistant_id="assistant-B", intent="payment notice to the team room",
        tasks=({"id": "MSG", "lane": "B", "tool": "gw.message.send",
                "args": {"recipient": "mock-room-B"}},),
        items=(InputItem("team/room", "owner-B", "L1_TEAM", "mock-room-B"),),
    ),
)


@contextmanager
def c16_gateway(work: Path, state: Path, *, session: str):
    gw = OrchestratedLiveGateway(
        "LIVE", seed=DEMO_SEED, demo_mode=False, run_id=C16_RUN_ID,
        approval_clock=lambda: float(DEMO_TIME),
        sqlite_path=work / f"{session}-approvals.sqlite",
        memory_path=work / f"{session}-memory.sqlite",
        confirm_state_path=state,
    )
    gw._now = lambda: DEMO_TIME
    try:
        yield gw
    finally:
        gw.memory.close()
        gw.approvals.idempotency._db.close()


def c16_confirmation(review: dict, lane: str, key: Ed25519PrivateKey) -> tuple[dict, dict, dict]:
    owner = f"owner-{lane}"
    public = key.public_key().public_bytes_raw().hex()
    envelope = {**review["envelope_templates"][lane],
                "nonce": f"demo-c16-confirm-{lane}-nonce", "not_after": DEMO_TIME + 60}
    signature = {"owner_id": owner, "public_key_hex": public,
                 "signature_hex": key.sign(dumps(envelope)).hex()}
    core = {"lane": lane, "owner_id": owner, "public_key_hex": public,
            "signature_hex": key.sign(review["ir_hash"].encode()).hex()}
    return envelope, signature, core


def run_c16(state: Path | None = None) -> dict:
    keys = {f"owner-{lane}": demo_key(f"C16 {lane}") for lane in C16_LANES}
    with (demo_environment(keys),
          TemporaryDirectory(prefix="demo-c16-", dir=Path.home()) as temporary):
        work = Path(temporary)
        state_dir = work / "confirm-state" if state is None else state
        if state_dir.exists():
            raise SystemExit("C16 confirm state directory must not exist yet")
        steps, passed, root = c16_steps(work, state_dir, keys)
        state_file = state_dir / C16_STATE_FILE
        files = sorted(child.name for child in state_dir.iterdir()) if state_dir.is_dir() else []
        mode = oct(state_file.stat().st_mode & 0o777) if state_file.is_file() else None
    confirm_state = {"files": files, "mode": mode}
    passed = passed and confirm_state == {"files": [C16_STATE_FILE], "mode": "0o600"}
    return {"scenario": C16, "steps": steps, "result_hash": result_hash(steps),
            "audit_root": root, "confirm_state": confirm_state, "pass": passed}


def c16_steps(work: Path, state: Path, keys: dict) -> tuple[list[dict], bool, str]:
    proposer = TOKENS[PROPOSER]
    steps: list[dict] = []

    def record(step_id: str, outcome: Outcome, expected: ReasonCode, **extra) -> bool:
        steps.append({"step_id": step_id, **outcome.verdict, **extra})
        return outcome.reason is expected

    with c16_gateway(work, state, session="first") as gw:
        forwarded = gw.forward(TOKENS["owner-A"], list(C16_REQUESTS))
        ok = record("c16.forward", forwarded, ReasonCode.OK)
        if not ok:
            return steps, False, gw.audit.audit_root
        proposal = Orchestrator().compose(forwarded.data)

        # LIVE-P97: a proposal that carries a ledger value is refused and stored nowhere.
        gw.register_confidential("owner-B", "L3_PRIVATE", C16_LEDGER_VALUE)
        leaked = json.loads(json.dumps(proposal))
        leaked["ir"]["process"]["name"] = f"notice {C16_LEDGER_VALUE}"
        ok = record("c16.ledger_match", gw.submit(proposer, leaked), ReasonCode.NO_WRITE_DOWN,
                    proposals=len(gw._proposals)) and not gw._proposals

        submitted = gw.submit(proposer, proposal)
        ok = record("c16.submit", submitted, ReasonCode.OK) and ok
        if submitted.reason is not ReasonCode.OK:
            return steps, False, gw.audit.audit_root
        review = submitted.data
        ir_hash = review["ir_hash"]
        for lane in C16_LANES:
            confirmed = gw.confirm(TOKENS[f"owner-{lane}"], ir_hash, lane,
                                   *c16_confirmation(review, lane, keys[f"owner-{lane}"]))
            ok = record(f"c16.confirm_{lane}", confirmed, ReasonCode.OK) and ok

    # LIVE-P98: a new instance on the same path, run and core restores the confirmations.
    with c16_gateway(work, state, session="second") as again:
        restored = sorted(again._proposals[ir_hash].confirmations) if ir_hash in again._proposals else []
        ok = ok and restored == list(C16_LANES)
        # LIVE-P95: the proposer still cannot release or execute after the reload.
        ok = record("c16.proposer_release", again.release(proposer, ir_hash),
                    ReasonCode.ORCHESTRATOR_NO_EXEC) and ok
        ok = record("c16.proposer_payment",
                    again.call(proposer, "gw.payment.create", transition_id="PAY", args=C16_PAY,
                               idempotency_key="demo-c16-pay"),
                    ReasonCode.ORCHESTRATOR_NO_EXEC) and ok
        ok = record("c16.reload_release", again.release(TOKENS["owner-B"], ir_hash), ReasonCode.OK,
                    restored_lanes=restored, ir_loaded=again.ir_hash == ir_hash) and ok
        ok = ok and again.ir_hash == ir_hash
        connectors = again.connectors
        effects = {"payment": connectors.payment.count, "message": connectors.message.count}
        steps[-1]["effects"] = effects
        ok = ok and effects == {"payment": 0, "message": 0}
        return steps, ok, again.audit.audit_root


def run_scenario(scenario: str, *, confirm_state: Path | None = None) -> dict:
    if scenario == C16:
        return run_c16(confirm_state)
    return run_x1() if scenario == "X1" else run_official(scenario)


def print_text(result: dict) -> None:
    scenario = result["scenario"]
    for step in result["steps"]:
        details = {key: value for key, value in step.items()
                   if key not in ("step_id", "decision", "reason_code")}
        suffix = " " + json.dumps(details, ensure_ascii=False, sort_keys=True) if details else ""
        print(f"[{scenario}] {step['step_id']} {step['decision']}/{step['reason_code']}{suffix}")
    if "audit_root" in result:
        status = {True: " (matches q94)", False: " (differs from q94)"}.get(
            result.get("audit_root_matches_q94"), "")
        print(f"[{scenario}] audit_root: {result['audit_root']}{status}")
    if "flow_audit_root" in result:
        print(f"[{scenario}] flow_audit_root: {result['flow_audit_root']}")
    if "confirm_state" in result:
        print(f"[{scenario}] confirm_state: {json.dumps(result['confirm_state'], sort_keys=True)}")
    print(f"[{scenario}] result_hash: {result['result_hash']}")
    if "verified" in result:
        status = "match" if result["verified"] else "mismatch"
        print(f"[{scenario}] verify: {status}")


def write_traces(results: list[dict]) -> None:
    directory = ROOT.parent / "demo" / "traces"
    directory.mkdir(parents=True, exist_ok=True)
    for result in results:
        scenario = result["scenario"]
        trace = {
            "scenario": scenario,
            "seed": DEMO_SEED,
            "run": {
                "pass": result["pass"],
                "audit_root": result["audit_root"],
                "steps_auto": result["steps_auto"],
                "steps_held": result["steps_held"],
            },
            "trace": {"result_hash": result["result_hash"]},
        }
        (directory / f"{scenario.lower()}.json").write_text(
            json.dumps(trace, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", choices=(*SCENARIOS, C16, "all"), default="all")
    parser.add_argument("--confirm-state-dir", type=Path,
                        help="C16 only: new directory that keeps the confirm state after the run")
    parser.add_argument("--verify", action="store_true", help="Compare two fresh runs of each scenario")
    parser.add_argument("--json", action="store_true", help="Emit a single JSON document")
    parser.add_argument("--write-traces", action="store_true",
                        help="Write seed-42 traces for the selected scenarios to demo/traces")
    options = parser.parse_args()
    if options.confirm_state_dir is not None and options.scenario != C16:
        parser.error("--confirm-state-dir requires --scenario C16")
    if options.scenario == C16 and options.write_traces:
        parser.error("--scenario C16 does not write traces")
    if options.confirm_state_dir is not None and options.verify:
        parser.error("--confirm-state-dir keeps one run; omit --verify")

    # The CLI owns this process. Remove inherited gateway configuration before
    # constructing any gateway or loading connection tokens.
    for name in tuple(os.environ):
        if name.startswith("GATEWAY_") or name == "DEMO_MODE":
            del os.environ[name]
    os.environ.update(DEMO_MODE="1", GATEWAY_CONNECTION_TOKEN=json.dumps(TOKENS))

    scenarios = SCENARIOS if options.scenario == "all" else (options.scenario,)
    results = []
    for scenario in scenarios:
        result = run_scenario(scenario, confirm_state=options.confirm_state_dir)
        if options.verify:
            repeated = run_scenario(scenario)
            result["verified"] = all(result.get(field) == repeated.get(field)
                                     for field in ("result_hash", "audit_root", "flow_audit_root"))
            result["pass"] = result["pass"] and repeated["pass"] and result["verified"]
        results.append(result)
    passed = all(result["pass"] for result in results)

    if options.write_traces and passed:
        write_traces(results)
    if options.json:
        print(json.dumps({"pass": passed, "scenarios": results}, ensure_ascii=False))
    else:
        for result in results:
            print_text(result)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
