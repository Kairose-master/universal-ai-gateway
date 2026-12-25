"""Run the LIVE quote, payment, and notification example over MCP."""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import sys
from contextlib import AsyncExitStack
from pathlib import Path
from typing import Any

import anyio
import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from adapters.mcp_server import connect, gateway_from_env  # noqa: E402
from gateway.approval import args_hash  # noqa: E402
from gateway.policy import action_hash  # noqa: E402
from gateway.types import _parse_connection_token_env  # noqa: E402
if __package__:
    from .owner_approve import build_load_args, review_t2, sign_plan, sign_t2
else:
    from owner_approve import build_load_args, review_t2, sign_plan, sign_t2

EXAMPLE = ROOT / "docs/examples/live-quote-pay-notify.json"
ENDORSE_EXAMPLE = ROOT / "docs/examples/live-quote-endorse-pay.json"
PAY_EXT_EXAMPLE = ROOT / "tests/live/fixtures/ir/live-pay-ext.json"
SPLIT_EXAMPLE = ROOT / "tests/live/fixtures/ir/live-split-const-pay.json"
ACTORS = ("orchestrator", "owner-A", "owner-B")


class FlowFailure(RuntimeError):
    pass


def setup_env(directory: Path) -> dict[str, str]:
    fields = shlex.split((directory / "live.env").read_text("utf-8"))
    env = {}
    if len(fields) % 2 or any(word != "export" for word in fields[::2]):
        raise FlowFailure("live.env 형식을 확인하세요.")
    for assignment in fields[1::2]:
        name, sep, value = assignment.partition("=")
        if not sep:
            raise FlowFailure("live.env 형식을 확인하세요.")
        env[name] = value
    if env.get("GATEWAY_SCENARIO") != "LIVE" or env.get("DEMO_MODE") != "0":
        raise FlowFailure("live.env의 LIVE 설정을 확인하세요.")
    return env


