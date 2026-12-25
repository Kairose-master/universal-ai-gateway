"""로컬 모의 퍼실리테이터.

POST /verify 는 상태를 바꾸지 않는다. POST /settle 은 같은 nonce의 두 번째 호출을 거부한다.
서명은 authorization 정규화 JSON에 대한 Ed25519다. 응답은 mock 이다.
"""

from __future__ import annotations

import hashlib
import json
import threading
from collections.abc import Callable, Mapping

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from pydantic import ValidationError

from ._http import LoopbackSite
from .codec import authorization_signing_bytes, canonical_json, dumps_model, loads_object
from .networks import allowed_networks, lookup_network
from .types import (
    Authorization,
    FacilitatorRequest,
    FacilitatorRequestV1,
    FacilitatorRequestV2,
    PaymentRequirements,
    PaymentRequirementsV1,
    SettleResponse,
    VerifyResponse,
)

Clock = Callable[[], int]


class MockFacilitator:
    """127.0.0.1 에 /verify, /settle, /supported 를 연다."""

    def __init__(
        self,
        verifying_keys: Mapping[str, Ed25519PublicKey],
        clock: Clock,
        host: str = "127.0.0.1",
        port: int = 0,
    ) -> None:
        if not isinstance(verifying_keys, Mapping) or not verifying_keys:
            raise ValueError("verifying key is required")
        keys: dict[str, Ed25519PublicKey] = {}
        for address, key in verifying_keys.items():
            if type(address) is not str or address == "":
                raise ValueError("signer address is empty")
            if not isinstance(key, Ed25519PublicKey):
                raise TypeError("verifying key must be Ed25519PublicKey")
            keys[address] = key
        if not callable(clock):
            raise TypeError("clock must be callable")
        self._keys = keys
        self._clock = clock
        self._used: set[tuple[str, str, str]] = set()
        self._lock = threading.Lock()
        self.verify_calls = 0
        self.settle_calls = 0
        self.settle_successes = 0
        self._supported = _supported_body()
        self._site = LoopbackSite(self._handle, host=host, port=port)

    @property
    def base_url(self) -> str:
        if not self._site.base_url:
            raise ValueError("server is not running")
        return self._site.base_url

    def start(self) -> str:
        return self._site.start()

    def close(self) -> None:
        self._site.close()

    def __enter__(self) -> MockFacilitator:
        self.start()
        return self

    def __exit__(self, *exc: object) -> bool:
        self.close()
        return False

    def _handle(self, method: str, path: str, headers, body: bytes):
        del headers
        if method == "GET" and path == "/supported":
            return 200, {}, self._supported
        if method == "POST" and path == "/verify":
            request = _parse_request(body)
            with self._lock:
                self.verify_calls += 1
            return 200, {}, dumps_model(self.verify(request))
        if method == "POST" and path == "/settle":
            request = _parse_request(body)
            with self._lock:
                self.settle_calls += 1
            return 200, {}, dumps_model(self.settle(request))
        if method in {"GET", "POST"}:
            return 404, {}, b'{"error":"not found","mock":true}'
        return 405, {}, b'{"error":"method not allowed","mock":true}'

    def verify(self, request: FacilitatorRequest) -> VerifyResponse:
        """읽기 전용 검증. nonce 집합을 바꾸지 않는다."""
        payer, reason = self._assess(request)
        if reason is None:
            return VerifyResponse(isValid=True, payer=payer, mock=True)
        return VerifyResponse(isValid=False, invalidReason=reason, payer=payer, mock=True)

    def settle(self, request: FacilitatorRequest) -> SettleResponse:
        """검증을 통과한 nonce를 한 번만 확정한다."""
        payer, reason = self._assess(request)
        network = request.paymentRequirements.network
        if reason is not None:
            return _failure(network, payer, reason)
        key = _nonce_key(request)
        with self._lock:
            if key in self._used:
                return _failure(network, payer, "nonce_already_used")
            self._used.add(key)
            self.settle_successes += 1
        return SettleResponse(
            success=True,
            payer=payer,
            transaction=_mock_transaction(_authorization(request)),
            network=network,
            amount=_amount(request.paymentRequirements),
            mock=True,
        )

    def _assess(self, request: FacilitatorRequest) -> tuple[str, str | None]:
        requirements = request.paymentRequirements
        authorization = _authorization(request)
        payer = authorization.from_
        accepted = _accepted(request)
        if accepted.scheme != requirements.scheme:
            return payer, "scheme_mismatch"
        if accepted.network != requirements.network:
            return payer, "network_mismatch"
        network = lookup_network(requirements.network)
        if requirements.asset != network.asset or accepted.asset != requirements.asset:
            return payer, "asset_mismatch"
        if accepted.pay_to != requirements.payTo:
            return payer, "payto_mismatch"
        amount = _amount(requirements)
        if accepted.amount != amount:
            return payer, "invalid_exact_evm_payload_authorization_value_mismatch"
        if accepted.timeout != requirements.maxTimeoutSeconds or accepted.extra_json != canonical_json(requirements.extra):
            return payer, "requirements_mismatch"
        if not self._signature_ok(authorization, request.paymentPayload.payload.signature):
            return payer, "invalid_signature"
        if authorization.value != amount:
            return payer, "invalid_exact_evm_payload_authorization_value_mismatch"
        if authorization.to != requirements.payTo:
            return payer, "payto_mismatch"
        now = self._clock()
        if type(now) is not int or now < 0:
            raise RuntimeError("clock must return a non-negative int")
        if now < int(authorization.validAfter):
            return payer, "authorization_not_yet_valid"
        if now >= int(authorization.validBefore):
            return payer, "authorization_expired"
        if self._nonce_used(_nonce_key(request)):
            return payer, "nonce_already_used"
        return payer, None

    def _signature_ok(self, authorization: Authorization, signature: str) -> bool:
        key = self._keys.get(authorization.from_)
        if key is None or not signature.startswith("0x") or len(signature) != 130:
            return False
        try:
            raw = bytes.fromhex(signature[2:])
        except ValueError:
            return False
        try:
            key.verify(raw, authorization_signing_bytes(authorization))
        except InvalidSignature:
            return False
        return True

    def _nonce_used(self, key: tuple[str, str, str]) -> bool:
        with self._lock:
            return key in self._used


