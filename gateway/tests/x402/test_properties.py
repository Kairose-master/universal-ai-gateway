"""X402-P1~P6 모의 x402 헤더, 흐름, 거부, 재현성."""

from __future__ import annotations

import base64
import json
import re
from contextlib import contextmanager
from pathlib import Path

import httpx
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from gateway.x402 import (
    BASE_SEPOLIA,
    PAYMENT_REQUIRED_HEADER,
    PAYMENT_RESPONSE_HEADER,
    PAYMENT_SIGNATURE_HEADER,
    PREMIUM_BODY,
    X_PAYMENT_HEADER,
    X_PAYMENT_RESPONSE_HEADER,
    Authorization,
    MockFacilitator,
    MockMerchant,
    MockSigner,
    PaymentRequired,
    authorization_signing_bytes,
    build_payment_header,
    decode_payment_required_body,
    decode_payment_required_header,
    decode_payment_response_header,
    decode_payment_signature_header,
    encode_payment_required_header,
    encode_payment_signature_header,
    fetch_requirements,
    lookup_network,
)
from gateway.x402.codec import dumps_model
from gateway.x402.types import ExactExtra, FacilitatorRequestV2, PaymentRequirements, ResourceInfo

PAYER = "0x857b06519E91e3A54538791bDbb0E22373e36b66"
PAYTO = "0x209693Bc6afc0C5328bA36FaF03C514EF312287C"
OTHER_PAYTO = "0x0000000000000000000000000000000000000001"
NOW = 1_700_000_000
AMOUNT = "10000"
_PACKAGE = Path(__file__).resolve().parents[2] / "gateway" / "x402"
_MAINNET = re.compile(r"eip155:8453(?!\d)")
_PRIVATE_KEY = re.compile(r"0x[0-9a-fA-F]{64}(?![0-9a-fA-F])")


def _nonce(byte: int = 0x11) -> str:
    return "0x" + f"{byte:02x}" * 32


def _signer(address: str = PAYER, seed: bytes = bytes(range(32))) -> MockSigner:
    return MockSigner(Ed25519PrivateKey.from_private_bytes(seed), address)


def _client() -> httpx.Client:
    return httpx.Client(trust_env=False, follow_redirects=False, timeout=5.0)


@contextmanager
def _pair(clock, *, network="eip155:84532", version=2, amount=AMOUNT, pay_to=PAYTO, address=PAYER, seed=bytes(range(32))):
    person = _signer(address, seed)
    facilitator = MockFacilitator({person.address: person.public_key}, clock=clock)
    facilitator.start()
    try:
        merchant = MockMerchant(
            facilitator_url=facilitator.base_url,
            amount=amount,
            pay_to=pay_to,
            network=network,
            version=version,
            resource_url="http://127.0.0.1/premium-data",
        )
        merchant.start()
        try:
            yield facilitator, merchant, person
        finally:
            merchant.close()
    finally:
        facilitator.close()


def _sample_required() -> PaymentRequired:
    extra = ExactExtra(name="USDC", version="2", assetTransferMethod="eip3009", paymentFlow="authorization")
    item = PaymentRequirements(
        scheme="exact",
        network="eip155:84532",
        amount=AMOUNT,
        asset=BASE_SEPOLIA.asset,
        payTo=PAYTO,
        maxTimeoutSeconds=60,
        extra=extra,
    )
    return PaymentRequired(
        x402Version=2,
        error="mock payment required",
        resource=ResourceInfo(
            url="http://127.0.0.1/premium-data",
            description="premium data",
            mimeType="application/json",
        ),
        accepts=[item],
        mock=True,
    )


def _reencode(payload: dict) -> str:
    raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return base64.b64encode(raw).decode("ascii")


def _paid(merchant, person, now, nonce, version, requirements):
    header = build_payment_header(requirements, person, now, nonce, version)
    name = X_PAYMENT_HEADER if version == 1 else PAYMENT_SIGNATURE_HEADER
    with _client() as client:
        paid = client.get(merchant.premium_url, headers={name: header})
    return header, paid


# --- X402-P1 -----------------------------------------------------------------


