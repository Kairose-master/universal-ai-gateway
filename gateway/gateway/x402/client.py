"""결제 헤더 생성과 루프백 402 조회.

`build_payment_header`는 헤더 문자열만 만들고 소켓을 열지 않는다.
`fetch_requirements`는 루프백 URL에만 GET을 보낸다.
"""

from __future__ import annotations

import httpx
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from pydantic import ValidationError

from ._http import require_loopback_url
from .codec import (
    MAX_HEADER_BYTES,
    PAYMENT_REQUIRED_HEADER,
    authorization_signing_bytes,
    decode_payment_required_body,
    decode_payment_required_header,
    encode_payment_signature_header,
)
from .networks import lookup_network
from .types import (
    Authorization,
    ExactPayload,
    PaymentPayload,
    PaymentPayloadV1,
    PaymentRequired,
    PaymentRequiredV1,
    PaymentRequirements,
    PaymentRequirementsV1,
    _NONCE,
    amount_of,
)

__all__ = ["MockSigner", "build_payment_header", "fetch_requirements"]


class MockSigner:
    """호출자가 넘긴 Ed25519 키로 authorization 바이트에 서명한다."""

    def __init__(self, private_key: Ed25519PrivateKey, address: str) -> None:
        if not isinstance(private_key, Ed25519PrivateKey):
            raise TypeError("private key must be an in-memory Ed25519 key")
        if type(address) is not str or address == "":
            raise ValueError("address format rejected")
        self._private = private_key
        self.address = address

    def __repr__(self) -> str:
        return f"MockSigner(address={self.address!r})"

    @property
    def public_key(self) -> Ed25519PublicKey:
        return self._private.public_key()

    def sign(self, message: bytes) -> bytes:
        if type(message) is not bytes:
            raise TypeError("message must be bytes")
        return self._private.sign(message)


def build_payment_header(requirements, signer, now, nonce, version) -> str:
    """accepts 항목 하나로 PAYMENT-SIGNATURE 또는 X-PAYMENT 값을 만든다."""
    if type(now) is not int or now < 0:
        raise ValueError("now must be a non-negative int")
    if version not in (1, 2):
        raise ValueError("version must be 1 or 2")
    if not isinstance(signer, MockSigner):
        raise TypeError("signer must be MockSigner")
    if type(nonce) is not str or _NONCE.fullmatch(nonce) is None:
        raise ValueError("nonce must be 32 bytes hex")
    if version == 2 and not isinstance(requirements, PaymentRequirements):
        raise TypeError("v2 requirements required")
    if version == 1 and not isinstance(requirements, PaymentRequirementsV1):
        raise TypeError("v1 requirements required")
    try:
        authorization = Authorization.model_validate(
            {
                "from": signer.address,
                "to": requirements.payTo,
                "value": amount_of(requirements),
                "validAfter": str(now),
                "validBefore": str(now + requirements.maxTimeoutSeconds),
                "nonce": nonce,
            }
        )
        signature = "0x" + signer.sign(authorization_signing_bytes(authorization)).hex()
        exact = ExactPayload(signature=signature, authorization=authorization)
        if version == 2:
            payload = PaymentPayload(x402Version=2, accepted=requirements, payload=exact)
            return encode_payment_signature_header(payload)
        network = lookup_network(requirements.network)
        if network.v1_name is None:
            raise ValueError("network has no v1 name")
        legacy = PaymentPayloadV1(
            x402Version=1,
            scheme="exact",
            network=network.v1_name,
            payload=exact,
        )
        return encode_payment_signature_header(legacy)
    except ValidationError as exc:
        raise ValueError("schema rejected") from exc


def fetch_requirements(url: str) -> PaymentRequired | PaymentRequiredV1:
    """루프백 GET의 402에서 결제 요구를 읽는다."""
    require_loopback_url(url)
    with httpx.Client(trust_env=False, follow_redirects=False, timeout=5.0) as client:
        response = client.get(url)
    if response.status_code != 402:
        raise ValueError("payment required status missing")
    if len(response.content) > MAX_HEADER_BYTES:
        raise ValueError("response exceeds 16KiB")
    header = response.headers.get(PAYMENT_REQUIRED_HEADER)
    if header:
        return decode_payment_required_header(header)
    return decode_payment_required_body(response.content)
