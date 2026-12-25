"""MCP 클라이언트 예제. FakeTransport와 대기 판정 대역만 사용한다."""

from __future__ import annotations

import sys
from pathlib import Path

if __name__ == "__main__" and sys.argv[1:] in (["--help"], ["-h"]):
    print("Usage: python mcp_fake.py")
    print(__doc__)
    print("서버와 API 키 없이 실행하며 Intent 해시와 대기 판정을 출력한다.")
    raise SystemExit(0)

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "sdk"), str(ROOT / "gateway")]

from assistant_adapters import (  # noqa: E402
    AssistantSession,
    FakeTransport,
    McpAdapter,
    ScriptedGateway,
)
from gateway.types import ConfLevel  # noqa: E402

PLAN_HASH = "sha256:" + "ab" * 32
RESPONSE = {
    "jsonrpc": "2.0",
    "id": 7,
    "method": "tools/call",
    "params": {
        "name": "gw.payment.create",
        "arguments": {
            "transition_id": "PAY",
            "args": {"amount": 30000, "currency": "KRW", "payee": "mock-merchant-01"},
        },
    },
}


def main() -> None:
    transport = FakeTransport(RESPONSE)
    gateway = ScriptedGateway.pending("owner-A", PLAN_HASH)
    session = AssistantSession(gateway, clearance=ConfLevel.L1_TEAM)
    results = McpAdapter(session, transport).run({"jsonrpc": "2.0", "method": "initialize"})
    text = results[0]["result"]["content"][0]["text"]
    if gateway.executions != 0 or "executed" in text or '"decision":"pending"' not in text:
        raise SystemExit("pending verdict was rendered as an execution")
    if results[0]["id"] != 7 or results[0]["result"]["isError"] is not False:
        raise SystemExit("MCP result id or error flag changed")
    print(gateway.submissions[0].digest)
    print(text)


if __name__ == "__main__":
    main()