def test_x402_p1_header_names_match_the_spec():
    """X402-P1 v2·v1 헤더 이름 상수는 스펙 문자열과 같다."""
    assert PAYMENT_REQUIRED_HEADER == "PAYMENT-REQUIRED"
    assert PAYMENT_SIGNATURE_HEADER == "PAYMENT-SIGNATURE"
    assert PAYMENT_RESPONSE_HEADER == "PAYMENT-RESPONSE"
    assert X_PAYMENT_HEADER == "X-PAYMENT"
    assert X_PAYMENT_RESPONSE_HEADER == "X-PAYMENT-RESPONSE"


def test_x402_p1_header_names_match_the_installed_package():
    """X402-P1 공식 x402 패키지가 있으면 헤더 상수 값이 같다."""
    pytest.importorskip("x402")
    from x402.http import constants as official

    assert PAYMENT_SIGNATURE_HEADER == official.PAYMENT_SIGNATURE_HEADER
    assert PAYMENT_REQUIRED_HEADER == official.PAYMENT_REQUIRED_HEADER
    assert PAYMENT_RESPONSE_HEADER == official.PAYMENT_RESPONSE_HEADER
    assert X_PAYMENT_HEADER == official.X_PAYMENT_HEADER
    assert X_PAYMENT_RESPONSE_HEADER == official.X_PAYMENT_RESPONSE_HEADER


# --- X402-P2 -----------------------------------------------------------------


def test_x402_p2_roundtrip_and_stable_bytes():
    """X402-P2 같은 입력은 같은 바이트이고, 키 순서가 달라도 다시 인코드하면 같다."""
    required = _sample_required()
    first = encode_payment_required_header(required)
    second = encode_payment_required_header(required)
    assert first.encode("ascii") == second.encode("ascii")
    assert decode_payment_required_header(first) == required
    decoded = json.loads(base64.b64decode(first))

    def reversed_keys(value):
        if isinstance(value, dict):
            return {key: reversed_keys(value[key]) for key in reversed(tuple(value))}
        if isinstance(value, list):
            return [reversed_keys(item) for item in value]
        return value

    again = encode_payment_required_header(decode_payment_required_header(_reencode(reversed_keys(decoded))))
    assert again.encode("ascii") == first.encode("ascii")
    header = build_payment_header(required.accepts[0], _signer(), NOW, _nonce(), 2)
    assert decode_payment_signature_header(header, version=2).x402Version == 2
    assert encode_payment_signature_header(decode_payment_signature_header(header)) == header


@pytest.mark.parametrize(
    "mutate",
    [
        lambda data: data.update({"unknown": 1}),
        lambda data: data.update({"x402Version": 1}),
        lambda data: data["accepts"][0].update({"amount": 10000}),
        lambda data: data["accepts"][0].update({"amount": "1.5"}),
        lambda data: data["accepts"][0].update({"amount": "-1"}),
        lambda data: data["accepts"][0].update({"amount": "01"}),
        lambda data: data["accepts"][0].update({"amount": "1e2"}),
    ],
)
def test_x402_p2_schema_rejections(mutate):
    """X402-P2 알 수 없는 필드, 버전 불일치, 정수가 아닌 금액은 ValueError다."""
    data = json.loads(base64.b64decode(encode_payment_required_header(_sample_required())))
    mutate(data)
    with pytest.raises(ValueError):
        decode_payment_required_header(_reencode(data))


def test_x402_p2_codec_rejects_broken_input():
    """X402-P2 크기 초과, 잘못된 base64·JSON·중복 키는 ValueError다."""
    with pytest.raises(ValueError):
        decode_payment_required_header("A" * (16 * 1024 + 1))
    with pytest.raises(ValueError):
        decode_payment_required_header("!!!!")
    with pytest.raises(ValueError):
        decode_payment_required_header(base64.b64encode(b"not-json").decode("ascii"))
    with pytest.raises(ValueError):
        decode_payment_required_header(base64.b64encode(b"[]").decode("ascii"))
    duplicated = base64.b64encode(b'{"x402Version":2,"x402Version":2}').decode("ascii")
    with pytest.raises(ValueError):
        decode_payment_required_header(duplicated)


def test_x402_p2_merchant_rejects_a_broken_header():
    """X402-P2 판매 서버는 깨진 결제 헤더에 400을 주고 확정은 0건이다."""
    with _pair(lambda: NOW) as (_facilitator, merchant, _person):
        with _client() as client:
            response = client.get(merchant.premium_url, headers={PAYMENT_SIGNATURE_HEADER: "!!!!"})
        assert response.status_code == 400
        assert merchant.counters.settle == 0
        assert merchant.counters.verify == 0
        assert response.content != PREMIUM_BODY


