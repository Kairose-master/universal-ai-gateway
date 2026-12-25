"""도구 호출을 게이트웨이 Intent로 확정한다."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Any

from gateway.crypto import hash_json
from gateway.intent import Intent

CLAIM_KEYS = ("owner", "actor", "lane", "label", "integrity")
RESERVED_KEYS = frozenset({
    "transition_id",
    "args",
    "idempotency_key",
    "intent_id",
    "approval",
    "declassification",
    "ir_hash",
    *CLAIM_KEYS,
})
_TOOL_NAME = re.compile(r"^[A-Za-z0-9_.:-]{1,128}$")


@dataclass(frozen=True)
class ToolCall:
    """어댑터가 모델 형식에서 꺼낸 도구 호출 하나."""

    call_id: str
    name: str
    arguments: dict[str, Any]
    raw_id: Any = None
    error: str | None = None


@dataclass(frozen=True)
class ProposedIntent:
    """실행 전 제안. digest는 서명 대상 payload의 해시이다."""

    call_id: str
    tool: str
    arguments: dict[str, Any]
    transition_id: str
    intent: Intent
    approval: dict[str, Any] | None = None
    declassification: dict[str, Any] | None = None
    claims: dict[str, Any] | None = None

    @property
    def digest(self) -> str:
        return intent_digest(self.intent)

    def signed(self, signature_hex: str) -> ProposedIntent:
        intent = Intent(
            self.intent.intent_id,
            self.intent.owner_id,
            self.intent.ir_hash,
            self.intent.transition_id,
            self.intent.tool,
            self.intent.args_hash,
            signature_hex,
        )
        return replace(self, intent=intent)


def intent_digest(intent: Intent) -> str:
    """서명 대상 payload의 JCS SHA-256. 같은 payload는 같은 해시다."""
    return hash_json(intent.payload())


def canonical_tool(name: str) -> str:
    """OpenAI 별칭을 계약 id로 바꾸고, 그 밖의 도구 이름은 형식만 확인한다."""
    from adapters.openai_names import to_contract_id

    try:
        return to_contract_id(name)
    except KeyError:
        if isinstance(name, str) and _TOOL_NAME.fullmatch(name):
            return name
        raise ValueError("tool name is not a contract id or registered alias") from None


def propose_intent(*, call: ToolCall, owner_id: str, ir_hash: str) -> ProposedIntent:
    """인증된 오너와 적재된 계획 해시로 Intent를 만든다.

    digest에 들어가는 입력은 도구 이름, 정규화된 인자, 전이 id, 오너, ir_hash이다.
    호출 id와 본문의 신원 주장은 digest 밖에 둔다.
    """
    if call.error:
        raise ValueError(call.error)
    if not isinstance(owner_id, str) or not owner_id:
        raise ValueError("owner_id is required")
    if not isinstance(ir_hash, str):
        raise ValueError("ir_hash must be a string")
    tool = canonical_tool(call.name)
    arguments, transition_id, claims, approval, declassification = _split(call.arguments)
    try:
        args_hash = hash_json(arguments)
        intent_id = hash_json({
            "tool": tool,
            "args_hash": args_hash,
            "transition_id": transition_id,
            "owner_id": owner_id,
            "ir_hash": ir_hash,
        })
    except (TypeError, ValueError) as exc:
        raise ValueError("arguments are not canonical JSON") from exc
    intent = Intent(intent_id, owner_id, ir_hash, transition_id, tool, args_hash, "")
    return ProposedIntent(
        call_id=call.call_id,
        tool=tool,
        arguments=arguments,
        transition_id=transition_id,
        intent=intent,
        approval=approval,
        declassification=declassification,
        claims=claims,
    )


def _split(
    arguments: Mapping[str, Any],
) -> tuple[dict[str, Any], str, dict[str, Any], dict[str, Any] | None, dict[str, Any] | None]:
    if not isinstance(arguments, Mapping):
        raise ValueError("arguments must be an object")
    transition_id = arguments.get("transition_id") or ""
    if not isinstance(transition_id, str):
        raise ValueError("transition_id must be a string")
    if "args" in arguments:
        raw_args = arguments["args"]
        if not isinstance(raw_args, Mapping):
            raise ValueError("args must be an object")
        tool_args = dict(raw_args)
    else:
        tool_args = {key: value for key, value in arguments.items() if key not in RESERVED_KEYS}
    claims = {key: arguments[key] for key in CLAIM_KEYS if key in arguments}
    approval = _object_or_none(arguments.get("approval"), "approval")
    declassification = _object_or_none(arguments.get("declassification"), "declassification")
    return tool_args, transition_id, claims, approval, declassification


def _object_or_none(value: Any, name: str) -> dict[str, Any] | None:
    if value is None:
        return None
    if not isinstance(value, Mapping):
        raise ValueError(f"{name} must be an object")
    return dict(value)