class _Accepted:
    def __init__(self, scheme, network, asset, pay_to, amount, timeout, extra_json) -> None:
        self.scheme = scheme
        self.network = network
        self.asset = asset
        self.pay_to = pay_to
        self.amount = amount
        self.timeout = timeout
        self.extra_json = extra_json


def _supported_body() -> bytes:
    kinds = []
    for network in allowed_networks():
        kinds.append(
            {
                "extra": {"facilitator": "mock"},
                "network": network.caip2,
                "scheme": "exact",
                "x402Version": 2,
            }
        )
        if network.v1_name is not None:
            kinds.append(
                {
                    "extra": {"facilitator": "mock"},
                    "network": network.v1_name,
                    "scheme": "exact",
                    "x402Version": 1,
                }
            )
    document = {"extensions": [], "kinds": kinds, "mock": True, "signers": {}}
    return json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _parse_request(body: bytes) -> FacilitatorRequest:
    data = loads_object(body)
    version = data.get("x402Version")
    if version == 2:
        model = FacilitatorRequestV2
    elif version == 1:
        model = FacilitatorRequestV1
    else:
        raise ValueError("x402Version mismatch")
    try:
        return model.model_validate(data)
    except ValidationError as exc:
        raise ValueError("schema rejected") from exc


def _authorization(request: FacilitatorRequest) -> Authorization:
    return request.paymentPayload.payload.authorization


def _amount(requirements: PaymentRequirements | PaymentRequirementsV1) -> str:
    if isinstance(requirements, PaymentRequirements):
        return requirements.amount
    return requirements.maxAmountRequired


def _accepted(request: FacilitatorRequest) -> _Accepted:
    requirements = request.paymentRequirements
    if isinstance(request, FacilitatorRequestV2):
        accepted = request.paymentPayload.accepted
        return _Accepted(
            accepted.scheme,
            accepted.network,
            accepted.asset,
            accepted.payTo,
            accepted.amount,
            accepted.maxTimeoutSeconds,
            canonical_json(accepted.extra),
        )
    payload = request.paymentPayload
    return _Accepted(
        payload.scheme,
        payload.network,
        requirements.asset,
        requirements.payTo,
        _amount(requirements),
        requirements.maxTimeoutSeconds,
        canonical_json(requirements.extra),
    )


def _nonce_key(request: FacilitatorRequest) -> tuple[str, str, str]:
    authorization = _authorization(request)
    network = lookup_network(request.paymentRequirements.network).caip2
    return (network, authorization.from_, authorization.nonce.lower())


def _mock_transaction(authorization: Authorization) -> str:
    digest = hashlib.sha256(authorization_signing_bytes(authorization)).hexdigest()
    return "mock:" + digest


def _failure(network: str, payer: str | None, reason: str) -> SettleResponse:
    return SettleResponse(
        success=False,
        errorReason=reason,
        payer=payer,
        transaction="",
        network=network,
        mock=True,
    )
