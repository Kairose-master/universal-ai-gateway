"""광장 비서의 OpenAI 호환 전송과 어댑터 응답 변환."""

from __future__ import annotations

import ipaddress
import json
import math
import os
from collections.abc import Mapping
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from .transport import _retry_failure, read_api_key

KEY_ENV = "OMNIROUTE_API_KEY"
NOTICE = "실제 AI: 재현 보장 없음"
DEFAULT_TIMEOUT = 60.0
MAX_RESPONSE_BYTES = 1024 * 1024


class LiveTransportError(RuntimeError):
    """외부 응답을 포함하지 않는 전송 오류."""


class _AttemptFailure(LiveTransportError):
    def __init__(self, code: str, *, transient: bool = False, retry_after: float = 0):
        super().__init__("live ai unavailable")
        self.code = code
        self.transient = transient
        self.retry_after = retry_after


def _retry_after(value: str) -> float:
    try:
        if value.isascii() and value.isdecimal():
            seconds = int(value)
        else:
            date = parsedate_to_datetime(value)
            if date.tzinfo is None:
                date = date.replace(tzinfo=timezone.utc)
            seconds = (date - datetime.now(timezone.utc)).total_seconds()
    except (ValueError, TypeError, OverflowError):
        return 0
    return min(5, max(0, seconds))


def _retry_scale() -> float:
    try:
        scale = float(os.environ.get("GATEWAY_LLM_RETRY_SCALE", "1"))
    except ValueError:
        return 1
    return scale if math.isfinite(scale) and 0 <= scale <= 1 else 1


def live_models(primary: str) -> tuple[str, ...]:
    models = os.environ.get("GATEWAY_LLM_MODELS", "").split(",")
    return tuple(dict.fromkeys((primary, *(model.strip() for model in models if model.strip()))))


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _allowed(base_url: str) -> bool:
    try:
        parts = urlsplit(base_url)
        parts.port
        host = parts.hostname
        loopback = host in {"localhost", "127.0.0.1", "::1"}
        if host and ":" in host:
            loopback = ipaddress.ip_address(host) == ipaddress.ip_address("::1")
    except ValueError:
        return False
    if (
        not host or parts.username is not None or parts.password is not None
        or any(ch in base_url for ch in "?#")
        or any(ch.isspace() or ord(ch) < 32 for ch in base_url)
    ):
        return False
    configured = os.environ.get("GATEWAY_LLM_BASE_URL", "").strip().rstrip("/")
    return (loopback and parts.scheme in {"http", "https"}) or (
        parts.scheme == "https" and base_url == configured
    )


class LiveTransport:
    def __init__(self, base_url: str, model: str, key_env: str, *, adapter: str = "openai"):
        base_url = base_url.rstrip("/")
        if not _allowed(base_url) or not model:
            raise LiveTransportError("live ai unavailable")
        self._adapter = adapter
        self._url = base_url + "/chat/completions"
        self._model = model
        self._key_env = key_env
        self._opener = build_opener(_NoRedirect(), ProxyHandler({}))

    def exchange_with_retry(
        self, request: Mapping, fallback_models: tuple[str, ...], attempts: list[str],
    ) -> Mapping:
        models = (self._model,) * 3 + fallback_models
        scale = _retry_scale()
        for index, model in enumerate(models):
            try:
                response = self._exchange_once(request, model, DEFAULT_TIMEOUT)
            except _AttemptFailure as failure:
                attempts.append(failure.code)
                if not failure.transient or index == len(models) - 1:
                    raise
                delay = max(index + 1 if index < 2 else 0, failure.retry_after) * scale
                if delay:
                    sleep(delay)
            else:
                attempts.append("ok" if response else "invalid_ai_proposal")
                return response

    def exchange(self, request: Mapping, *, timeout: float | None = None) -> Mapping:
        return self._exchange_once(request, self._model, timeout or DEFAULT_TIMEOUT)

    def _exchange_once(self, request: Mapping, model: str, timeout: float) -> Mapping:
        try:
            key = read_api_key(self._key_env)
            payload = {**request, "model": model}
            if key in self._url or _contains_key(payload, key):
                raise ValueError
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            call = Request(self._url, data=data, method="POST", headers={
                "Authorization": "Bearer " + key,
                "Content-Type": "application/json",
                "Accept": "application/json",
            })
            with self._opener.open(call, timeout=timeout) as response:
                raw = response.read(MAX_RESPONSE_BYTES + 1)
            if len(raw) > MAX_RESPONSE_BYTES:
                raise ValueError
            result = json.loads(raw, object_pairs_hook=_unique_object)
            return _convert(result, request, self._adapter, key)
        except HTTPError as error:
            status = error.code
            transient = status in {429, 502, 503, 504}
            delay = _retry_after(error.headers.get("Retry-After", "").strip()) if transient else 0
            error.close()
            failure = _AttemptFailure(f"http_{status}", transient=transient, retry_after=delay)
        except Exception as error:
            cause = error.reason if isinstance(error, URLError) else error
            if isinstance(cause, TimeoutError):
                failure = _AttemptFailure("timeout", transient=True)
            elif _retry_failure(error):
                failure = _AttemptFailure("connection", transient=True)
            else:
                failure = _AttemptFailure("invalid_response")
        raise failure from None


