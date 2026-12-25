"""로컬 카카오 채널 메시지 모의.

바인드 주소는 127.0.0.1이다. 토큰은 생성 인자로 받고, 응답 본문과 저장 목록에 복사하지 않는다.
"""

from __future__ import annotations

import copy
import hmac
import ipaddress
import json
import threading
from collections.abc import Callable, Iterable
from typing import Any
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

DEFAULT_MAX_TEXT_LENGTH = 200
_BIND_HOST = "127.0.0.1"
_LINE_BREAKS = frozenset("\n\r\v\f\u0085\u2028\u2029")
_LOOPBACK_SCHEMES = frozenset({"http", "https"})


class _SequenceClock:
    """서버 인스턴스마다 1부터 증가하는 논리 시계."""

    def __init__(self) -> None:
        self._n = 0

    def __call__(self) -> int:
        self._n += 1
        return self._n


def validate_bind_host(host: str) -> None:
    """바인드 주소가 127.0.0.1이 아니면 ValueError."""
    if host != _BIND_HOST:
        raise ValueError("bind host must be 127.0.0.1")


def _is_loopback_host(host: str) -> bool:
    if host.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _require_loopback_url(url: str) -> None:
    if not isinstance(url, str) or url == "":
        raise ValueError("url must be a loopback http(s) URL")
    parts = urlsplit(url)
    if parts.scheme not in _LOOPBACK_SCHEMES:
        raise ValueError("url scheme must be http or https")
    if parts.username is not None or parts.password is not None:
        raise ValueError("url userinfo is not allowed")
    host = parts.hostname
    if host is None or not _is_loopback_host(host):
        raise ValueError("url host must be loopback")


def _token_matches(presented: str, expected: str) -> bool:
    presented_b = presented.encode("utf-8")
    expected_b = expected.encode("utf-8")
    same_len = len(presented_b) == len(expected_b)
    if not same_len:
        presented_b = expected_b
    return same_len and hmac.compare_digest(presented_b, expected_b)


def _authorized(header: str | None, token: str) -> bool:
    if header is None:
        return False
    scheme, sep, presented = header.partition(" ")
    if scheme != "Bearer" or sep != " " or presented == "":
        return False
    if any(ch.isspace() for ch in presented):
        return False
    return _token_matches(presented, token)


def _error(status: int, code: int, msg: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"code": code, "msg": msg})


