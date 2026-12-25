"""Intent 제안을 게이트웨이 판정으로 넘기는 세션."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Protocol

from gateway.enforce import AuthenticationError, Gateway, Outcome
from gateway.intent import Intent
from gateway.types import ConfLevel, Decision, ReasonCode

from .filter import verdict_body
from .intent import ProposedIntent, ToolCall, propose_intent

__all__ = [
    "AssistantSession",
    "AuthenticationError",
    "LiveGatewayPort",
    "ScriptedGateway",
    "Signer",
    "Turn",
]


class Signer(Protocol):
    def sign_intent(self, intent: Intent) -> str:
        """jcs(intent.payload())에 대한 signature_hex를 돌려준다."""


class GatewayPort(Protocol):
    owner_id: str

    def ir_hash(self) -> str: ...

    def submit(self, proposal: ProposedIntent) -> Outcome: ...


@dataclass(frozen=True)
class Turn:
    call_id: str
    proposal: ProposedIntent | None
    decision: str
    reason_code: str
    body: dict[str, Any]
    raw_id: Any = None


class AssistantSession:
    """한 연결의 오너와 모델 기록의 허가 범위를 고정한다."""

    def __init__(self, port: GatewayPort, *, clearance: ConfLevel) -> None:
        self.port = port
        self.clearance = clearance

    def propose(self, call: ToolCall) -> ProposedIntent:
        return propose_intent(call=call, owner_id=self.port.owner_id, ir_hash=self.port.ir_hash())

    def submit_call(self, call: ToolCall) -> Turn:
        if call.error:
            return self._denied(call, call.error)
        try:
            proposal = self.propose(call)
        except ValueError:
            return self._denied(call, ReasonCode.SCHEMA_VIOLATION.value)
        outcome = self.port.submit(proposal)
        body = verdict_body(outcome, clearance=self.clearance)
        return Turn(call.call_id, proposal, body["decision"], body["reason_code"], body, call.raw_id)

    def _denied(self, call: ToolCall, reason: str) -> Turn:
        body = {"decision": Decision.DENY.value, "reason_code": reason}
        return Turn(call.call_id, None, Decision.DENY.value, reason, body, call.raw_id)


class LiveGatewayPort:
    """서명된 Intent를 게이트웨이의 단일 진입점에 제출한다."""

    def __init__(self, gateway: Gateway, token: str, signer: Signer | None = None) -> None:
        self.gateway = gateway
        self.token = token
        self.signer = signer
        self.owner_id = Gateway.authenticate(token)
        self.call_count = 0

    def ir_hash(self) -> str:
        return self.gateway.ir_hash or ""

    def submit(self, proposal: ProposedIntent) -> Outcome:
        signed = self._signed(proposal)
        self.call_count += 1
        return self.gateway.submit_intent(
            self.token,
            signed.intent,
            args=signed.arguments,
            approval=signed.approval,
            declassification=signed.declassification,
        )

    def _signed(self, proposal: ProposedIntent) -> ProposedIntent:
        if proposal.intent.signature_hex or self.signer is None:
            return proposal
        return proposal.signed(self.signer.sign_intent(proposal.intent))


@dataclass
class ScriptedGateway:
    """미리 정한 Outcome을 돌려주는 대역. allow일 때만 executions를 센다."""

    owner_id: str
    plan_hash: str
    outcome: Outcome
    submissions: list[ProposedIntent] = field(default_factory=list)
    executions: int = 0

    @classmethod
    def pending(cls, owner_id: str, plan_hash: str) -> ScriptedGateway:
        outcome = Outcome(ReasonCode.PENDING_OWNER_APPROVAL, "0x0002", {}, {})
        return cls(owner_id, plan_hash, outcome)

    def ir_hash(self) -> str:
        return self.plan_hash

    def submit(self, proposal: ProposedIntent) -> Outcome:
        self.submissions.append(proposal)
        if self.outcome.decision is Decision.ALLOW:
            self.executions += 1
        return self.outcome
