"""세 어댑터가 공유하는 도구 호출 처리."""

from __future__ import annotations

import json
import math
from collections.abc import Callable, Mapping
from time import sleep as default_sleep
from typing import Any

from .session import AssistantSession, Turn
from .transport import Transport, _exchange


def decode_arguments(value: Any) -> dict[str, Any]:
    if isinstance(value, str):
        value = json.loads(value)
    if not isinstance(value, Mapping):
        raise ValueError("arguments must be an object")
    return dict(value)


class BaseAdapter:
    _transport_failure: str | None = None

    def __init__(
        self,
        session: AssistantSession,
        transport: Transport | None = None,
        *,
        timeout: float | None = None,
        retries: int = 0,
        sleep: Callable[[float], None] = default_sleep,
    ) -> None:
        if timeout is not None and (
            isinstance(timeout, bool)
            or not isinstance(timeout, (int, float))
            or not 0 < timeout
            or timeout >= math.inf
        ):
            raise ValueError("timeout은 양의 유한한 초 단위 값이어야 한다.")
        if type(retries) is not int or retries < 0:
            raise ValueError("retries는 0 이상의 정수여야 한다.")
        if not callable(sleep):
            raise TypeError("sleep은 호출 가능한 대기 함수여야 한다.")
        self.session = session
        self.transport = transport
        self._timeout = timeout
        self._retries = retries
        self._sleep = sleep

    def tool_calls(self, message: Mapping[str, Any]) -> list[Any]:
        raise NotImplementedError

    def render(self, turn: Turn) -> dict[str, Any]:
        raise NotImplementedError

    def handle(self, message: Mapping[str, Any]) -> list[dict[str, Any]]:
        return [self.render(self.session.submit_call(call)) for call in self.tool_calls(message)]

    def run(self, request: Mapping[str, Any]) -> list[dict[str, Any]]:
        if self.transport is None:
            raise RuntimeError("transport is required")
        response = _exchange(
            self.transport,
            request,
            fallback=self._transport_failure,
            timeout=self._timeout,
            retries=self._retries,
            sleep=self._sleep,
        )
        return self.handle(response)