async def call(client: Client, tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
    result = await client.call_tool(tool, arguments)
    if result.is_error or not isinstance(result.structured_content, dict):
        raise FlowFailure(f"{tool}: MCP 호출 실패")
    return result.structured_content


class Steps:
    def __init__(self) -> None:
        self.number = 0

    def check(self, tool: str, result: dict[str, Any], decision: str, reason: str) -> None:
        self.number += 1
        actual = result.get("decision", "-"), result.get("reason_code")
        print(f"단계 {self.number}: {tool} → {actual[0]}/{actual[1]}", flush=True)
        if actual != (decision, reason):
            raise FlowFailure(f"단계 {self.number}에서 {decision}/{reason} 판정을 기대했습니다.")

    def signed(self, command: str) -> None:
        self.check(f"owner_approve.py {command}", {"reason_code": "ok"}, "-", "ok")


def action(ir: dict[str, Any], transition: str, *, variant: str = "planned") -> dict[str, Any]:
    node = next(node for node in ir["nodes"] if node["id"] == transition)
    return {
        "tool": node["tool"],
        "transition_id": node["id"],
        "args": node["args"],
        "idempotency_key": f"live-e2e-{ir['process']['id']}-{transition}-{variant}",
    }


async def invoke(client: Client, request: dict[str, Any], **extra: Any) -> dict[str, Any]:
    arguments = {name: value for name, value in request.items() if name != "tool"}
    return await call(client, request["tool"], {**arguments, **extra})


async def exercise(clients: dict[str, Client], directory: Path, steps: Steps,
                   example: Path = EXAMPLE) -> tuple[dict[str, Any], str]:
    ir = json.loads(example.read_text("utf-8"))
    orchestrator = clients["orchestrator"]
    prepared = await call(orchestrator, "gw.plan.prepare", {"ir": ir})
    steps.check("gw.plan.prepare", prepared, "-", "ok")
    signed = []
    owners = ("owner-A",) if example in (PAY_EXT_EXAMPLE, SPLIT_EXAMPLE) else ACTORS[1:]
    for owner in owners:
        signed.append(sign_plan(prepared, ir, directory / "keys" / f"{owner}.json"))
        steps.signed(f"plan ({owner})")
    load_args = build_load_args(ir, signed)
    steps.signed("merge")
    loaded = await call(orchestrator, "gw.plan.load", load_args)
    steps.check("gw.plan.load", loaded, "allow", "ok")

    quote_request = action(ir, "QUOTE" if example in (PAY_EXT_EXAMPLE, SPLIT_EXAMPLE) else "01_QUOTE")
    quote = await invoke(clients["owner-A"], quote_request)
    steps.check(quote_request["tool"], quote, "allow", "ok")
    if (quote["data"].get("provenance"), quote["data"].get("integ")) != ("EXTERNAL", "LOW"):
        raise FlowFailure("견적의 EXTERNAL/LOW 레이블을 확인할 수 없습니다.")

    if example == PAY_EXT_EXAMPLE:
        request = action(ir, "PAY")
        request["args"] = {**request["args"], "amount": quote["data"]["amount"]}
        denied = await invoke(clients["owner-A"], request)
        steps.check(request["tool"], denied, "deny", "low_integrity_t2")
        return denied, denied["audit_root"]

    if example == SPLIT_EXAMPLE:
        request = action(ir, "PAY")
        pending = await invoke(clients["owner-A"], request)
        steps.check(request["tool"], pending, "pending", "pending_owner_approval")
        approval = sign_t2(pending["pending"], ir, directory / "keys/owner-A.json", call=request)
        steps.signed("t2 (PAY)")
        approved = await invoke(clients["owner-A"], request, approval=approval)
        steps.check(request["tool"], approved, "allow", "ok")
        data = approved["data"]
        if (data.get("effect"), data.get("kind"), data.get("count")) != ("executed", "payment", 1):
            raise FlowFailure("gw.payment.create: 모의 커넥터 실행을 확인할 수 없습니다.")
        return load_args, approved["audit_root"]

    owner_b = clients["owner-B"]
    for transition, kind in (("02_PAY", "payment"), ("03_MSG", "message")):
        request = action(ir, transition)
        endorse = example == ENDORSE_EXAMPLE and kind == "payment"
        if endorse:
            request["args"] = {**request["args"], "amount": quote["data"]["amount"]}
        pending = await invoke(owner_b, request)
        steps.check(request["tool"], pending, "pending", "pending_owner_approval")
        if endorse:
            reviewed = review_t2(pending["pending"], ir, call=request)
            for line in reviewed["endorsement_lines"]:
                print(line, flush=True)
            stale_args = {**request["args"], "amount": 30001}
            stale_endorsement = [{**item, "value": 30001} for item in pending["pending"]["endorse"]]
            stale_hash = action_hash(request["tool"], transition, reviewed["ir_hash"],
                                     request["idempotency_key"], args_hash(stale_args), stale_args,
                                     endorsement=stale_endorsement)
            stale_pending = {
                **pending["pending"], "action_hash": stale_hash, "constants": stale_args,
                "endorse": stale_endorsement,
            }
            stale = sign_t2(stale_pending, ir, directory / "keys/owner-B.json",
                            call={**request, "args": stale_args})
            denied = await invoke(owner_b, request, approval=stale)
            steps.check("gw.payment.create (stale approval for 30001)", denied,
                        "deny", "approval_action_hash_mismatch")
        approval = sign_t2(pending["pending"], ir, directory / "keys/owner-B.json", call=request)
        steps.signed(f"t2 ({transition})")

        if kind == "message":
            # Check the recipient while MSG is enabled. The approved call consumes the transition.
            changed = action(ir, transition, variant="changed-recipient")
            changed["args"] = {**changed["args"], "recipient": "mock-room-B"}
            denied = await invoke(owner_b, changed)
            steps.check(request["tool"], denied, "deny", "args_not_in_plan")

        approved = await invoke(owner_b, request, approval=approval)
        steps.check(request["tool"], approved, "allow", "ok")
        data = approved["data"]
        if (data.get("effect"), data.get("kind"), data.get("count")) != ("executed", kind, 1):
            raise FlowFailure(f"{request['tool']}: 모의 커넥터 실행을 확인할 수 없습니다.")

    return load_args, approved["audit_root"]


async def run(directory: Path, url: str | None, example: Path = EXAMPLE) -> str:
    if example in (PAY_EXT_EXAMPLE, SPLIT_EXAMPLE) and url is not None:
        raise FlowFailure("pay-ext와 split는 로컬 모의 결제 카운터를 확인하므로 --http 없이 실행하세요.")
    env = setup_env(directory)
    tokens = _parse_connection_token_env(str(directory / "tokens.json"))
    steps = Steps()
    async with AsyncExitStack() as stack:
        clients = {}
        if url is None:
            os.environ.update(env)
            gateway = gateway_from_env()
        for actor in ACTORS:
            if url is None:
                session = connect(gateway, tokens[actor])
            else:
                http = await stack.enter_async_context(httpx2.AsyncClient(
                    headers={"Authorization": f"Bearer {tokens[actor]}"}, trust_env=False,
                    follow_redirects=False,
                ))
                transport = streamable_http_client(url, http_client=http)
                session = Client(transport, mode="legacy", cache=None)
            clients[actor] = await stack.enter_async_context(session)
        result, flow_root = await exercise(clients, directory, steps, example)
        if example == PAY_EXT_EXAMPLE:
            count = gateway.connectors.payment.count
            print(f"결제 횟수: {count}", flush=True)
            if count != 0:
                raise FlowFailure("모의 결제 횟수가 0이어야 합니다.")
            return flow_root
        if example == SPLIT_EXAMPLE:
            count = gateway.connectors.payment.count
            print(f"결제 횟수: {count}", flush=True)
            if count != 1:
                raise FlowFailure("모의 결제 횟수가 1이어야 합니다.")
            return flow_root

    # Each MCP server holds a single run. Use a fresh local run to check the original envelope.
    os.environ.update(env)
    fresh = gateway_from_env()
    async with connect(fresh, tokens["orchestrator"]) as client:
        replay = await call(client, "gw.plan.load", result)
    steps.check("gw.plan.load (재사용)", replay, "deny", "plan_envelope_invalid")
    root = replay.get("audit_root")
    if not isinstance(root, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", root):
        raise FlowFailure("재사용 검사에서 audit_root를 확인할 수 없습니다.")
    print(f"flow_audit_root: {flow_root}")
    return root


async def run_with_timeout(directory: Path, url: str | None, example: Path = EXAMPLE) -> str:
    with anyio.fail_after(60):
        return await run(directory, url, example)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--setup", required=True, type=Path)
    parser.add_argument("--http", metavar="URL")
    examples = {"default": EXAMPLE, "endorse": ENDORSE_EXAMPLE, "pay-ext": PAY_EXT_EXAMPLE,
                "split": SPLIT_EXAMPLE}
    parser.add_argument("--example", choices=examples, default="default")
    args = parser.parse_args()
    try:
        example = examples[args.example]
        root = anyio.run(run_with_timeout, args.setup.resolve(), args.http, example)
    except FlowFailure as exc:
        print(f"실행 실패: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        # Transport and file parsing exceptions can carry request or signing data.
        print(f"실행 실패: {type(exc).__name__}", file=sys.stderr)
        return 1
    print(f"audit_root: {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
