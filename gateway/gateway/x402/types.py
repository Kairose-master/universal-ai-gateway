"""x402 v2 기본 스키마와 v1 호환 스키마.

알 수 없는 필드와 x402Version 불일치는 거부한다.
금액·시각은 원자 단위의 십진 문자열만 받는다.
"""

from __future__ import annotations

import re
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from pydantic.functional_validators import BeforeValidator

from .networks import lookup_network

_ATOMIC = re.compile(r"^(?:0|[1-9][0-9]{0,77})$")
_EVM_ADDRESS = re.compile(r"^0x[0-9a-fA-F]{40}$")
_TOKEN = re.compile(r"^[A-Za-z0-9:._-]{1,128}$")
_NONCE = re.compile(r"^0x[0-9a-fA-F]{64}$")
_TX = re.compile(r"^(?:|mock:[0-9a-f]{64})$")


def atomic_decimal(value: object) -> str:
    """음수·부동소수점·빈 문자열을 거부하고 십진 원자 단위 문자열만 남긴다."""
    if type(value) is not str or _ATOMIC.fullmatch(value) is None:
        raise ValueError("atomic decimal string required")
    return value


def strict_bool(value: object) -> bool:
    if type(value) is not bool:
        raise ValueError("boolean required")
    return value


def strict_version(expected: int):
    def parse(value: object) -> int:
        if type(value) is not int or value != expected:
            raise ValueError("x402Version mismatch")
        return value

    return parse


Atomic = Annotated[str, BeforeValidator(atomic_decimal)]
StrictBool = Annotated[bool, BeforeValidator(strict_bool)]


def _timeout(value: object) -> int:
    if type(value) is not int or not 1 <= value <= 86400:
        raise ValueError("maxTimeoutSeconds out of range")
    return value


Timeout = Annotated[int, BeforeValidator(_timeout)]


def _party(network_name: str, value: str) -> None:
    network = lookup_network(network_name)
    pattern = _TOKEN if network.mock else _EVM_ADDRESS
    if type(value) is not str or pattern.fullmatch(value) is None:
        raise ValueError("account format rejected")


def _asset(network_name: str, value: str) -> None:
    network = lookup_network(network_name)
    if network.mock:
        if type(value) is not str or _TOKEN.fullmatch(value) is None:
            raise ValueError("asset format rejected")
        return
    if type(value) is not str or _EVM_ADDRESS.fullmatch(value) is None:
        raise ValueError("asset format rejected")


class ExactExtra(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=64)
    version: str = Field(min_length=1, max_length=16)
    assetTransferMethod: Literal["eip3009"] | None = None
    paymentFlow: Literal["authorization"] | None = None


class ResourceInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    url: str = Field(min_length=1, max_length=2048)
    description: str | None = Field(default=None, max_length=256)
    mimeType: str | None = Field(default=None, max_length=128)


class PaymentRequirements(BaseModel):
    """v2 accepts 항목."""

    model_config = ConfigDict(extra="forbid")

    scheme: Literal["exact"]
    network: str
    amount: Atomic
    asset: str
    payTo: str
    maxTimeoutSeconds: Timeout
    extra: ExactExtra

    @model_validator(mode="after")
    def _network(self) -> PaymentRequirements:
        network = lookup_network(self.network)
        if self.network != network.caip2:
            raise ValueError("v2 network must be CAIP-2")
        _asset(self.network, self.asset)
        _party(self.network, self.payTo)
        return self


class PaymentRequired(BaseModel):
    model_config = ConfigDict(extra="forbid")

    x402Version: Annotated[Literal[2], BeforeValidator(strict_version(2))]
    error: str | None = Field(default=None, max_length=256)
    resource: ResourceInfo
    accepts: list[PaymentRequirements] = Field(min_length=1, max_length=8)
    extensions: dict[str, Any] | None = None
    mock: Literal[True] = True


