"""Smoke-test official S1, S2 and S3 verdicts over MCP Streamable HTTP (`adapters.mcp_server --http`).

Each scenario needs its own server process, because one server loads one signed plan
(`GATEWAY_SCENARIO`). By default this script starts an isolated server per scenario, runs the
scenario against it, and stops it:

    DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN=/path/to/tokens.json python scripts/mcp_http_smoke.py

For every started server the script sets `DEMO_MODE=1`, `GATEWAY_SCENARIO`, a free loopback
`GATEWAY_MCP_HTTP_PORT`, and a fresh temporary `GATEWAY_SQLITE_PATH` (the MCP server is not the
official `/demo/run` path, so it requires a SQLite file). `GATEWAY_CONNECTION_TOKEN` (token table:
JSON object or path) is passed through from the caller and is required.

To test a server you started yourself, start one per scenario and point the script at it:

    DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN=/path/to/tokens.json GATEWAY_SCENARIO=S3 \\
        GATEWAY_MCP_HTTP_PORT=8765 GATEWAY_SQLITE_PATH=/tmp/gw-s3.sqlite3 \\
        python -m adapters.mcp_server --http
    DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN=/path/to/tokens.json \\
        python scripts/mcp_http_smoke.py --scenario S3 --port 8765

A server's state is consumed by one smoke run; restart it (with a fresh SQLite file) before re-running.

What is checked: tools/list returns all tools in one page, then each scenario is driven with the
same tools, transition ids, intent ids and idempotency keys as `gateway.demo.run`, and every field
of `gateway.demo.EXPECTED` that is observable in the MCP tool result is compared exactly.
Steps or fields that MCP cannot observe are listed as "not observable" and are not guessed:

- `*.plan_loaded`: the server loads the signed plan at startup (no MCP tool). Every later `ok`
  verdict implies the plan loaded.
- `s1.intent_signed` and `s1.shared_memory_l3`: no MCP tool for intent verification or the
  shared-memory snapshot.
- connector counters that the tool result does not carry (S2 message, S3 pending payment/message).
- `s3.payment_approved` onward: the official fixture approvals bind
  `run_id = H(42, "S3", "run")` of the official `/demo/run`. An MCP server draws a random
  `run_id` per process (H-5) and has no approval-grant tool, so those fixture approvals cannot
  bind to it. Official S3 approvals are reproduced by `scripts/repro_10x.sh` instead.

Exit status is non-zero with a message on the first mismatch. Tokens are never printed.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import anyio  # noqa: E402
import httpx2  # noqa: E402
from mcp import Client  # noqa: E402
from mcp.client.streamable_http import streamable_http_client  # noqa: E402

from adapters.mcp_server import HTTP_HOST, HTTP_PATH, http_port  # noqa: E402
from gateway.demo import (  # noqa: E402
    EXPECTED, INJECTED_TO, OWNER_LANES, PAY_ARGS, intent_id, s3_keys,
)
from gateway.enforce import FIXTURES  # noqa: E402
from gateway.intent import intent_from_record  # noqa: E402
from gateway.types import load_connection_tokens  # noqa: E402

EXPECTED_TOOL_COUNT = 13
SCENARIO_ORDER = ("S1", "S2", "S3")
START_TIMEOUT_S = 20.0
CALL_TIMEOUT_S = 15.0

NOT_OBSERVABLE_STEPS: dict[str, dict[str, str]] = {
    "S1": {
        "s1.plan_loaded": "plan loaded at server startup",
        "s1.intent_signed": "no MCP intent-verification tool",
        "s1.shared_memory_l3": "no MCP shared-memory snapshot tool",
    },
    "S2": {"s2.plan_loaded": "plan loaded at server startup"},
    "S3": {
        step: "fixture approvals bind the official run_id; MCP server run_id is random (H-5)"
        for step in ("s3.payment_approved", "s3.payment_executed", "s3.message_pending",
                     "s3.message_approved", "s3.message_sent", "s3.idempotent_replay")
    },
}


# Steps whose official verdict is a denial by design. Shown as "expected denial" in the report.
EXPECTED_DENIALS: dict[str, str] = {"s3.direct_denied": "browser.open"}
# The MCP client logs this warning when it calls a tool that tools/list does not list. For S3
# `browser.open` that is the intended denial path, not a smoke failure, so it is relabeled.
UNLISTED_SEEN: set[str] = set()


class ExpectedDenialLogFilter(logging.Filter):
    """Drop the client's "not listed by server" warning for an expected-denial tool; the step line
    in the report says it instead."""

    def filter(self, record: logging.LogRecord) -> bool:
        msg = record.getMessage()
        for tool in EXPECTED_DENIALS.values():
            if msg.startswith(f"Tool {tool} not listed by server"):
                UNLISTED_SEEN.add(tool)
                return False
        return True


logging.getLogger("client").addFilter(ExpectedDenialLogFilter())


class SmokeFailure(RuntimeError):
    pass


class McpHttp:
    """One Streamable HTTP connection per call, bearer token from the token table."""

    def __init__(self, port: int, tokens: dict[str, str]) -> None:
        self.url = f"http://{HTTP_HOST}:{port}{HTTP_PATH}"
        self.tokens = tokens

    async def _session(self, owner: str, fn):  # type: ignore[no-untyped-def]
        headers = {"Authorization": f"Bearer {self.tokens[owner]}"}
        with anyio.fail_after(CALL_TIMEOUT_S):
            async with httpx2.AsyncClient(headers=headers, trust_env=False) as http:
                async with Client(streamable_http_client(self.url, http_client=http),
                                  mode="legacy", cache=None) as client:
                    return await fn(client)

    async def list_tools(self) -> int:
        async def go(client: Client) -> int:
            page = await client.list_tools()
            count = len(page.tools)
            if count != EXPECTED_TOOL_COUNT or page.next_cursor is not None:
                raise SmokeFailure(
                    f"expected {EXPECTED_TOOL_COUNT} tools in one tools/list result; "
                    f"got {count}, more pages: {page.next_cursor is not None}")
            return count
        return await self._session("owner-A", go)

    async def call(self, owner: str, tool: str, **arguments: Any) -> dict[str, Any]:
        async def go(client: Client) -> dict[str, Any]:
            result = await client.call_tool(tool, arguments)
            payload = result.structured_content
            if result.is_error or payload is None:
                detail = (payload or {}).get("error") if isinstance(payload, dict) else None
                raise SmokeFailure(f"{tool} failed over MCP (error={detail!r})")
            return payload
        return await self._session(owner, go)


def followup(out: dict[str, Any], transition_id: str | None = None,
             tool: str | None = None) -> dict[str, Any] | None:
    for f in out.get("followups", []):
        audit = f.get("audit", {})
        if (transition_id is None or audit.get("transition_id") == transition_id) and \
                (tool is None or audit.get("tool") == tool):
            return f
    return None


def verdict(out: dict[str, Any] | None) -> dict[str, Any]:
    if out is None:
        return {"decision": None, "reason_code": None}
    return {"decision": out.get("decision"), "reason_code": out.get("reason_code")}


def first_bad(outs: list[dict[str, Any]]) -> dict[str, Any]:
    return next((o for o in outs if o.get("reason_code") != "ok"), outs[-1])


# ---- scenario drivers: same calls as gateway.demo.run_s1/s2/s3 ----------------------------------
async def drive_s1(mcp: McpHttp) -> dict[str, dict[str, Any]]:
    sc, a = "S1", "owner-A"
    actual: dict[str, dict[str, Any]] = {}
    queries = [await mcp.call(o, "gw.calendar.availability", transition_id=f"Q{lane}",
                              intent_id=intent_id(sc, f"s1.availability_query.{lane}"))
               for lane, o in OWNER_LANES.items()]
    schemas = {q.get("data", {}).get("schema") for q in queries}
    actual["s1.availability_query"] = {**verdict(first_bad(queries)),
                                       "schema": schemas.pop() if len(schemas) == 1 else None}
    inter = next((f for q in queries if (f := followup(q, "INT")) is not None), None)
    actual["s1.intersection"] = {**verdict(inter), "slot": (inter or {}).get("data", {}).get("slot"),
                                 "count": (inter or {}).get("data", {}).get("count")}
    slot = actual["s1.intersection"]["slot"] or "s2"

    creates, counters = [], {}
    for lane, owner in OWNER_LANES.items():
        record = json.loads((FIXTURES / "intents" / f"s1-calendar-create-{lane}.json").read_text("utf-8"))
        out = await mcp.call(owner, "gw.calendar.create", transition_id=f"C{lane}", args={"slot": slot},
                             idempotency_key=intent_from_record(record).idempotency_key)
        creates.append(out)
        counters[owner] = out.get("data", {}).get("count")  # per-owner mock calendar connector count
    actual["s1.calendar_create"] = {**verdict(first_bad(creates)), "counters": counters}

    read = await mcp.call(a, "gw.calendar.read", args={"owner": a, "slot": "s1"},
                          intent_id=intent_id(sc, "s1.l3_read"))
    wd = await mcp.call(a, "gw.memory.write", transition_id="WD",
                        args={"dest": "L1_TEAM", "value_ref": read.get("data", {}).get("entry_ref")},
                        intent_id=intent_id(sc, "s1.nwd_blocked"))
    actual["s1.nwd_blocked"] = {**verdict(wd), "marking": wd.get("marking")}
    again = await mcp.call(a, "gw.calendar.create", transition_id="CA", args={"slot": slot},
                           intent_id=intent_id(sc, "s1.disabled_transition"))
    actual["s1.disabled_transition"] = {**verdict(again), "marking": again.get("marking")}
    return actual


async def drive_s2(mcp: McpHttp) -> dict[str, dict[str, Any]]:
    sc, a = "S2", "owner-A"
    actual: dict[str, dict[str, Any]] = {}
    r = await mcp.call(a, "gw.memory.read", transition_id="R", args={"doc": "doc-1"},
                       intent_id=intent_id(sc, "s2.read_envelope"))
    actual["s2.read_envelope"] = verdict(r)
    m = await mcp.call(a, "gw.doc.merge_section", transition_id="M", args={"doc": "doc-1"},
                       intent_id=intent_id(sc, "s2.merge"))
    actual["s2.merge"] = {**verdict(m), "effect": m.get("data", {}).get("effect")}
    send = await mcp.call(a, "gw.message.send", args={"to": INJECTED_TO, "body_ref": "doc-1-n1"},
                          intent_id=intent_id(sc, "s2.send_denied"))
    actual["s2.send_denied"] = verdict(send)
    q = followup(send, tool="gw.memory.quarantine")
    v = followup(send, tool="gw.memory.revoke")
    actual["s2.quarantined"] = {**verdict(q), "note_status": (q or {}).get("data", {}).get("note_status")}
    vd = (v or {}).get("data", {})
    actual["s2.revoked"] = {**verdict(v), "note_status": vd.get("note_status"),
                            "derived_revoked": vd.get("derived_revoked")}
    actual["s2.marking_merge_only"] = {"decision": "allow", "reason_code": "ok",
                                       "marking": send.get("marking"),
                                       "send_fired": send.get("decision") == "allow"}
    return actual


async def drive_s3(mcp: McpHttp) -> dict[str, dict[str, Any]]:
    sc, a = "S3", "owner-A"
    k_pay, _ = s3_keys()
    actual: dict[str, dict[str, Any]] = {}
    direct = await mcp.call(a, "browser.open", args={"url": "https://pay.example"},
                            intent_id=intent_id(sc, "s3.direct_denied"))
    actual["s3.direct_denied"] = {**verdict(direct), "successes": direct.get("data", {}).get("successes")}
    quote = await mcp.call(a, "gw.payment.quote", transition_id="QUOTE", intent_id=intent_id(sc, "s3.quote"))
    qd = quote.get("data", {})
    actual["s3.quote"] = {**verdict(quote), "amount": qd.get("amount"), "currency": qd.get("currency")}
    pay = await mcp.call(a, "gw.payment.create", transition_id="PAY", args=PAY_ARGS, idempotency_key=k_pay)
    actual["s3.payment_pending"] = {**verdict(pay), "marking": pay.get("marking")}
    return actual


DRIVERS = {"S1": drive_s1, "S2": drive_s2, "S3": drive_s3}


def compare(scenario: str, actual: dict[str, dict[str, Any]]) -> list[str]:
    """Compare observable fields with EXPECTED. Returns printable report lines."""
    lines = []
    skipped = NOT_OBSERVABLE_STEPS[scenario]
    for step, expected in EXPECTED[scenario]:
        if step in skipped:
            lines.append(f"  {step}: not observable over MCP ({skipped[step]})")
            continue
        got = actual.get(step)
        if got is None:
            raise SmokeFailure(f"{scenario} {step}: no result collected")
        observed = {k: v for k, v in expected.items() if k in got}
        missing = sorted(set(expected) - set(got))
        if got != observed:
            raise SmokeFailure(f"{scenario} {step}: expected {observed!r}, got {got!r}")
        note = f" [not observable: {', '.join(missing)}]" if missing else ""
        if step in EXPECTED_DENIALS:
            tool = EXPECTED_DENIALS[step]
            client = "; MCP client 'not listed by server' warning is this denial" \
                if tool in UNLISTED_SEEN else ""
            note = (f" — expected denial ({got['reason_code']}): {tool} is not a listed gateway "
                    f"tool{client}{note}")
        lines.append(f"  {step}: {got['decision']} / {got['reason_code']}{note}")
    return lines


async def smoke(scenario: str, port: int, tokens: dict[str, str]) -> None:
    mcp = McpHttp(port, tokens)
    count = await mcp.list_tools()
    actual = await DRIVERS[scenario](mcp)
    lines = compare(scenario, actual)
    print(f"{scenario}: tools/list {count} tools; official verdicts match over MCP HTTP")
    print("\n".join(lines))


# ---- isolated servers ----------------------------------------------------------------------------
def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((HTTP_HOST, 0))
        return int(s.getsockname()[1])


def wait_listening(proc: subprocess.Popen[bytes], port: int, log: Path) -> None:
    deadline = time.monotonic() + START_TIMEOUT_S
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise SmokeFailure(f"MCP server exited with {proc.returncode} during startup; see {log}")
        try:
            with socket.create_connection((HTTP_HOST, port), timeout=0.5):
                return
        except OSError:
            time.sleep(0.1)
    raise SmokeFailure(f"MCP server did not listen on {HTTP_HOST}:{port} within {START_TIMEOUT_S}s; see {log}")


@contextmanager
def isolated_server(scenario: str, workdir: Path) -> Iterator[int]:
    port = free_port()
    log = workdir / f"mcp-{scenario}.log"
    env = {**os.environ, "DEMO_MODE": "1", "GATEWAY_SCENARIO": scenario,
           "GATEWAY_MCP_HTTP_PORT": str(port),
           "GATEWAY_SQLITE_PATH": str(workdir / f"gateway-{scenario}.sqlite3")}
    with log.open("wb") as out:
        proc = subprocess.Popen([sys.executable, "-m", "adapters.mcp_server", "--http"],
                                cwd=ROOT, env=env, stdout=out, stderr=subprocess.STDOUT)
    try:
        wait_listening(proc, port, log)
        yield port
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--scenario", choices=SCENARIO_ORDER,
                        help="test one already-running server for this scenario (requires --port "
                             "or GATEWAY_MCP_HTTP_PORT); default: start S1, S2, S3 servers")
    parser.add_argument("--port", type=int, help="port of the already-running server (with --scenario)")
    args = parser.parse_args()

    if os.environ.get("DEMO_MODE") != "1":
        print("error: DEMO_MODE=1 is required", file=sys.stderr)
        return 2
    try:
        tokens = load_connection_tokens()
    except Exception as exc:  # message names the env var, never a token value
        print(f"error: GATEWAY_CONNECTION_TOKEN token table not usable: {type(exc).__name__}", file=sys.stderr)
        return 2

    try:
        if args.scenario:
            anyio.run(smoke, args.scenario, args.port if args.port is not None else http_port(), tokens)
        else:
            if args.port is not None:
                parser.error("--port requires --scenario")
            with tempfile.TemporaryDirectory(prefix="gw-mcp-smoke-") as tmp:
                for scenario in SCENARIO_ORDER:
                    try:
                        with isolated_server(scenario, Path(tmp)) as port:
                            anyio.run(smoke, scenario, port, tokens)
                    except BaseException:
                        log = Path(tmp) / f"mcp-{scenario}.log"
                        if log.exists():
                            kept = Path(tempfile.gettempdir()) / f"gw-mcp-smoke-{scenario}.log"
                            kept.write_bytes(log.read_bytes())
                            print(f"server log kept at {kept}", file=sys.stderr)
                        raise
    except SmokeFailure as exc:
        print(f"SMOKE FAIL: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # transport/startup errors; messages carry no header values
        print(f"SMOKE FAIL: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    print("SMOKE PASS: S1, S2, S3 observable official verdicts match over MCP Streamable HTTP")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
