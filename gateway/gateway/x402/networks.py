"""허용 네트워크 표.

표에 있는 이름만 결제 요구로 받는다. 환경 변수나 파일로 항목을 더하지 않는다.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Network:
    """결제에 쓰는 네트워크 한 항목."""

    caip2: str
    v1_name: str | None
    asset: str
    asset_name: str
    asset_version: str
    mock: bool


# Base Sepolia USDC. 주소는 공개 계약 주소다.
BASE_SEPOLIA = Network(
    caip2="eip155:84532",
    v1_name="base-sepolia",
    asset="0x036CbD53842c5426634e7929541eC2318f3dCF7e",
    asset_name="USDC",
    asset_version="2",
    mock=False,
)

MOCK_TEST = Network(
    caip2="mock:test",
    v1_name=None,
    asset="mock:usdc",
    asset_name="MOCK",
    asset_version="0",
    mock=True,
)

_BY_NAME = {
    BASE_SEPOLIA.caip2: BASE_SEPOLIA,
    BASE_SEPOLIA.v1_name: BASE_SEPOLIA,
    MOCK_TEST.caip2: MOCK_TEST,
}


def allowed_networks() -> tuple[Network, ...]:
    """표의 네트워크를 고정 순서로 반환한다."""
    return (BASE_SEPOLIA, MOCK_TEST)


def lookup_network(name: str) -> Network:
    """CAIP-2 이름 또는 v1 이름으로 표의 항목을 찾는다."""
    if type(name) is not str:
        raise ValueError("network name must be a string")
    found = _BY_NAME.get(name)
    if found is None:
        raise ValueError("network is not allowed")
    return found