class Authorization(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    from_: str = Field(alias="from")
    to: str
    value: Atomic
    validAfter: Atomic
    validBefore: Atomic
    nonce: str

    @field_validator("from_", "to")
    @classmethod
    def _account(cls, value: str) -> str:
        if _TOKEN.fullmatch(value) is None:
            raise ValueError("account format rejected")
        return value

    @field_validator("nonce")
    @classmethod
    def _nonce(cls, value: str) -> str:
        if _NONCE.fullmatch(value) is None:
            raise ValueError("nonce must be 32 bytes hex")
        return value


class ExactPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    signature: str
    authorization: Authorization

    @field_validator("signature")
    @classmethod
    def _signature(cls, value: str) -> str:
        if not value.startswith("0x") or len(value) > 200:
            raise ValueError("signature format rejected")
        hexpart = value[2:]
        if hexpart == "" or any(ch not in "0123456789abcdefABCDEF" for ch in hexpart):
            raise ValueError("signature format rejected")
        return value


class PaymentPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    x402Version: Annotated[Literal[2], BeforeValidator(strict_version(2))]
    resource: ResourceInfo | None = None
    accepted: PaymentRequirements
    payload: ExactPayload
    extensions: dict[str, Any] | None = None

    @model_validator(mode="after")
    def _parties(self) -> PaymentPayload:
        _party(self.accepted.network, self.payload.authorization.from_)
        _party(self.accepted.network, self.payload.authorization.to)
        return self


class PaymentRequirementsV1(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scheme: Literal["exact"]
    network: str
    maxAmountRequired: Atomic
    asset: str
    payTo: str
    resource: str = Field(min_length=1, max_length=2048)
    description: str | None = Field(default=None, max_length=256)
    mimeType: str | None = Field(default=None, max_length=128)
    outputSchema: None = None
    maxTimeoutSeconds: Timeout
    extra: ExactExtra

    @model_validator(mode="after")
    def _network(self) -> PaymentRequirementsV1:
        network = lookup_network(self.network)
        if network.v1_name is None or self.network != network.v1_name:
            raise ValueError("v1 network name rejected")
        _asset(network.caip2, self.asset)
        _party(network.caip2, self.payTo)
        return self


class PaymentRequiredV1(BaseModel):
    model_config = ConfigDict(extra="forbid")

    x402Version: Annotated[Literal[1], BeforeValidator(strict_version(1))]
    error: str | None = Field(default=None, max_length=256)
    accepts: list[PaymentRequirementsV1] = Field(min_length=1, max_length=8)
    mock: Literal[True] = True


class PaymentPayloadV1(BaseModel):
    model_config = ConfigDict(extra="forbid")

    x402Version: Annotated[Literal[1], BeforeValidator(strict_version(1))]
    scheme: Literal["exact"]
    network: str
    payload: ExactPayload

    @model_validator(mode="after")
    def _parties(self) -> PaymentPayloadV1:
        network = lookup_network(self.network)
        if network.v1_name is None or self.network != network.v1_name:
            raise ValueError("v1 network name rejected")
        _party(network.caip2, self.payload.authorization.from_)
        _party(network.caip2, self.payload.authorization.to)
        return self


class VerifyResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    isValid: StrictBool
    invalidReason: str | None = Field(default=None, max_length=128)
    payer: str | None = None
    mock: Literal[True] = True


class SettleResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    success: StrictBool
    errorReason: str | None = Field(default=None, max_length=128)
    payer: str | None = None
    transaction: str
    network: str
    amount: Atomic | None = None
    mock: Literal[True] = True

    @field_validator("transaction")
    @classmethod
    def _transaction(cls, value: str) -> str:
        if _TX.fullmatch(value) is None:
            raise ValueError("transaction format rejected")
        return value

    @field_validator("network")
    @classmethod
    def _network(cls, value: str) -> str:
        lookup_network(value)
        return value


class FacilitatorRequestV2(BaseModel):
    model_config = ConfigDict(extra="forbid")

    x402Version: Annotated[Literal[2], BeforeValidator(strict_version(2))]
    paymentPayload: PaymentPayload
    paymentRequirements: PaymentRequirements


class FacilitatorRequestV1(BaseModel):
    model_config = ConfigDict(extra="forbid")

    x402Version: Annotated[Literal[1], BeforeValidator(strict_version(1))]
    paymentPayload: PaymentPayloadV1
    paymentRequirements: PaymentRequirementsV1


FacilitatorRequest = FacilitatorRequestV2 | FacilitatorRequestV1


def amount_of(requirements: PaymentRequirements | PaymentRequirementsV1) -> str:
    if isinstance(requirements, PaymentRequirements):
        return requirements.amount
    return requirements.maxAmountRequired
