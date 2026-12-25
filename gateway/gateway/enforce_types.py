"""호출 자료형과 순수 변환.

판정 결과, 인증된 호출, 도구 등급, 레인 오너 정규화, 연결 토큰 인증 실패를 담는다.
상태 갱신, 도구 상수, 효과 적용은 enforce.Gateway에 둔다.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .labels import Label, Taint
from .types import Decision, ReasonCode, RiskTier, decision_for, risk_tier_of


class AuthenticationError(Exception):
    """연결 토큰이 없거나 알 수 없음. 실행 전 거부(신원을 모르므로 감사도 남기지 않는다)."""


def tier_of(tool: str | None) -> RiskTier | None:
    if tool is None:
        return None
    if tool == "gw.browser.act":
        return RiskTier.T0
    return risk_tier_of(tool)


def owner_of_role(role: str | None) -> str | None:
    # 레인 상수는 enforce.GATEWAY_LANE에 둔다. 호출 때마다 그 바인딩을 읽는다.
    from .enforce import GATEWAY_LANE

    if role is None or role == GATEWAY_LANE:
        return None
    return role if role.startswith("owner-") else "owner-" + role


@dataclass
class Outcome:
    reason: ReasonCode
    marking: str | None
    data: dict[str, Any] = field(default_factory=dict)
    record: dict[str, Any] = field(default_factory=dict)
    followups: list["Outcome"] = field(default_factory=list)

    @property
    def decision(self) -> Decision:
        return decision_for(self.reason)

    @property
    def verdict(self) -> dict[str, str]:
        return {"decision": self.decision.value, "reason_code": self.reason.value}


@dataclass
class _Call:
    actor: str
    tool: str
    args: dict[str, Any]
    args_hash: str
    idem_key: str
    transition_id: str | None = None
    node: dict[str, Any] | None = None
    action_hash: str | None = None
    labels: Label | None = None
    approval_action_hash: str | None = None
    approver_id: str | None = None
    declass_rule_id: str | None = None
    endorsement: list[dict[str, Any]] | None = None
    endorsement_source: str | None = None
    external_attempt_taint: Taint | None = None

    @property
    def lane(self) -> str | None:
        return self.node.get("role") if self.node else None

    @property
    def owner(self) -> str | None:
        return owner_of_role(self.lane) if self.node else self.actor