class KakaoChannelMock:
    """허용 목록 방의 한 줄 공지를 메모리에 받는다."""

    def __init__(
        self,
        token: str,
        allowed_rooms: Iterable[str],
        *,
        clock: Callable[[], int] | None = None,
        max_text_length: int = DEFAULT_MAX_TEXT_LENGTH,
    ) -> None:
        if not isinstance(token, str) or token == "":
            raise ValueError("token must be a non-empty string")
        if isinstance(allowed_rooms, (str, bytes)):
            raise TypeError("allowed_rooms must be a collection of strings")
        try:
            rooms = frozenset(allowed_rooms)
        except TypeError as exc:
            raise TypeError("allowed_rooms must be a collection of strings") from exc
        if any(not isinstance(room, str) for room in rooms):
            raise TypeError("allowed_rooms must be a collection of strings")
        if type(max_text_length) is not int or max_text_length < 1:
            raise ValueError("max_text_length must be a positive int")
        if clock is None:
            clock = _SequenceClock()
        elif not callable(clock):
            raise TypeError("clock must be callable")
        self._token = token
        self._allowed_rooms = rooms
        self._clock = clock
        self._max_text_length = max_text_length
        self._messages: list[dict[str, Any]] = []
        self._replay: dict[str, tuple[int, dict[str, Any]]] = {}
        self._seq = 0
        self._lock = threading.Lock()
        self.app = self._build_app()

    def serve(self, host: str, port: int) -> None:
        """127.0.0.1에만 바인드한다. 다른 주소는 ValueError."""
        validate_bind_host(host)
        if type(port) is not int or not (0 <= port <= 65535):
            raise ValueError("port must be an int from 0 to 65535")
        import uvicorn

        uvicorn.run(self.app, host=host, port=port, access_log=False)

    def _build_app(self) -> FastAPI:
        app = FastAPI(
            title="local channel mock",
            docs_url=None,
            redoc_url=None,
            openapi_url=None,
            redirect_slashes=False,
        )

        @app.get("/healthz")
        def healthz() -> dict[str, str]:
            return {"status": "ok"}

        @app.post("/v1/channel/messages")
        async def post_message(request: Request) -> JSONResponse:
            return await self._post(request)

        @app.get("/v1/channel/messages")
        async def list_messages(request: Request) -> JSONResponse:
            return self._list(request)

        return app

    async def _post(self, request: Request) -> JSONResponse:
        if not _authorized(request.headers.get("authorization"), self._token):
            return _error(401, -401, "invalid_token")
        media = request.headers.get("content-type", "")
        if media.split(";", 1)[0].strip().lower() != "application/json":
            return _error(400, -8, "invalid_content_type")
        try:
            payload = await request.json()
        except (json.JSONDecodeError, UnicodeDecodeError):
            return _error(400, -2, "invalid_json")
        with self._lock:
            return self._handle_locked(payload)

    def _list(self, request: Request) -> JSONResponse:
        if not _authorized(request.headers.get("authorization"), self._token):
            return _error(401, -401, "invalid_token")
        with self._lock:
            messages = copy.deepcopy(self._messages)
        return JSONResponse(status_code=200, content={"messages": messages})

    def _handle_locked(self, payload: Any) -> JSONResponse:
        if not isinstance(payload, dict):
            return _error(400, -2, "invalid_body")
        request_id = payload.get("request_id")
        replayable = isinstance(request_id, str) and request_id != ""
        if replayable:
            cached = self._replay.get(request_id)
            if cached is not None:
                status, body = cached
                return JSONResponse(status_code=status, content=copy.deepcopy(body))
        status, body = self._decide(payload)
        if replayable:
            self._replay[request_id] = (status, copy.deepcopy(body))
        return JSONResponse(status_code=status, content=body)

    def _decide(self, payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        request_id = payload.get("request_id")
        if not isinstance(request_id, str) or request_id == "":
            return 400, {"code": -2, "msg": "invalid_request_id"}
        room = payload.get("room")
        if not isinstance(room, str):
            return 400, {"code": -2, "msg": "invalid_room"}
        if room not in self._allowed_rooms:
            return 403, {"code": -5, "msg": "room_not_allowed"}
        text = payload.get("text")
        text_msg = self._text_msg(text)
        if text_msg is not None:
            return 400, {"code": -2, "msg": text_msg}
        stamp = self._clock()
        if type(stamp) is not int:
            raise RuntimeError("clock must return int")
        self._seq += 1
        uid = str(self._seq)
        self._messages.append(
            {
                "uid": uid,
                "cid": request_id,
                "request_id": request_id,
                "room": room,
                "text": text,
                "received_at": stamp,
            }
        )
        return 200, {
            "code": "200",
            "uid": uid,
            "cid": request_id,
            "result": {
                "detail_code": "NRM0000",
                "detail_message": "성공",
            },
        }

    def _text_msg(self, text: Any) -> str | None:
        if not isinstance(text, str):
            return "invalid_text"
        if text == "":
            return "text_empty"
        if any(ch in _LINE_BREAKS for ch in text):
            return "text_not_single_line"
        if len(text) > self._max_text_length:
            return "text_too_long"
        return None


def send(url: str, token: str, room: str, text: str, request_id: str) -> Any:
    """루프백 URL로 채널 메시지 한 건을 POST한다."""
    _require_loopback_url(url)
    import httpx

    with httpx.Client(follow_redirects=False, trust_env=False, timeout=5.0) as client:
        return client.post(
            url,
            headers={
                "Authorization": "Bearer " + token,
                "Content-Type": "application/json",
            },
            json={"room": room, "text": text, "request_id": request_id},
        )