def _convert(result, request: Mapping, adapter: str, key: str) -> dict:
    choices = result["choices"]
    if not isinstance(choices, list) or len(choices) != 1:
        return {}
    calls = choices[0]["message"].get("tool_calls", [])
    expected = request.get("tools", [])
    if not isinstance(calls, list) or len(calls) != 1:
        return {}
    call = calls[0]
    if not isinstance(call, dict) or call.get("type") != "function":
        return {}
    function = call.get("function")
    if not isinstance(function, dict):
        return {}
    name = function.get("name")
    try:
        args = json.loads(function.get("arguments"), object_pairs_hook=_unique_object)
    except (ValueError, TypeError, RecursionError):
        return {}
    if not isinstance(name, str) or not isinstance(args, dict):
        return {}
    if _contains_key(name, key) or _contains_key(args, key):
        return {}
    if expected:
        spec = expected[0]["function"]
        # 광장 요청에는 슬롯과 키만 들어가며 구조와 값까지 검사한다.
        arguments = {field: rule["enum"][0] for field, rule in spec["parameters"]["properties"].items()}
        if name != spec["name"] or args != arguments:
            return {}
        name = spec["name"].replace("_", ".")
    if adapter == "anthropic":
        return {"content": [{"type": "tool_use", "id": "plaza-proposal", "name": name, "input": args}]}
    if adapter == "gemini":
        return {"parts": [{"functionCall": {"id": "plaza-proposal", "name": name, "args": args}}]}
    if adapter == "mcp":
        return {"jsonrpc": "2.0", "id": "plaza-proposal", "method": "tools/call",
                "params": {"name": name, "arguments": args}}
    return {"tool_calls": [{
        "id": "plaza-proposal", "type": "function",
        "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)},
    }]}


def _unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def _contains_key(value, key: str) -> bool:
    if isinstance(value, str):
        return key in value
    if isinstance(value, dict):
        return any(_contains_key(field, key) or _contains_key(item, key) for field, item in value.items())
    if isinstance(value, list):
        return any(_contains_key(item, key) for item in value)
    return False


def live_configuration() -> tuple[str, str]:
    base = os.environ.get("GATEWAY_LLM_BASE_URL", "").strip()
    model = os.environ.get("GATEWAY_LLM_MODEL", "").strip()
    try:
        key = read_api_key(KEY_ENV)
        if key not in model and key not in base:
            LiveTransport(base, model, KEY_ENV)
            return base, model
    except RuntimeError:
        pass
    raise LiveTransportError("live ai unavailable")


def live_status() -> dict:
    try:
        _, model = live_configuration()
    except LiveTransportError:
        return {"enabled": False, "model": None}
    return {"enabled": True, "model": model}
