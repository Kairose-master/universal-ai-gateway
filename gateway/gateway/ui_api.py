"""`/demo/ui` 화면이 읽는 데이터 출처. 같은 앱의 HTTP 경로를 호출한다.

- 시나리오 데이터는 `POST /demo/run`(`{"scenario": S1|S2|S3, "seed": 42}`) 응답 본문 그대로다.
  같은 앱 인스턴스에 ASGI로 요청하므로 `/demo/run`의 캐시·검증·직렬화를 그대로 거친다.
- 필드 이름은 응답(docs/demo-api.md §2.1)을 따른다. 화면은 `verdicts[].actual.decision`,
  `trace.records[].verdict`·`reason`, `trace.approvals`, `trace.ir_hash`를 읽는다.
- 내부 `POST /demo/run`에는 `X-Demo-Read-Only: 1`을 붙여 `/demo/state`를 바꾸지 않는다.
- 이 모듈은 값을 만들거나 고치지 않는다. 응답이 200이 아니면 `DemoApiError`를 낸다.
"""

from __future__ import annotations

import json
from typing import Any

import httpx
from fastapi import FastAPI

from .types import SCENARIOS, SEED_ONLY

_BASE = "http://gateway.local"


class DemoApiError(RuntimeError):
    """`/demo/run`이 200 외 상태를 돌려줬다."""


async def demo_run(app: FastAPI, scenario: str) -> dict[str, Any]:
    if scenario not in SCENARIOS:
        raise ValueError("unknown scenario")
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url=_BASE) as client:
        response = await client.post(
            "/demo/run",
            json={"scenario": scenario, "seed": SEED_ONLY},
            headers={"X-Demo-Read-Only": "1"},
        )
    if response.status_code != 200:
        raise DemoApiError(f"/demo/run {scenario} returned {response.status_code}")
    return json.loads(response.content)


async def demo_runs(app: FastAPI) -> dict[str, dict[str, Any]]:
    return {name: await demo_run(app, name) for name in SCENARIOS}


def roots(response: dict[str, Any]) -> list[tuple[str, str]]:
    """화면에 보일 감사 루트. 첫 줄은 항상 `audit_root`다.

    `/demo/run`은 S1~S3만 받으므로 `flow_audit_root`가 따로 있는 W2는 이 화면에 오지 않는다.
    응답에 `flow_audit_root`가 있고 값이 다르면 둘째 줄로 붙인다.
    """
    rows = [("audit_root", response["audit_root"])]
    flow = response.get("flow_audit_root")
    if flow and flow != response["audit_root"]:
        rows.append(("결제 흐름 루트", flow))
    return rows


def approval_pending(response: dict[str, Any], transition_id: str = "PAY") -> dict[str, Any]:
    """S3 응답에서 첫 T2 보류(`verdict == "pending"`) 블록을 §3.3 `pending` 키 이름으로 읽는다.

    - `tool`·`transition_id`: 그 보류 레코드(`trace.records[]`).
    - `action_hash`·`resource_owner`: 같은 전이의 `trace.approvals[]` `approval_action_hash`·`approver_id`.
    - `args_hash`: 그 보류 레코드의 `args_hash`. 화면이 호출 다이제스트로 그대로 쓴다.
    - `constants`: 견적 판정(`verdicts[].actual`)의 `amount`·`currency`.
    - `ir_hash`: `trace.ir_hash`. `run_id`는 응답에 없어 비운다.
    """
    trace = response["trace"]
    record = next(r for r in trace["records"] if r["transition_id"] == transition_id and r["verdict"] == "pending")
    approval = next(a for a in trace["approvals"] if a["transition_id"] == transition_id)
    quote = next((v["actual"] for v in response["verdicts"] if "amount" in v["actual"]), {})
    constants = {key: quote[key] for key in ("amount", "currency") if key in quote}
    return {
        "tool": record["tool"],
        "transition_id": record["transition_id"],
        "action_hash": approval["approval_action_hash"],
        "resource_owner": approval["approver_id"],
        "ir_hash": trace["ir_hash"],
        "run_id": None,
        "constants": constants,
        "endorse": [],
        "reason": record["reason"],
        "record_hash": record["record_hash"],
        "args_hash": record["args_hash"],
    }
