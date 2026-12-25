"""VAPE 콘솔 등급 ↔ 아키텍처 등급 매핑. 계약 0절(plan 13.2).

이 모듈은 VAPE 이관·표시 코드만 쓴다. 판정 경로(`gateway.*`)는 이 모듈을 import하지 않는다.
방향 주의: VAPE는 L1=Secret(가장 높음)이고, 아키텍처는 `L3_PRIVATE`가 가장 높다.
MVP 아키텍처는 `L3_PRIVATE`·`L1_TEAM`만 쓰며 `L2_ACQUAINTANCE`는 식별자만 둔다.
"""

from __future__ import annotations

from gateway.types import ConfLevel

# VAPE 콘솔 등급 → 아키텍처 등급.
VAPE_TO_ARCH: dict[str, ConfLevel] = {
    "L1": ConfLevel.L3_PRIVATE,       # VAPE L1 = Secret
    "L2": ConfLevel.L2_ACQUAINTANCE,  # VAPE L2 = Restricted/Internal 대응(MVP 미사용)
    "L3": ConfLevel.L1_TEAM,          # VAPE L3 = 팀 공유
}

ARCH_TO_VAPE: dict[ConfLevel, str] = {arch: vape for vape, arch in VAPE_TO_ARCH.items()}


def to_arch(vape_level: str) -> ConfLevel:
    try:
        return VAPE_TO_ARCH[vape_level]
    except KeyError as exc:
        raise ValueError(f"unknown VAPE level: {vape_level!r}") from exc


def to_vape(level: ConfLevel | str) -> str:
    return ARCH_TO_VAPE[ConfLevel(level)]
