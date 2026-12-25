"""FastAPI 데모 표면. 계약 1절.

    DEMO_MODE=1 uvicorn gateway.api:app --host 127.0.0.1 --port 8000

- `python -m gateway.api`·`gateway.start_http`는 `served_app()`(Host 허용 목록, `GATEWAY_ALLOWED_HOSTS`)으로
  연다. 바인드 주소·포트는 `GATEWAY_HOST`·`GATEWAY_PORT`(기본 127.0.0.1·8000, start_http는 0.0.0.0·8000).

- `POST /demo/run`은 DEMO_MODE=1일 때만 등록된다. 0이면 이 경로가 없어 404다.
  등록된 `/demo/run`은 항상 `demo_mode=True`로 실행하므로 판정과 `audit_root`가 같다.
- GATEWAY_SCENARIO=LIVE이면 앱 생성을 거부한다. LIVE는 MCP 서버에서만 연다.
- DEMO_MODE는 '1' 또는 '0'이어야 하며, 비어 있거나 다른 값이면 앱이 만들어지지 않는다.
- GATEWAY_CONNECTION_TOKEN이 없거나 비어 있으면 앱이 만들어지지 않는다.
- 완성된 200 본문은 `(scenario, seed)`로 캐시한다. 캐시 히트는 슬롯을 잡지 않고 같은 바이트를 돌려주며,
  같은 키의 첫 계산은 한 번만 돈다(동시 요청은 그 결과를 함께 기다린다). 슬롯(2)은 서로 다른
  계산에만 쓰이고, 슬롯이 없으면 429다.
- `DEMO_MODE=1`이면 `create_app()`이 S1·S2·S3(seed 42) 공식 응답을 캐시에 미리 채운 뒤에만
  앱을 돌려준다. 채우기에 실패하면 기동을 거부한다. 미리 채운 본문은 요청 경로와 같은
  `run(..., demo_mode=True)`와 같은 직렬화라 바이트가 같다.
- `GET /demo/approval` DEMO_MODE=1 전용 S3 승인 대기 화면.
- `GET /demo/state` 마지막 런의 결정적 스냅샷(없으면 빈 초기 상태).
- `GET /demo/health` `{"ok": true, "demo_mode": bool}`. `DEMO_MODE=1`에서는 공식 캐시를
  다 채운 뒤에만 `ok`가 true다. 데모 작업을 기다리지 않는다.
응답에는 계약 1.2절 필드만 둔다(VAPE 필드 없음).
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import json
import os
import threading
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
from starlette.requests import ClientDisconnect

from .demo import (
    INVALID_SEED_MESSAGE,
    UNKNOWN_SCENARIO_MESSAGE,
    DemoInputError,
    demo_mode_from_env,
    empty_state,
    require_startup_env,
    run,
)
from .demo_approval import render_approval
from .demo_views import DEMO_HTML_HEADERS
from .host_check import HostCheck, allowed_hosts, listen_port
from .types import LOCAL_BASE_URL, SCENARIOS, SEED_ONLY

HOST, PORT = "127.0.0.1", 8000
assert LOCAL_BASE_URL == f"http://{HOST}:{PORT}"

MAX_BODY_BYTES = 1024
REQUEST_TIMEOUT_SECONDS = 5
_run_slots = threading.BoundedSemaphore(2)
_last_state: dict[str, Any] | None = None

# M-A: (scenario, seed) → 완성된 200 응답 본문 바이트와 그 state.
# 완료된 run()만 넣는다. 4xx/5xx·예외·부분 결과는 넣지 않는다.
# 같은 키의 첫 계산은 단일 비행이다: `_in_flight`의 Future를 동시 요청이 함께 기다린다.
CachedRun = tuple[bytes, dict[str, Any]]
_cache_lock = threading.Lock()
_response_cache: dict[tuple[str, int], CachedRun] = {}
_in_flight: dict[tuple[str, int], concurrent.futures.Future[CachedRun]] = {}
_OFFICIAL_CACHE_KEYS = tuple((scenario, SEED_ONLY) for scenario in SCENARIOS)
_demo_cache_ready = False


def _parse_json_body(raw: bytes | bytearray) -> Any:
    return json.loads(raw)


def _bad_request(message: str) -> JSONResponse:
    return JSONResponse(status_code=400, content={"error": message})


def _render(content: Any) -> bytes:
    """JSONResponse와 같은 결정적 직렬화(같은 입력 → 같은 바이트)."""
    return json.dumps(content, ensure_ascii=False, allow_nan=False, indent=None,
                      separators=(",", ":")).encode("utf-8")


def _ok(cached: CachedRun, *, read_only: bool) -> Response:
    global _last_state
    body, state = cached
    if not read_only:
        _last_state = state
    return Response(content=body, media_type="application/json")


def _warmup_official_demo_cache() -> None:
    """S1–S3(seed 42)를 같은 렌더 경로로 캐시에 넣고, 실패하면 기동을 거부한다."""
    global _demo_cache_ready
    _demo_cache_ready = False
    filled: dict[tuple[str, int], CachedRun] = {}
    try:
        for key in _OFFICIAL_CACHE_KEYS:
            response, _ = run(key[0], key[1], demo_mode=True)
            if response.get("pass") is not True:
                raise RuntimeError(f"official warmup {key[0]} did not pass")
            filled[key] = (_render(response), response["state"])
    except Exception as exc:
        with _cache_lock:
            for key in _OFFICIAL_CACHE_KEYS:
                _response_cache.pop(key, None)
        raise RuntimeError("official demo cache warmup failed") from exc
    with _cache_lock:
        _response_cache.update(filled)
        for key in _OFFICIAL_CACHE_KEYS:
            _in_flight.pop(key, None)
    _demo_cache_ready = True


def _compute(key: tuple[str, int], flight: concurrent.futures.Future[CachedRun],
             slots: threading.BoundedSemaphore) -> None:
    """워커 스레드에서 한 번만 실행한다. 성공한 본문만 캐시에 넣고, 끝나면 슬롯을 돌려준다."""
    try:
        try:
            response, _ = run(key[0], key[1], demo_mode=True)
            result = (_render(response), response["state"])
        except BaseException as exc:
            with _cache_lock:
                _in_flight.pop(key, None)
            flight.set_exception(exc)
            return
        with _cache_lock:
            _response_cache[key] = result
            _in_flight.pop(key, None)
        flight.set_result(result)
    finally:
        slots.release()


async def demo_run(request: Request) -> Response:
    read_only = request.headers.get("X-Demo-Read-Only") == "1"
    length = request.headers.get("content-length")
    if length is not None:
        try:
            size = int(length)
        except ValueError:
            return _bad_request("invalid content-length")
        if size < 0:
            return _bad_request("invalid content-length")
        if size > MAX_BODY_BYTES:
            return JSONResponse(status_code=413, content={"error": "body exceeds 1024 bytes"})

    waiting = False
    try:
        async with asyncio.timeout(REQUEST_TIMEOUT_SECONDS):
            raw = bytearray()
            async for chunk in request.stream():
                if len(raw) + len(chunk) > MAX_BODY_BYTES:
                    return JSONResponse(status_code=413, content={"error": "body exceeds 1024 bytes"})
                raw.extend(chunk)
            try:
                body = _parse_json_body(raw)
            except (ValueError, RecursionError):
                return _bad_request("body must be JSON")
            if not isinstance(body, dict):
                return _bad_request("body must be an object")
            scenario, seed = body.get("scenario"), body.get("seed")
            if not isinstance(scenario, str) or scenario not in SCENARIOS:
                return _bad_request(UNKNOWN_SCENARIO_MESSAGE)
            if type(seed) is not int or seed != SEED_ONLY:
                return _bad_request(INVALID_SEED_MESSAGE)
            key = (scenario, seed)

            slots = _run_slots
            with _cache_lock:
                cached = _response_cache.get(key)
                flight = None if cached is not None else _in_flight.get(key)
                leader = cached is None and flight is None
                if leader:
                    # 캐시 미스이고 같은 키의 계산이 없을 때만 슬롯을 잡는다.
                    if not slots.acquire(blocking=False):
                        return JSONResponse(status_code=429, content={"error": "demo is busy"})
                    flight = concurrent.futures.Future()
                    _in_flight[key] = flight
            if cached is not None:
                return _ok(cached, read_only=read_only)
            assert flight is not None
            if leader:
                threading.Thread(target=_compute, args=(key, flight, slots),
                                 name=f"demo-run-{scenario}", daemon=True).start()
            waiting = True
            # shield: 요청이 타임아웃·취소돼도 워커는 슬롯을 쥔 채 끝까지 돈다.
            return _ok(await asyncio.shield(asyncio.wrap_future(flight)), read_only=read_only)
    except ClientDisconnect:
        return _bad_request("request body was interrupted")
    except DemoInputError as exc:
        return _bad_request(str(exc))
    except TimeoutError:
        if not waiting:
            return JSONResponse(status_code=408, content={"error": "request body timed out"})
        return JSONResponse(status_code=504, content={"error": "demo run timed out"})


def demo_approval() -> HTMLResponse:
    return HTMLResponse(render_approval(), headers=DEMO_HTML_HEADERS)


def demo_state() -> dict[str, Any]:
    return _last_state if _last_state is not None else empty_state()


async def demo_health() -> dict[str, Any]:
    """Return immediately; do not await demo work or block the event loop.

    `DEMO_MODE=1` 기동은 공식 캐시를 채운 뒤에만 `create_app()`이 끝나므로,
    이 경로가 열리는 시점에는 이미 `_demo_cache_ready`다.
    """
    if demo_mode_from_env() and not _demo_cache_ready:
        return {"ok": False, "demo_mode": True}
    return {"ok": True, "demo_mode": demo_mode_from_env()}


def create_app(*, warmup: bool = True) -> FastAPI:
    """DEMO_MODE가 '1' 또는 '0'이고, GATEWAY_CONNECTION_TOKEN이 있을 때만 앱을 만든다. '1'이면 `/demo/run`을 등록한다.

    `DEMO_MODE=1`이고 `warmup=True`(기본값)이면 S1–S3(seed 42) 캐시를 채운 뒤에만 앱을 돌려준다.
    채우기에 실패하면 예외를 올려 기동을 거부한다. 테스트가 빈 캐시가 필요하면 `warmup=False`로 부른다.
    """
    if os.environ.get("GATEWAY_SCENARIO") == "LIVE":
        raise RuntimeError("LIVE는 MCP 서버에서만 연다")
    mode = require_startup_env()
    application = FastAPI(title="kakao-gateway local core (demo)", docs_url=None, redoc_url=None, openapi_url=None)
    if mode == "1":
        application.add_api_route("/demo/run", demo_run, methods=["POST"])
        application.add_api_route("/demo/approval", demo_approval, methods=["GET"],
                                  response_class=HTMLResponse)
        from .ui_routes import register_ui_routes

        # plan/mcp는 ui_routes가 한 번만 등록하고, wants_json으로 JSON·HTML을 나눈다.
        register_ui_routes(application)
        if warmup:
            _warmup_official_demo_cache()
    application.add_api_route("/demo/state", demo_state, methods=["GET"])
    application.add_api_route("/demo/health", demo_health, methods=["GET"])
    return application


app = create_app()


def served_app() -> HostCheck:
    """uvicorn factory for served processes: `app` behind the Host allow list."""
    return HostCheck(app, allowed_hosts(os.environ.get("GATEWAY_ALLOWED_HOSTS")))


def main() -> None:  # pragma: no cover
    import uvicorn

    host = os.environ.get("GATEWAY_HOST") or HOST
    port = listen_port(os.environ.get("GATEWAY_PORT"), "GATEWAY_PORT", PORT)
    uvicorn.run(served_app(), host=host, port=port)


if __name__ == "__main__":  # pragma: no cover
    main()
