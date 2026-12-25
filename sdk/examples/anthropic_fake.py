"""Anthropic 도구 사용 예제. FakeTransport와 대기 판정 대역만 사용한다."""

from __future__ import annotations

import sys
from pathlib import Path

if __name__ == "__main__" and sys.argv[1:] in (["--help"], ["-h"]):
    print("Usage: python anthropic_fake.py")
    print(__doc__)
    print("서버와 API 키 없이 실행하며 Intent 해시와 대기 판정을 출력한다.")
    raise SystemExit(0)

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "sdk"), str(ROOT / "gateway")]

from assistant_adapters import (  # noqa: E402
    AnthropicAdapter,
    AssistantSession,
    FakeTransport,
    ScriptedGateway,
)
from gateway.types import ConfLevel  # noqa: E402

PLAN_HASH = "sha256:" + "ab" * 32
RESPONSE = {
    "role": "assistant",
    "stop_reason": "tool_use",
    "content": [
        {"type": "text", "text": "결제 승인을 요청한다."},
        {
            "type": "tool_use",
            "id": "toolu_pay",
            "name": "gw_payment_create",
            "input": {
                "transition_id": "PAY",
                "args": {"amount": 30000, "currency": "KRW", "payee": "mock-merchant-01"},
            },
        },
    ],
}


def main() -> None:
    transport = FakeTransport(RESPONSE)
    gateway = ScriptedGateway.pending("owner-A", PLAN_HASH)
    session = AssistantSession(gateway, clearance=ConfLevel.L1_TEAM)
    results = AnthropicAdapter(session, transport).run({"model": "fake", "messages": []})
    content = results[0]["content"][0]["content"]
    if gateway.executions != 0 or "executed" in content or '"decision":"pending"' not in content:
        raise SystemExit("pending verdict was rendered as an execution")
    print(gateway.submissions[0].digest)
    print(content)


if __name__ == "__main__":
    main()
