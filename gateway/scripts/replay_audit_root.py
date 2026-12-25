#!/usr/bin/env python3
"""떠 있는 데모 서버에 S1/S2/S3를 각 10회 `POST /demo/run` 하고 `verdicts`·`audit_root`가 같은지 본다.

    GATEWAY_DEMO_BASE_URL=http://127.0.0.1:8000 python scripts/replay_audit_root.py

- 파일 검증: python -m scripts.replay_audit_root verify PATH --public-key-hex HEX --expected-root ROOT
- 베이스 URL: 환경 변수 `GATEWAY_DEMO_BASE_URL`(기본 `http://127.0.0.1:8000`). 값이 빈 문자열이면 종료 코드 2.
- 서버에 닿지 않으면 종료 코드 3. 불일치·pass=false면 1. 모두 같고 통과면 0.
- 로컬 데모 서버만 호출한다(외부 발신 없음).
- 이 스크립트는 HTTP 캐시를 그대로 읽는다. `DEMO_MODE=1`로 기동이 끝난 서버에서는
  공식 seed 42 응답이 기동 때 채운 캐시일 수 있으며, 새 프로세스에서 `run()`을 다시
  계산하지 않는다. 프로세스 단위 공식 10회 재현은 `scripts/repro_10x.sh`를 쓴다.
"""

from __future__ import annotations

import json
import os
import sys

import httpx

DEFAULT_BASE = "http://127.0.0.1:8000"
SCENARIOS = ("S1", "S2", "S3")
RUNS = 10


def canonical(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def main() -> int:
    if sys.argv[1:] in (["-h"], ["--help"]):
        print("Usage: python gateway/scripts/replay_audit_root.py [verify …]")
        print("데모 서버의 감사 루트 재현성을 확인한다. 파일 검증 옵션은 verify --help에서 확인한다.")
        return 0

    if sys.argv[1:2] == ["verify"]:
        if __package__:
            from .verify_audit_file import main as verify_file
        else:
            from verify_audit_file import main as verify_file
        verify_file(sys.argv[2:], require_expected_root=True)
        return 0
    base = os.environ.get("GATEWAY_DEMO_BASE_URL", DEFAULT_BASE).strip()
    if not base:
        print("GATEWAY_DEMO_BASE_URL is empty", file=sys.stderr)
        return 2
    base = base.rstrip("/")
    ok = True
    try:
        with httpx.Client(base_url=base, timeout=30.0) as client:
            client.get("/demo/health").raise_for_status()
            for scenario in SCENARIOS:
                seen_verdicts, seen_roots, passes = set(), set(), []
                for _ in range(RUNS):
                    resp = client.post("/demo/run", json={"scenario": scenario, "seed": 42})
                    resp.raise_for_status()
                    body = resp.json()
                    seen_verdicts.add(canonical(body["verdicts"]))
                    seen_roots.add(body["audit_root"])
                    passes.append(body["pass"] is True)
                same = len(seen_verdicts) == 1 and len(seen_roots) == 1
                good = same and all(passes)
                ok &= good
                root = next(iter(seen_roots)) if len(seen_roots) == 1 else f"{len(seen_roots)} distinct"
                print(f"{scenario}: runs={RUNS} identical={same} pass={all(passes)} audit_root={root}")
    except httpx.HTTPError as exc:
        print(f"cannot reach {base}: {exc}", file=sys.stderr)
        return 3
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
