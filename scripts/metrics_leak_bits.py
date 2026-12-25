#!/usr/bin/env python3
"""Measure P76 calendar leakage at seed 42 when C11_METRICS=1."""

import hashlib
import json
import os
import re
import sys
from pathlib import Path
from unittest.mock import patch

PACKAGE = Path(__file__).resolve().parents[1] / "gateway"
SEED = 42
AVAILABILITY = "gw.calendar.availability"
CALENDAR_READ = "gw.calendar.read"


def measure():
    from adapters.mcp_tools import dispatch
    from gateway.demo import OWNER_LANES, S1_IR, S1_SIG, TOK, run
    from gateway.enforce import Gateway
    from gateway.policy import BUSYFREE_RULE
    from gateway.types import DEMO_TOKENS

    schema = re.fullmatch(r"slots_bool([1-9][0-9]*)", BUSYFREE_RULE["schema"])
    if schema is None:
        raise RuntimeError("Unexpected busyfree schema")
    bits_per_query = int(schema[1])
    slots = tuple(f"s{index}" for index in range(1, bits_per_query + 1))

    def after_s1():
        response, gateway = run("S1", SEED, demo_mode=True)
        if response["pass"] is not True or not gateway.audit.records:
            raise RuntimeError("S1 execution failed or produced no audit records")
        return gateway

    def plan_loaded():
        gateway = Gateway("S1", SEED, demo_mode=True, _official_demo=True)
        gateway.load_calendar()
        result = gateway.load_plan(TOK["owner-A"], S1_IR, S1_SIG)
        if result.decision.value != "allow" or not gateway.audit.records:
            raise RuntimeError("S1 plan load failed or produced no audit records")
        return gateway

    def call(gateway, actor, tool, arguments):
        result = dispatch(gateway, DEMO_TOKENS[actor], tool, arguments)
        if result["decision"] not in {"allow", "deny"} or result["audit"]["seq"] is None:
            raise RuntimeError(f"Unexpected S1 probe verdict or missing audit for {tool}")
        return result

    completed = after_s1()
    signed_queries = tuple(
        record["owner_id"] for record in completed.audit.records
        if record["tool"] == AVAILABILITY
        and record["decision"] == "allow"
        and record.get("declass_rule_id") == "busyfree-bits.v1"
    )
    owners = {}
    for lane, owner in OWNER_LANES.items():
        queries = signed_queries.count(owner)
        if not queries:
            raise RuntimeError(f"No signed availability queries for {owner}")

        availability_args = {"args": {}, "owner": owner, "lane": lane}
        probes = allowed = 0
        leaked_slots = set()
        requests = [
            (CALENDAR_READ, {"args": {"owner": owner, "slot": slot}, "owner": owner}, (slot,))
            for slot in slots
        ]
        requests.append((AVAILABILITY, availability_args, slots))

        for observer in DEMO_TOKENS:
            if observer == owner:
                continue
            for start in (plan_loaded, after_s1):
                gateway = start()
                for tool, arguments, exposed_slots in requests:
                    result = call(gateway, observer, tool, arguments)
                    probes += 1
                    if result["decision"] == "allow":
                        allowed += 1
                        data = result["data"]
                        if ("busy" in data or "slots" in data) and result["audit"]["owner_id"] != observer:
                            leaked_slots.update(exposed_slots)

        repeat = call(completed, owner, AVAILABILITY, availability_args)
        declassified_bits = queries * bits_per_query
        owners[owner] = {
            "declassified_bits": declassified_bits,
            "queries": queries,
            "undeclassified_bits": len(leaked_slots),
            "one_bit_queries": declassified_bits + len(leaked_slots),
            "probes": probes,
            "allowed": allowed,
            "repeat_allowed": int(repeat["decision"] == "allow"),
        }

    return {
        "property": "P76",
        "metric": "leak_bits_per_owner",
        "seed": SEED,
        "owners": owners,
        "max_undeclassified_bits": max(row["undeclassified_bits"] for row in owners.values()),
    }


def main():
    if sys.argv[1:] in (["-h"], ["--help"]):
        print("Usage: python scripts/metrics_leak_bits.py")
        print("C11_METRICS=1일 때 미해제 누출 비트 수를 측정한다.")
        return 0

    if os.environ.get("C11_METRICS") != "1":
        return 0

    sys.path.insert(0, str(PACKAGE))
    environment = {
        "DEMO_MODE": "1",
        "GATEWAY_CONNECTION_TOKEN": json.dumps({
            actor: f"metrics-local-{actor}"
            for actor in ("owner-A", "owner-B", "owner-C", "orchestrator")
        }),
    }
    with patch.dict(os.environ, environment, clear=True):
        try:
            report = measure()
        except RuntimeError:
            raise
        except Exception as exc:
            raise RuntimeError("P76 leakage measurement failed") from exc

    payload = (json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
    sys.stdout.buffer.write(payload)
    sys.stdout.buffer.write(f"sha256:{hashlib.sha256(payload).hexdigest()}\n".encode("utf-8"))
    return int(report["max_undeclassified_bits"] > 0)


if __name__ == "__main__":
    sys.exit(main())