# --- X402-P3 -----------------------------------------------------------------


def _assert_success(merchant, paid, response_header, network):
    assert paid.status_code == 200
    assert paid.content == PREMIUM_BODY
    settled = decode_payment_response_header(paid.headers[response_header])
    assert settled.success is True
    assert settled.mock is True
    assert settled.network == network
    assert settled.transaction.startswith("mock:")
    assert merchant.counters.payment_required == 1
    assert merchant.counters.verify == 1
    assert merchant.counters.settle == 1
    assert merchant.events == ("verify", "resource", "settle")


def test_x402_p3_v2_flow():
    """X402-P3 v2는 402 한 번 뒤 재요청으로 200과 응답 헤더를 받는다."""
    with _pair(lambda: NOW) as (_facilitator, merchant, person):
        with _client() as client:
            challenge = client.get(merchant.premium_url)
        assert challenge.status_code == 402
        assert PAYMENT_REQUIRED_HEADER in challenge.headers
        assert X_PAYMENT_HEADER not in challenge.headers
        required = decode_payment_required_header(challenge.headers[PAYMENT_REQUIRED_HEADER])
        _header, paid = _paid(merchant, person, NOW, _nonce(), 2, required.accepts[0])
        assert X_PAYMENT_RESPONSE_HEADER not in paid.headers
        _assert_success(merchant, paid, PAYMENT_RESPONSE_HEADER, "eip155:84532")


def test_x402_p3_mock_network_flow():
    """X402-P3 mock:test 도 402 1, verify 1, settle 1이다."""
    with _pair(lambda: NOW, network="mock:test", pay_to="mock-merchant", address="payer-1", seed=bytes(range(1, 33))) as (
        _facilitator,
        merchant,
        person,
    ):
        with _client() as client:
            challenge = client.get(merchant.premium_url)
        required = decode_payment_required_header(challenge.headers[PAYMENT_REQUIRED_HEADER])
        assert required.accepts[0].network == "mock:test"
        _header, paid = _paid(merchant, person, NOW, _nonce(0x22), 2, required.accepts[0])
        _assert_success(merchant, paid, PAYMENT_RESPONSE_HEADER, "mock:test")


def test_x402_p3_v1_flow():
    """X402-P3 v1은 JSON 본문 402와 X-PAYMENT 계열 헤더로 같은 횟수를 만든다."""
    with _pair(lambda: NOW, version=1) as (_facilitator, merchant, person):
        with _client() as client:
            challenge = client.get(merchant.premium_url)
        assert challenge.status_code == 402
        assert PAYMENT_REQUIRED_HEADER not in challenge.headers
        assert X_PAYMENT_RESPONSE_HEADER not in challenge.headers
        required = decode_payment_required_body(challenge.content)
        assert required.x402Version == 1
        assert required.accepts[0].network == "base-sepolia"
        assert required.accepts[0].maxAmountRequired == AMOUNT
        _header, paid = _paid(merchant, person, NOW, _nonce(0x33), 1, required.accepts[0])
        assert PAYMENT_RESPONSE_HEADER not in paid.headers
        assert PAYMENT_SIGNATURE_HEADER not in paid.headers
        _assert_success(merchant, paid, X_PAYMENT_RESPONSE_HEADER, "base-sepolia")
        with pytest.raises(ValueError):
            MockMerchant(
                facilitator_url="http://127.0.0.1:9",
                amount=AMOUNT,
                pay_to="mock-merchant",
                network="mock:test",
                version=1,
            )


# --- X402-P4 -----------------------------------------------------------------


def _challenge(merchant):
    with _client() as client:
        response = client.get(merchant.premium_url)
    assert response.status_code == 402
    return decode_payment_required_header(response.headers[PAYMENT_REQUIRED_HEADER]).accepts[0]


def _send(merchant, header):
    with _client() as client:
        return client.get(merchant.premium_url, headers={PAYMENT_SIGNATURE_HEADER: header})


def _resign(header, signer: MockSigner, **changes) -> str:
    payload = decode_payment_signature_header(header, version=2)
    data = payload.payload.authorization.model_dump(by_alias=True)
    data.update(changes)
    authorization = Authorization.model_validate(data)
    signature = "0x" + signer.sign(authorization_signing_bytes(authorization)).hex()
    exact = payload.payload.model_copy(update={"signature": signature, "authorization": authorization})
    return encode_payment_signature_header(payload.model_copy(update={"payload": exact}))


