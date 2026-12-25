"""모델 왕복의 전송 계층. 테스트와 예제는 FakeTransport를 쓴다."""

from __future__ import annotations

import errno
import os
from collections.abc import Callable, Mapping
from copy import deepcopy
from json import JSONDecodeError
from socket import gaierror
from typing import Any, Protocol, cast
from urllib.error import HTTPError, URLError


class Transport(Protocol):
    def exchange(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        """요청 본문을 보내고 응답 본문을 돌려준다."""


class TimeoutTransport(Transport, Protocol):
    def exchange(
        self, request: Mapping[str, Any], *, timeout: float | None = None,
    ) -> Mapping[str, Any]:
        """명시된 시도별 시간 제한을 전송에 적용한다."""


class RetryExhaustedError(RuntimeError):
    """재시도 소진과 마지막 실패의 공개 가능한 정보를 담는다."""

    def __init__(self, message: str, *, attempts: int, status_code: int | None) -> None:
        super().__init__(message)
        self.attempts = attempts
        self.status_code = status_code


def _exchange(
    transport: Transport,
    request: Mapping[str, Any],
    *,
    fallback: str | None,
    timeout: float | None,
    retries: int,
    sleep: Callable[[float], None],
) -> Mapping[str, Any]:
    delay = 0.25
    for attempts in range(1, retries + 2):
        try:
            if timeout is None:
                return transport.exchange(request)
            return cast(TimeoutTransport, transport).exchange(request, timeout=timeout)
        except Exception as error:
            if fallback is None and timeout is None and retries == 0:
                raise
            failure = _retry_failure(error) if retries else None
            if failure is None:
                final_error = RuntimeError(_exchange_failure_message(
                    error, fallback or "요청 전송에 실패했다. 전송 설정을 확인한다.",
                ))
                break
            if attempts > retries:
                cause, action, status = failure
                final_error = RetryExhaustedError(
                    f"{attempts}회 시도 후 {cause} {action}",
                    attempts=attempts,
                    status_code=status,
                )
                break
        sleep(delay)
        delay = min(delay * 2, 4.0)

    # 원본 예외가 인증 값을 담을 수 있으므로 처리 블록을 벗어나 새 예외를 발생시킨다.
    raise final_error from None


def _retry_failure(error: Exception) -> tuple[str, str, int | None] | None:
    if isinstance(error, HTTPError):
        if type(error.code) is int and 500 <= error.code <= 599:
            return (
                f"서버 오류가 발생했다(HTTP {error.code}).",
                "서버 상태를 확인한다.",
                error.code,
            )
        return None
    cause = error.reason if isinstance(error, URLError) else error
    if isinstance(cause, (ConnectionError, gaierror)) or (
        isinstance(cause, OSError) and cause.errno in (errno.ENETUNREACH, errno.EHOSTUNREACH)
    ):
        return (
            "서버 연결에 실패했다.",
            "서버 주소와 포트가 맞고 서버가 실행 중인지 확인한다.",
            None,
        )
    return None


def _exchange_failure_message(error: Exception, fallback: str) -> str:
    if isinstance(error, HTTPError):
        if error.code == 401:
            return "서버가 인증을 거부했다(HTTP 401). 연결 토큰 설정과 서버의 토큰 표 경로를 확인한다."
        return fallback
    cause = error.reason if isinstance(error, URLError) else error
    if isinstance(cause, TimeoutError):
        return "요청 시간이 초과됐다. 서버 상태와 전송 계층의 시간 제한 설정을 확인한다."
    if isinstance(error, URLError) or isinstance(cause, ConnectionError):
        return "서버 연결에 실패했다. 서버 주소와 포트가 맞고 서버가 실행 중인지 확인한다."
    if isinstance(error, (JSONDecodeError, UnicodeDecodeError)):
        return "서버 응답을 JSON으로 읽을 수 없다. 서버 응답 본문의 JSON 형식과 인코딩을 확인한다."
    return fallback


def read_api_key(env_name: str) -> str:
    """모델 API 키를 환경 변수에서 읽는다. 값이 없으면 생성을 거부한다."""
    value = os.environ.get(env_name, "").strip()
    if not value:
        raise RuntimeError(f"{env_name} is required")
    return value


class FakeTransport:
    """미리 넣은 응답을 돌려주는 전송. 네트워크 호출은 하지 않는다."""

    def __init__(self, response: Mapping[str, Any]) -> None:
        self.response = response
        self.requests: list[dict[str, Any]] = []

    def exchange(
        self, request: Mapping[str, Any], *, timeout: float | None = None,
    ) -> Mapping[str, Any]:
        self.requests.append(deepcopy(dict(request)))
        return deepcopy(dict(self.response))
