"""로컬 모의 판매 서버.

GET /premium-data 는 결제 헤더가 없으면 402를 돌려준다.
결제 헤더가 있으면 모의 퍼실리테이터 verify, 고정 본문 준비, settle 순서로 처리한다.
"""

from __future__ import annotations

import json
import threading
from dataclasses import dataclass
from urllib.parse import urlsplit

import httpx
from pydantic import ValidationError

from ._http import LoopbackSite, require_loopback_url
from .codec import (
    PAYMENT_REQUIRED_HEADER,
    PAYMENT_RESPONSE_HEADER,
    PAYMENT_SIGNATURE_HEADER,
    X_PAYMENT_HEADER,
    X_PAYMENT_RESPONSE_HEADER,
    decode_payment_signature_header,
    dumps_model,
    encode_payment_required_body,
    encode_payment_required_header,
    encode_payment_response_header,
    loads_object,
)
from .networks import lookup_network
from .types import (
    ExactExtra,
    FacilitatorRequestV1,
    FacilitatorRequestV2,
    PaymentPayload,
    PaymentPayloadV1,
    PaymentRequired,
    PaymentRequiredV1,
    PaymentRequirements,
    PaymentRequirementsV1,
    ResourceInfo,
    SettleResponse,
    VerifyResponse,
    atomic_decimal,
)

PREMIUM_BODY = b'{"data":"premium","mock":true}'
_TIMEOUT_SECONDS = 60


@dataclass
class CallCounters:
    payment_required: int = 0
    verify: int = 0
    settle: int = 0