def test_x402_p4_rejections_settle_zero():
    """X402-P4 금액·수취인·네트워크 불일치, 만료, 잘못된 서명은 확정 0건이다."""
    cases = {
        "amount": ("invalid_exact_evm_payload_authorization_value_mismatch", lambda header, signer, _clock: _resign(header, signer, value="10001")),
        "payto": ("payto_mismatch", lambda header, signer, _clock: _resign(header, signer, to=OTHER_PAYTO)),
        "network": ("network_mismatch", lambda header, _signer, _clock: _retarget_network(header)),
        "expired": ("authorization_expired", lambda header, _signer, clock: _expire(header, clock)),
        "signature": ("invalid_signature", lambda header, _signer, _clock: _flip_signature(header)),
    }
    for name, (reason, edit) in cases.items():
        clock = [NOW]
        with _pair(lambda clock=clock: clock[0]) as (_facilitator, merchant, person):
            requirements = _challenge(merchant)
            header = build_payment_header(requirements, person, NOW, _nonce(), 2)
            edited = edit(header, person, clock)
            response = _send(merchant, edited)
            assert response.status_code == 402, name
            assert response.json()["invalidReason"] == reason
            assert response.content != PREMIUM_BODY
            assert merchant.counters.settle == 0
            assert merchant.counters.verify == 1
            assert "resource" not in merchant.events
            assert "settle" not in merchant.events


def _retarget_network(header: str) -> str:
    payload = decode_payment_signature_header(header, version=2)
    accepted = payload.accepted.model_copy(update={"network": "mock:test"})
    return encode_payment_signature_header(payload.model_copy(update={"accepted": accepted}))


def _expire(header: str, clock: list[int]) -> str:
    clock[0] = NOW + 60
    return header


def _flip_signature(header: str) -> str:
    payload = decode_payment_signature_header(header, version=2)
    signature = payload.payload.signature
    last = "0" if signature[-1] != "0" else "1"
    exact = payload.payload.model_copy(update={"signature": signature[:-1] + last})
    return encode_payment_signature_header(payload.model_copy(update={"payload": exact}))


def test_x402_p4_nonce_reuse_adds_no_settlement():
    """X402-P4 verify는 nonce를 소비하지 않고, 두 번째 settle과 재요청은 추가 확정이 없다."""
    with _pair(lambda: NOW) as (facilitator, merchant, person):
        requirements = _challenge(merchant)
        header = build_payment_header(requirements, person, NOW, _nonce(0x44), 2)
        payload = decode_payment_signature_header(header, version=2)
        request = FacilitatorRequestV2(
            x402Version=2,
            paymentPayload=payload,
            paymentRequirements=payload.accepted,
        )
        raw = dumps_model(request)
        with _client() as client:
            first = client.post(facilitator.base_url + "/verify", content=raw)
            second = client.post(facilitator.base_url + "/verify", content=raw)
            assert first.json()["isValid"] is True
            assert second.json()["isValid"] is True
            assert facilitator.settle_successes == 0
            settled = client.post(facilitator.base_url + "/settle", content=raw)
            replay = client.post(facilitator.base_url + "/settle", content=raw)
        assert settled.json()["success"] is True
        assert replay.json()["success"] is False
        assert replay.json()["errorReason"] == "nonce_already_used"
        assert facilitator.settle_successes == 1
        paid = _send(merchant, header)
        assert paid.status_code == 402
        assert paid.json()["invalidReason"] == "nonce_already_used"
        again = _send(merchant, header)
        assert again.status_code == 402
        assert merchant.counters.settle == 0


def test_x402_p4_merchant_replay_does_not_settle_again():
    """X402-P4 판매 서버에서 같은 결제 헤더의 재요청은 확정을 늘리지 않는다."""
    with _pair(lambda: NOW) as (_facilitator, merchant, person):
        requirements = _challenge(merchant)
        header = build_payment_header(requirements, person, NOW, _nonce(0x55), 2)
        first = _send(merchant, header)
        assert first.status_code == 200
        assert merchant.counters.settle == 1
        replay = _send(merchant, header)
        assert replay.status_code == 402
        assert replay.json()["invalidReason"] == "nonce_already_used"
        assert replay.content != PREMIUM_BODY
        assert merchant.counters.settle == 1


# --- X402-P5 -----------------------------------------------------------------


