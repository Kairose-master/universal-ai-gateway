"""x402 HTTP 헤더 이름과 base64 JSON 코덱.

같은 모델은 키 정렬과 공백 없는 JSON으로 같은 바이트를 낸다.
디코드 입력은 16KiB를 넘기면 ValueError다.
"""

from __future__ import annotations

import base64
import json
from typing import Any

from pydantic import BaseModel, ValidationError

from .types import (
    PaymentPayload,
    PaymentPayloadV1,
    PaymentRequired,
    PaymentRequiredV1,
    SettleResponse,
)

PAYMENT_REQUIRED_HEADER = "PAYMENT-REQUIRED"
PAYMENT_SIGNATURE_HEADER = "PAYMENT-SIGNATURE"
PAYMENT_RESPONSE_HEADER = "PAYMENT-RESPONSE"
X_PAYMENT_HEADER = "X-PAYMENT"
X_PAYMENT_RESPONSE_HEADER = "X-PAYMENT-RESPONSE"

MAX_HEADER_BYTES = 16 * 1024


def canonical_json(model: BaseModel) -> str:
    """키를 정렬하고 공백을 뺀 JSON 문자열."""
    payload = model.model_dump(mode="json", by_alias=True, exclude_none=True)
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def dumps_model(model: BaseModel) -> bytes:
    raw = canonical_json(model).encode("utf-8")
    if len(raw) > MAX_HEADER_BYTES:
        raise ValueError("document exceeds 16KiB")
    return raw


def authorization_signing_bytes(authorization: BaseModel) -> bytes:
    """Ed25519가 덮는 authorization 정규화 바이트."""
    return dumps_model(authorization)


def _pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
    data: dict[str, Any] = {}
    for key, value in items:
        if key in data:
            raise ValueError("duplicate json key")
        data[key] = value
    return data


def loads_object(raw: bytes) -> dict[str, Any]:
    if len(raw) > MAX_HEADER_BYTES:
        raise ValueError("document exceeds 16KiB")
    try:
        text = raw.decode("utf-8")
        data = json.loads(text, object_pairs_hook=_pairs)
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("document is not json") from exc
    if not isinstance(data, dict):
        raise ValueError("json must be an object")
    return data


def _validate(model: type[BaseModel], data: dict[str, Any]) -> BaseModel:
    try:
        return model.model_validate(data)
    except ValidationError as exc:
        raise ValueError("schema rejected") from exc


def _decode_header(value: str) -> dict[str, Any]:
    if type(value) is not str:
        raise ValueError("header must be a string")
    try:
        encoded = value.encode("ascii")
    except UnicodeEncodeError as exc:
        raise ValueError("header is not base64") from exc
    if len(encoded) > MAX_HEADER_BYTES:
        raise ValueError("header exceeds 16KiB")
    try:
        raw = base64.b64decode(encoded, validate=True)
    except Exception as exc:
        raise ValueError("header is not base64") from exc
    return loads_object(raw)


def _encode_header(model: BaseModel) -> str:
    return base64.b64encode(dumps_model(model)).decode("ascii")


def encode_payment_required_header(payment_required: PaymentRequired) -> str:
    if not isinstance(payment_required, PaymentRequired):
        raise ValueError("v2 payment required required")
    return _encode_header(payment_required)


def decode_payment_required_header(value: str) -> PaymentRequired:
    found = _validate(PaymentRequired, _decode_header(value))
    assert isinstance(found, PaymentRequired)
    return found


def encode_payment_required_body(payment_required: PaymentRequiredV1) -> bytes:
    if not isinstance(payment_required, PaymentRequiredV1):
        raise ValueError("v1 payment required required")
    return dumps_model(payment_required)


def decode_payment_required_body(raw: bytes) -> PaymentRequiredV1:
    found = _validate(PaymentRequiredV1, loads_object(raw))
    assert isinstance(found, PaymentRequiredV1)
    return found


def encode_payment_signature_header(payload: PaymentPayload | PaymentPayloadV1) -> str:
    if not isinstance(payload, (PaymentPayload, PaymentPayloadV1)):
        raise ValueError("payment payload required")
    return _encode_header(payload)


def decode_payment_signature_header(
    value: str, *, version: int | None = None
) -> PaymentPayload | PaymentPayloadV1:
    data = _decode_header(value)
    found = data.get("x402Version")
    if version is not None and found != version:
        raise ValueError("x402Version mismatch")
    if found == 2:
        parsed = _validate(PaymentPayload, data)
        assert isinstance(parsed, PaymentPayload)
        return parsed
    if found == 1:
        parsed = _validate(PaymentPayloadV1, data)
        assert isinstance(parsed, PaymentPayloadV1)
        return parsed
    raise ValueError("x402Version mismatch")


def encode_payment_response_header(settle_response: SettleResponse) -> str:
    if not isinstance(settle_response, SettleResponse):
        raise ValueError("settle response required")
    return _encode_header(settle_response)


def decode_payment_response_header(value: str) -> SettleResponse:
    found = _validate(SettleResponse, _decode_header(value))
    assert isinstance(found, SettleResponse)
    return found
