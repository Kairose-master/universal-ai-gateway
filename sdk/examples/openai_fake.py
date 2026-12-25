"""OpenAI 함수 호출 예제. FakeTransport와 대기 판정 대역만 사용한다."""

from __future__ import annotations

import sys
from pathlib import Path

if __name__ == "__main__" and sys.argv[1:] in (["--help"], ["-h"]):
    print("Usage: python openai_fake.py")
    print(__doc__)
    print("서버와 API 키 없이 실행하며 Intent 해시와 대기 판정을 출력한다.")
    raise SystemExit(0)

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "sdk"), str(ROOT / "gateway")]

from assistant_adapters import (  # noqa: E402
    AssistantSession,
    FakeTransport,
    OpenAIAdapter,
    ScriptedGateway,
)
from gateway.types import ConfLevel  # noqa: E402

PLAN_HASH = "sha256:" + "ab" * 32
RESPONSE = {
    "id": "chatcmpl-fake",
    "choices": [
        {
            "message": {
                "role": "assistant",
                "tool_calls": [
                    {
                        "id": "call_pay",
                        "type": "function",
                        "function": {
                            "name": "gw_payment_create",
                            "arguments": (
                                '{"transition_id":"PAY","args":'
                                '{"amount":30000,"currency":"KRW","payee":"mock-merchant-01"}}'
                            ),
                        },
                    }
                ],
            }
        }
    ],
}


def main() -> None:
    transport = FakeTransport(RESPONSE)
    gateway = ScriptedGateway.pending("owner-A", PLAN_HASH)
    session = AssistantSession(gateway, clearance=ConfLevel.L1_TEAM)
    results = OpenAIAdapter(session, transport).run({"model": "fake", "messages": []})
    content = results[0]["content"]
    if gateway.executions != 0 or "executed" in content or '"decision":"pending"' not in content:
        raise SystemExit("pending verdict was rendered as an execution")
    print(gateway.submissions[0].digest)
    print(content)


if __name__ == "__main__":
    main()