def test_x402_p5_rejects_mainnet_and_remote_hosts(monkeypatch):
    """X402-P5 표 밖 네트워크와 루프백이 아닌 호스트는 ValueError이고 헤더 생성은 소켓을 열지 않는다."""
    for name in ("eip155:8453", "eip155:1", "base", ""):
        with pytest.raises(ValueError):
            lookup_network(name)
    assert lookup_network("eip155:84532") is BASE_SEPOLIA
    assert lookup_network("base-sepolia").caip2 == "eip155:84532"
    assert lookup_network("mock:test").asset == "mock:usdc"

    def forbid_get(*_args, **_kwargs):
        raise AssertionError("network")

    monkeypatch.setattr(httpx.Client, "get", forbid_get)
    for url in (
        "http://example.com/premium-data",
        "http://8.8.8.8/premium-data",
        "https://example.com/premium-data",
        "http://127.0.0.1.example.com/premium-data",
        "http://user@127.0.0.1/premium-data",
        "ftp://127.0.0.1/premium-data",
    ):
        with pytest.raises(ValueError):
            fetch_requirements(url)
    header = build_payment_header(_sample_required().accepts[0], _signer(), NOW, _nonce(), 2)
    assert header.startswith("ey")
    person = _signer()
    with pytest.raises(ValueError):
        MockFacilitator({person.address: person.public_key}, clock=lambda: NOW, host="0.0.0.0")
    with pytest.raises(ValueError):
        MockMerchant(
            facilitator_url="http://example.com",
            amount=AMOUNT,
            pay_to=PAYTO,
            network="eip155:84532",
        )
    with pytest.raises(ValueError):
        MockMerchant(
            facilitator_url="http://127.0.0.1:9",
            amount=AMOUNT,
            pay_to=PAYTO,
            network="eip155:84532",
            host="localhost",
        )


def test_x402_p5_source_has_no_mainnet_or_remote_facilitator():
    """X402-P5 서브패키지 소스에 금지 문자열이 0건이다."""
    files = [path for path in _PACKAGE.rglob("*") if path.is_file() and "__pycache__" not in path.parts]
    assert files
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert "x402.org" not in text
        assert _MAINNET.search(text) is None
        assert _PRIVATE_KEY.search(text) is None
        assert "os.environ" not in text
        assert "time.time" not in text


def test_x402_p5_supported_lists_only_allowed_networks():
    """X402-P5 /supported 와 루프백 조회는 허용 네트워크만 다룬다."""
    person = _signer()
    with MockFacilitator({person.address: person.public_key}, clock=lambda: NOW) as facilitator:
        with _client() as client:
            supported = client.get(facilitator.base_url + "/supported")
        assert supported.status_code == 200
        body = supported.text
        assert supported.json()["mock"] is True
        assert _MAINNET.search(body) is None
        assert "eip155:84532" in body
        assert "mock:test" in body
        assert "base-sepolia" in body
    with _pair(lambda: NOW) as (_facilitator, merchant, _person):
        required = fetch_requirements(merchant.premium_url)
        assert required.accepts[0].asset == BASE_SEPOLIA.asset
        assert merchant.base_url.startswith("http://127.0.0.1:")


# --- X402-P6 -----------------------------------------------------------------


def _run_once(seed: bytes, nonce: str, now: int):
    with _pair(lambda: now, seed=seed) as (_facilitator, merchant, person):
        with _client() as client:
            challenge = client.get(merchant.premium_url)
            requirements = decode_payment_required_header(challenge.headers[PAYMENT_REQUIRED_HEADER])
            signature = build_payment_header(requirements.accepts[0], person, now, nonce, 2)
            paid = client.get(merchant.premium_url, headers={PAYMENT_SIGNATURE_HEADER: signature})
        return (
            challenge.headers[PAYMENT_REQUIRED_HEADER].encode("ascii"),
            signature.encode("ascii"),
            paid.headers[PAYMENT_RESPONSE_HEADER].encode("ascii"),
        )


def test_x402_p6_headers_are_byte_stable():
    """X402-P6 고정 시계·nonce·키로 두 번 실행하면 세 헤더 값이 바이트까지 같다."""
    seed = bytes(range(32))
    nonce = _nonce(0x66)
    first = _run_once(seed, nonce, NOW)
    second = _run_once(seed, nonce, NOW)
    assert first == second
    assert first[0] == second[0]
    assert first[1] == second[1]
    assert first[2] == second[2]
