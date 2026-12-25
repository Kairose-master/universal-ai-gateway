#!/usr/bin/env python3
"""OpenAI 호환 모델 목록 엔드포인트의 상태를 한 번 확인한다."""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from http.client import HTTPException
from pathlib import Path
from time import monotonic_ns
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sdk.assistant_adapters.live_transport import KEY_ENV, MAX_RESPONSE_BYTES, _allowed, _NoRedirect

BASE_ENV = "GATEWAY_LLM_BASE_URL"


class ProbeParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        # argparse 오류에는 입력 인자가 그대로 들어갈 수 있다.
        self.exit(2, "잘못된 옵션이다. --help로 사용법을 확인한다.\n")


def _model_count(response) -> int | None:
    try:
        raw = response.read(MAX_RESPONSE_BYTES + 1)
        if len(raw) > MAX_RESPONSE_BYTES:
            return None
        payload = json.loads(raw)
    except (HTTPException, OSError, ValueError, RecursionError):
        return None
    models = payload.get("data") if isinstance(payload, dict) else payload
    return len(models) if isinstance(models, list) else None


def main(argv: list[str] | None = None) -> int:
    parser = ProbeParser(
        prog="llm_endpoint_probe.py",
        description="OpenAI 호환 모델 목록 엔드포인트의 HTTP 상태를 확인한다.",
        allow_abbrev=False,
    )
    parser.add_argument("--timeout", type=float, default=5.0, metavar="초")
    args = parser.parse_args(argv)
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("")

    base = os.environ.get(BASE_ENV, "").strip().rstrip("/")
    key = os.environ.get(KEY_ENV, "").strip()
    print(f"{KEY_ENV} {'있음' if key else '없음'}")
    if not base:
        print(f"{BASE_ENV}을 설정한다.", file=sys.stderr)
        return 3
    if not _allowed(base) or (key and key in base):
        print("엔드포인트 주소를 사용할 수 없다.", file=sys.stderr)
        return 4

    headers = {"Accept": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key

    count = None
    started = monotonic_ns()
    try:
        request = Request(base + "/models", headers=headers, method="GET")
        with build_opener(_NoRedirect(), ProxyHandler({})).open(
            request, timeout=args.timeout,
        ) as response:
            status = response.status
            count = _model_count(response)
    except HTTPError as error:
        status = error.code
        error.close()
    except (HTTPException, OSError, ValueError, OverflowError):
        print("엔드포인트에 연결할 수 없다.", file=sys.stderr)
        return 4

    elapsed_ms = (monotonic_ns() - started) // 1_000_000
    print(f"HTTP {status} · 소요 {elapsed_ms} ms")
    if count is not None:
        print(f"모델 개수 {count}")
    return 0 if status == 200 else 1


if __name__ == "__main__":
    raise SystemExit(main())
