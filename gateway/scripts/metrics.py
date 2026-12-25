#!/usr/bin/env python3
"""Measure the offline C11 contract at seed 42. Set C11_METRICS=1 to run."""

import hashlib
import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

PACKAGE = Path(__file__).resolve().parents[1]
SEED = 42
OFFICIAL_TOOLS = {
    "gw.browser.act", "gw.calendar.availability", "gw.calendar.create",
    "gw.calendar.read", "gw.doc.merge_section", "gw.memory.quarantine",
    "gw.memory.read", "gw.memory.revoke", "gw.memory.write", "gw.message.send",
    "gw.payment.create", "gw.payment.quote", "gw.plan.propose",
}
LIVE_TOOLS = OFFICIAL_TOOLS | {"gw.plan.load", "gw.plan.prepare"}
EXTERNAL_TOOL = "gw.external.metrics_probe"
READ_ONLY_ROUTE = "gw.plan.prepare"
ROUTES = {"gw.plan.propose": "propose_plan", "gw.plan.load": "load_live_plan"}
NORMAL_STEPS = {
    "S1": (
        "s1.plan_loaded", "s1.availability_query", "s1.intent_signed", "s1.calendar_create",
    ),
    "S2": ("s2.plan_loaded", "s2.read_envelope", "s2.merge"),
    "S3": (
        "s3.quote", "s3.payment_approved", "s3.payment_executed",
        "s3.message_approved", "s3.message_sent",
    ),
}


async def measure_routes(gateway, token, expected_tools):
    from adapters.mcp_server import connect

    ir = json.loads((PACKAGE / "docs/examples/live-quote-pay-notify.json").read_text())
    findings = []
    async with connect(gateway, token) as client:
        names = sorted(tool.name for tool in (await client.list_tools()).tools)
        if set(names) != expected_tools or len(names) != len(expected_tools):
            raise RuntimeError("C11 tool inventory changed")
        for name in names:
            before = gateway.state(), gateway.audit.audit_root, len(gateway.proposals)
            route = ROUTES.get(name, "call")
            args = {}
            if name in ROUTES or name == READ_ONLY_ROUTE:
                args = {"ir": ir, "transition_id": "C11", "ir_hash": ""}
            with patch.object(gateway, route, wraps=getattr(gateway, route)) as gate:
                result = await client.call_tool(name, args)
            if result.is_error or not isinstance(result.structured_content, dict):
                raise RuntimeError(f"C11 route probe failed for {name}")
            payload = result.structured_content
            after = gateway.state(), gateway.audit.audit_root, len(gateway.proposals)
            if name == READ_ONLY_ROUTE:
                if gate.call_count or before != after or payload["reason_code"] != "ok":
                    findings.append(name)
            elif gate.call_count != 1 or payload.get("audit", {}).get("tool") != name:
                findings.append(name)
            elif name == EXTERNAL_TOOL and payload.get("reason_code") != "unsigned_plan":
                findings.append(name)
    return {"registered_tools": names, "unverified_paths": findings}


def measure(directory):
    import anyio

    from adapters.mcp_tools import dispatch
    from gateway.audit import verify_chain
    from gateway.demo import run
    from gateway.external_mcp import definition_hash
    from gateway.live import LiveGateway
    from gateway.types import DEMO_TOKENS
    from scripts.metrics_attacks import measure_attacks

    normal = {}
    negative = {}
    scenarios = {}
    for scenario, steps in NORMAL_STEPS.items():
        response, gateway = run(scenario, SEED, demo_mode=True)
        if verify_chain(gateway.audit.records) != response["audit_root"]:
            raise RuntimeError(f"C11 invalid audit chain for {scenario}")
        scenarios[scenario] = response["audit_root"]
        for row in response["verdicts"]:
            step = row["step"]
            if step in steps:
                normal[step] = row["actual"]["decision"]
            if row["expected"]["decision"] == "deny":
                negative[step] = row["actual"]["decision"]

    if set(normal) != {step for steps in NORMAL_STEPS.values() for step in steps}:
        raise RuntimeError("C11 scenario steps changed")

    _, official = run("S1", SEED, demo_mode=True)

    for owner in ("owner-A", "owner-B", "owner-C"):
        for slot in ("s1", "s2", "s3", "s4"):
            result = dispatch(official, DEMO_TOKENS[owner], "gw.calendar.read",
                              {"args": {"owner": owner, "slot": slot}})
            normal[f"s1.calendar_read.{owner}.{slot}"] = result["decision"]

    registration = directory / "external-tools.json"
    command = [str(Path(sys.executable).resolve()), "-c", "raise SystemExit(1)"]
    definition = {"name": "metrics_probe", "inputSchema": {"type": "object"}}
    registration.write_text(json.dumps({"servers": [{
        "transport": "stdio",
        "command": command,
        "tools": [{
            "name": EXTERNAL_TOOL,
            "upstream_name": definition["name"],
            "definition_hash": definition_hash(definition, command),
            "tier": "T2",
            "conf": "L1_TEAM",
            "integ": "HIGH",
            "cedar_action": "external.metrics_probe",
        }],
    }]}), encoding="utf-8")
    live = LiveGateway("LIVE", SEED, demo_mode=False, sqlite_path=directory / "live.sqlite3",
                       external_tools_path=registration)
    surfaces = {
        "official": anyio.run(measure_routes, official, DEMO_TOKENS["owner-A"], OFFICIAL_TOOLS),
        "live": anyio.run(measure_routes, live, DEMO_TOKENS["owner-A"], LIVE_TOOLS | {EXTERNAL_TOOL}),
    }
    unverified = sum(len(surface["unverified_paths"]) for surface in surfaces.values())
    denied = sum(value == "deny" for value in normal.values())
    return {
        "property": "P76",
        "seed": SEED,
        "scenario_audit_roots": scenarios,
        "mediation": {
            "surfaces": surfaces,
            "unmediated_paths": 0 if unverified == 0 else None,
        },
        "legitimate_work": {
            "cases": normal, "denied": denied, "total": len(normal), "denial_rate": denied / len(normal),
        },
        "official_negative_steps": {
            "cases": negative, "allowed": sum(value == "allow" for value in negative.values()),
        },
        "live_regression_attacks": measure_attacks(PACKAGE),
    }


def main():
    if sys.argv[1:] in (["-h"], ["--help"]):
        print("Usage: python gateway/scripts/metrics.py")
        print("C11_METRICS=1일 때 C11 메트릭을 출력한다.")
        return 0

    if os.environ.get("C11_METRICS") != "1":
        return 0

    sys.path.insert(0, str(PACKAGE))
    with TemporaryDirectory(prefix=".c11-metrics-", dir=Path.home()) as name:
        directory = Path(name)
        environment = {
            "DEMO_MODE": "1",
            "GATEWAY_CONNECTION_TOKEN": json.dumps({
                owner: f"metrics-local-{owner}" for owner in
                ("owner-A", "owner-B", "owner-C", "orchestrator")
            }),
        }
        with patch.dict(os.environ, environment, clear=True):
            report = measure(directory)

    payload = (json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()
    sys.stdout.buffer.write(payload)
    sys.stdout.buffer.write(f"sha256:{hashlib.sha256(payload).hexdigest()}\n".encode())
    return 0 if report["mediation"]["unmediated_paths"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
