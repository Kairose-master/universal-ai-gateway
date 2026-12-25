#!/usr/bin/env python3
"""제출·심사 기간 엔드포인트 확인. `/demo/health` 1회와 공식 S1·S2·S3(seed 42) `/demo/run` 각 1회.

    GATEWAY_DEMO_BASE_URL=<BUILDER_ENDPOINT_URL> python scripts/endpoint_watch.py

- 베이스 URL: `GATEWAY_DEMO_BASE_URL`(기본 `http://127.0.0.1:8000`). 값이 빈 문자열이면 종료 코드 2.
- 선택 토큰: `GATEWAY_WATCH_TOKEN`이 있으면 `Authorization: Bearer` 헤더로 보낸다. 없으면 헤더를 생략한다.
  토큰은 환경 변수에서만 읽고 출력하지 않는다.
- 출력은 한 줄 판정이다. `PASS health=ok S1=v3 S2=v3 S3=v3` 또는 다른 항목을 적은 `FAIL ...`.
- 종료 코드: 통과 0, 판정 불일치 1, 빈 URL 2, 접속 불가 3.
- 읽기 전용이다. 공식 캐시 경로인 S1–S3 seed 42 `POST /demo/run` 외의 변경 요청을 보내지 않는다.
  10회 재현은 `scripts/replay_audit_root.py`를 쓴다.
"""

from __future__ import annotations

import logging
import os
import sys

import httpx

DEFAULT_BASE = "http://127.0.0.1:8000"
SEED = 42
EXPECTED_V3 = {
    "S1": "sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996",
    "S2": "sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177",
    "S3": "sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0",
}
TOKEN_ENV = "GATEWAY_WATCH_TOKEN"


def _headers() -> dict[str, str]:
    token = os.environ.get(TOKEN_ENV, "").strip()
    return {"Authorization": f"Bearer {token}"} if token else {}


def check(client: httpx.Client) -> list[str]:
    """실패 항목 목록을 돌려준다. 빈 목록이면 통과. 접속 오류는 httpx.TransportError로 올린다."""
    failures: list[str] = []

    resp = client.get("/demo/health")
    try:
        health = resp.json()
    except (ValueError, RecursionError):
        health = None
    health_ok = resp.status_code == 200 and isinstance(health, dict) and health.get("ok") is True
    if not health_ok:
        failures.append(f"health=http{resp.status_code}" if resp.status_code != 200 else "health=not_ok")

    for scenario, expected in EXPECTED_V3.items():
        resp = client.post("/demo/run", json={"scenario": scenario, "seed": SEED})
        if resp.status_code != 200:
            failures.append(f"{scenario}=http{resp.status_code}")
            continue
        try:
            body = resp.json()
        except (ValueError, RecursionError):
            failures.append(f"{scenario}=bad_json")
            continue
        root = body.get("audit_root") if isinstance(body, dict) else None
        passed = isinstance(body, dict) and body.get("pass") is True
        if root != expected:
            failures.append(f"{scenario}=root_mismatch")
        if not passed:
            failures.append(f"{scenario}=pass_false")
    return failures


def main() -> int:
    if sys.argv[1:] in (["-h"], ["--help"]):
        print("Usage: python gateway/scripts/endpoint_watch.py")
        print("데모 서버의 상태와 공식 감사 루트를 확인한다.")
        return 0

    base = os.environ.get("GATEWAY_DEMO_BASE_URL", DEFAULT_BASE).strip()
    if not base:
        print("FAIL base_url=empty (GATEWAY_DEMO_BASE_URL)")
        return 2
    base = base.rstrip("/")
    previous_log_level = logging.root.manager.disable
    try:
        # HTTP transport debug messages can include arbitrary response headers.
        logging.disable(logging.CRITICAL)
        with httpx.Client(base_url=base, timeout=30.0, headers=_headers(),
                          follow_redirects=False) as client:
            failures = check(client)
    except (httpx.HTTPError, httpx.InvalidURL, ValueError) as exc:
        print(f"FAIL unreachable ({type(exc).__name__})")
        return 3
    finally:
        logging.disable(previous_log_level)
    if failures:
        print("FAIL " + " ".join(failures))
        return 1
    print("PASS health=ok " + " ".join(f"{s}=v3" for s in EXPECTED_V3))
    return 0


if __name__ == "__main__":
    sys.exit(main())
