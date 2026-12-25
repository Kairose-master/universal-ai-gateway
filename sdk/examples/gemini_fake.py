"""Gemini 함수 호출 예제. FakeTransport와 대기 판정 대역만 사용한다."""

from __future__ import annotations

import json
import sys
from pathlib import Path

if __name__ == "__main__" and sys.argv[1:] in (["--help"], ["-h"]):
    print("Usage: python gemini_fake.py")
    print(__doc__)
    print("서버와 API 키 없이 실행하며 Intent 해시와 대기 판정을 출력한다.")
    raise SystemExit(0)

ROOT = Path(__file__).resolve().parents[2]
if __name__ == "__main__":
    sys.path[:0] = [str(ROOT / "sdk"), str(ROOT / "gateway")]

from assistant_adapters import AssistantSession, FakeTransport, ScriptedGateway  # noqa: E402
from assistant_adapters.gemini_adapter import GeminiAdapter  # noqa: E402
from gateway.types import ConfLevel  # noqa: E402

PLAN_HASH = "sha256:" + "ab" * 32
SYNTHETIC_API_KEY = "synthetic-gemini-example-key"
RESPONSE = {
    "candidates": [
        {
            "content": {
                "role": "model",
                "parts": [
                    {
                        "functionCall": {
                            "id": "call_pay",
                            "name": "gw_payment_create",
                            "args": {
                                "transition_id": "PAY",
                                "args": {
                                    "amount": 30000,
                                    "currency": "KRW",
                                    "payee": "mock-merchant-01",
                                },
                            },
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
    request = {"contents": [], "headers": {"x-goog-api-key": SYNTHETIC_API_KEY}}
    result, = GeminiAdapter(session, transport).run(request)
    response = result["parts"][0]["functionResponse"]["response"]
    if gateway.executions != 0 or response.get("decision") != "pending":
        raise SystemExit("expected a pending verdict and zero executions")
    proposal, = gateway.submissions
    print(proposal.digest)
    print(json.dumps(response, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