class MockMerchant:
    """127.0.0.1 의 /premium-data. 가격·수취인·네트워크는 생성 인자다."""

    def __init__(
        self,
        *,
        facilitator_url: str,
        amount: str,
        pay_to: str,
        network: str,
        version: int = 2,
        resource_url: str = "http://127.0.0.1/premium-data",
        host: str = "127.0.0.1",
        port: int = 0,
    ) -> None:
        require_loopback_url(facilitator_url)
        require_loopback_url(resource_url)
        parts = urlsplit(facilitator_url)
        if parts.path not in {"", "/"} or parts.query or parts.fragment:
            raise ValueError("facilitator url path must be empty")
        if version not in (1, 2):
            raise ValueError("version must be 1 or 2")
        selected = lookup_network(network)
        if version == 1 and selected.v1_name is None:
            raise ValueError("network has no v1 name")
        self._version = version
        self._facilitator_url = facilitator_url.rstrip("/")
        self._network = selected
        self._amount = atomic_decimal(amount)
        self._resource_url = resource_url
        extra = ExactExtra(name=selected.asset_name, version=selected.asset_version)
        if not selected.mock:
            extra = ExactExtra(
                name=selected.asset_name,
                version=selected.asset_version,
                assetTransferMethod="eip3009",
                paymentFlow="authorization",
            )
        if version == 2:
            self._requirements = PaymentRequirements(
                scheme="exact",
                network=selected.caip2,
                amount=self._amount,
                asset=selected.asset,
                payTo=pay_to,
                maxTimeoutSeconds=_TIMEOUT_SECONDS,
                extra=extra,
            )
            required = PaymentRequired(
                x402Version=2,
                error="mock payment required",
                resource=ResourceInfo(
                    url=resource_url,
                    description="premium data",
                    mimeType="application/json",
                ),
                accepts=[self._requirements],
                mock=True,
            )
            self._challenge_header = encode_payment_required_header(required)
            self._challenge_body = b"{}"
        else:
            assert selected.v1_name is not None
            self._requirements = PaymentRequirementsV1(
                scheme="exact",
                network=selected.v1_name,
                maxAmountRequired=self._amount,
                asset=selected.asset,
                payTo=pay_to,
                resource=resource_url,
                description="premium data",
                mimeType="application/json",
                maxTimeoutSeconds=_TIMEOUT_SECONDS,
                extra=extra,
            )
            required_v1 = PaymentRequiredV1(
                x402Version=1,
                error="mock payment required",
                accepts=[self._requirements],
                mock=True,
            )
            self._challenge_header = ""
            self._challenge_body = encode_payment_required_body(required_v1)
        self.counters = CallCounters()
        self._events: list[str] = []
        self._lock = threading.Lock()
        self._client: httpx.Client | None = None
        self._site = LoopbackSite(self._handle, host=host, port=port)

    @property
    def base_url(self) -> str:
        if not self._site.base_url:
            raise ValueError("server is not running")
        return self._site.base_url

    @property
    def premium_url(self) -> str:
        return self.base_url + "/premium-data"

    @property
    def events(self) -> tuple[str, ...]:
        with self._lock:
            return tuple(self._events)

    def start(self) -> str:
        created = self._client is None
        if created:
            self._client = httpx.Client(trust_env=False, follow_redirects=False, timeout=5.0)
        try:
            return self._site.start()
        except Exception:
            if created and self._client is not None:
                self._client.close()
                self._client = None
            raise

    def close(self) -> None:
        self._site.close()
        if self._client is not None:
            self._client.close()
            self._client = None

    def __enter__(self) -> MockMerchant:
        self.start()
        return self

    def __exit__(self, *exc: object) -> bool:
        self.close()
        return False

    def _handle(self, method: str, path: str, headers, body: bytes):
        del body
        if method == "GET" and path == "/counters":
            return 200, {}, self._counters_body()
        if path != "/premium-data":
            return 404, {}, b'{"error":"not found","mock":true}'
        if method != "GET":
            return 405, {}, b'{"error":"method not allowed","mock":true}'
        header_name = X_PAYMENT_HEADER if self._version == 1 else PAYMENT_SIGNATURE_HEADER
        raw = _one_header(headers, header_name)
        if raw is None:
            return self._challenge()
        payload = decode_payment_signature_header(raw, version=self._version)
        verified = self._post("/verify", payload)
        self._note("verify", verify=1)
        if not verified.isValid:
            return self._reject(reason=verified.invalidReason)
        self._note("resource")
        premium = PREMIUM_BODY
        self._note("settle")
        settled = self._post("/settle", payload)
        if not settled.success:
            return self._reject(settled=settled)
        self._note_settle()
        name = X_PAYMENT_RESPONSE_HEADER if self._version == 1 else PAYMENT_RESPONSE_HEADER
        return 200, {name: encode_payment_response_header(settled)}, premium

    def _challenge(self):
        with self._lock:
            self.counters.payment_required += 1
        if self._version == 1:
            return 402, {}, self._challenge_body
        return 402, {PAYMENT_REQUIRED_HEADER: self._challenge_header}, self._challenge_body

    def _reject(self, settled: SettleResponse | None = None, reason: str | None = None):
        with self._lock:
            self.counters.payment_required += 1
        if settled is not None:
            name = X_PAYMENT_RESPONSE_HEADER if self._version == 1 else PAYMENT_RESPONSE_HEADER
            document = {"error": "payment failed", "errorReason": settled.errorReason, "mock": True}
            body = json.dumps(document, sort_keys=True, separators=(",", ":")).encode("utf-8")
            return 402, {name: encode_payment_response_header(settled)}, body
        document = {"error": "payment failed", "invalidReason": reason, "mock": True}
        body = json.dumps(document, sort_keys=True, separators=(",", ":")).encode("utf-8")
        if self._version == 1:
            return 402, {}, body
        return 402, {PAYMENT_REQUIRED_HEADER: self._challenge_header}, body

    def _post(self, path: str, payload: PaymentPayload | PaymentPayloadV1):
        if self._client is None:
            raise RuntimeError("merchant is not running")
        if self._version == 2:
            assert isinstance(payload, PaymentPayload)
            assert isinstance(self._requirements, PaymentRequirements)
            request = FacilitatorRequestV2(
                x402Version=2,
                paymentPayload=payload,
                paymentRequirements=self._requirements,
            )
        else:
            assert isinstance(payload, PaymentPayloadV1)
            assert isinstance(self._requirements, PaymentRequirementsV1)
            request = FacilitatorRequestV1(
                x402Version=1,
                paymentPayload=payload,
                paymentRequirements=self._requirements,
            )
        response = self._client.post(
            self._facilitator_url + path,
            content=dumps_model(request),
            headers={"content-type": "application/json"},
        )
        if response.status_code == 400:
            raise ValueError("facilitator rejected the request")
        if response.status_code != 200:
            raise RuntimeError("facilitator unavailable")
        data = loads_object(response.content)
        model = VerifyResponse if path == "/verify" else SettleResponse
        try:
            return model.model_validate(data)
        except ValidationError as exc:
            raise RuntimeError("facilitator response rejected") from exc

    def _note(self, event: str, verify: int = 0) -> None:
        with self._lock:
            self._events.append(event)
            self.counters.verify += verify

    def _note_settle(self) -> None:
        with self._lock:
            self.counters.settle += 1

    def _counters_body(self) -> bytes:
        with self._lock:
            document = {
                "mock": True,
                "payment_required": self.counters.payment_required,
                "settle": self.counters.settle,
                "verify": self.counters.verify,
            }
        return json.dumps(document, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _one_header(headers, name: str) -> str | None:
    values = list(headers.get_all(name) or [])
    if not values:
        return None
    if len(values) != 1 or type(values[0]) is not str:
        raise ValueError("duplicate payment header")
    return values[0]
