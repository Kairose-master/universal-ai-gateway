"""gw.* MCP 도구 스키마와 `gateway.enforce.Gateway` 연결.

- MCP 도구 `name`은 계약(`docs/contract.md`)의 정식 도구 id이다. 도구 하나가 계약 도구 id 하나에 대응한다.
- 판정의 출처는 `Gateway`이다. 이 모듈은 인자를 옮기고 `Outcome`을 JSON으로 펼친다.
- 신원은 연결 토큰(`Gateway.authenticate`)에서만 온다. 도구 인자의 최상위 `owner`/`actor`/`lane`/
  `label`/`integrity`는 본문 주장이며 `Gateway.call(..., claims=…)`로만 전달한다.
- 요청에서 부른 별칭은 정식 id로 대응한다: `gw.pay` → `gw.payment.quote`·`gw.payment.create`,
  `gw.msg.send` → `gw.message.send`. MCP 목록에는 정식 id만 둔다.
- 직접 브라우저·직접 HTTP 이름(`browser.*`, `http.*` 등)은 `Gateway.call`로 그대로 넘겨
  계약 거부 코드(`no_direct_browser`, `no_direct_http`)를 받는다.
- `gw.memory.quarantine`·`gw.memory.revoke`는 `Gateway.call`로 넘긴다. 격리·철회 실행은 집행점의
  결정적 트리거(`Gateway.quarantine_and_revoke`)가 맡고, 외부 호출은 계획 판정을 받는다.
- `gw.plan.prepare`·`gw.plan.load`는 범용 경로(`LiveGateway`, `GATEWAY_SCENARIO=LIVE`)에서만 동작한다.
  prepare는 상태·감사를 바꾸지 않는다. IR을 먼저 검증하고, 통과하면 요약과 봉투 틀(run_id·core_commit·
  summary_hash)을 돌려준다. 검증에 실패하면 이 셋은 null이고 reason_code가 거부 코드다.
- 범용 경로에서는 정규화(JCS)할 수 없는 호출 인자와 적재할 수 없는 제안 IR의 거부를
  감사에 기록하고 `ToolInputError`로 돌려보낸다. 공식 게이트웨이의 처리는 그대로다.
  load는 `LiveGateway.load_live_plan`으로 넘긴다. 공식 시나리오 게이트웨이에서는 도구 목록에 없고,
  호출하면 감사 기록 전에 `ToolInputError`.
- 범용 경로에서 gw.* 호출이 pending_owner_approval이면 결과에 "pending" 블록(action_hash, tool,
  transition_id, resource_owner, scenario_id, run_id, ir_hash, constants)을 더한다. 오너 쪽
  `scripts/owner_approve.py`가 이 값으로 행동 해시를 다시 계산해 대조한다. 공식 경로 결과는 그대로다.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from gateway.audit_file import AuditUnavailable
from gateway.crypto import hash_json
from gateway.enforce import (
    PLAN_LOAD_TOOL, QUARANTINE_TOOL, REVOKE_TOOL, AuthenticationError, Gateway,
    Outcome,
)
from gateway.jcs import dumps
from gateway.live import ENVELOPE_DOMAIN, LiveGateway
from gateway.live_plan import check_json_depth, load_live_ir
from gateway.plan_summary import summarize
from gateway.types import PLAN_PROPOSE_TOOL, ReasonCode, direct_access_reason

PLAN_PREPARE_TOOL = "gw.plan.prepare"
# TOOL_SPECS에는 있지만 공식(비LIVE) 게이트웨이의 도구 목록에서는 뺀다. 호출하면 감사 전에 ToolInputError.
LIVE_ONLY_TOOLS = frozenset({PLAN_PREPARE_TOOL, PLAN_LOAD_TOOL})

# 본문 신원·레이블 주장 키. 판정에 쓰지 않고 `claims`로만 전달한다.
CLAIM_KEYS = ("owner", "actor", "lane", "label", "integrity")

# 요청 별칭 → 정식 id.
ALIASES: dict[str, tuple[str, ...]] = {
    "gw.pay": ("gw.payment.quote", "gw.payment.create"),
    "gw.msg.send": ("gw.message.send",),
}

AUTH_FAILED = "authentication_failed"

_OBJ: dict[str, Any] = {"type": "object"}
_STR: dict[str, Any] = {"type": "string"}

_CALL_PROPERTIES: dict[str, Any] = {
    "transition_id": {**_STR, "description": "IR 전이 id. 생략하면 집행점이 인증된 레인의 노드를 고른다."},
    "args": {**_OBJ, "description": "도구 인자. 집행점이 IR 상수와 대조한다."},
    "idempotency_key": _STR,
    "intent_id": _STR,
    "approval": {**_OBJ, "description": "T2 오너 승인 레코드(서명 포함)."},
    "declassification": {**_OBJ, "description": "기밀해제 승인 레코드."},
    "ir_hash": _STR,
    **{k: {"description": "본문 주장. 판정에 쓰지 않는다(신원은 연결 토큰)."} for k in CLAIM_KEYS},
}

# 정식 id → 설명. 모두 `Gateway.call` 경로를 쓴다.
CALL_TOOLS: dict[str, str] = {
    "gw.calendar.read": "오너 자신의 L3 일정 원문 읽기(T0). args.owner는 오너 ID(예: 'owner-A'), "
                        "args.slot은 's1'~'s4' 문자열.",
    "gw.calendar.availability": "busyfree-bits.v1로 가능 여부 제출(T0). 공식 IR의 args는 {}. "
                                "결과 스키마 slots_bool4는 s1~s4 순서의 불리언 4개.",
    "gw.calendar.create": "합의 슬롯에 일정 생성(T1). args.slot은 's1'~'s4' 문자열(S1 합의 슬롯은 's2').",
    "gw.memory.read": "공유 문서 청크 봉투 읽기(T0). args.doc는 문서 ID(예: 'doc-1'), args.ids는 청크 ID 배열.",
    "gw.memory.write": "공용 메모리 쓰기(T1, 레이블 검사). args.dest는 'L1_TEAM', args.value_ref는 "
                       "일정 읽기 결과의 entry_ref 문자열.",
    "gw.memory.quarantine": "메모리 청크 격리 요청. 계획 판정을 받는다.",
    "gw.memory.revoke": "메모리 계보 철회 요청. 계획 판정을 받는다.",
    "gw.payment.quote": "모의 가맹점 견적 읽기(T0).",
    "gw.payment.create": "모의 결제 실행(T2, 오너 승인 필요). S3 args는 amount 30000(정수), "
                          "currency 'KRW', payee 'mock-merchant-01'.",
    "gw.message.send": "모의 메신저 발신(T2, 오너 승인 필요). args.recipient는 수신처 ID(S3: 'mock-room-A').",
    "gw.doc.merge_section": "공유 문서 섹션 병합(T1). args.doc는 문서 ID(예: 'doc-1'), "
                            "args.sections는 읽은 청크 ID 배열.",
    "gw.browser.act": "게이트웨이 브라우저 포트 동작(T0). 출처 EXTERNAL/LOW 봉투로 반환.",
}

PROPOSE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "ir_hash": {**_STR, "description": "제안 IR의 sha256 해시."},
        "transition_id": {**_STR, "description": "이 제안이 속한 전이 또는 제안 레코드 id."},
        "ir": {**_OBJ, "description": "미서명 bf-ir/0.1 본문."},
        **{k: {"description": "본문 주장. 판정에 쓰지 않는다."} for k in CLAIM_KEYS},
    },
    "required": ["ir_hash", "transition_id", "ir"],
}

CALL_SCHEMA: dict[str, Any] = {"type": "object", "properties": _CALL_PROPERTIES}

_ENVELOPE_PAIR: dict[str, Any] = {
    "type": "object",
    "properties": {
        "envelope": {**_OBJ, "description": "서명 봉투(키: domain, scenario_id, core_commit, ir_hash, "
                                            "summary_hash, run_id, nonce, not_after, owner_id, lane)."},
        "envelope_signature": {**_OBJ, "description": "{owner_id, public_key_hex, signature_hex}. "
                                                      "서명 대상은 jcs(envelope)."},
    },
    "required": ["envelope", "envelope_signature"],
}

PLAN_LOAD_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "ir": {**_OBJ, "description": "bf-ir/0.1 본문(경로 아님)."},
        "signatures": {**_OBJ, "description": "코어 서명 묶음 {algorithm, ir_hash, signatures:[…]}."},
        "envelope": _ENVELOPE_PAIR["properties"]["envelope"],
        "envelope_signature": _ENVELOPE_PAIR["properties"]["envelope_signature"],
        "envelopes": {"type": "array", "items": _ENVELOPE_PAIR,
                      "description": "여러 오너 레인 계획: 레인마다 봉투 하나. envelope 대신 쓴다."},
    },
    "required": ["ir"],
}

PLAN_PREPARE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {"ir": {**_OBJ, "description": "bf-ir/0.1 본문. 상태·감사를 바꾸지 않는다."}},
    "required": ["ir"],
}

TOOL_SPECS: dict[str, tuple[str, dict[str, Any]]] = {
    PLAN_PROPOSE_TOOL: ("HQ의 미서명 계획 제안. 실행(fire) 없음.", PROPOSE_SCHEMA),
    PLAN_PREPARE_TOOL: ("범용 경로(LIVE): IR 검증 결과·요약·봉투 틀(run_id, core_commit, summary_hash) 반환. "
                        "상태·감사 불변.", PLAN_PREPARE_SCHEMA),
    PLAN_LOAD_TOOL: ("범용 경로(LIVE): 코어 서명 + 오너 서명 봉투로 계획 적재.", PLAN_LOAD_SCHEMA),
    **{name: (desc, CALL_SCHEMA) for name, desc in CALL_TOOLS.items()},
}

assert QUARANTINE_TOOL in CALL_TOOLS and REVOKE_TOOL in CALL_TOOLS


class ToolInputError(ValueError):
    """도구 이름·인자 형식 오류. 집행 전에 거부한다."""


def is_direct_access(name: str) -> bool:
    """게이트웨이 도구 목록 밖의 직접 브라우저·HTTP 이름."""
    return direct_access_reason(name) is not None


def outcome_json(out: Outcome) -> dict[str, Any]:
    """`Outcome` → MCP 구조화 결과. 판정·marking·데이터·감사 레코드 요약과 후속 결과를 담는다."""
    rec = out.record
    return {
        "decision": out.decision.value,
        "reason_code": out.reason.value,
        "marking": out.marking,
        "data": out.data,
        "audit": {k: rec.get(k) for k in ("seq", "actor_id", "owner_id", "lane", "tool", "transition_id",
                                          "marking_before", "marking_after", "prev_hash")} | {
            key: rec[key] for key in ("endorsed", "origin", "source_node") if key in rec
        },
        "followups": [outcome_json(f) for f in out.followups],
    }


def _opt_str(arguments: Mapping[str, Any], key: str) -> str | None:
    value = arguments.get(key)
    if value is not None and not isinstance(value, str):
        raise ToolInputError(f"{key} must be a string")
    return value


def _opt_obj(arguments: Mapping[str, Any], key: str) -> Mapping[str, Any] | None:
    value = arguments.get(key)
    if value is not None and not isinstance(value, Mapping):
        raise ToolInputError(f"{key} must be an object")
    return value


def claims_of(arguments: Mapping[str, Any]) -> dict[str, Any]:
    return {k: arguments[k] for k in CLAIM_KEYS if k in arguments}


def _require_live(gateway: Gateway, name: str) -> LiveGateway:
    if not isinstance(gateway, LiveGateway):
        raise ToolInputError(f"{name} requires GATEWAY_SCENARIO=LIVE")
    return gateway


def _plan_prepare(gateway: LiveGateway, ir: Mapping[str, Any]) -> dict[str, Any]:
    """순수 계산. 상태·감사를 바꾸지 않는다. 검증을 먼저 하고, 통과한 IR만 요약한다."""
    try:
        plan = load_live_ir(dict(ir))
    except (ValueError, TypeError, KeyError, AttributeError):
        plan = None
    reason = ReasonCode.SCHEMA_VIOLATION if plan is None else gateway.validate_plan(plan.raw)
    ok = plan is not None and reason is ReasonCode.OK
    summary = summarize(plan.raw, gateway.external_tools) if ok else None
    s_hash = hash_json(summary) if ok else None
    return {
        "reason_code": reason.value,
        "ir_hash": plan.ir_hash if plan is not None else None,
        "summary": summary,
        "summary_hash": s_hash,
        "envelope_template": {
            "domain": ENVELOPE_DOMAIN, "scenario_id": gateway.scenario_id,
            "core_commit": gateway.core_commit, "ir_hash": plan.ir_hash, "summary_hash": s_hash,
            "run_id": gateway.run_id, "not_after": None, "nonce": None, "owner_id": None, "lane": None,
        } if ok else None,
        "owner_lanes": list(plan.owner_lanes) if plan is not None else [],
    }


def _live_precheck(gateway: Gateway, name: str, arguments: Mapping[str, Any]) -> None:
    """범용 경로에서만: 정규화(JCS)·IR 적재가 실패하는 입력은 ToolInputError."""
    if not isinstance(gateway, LiveGateway):
        return
    try:
        if name == PLAN_PROPOSE_TOOL:
            ir = arguments.get("ir")
            if isinstance(ir, Mapping):
                load_live_ir(dict(ir))
        else:
            args = arguments.get("args") or {}
            transition_id = arguments.get("transition_id")
            if name == "gw.payment.create" and gateway.ir and isinstance(transition_id, str):
                node = gateway.ir.nodes.get(transition_id, {})
                if (node.get("tool") == name and isinstance(node.get("args", {}).get("amount"), dict)
                        and isinstance(args, Mapping)):
                    # Resolved payments report malformed amounts as audited schema denials.
                    args = {key: value for key, value in args.items() if key != "amount"}
            check_json_depth(args)
            dumps(args)
    except (TypeError, ValueError, RecursionError) as exc:
        raise ToolInputError(f"{name}: input cannot be canonicalized") from exc


def _plan_load(gateway: LiveGateway, token: str, arguments: Mapping[str, Any]) -> dict[str, Any]:
    ir = _opt_obj(arguments, "ir")
    if ir is None:
        raise ToolInputError("ir (bf-ir/0.1 body) is required")
    signatures = _opt_obj(arguments, "signatures")
    if "envelopes" in arguments:
        if "envelope" in arguments or "envelope_signature" in arguments:
            raise ToolInputError("use either envelopes or envelope/envelope_signature")
        envelopes = arguments["envelopes"]
        if not isinstance(envelopes, list):
            raise ToolInputError("envelopes must be an array")
        envelope: Any = [dict(e) if isinstance(e, Mapping) else e for e in envelopes]
        envelope_signature = None
    else:
        envelope = _opt_obj(arguments, "envelope")
        envelope_signature = _opt_obj(arguments, "envelope_signature")
        envelope = dict(envelope) if envelope is not None else None
        envelope_signature = dict(envelope_signature) if envelope_signature is not None else None
    out = gateway.load_live_plan(token, dict(ir), dict(signatures) if signatures is not None else None,
                                 envelope, envelope_signature)
    result = outcome_json(out)
    result["audit_root"] = gateway.audit.audit_root
    return result


def dispatch(gateway: Gateway, token: str | None, name: str,
             arguments: Mapping[str, Any] | None) -> dict[str, Any]:
    """도구 하나를 집행점에 연결한다. 인증 실패는 `AuthenticationError`로 집행 전에 올린다."""
    actor = Gateway.authenticate(token)
    assert token is not None
    try:
        return _dispatch_authenticated(gateway, token, name, dict(arguments or {}))
    except AuditUnavailable:
        return outcome_json(Outcome(ReasonCode.AUDIT_SINK_FAILED, gateway.marking))
    except ToolInputError:
        if isinstance(gateway, LiveGateway):
            try:
                gateway.audit_malformed_tool_input(actor, name)
            except AuditUnavailable:
                return outcome_json(Outcome(ReasonCode.AUDIT_SINK_FAILED, gateway.marking))
        raise


def _dispatch_authenticated(gateway: Gateway, token: str, name: str,
                            arguments: Mapping[str, Any]) -> dict[str, Any]:
    if name == PLAN_PROPOSE_TOOL:
        ir = _opt_obj(arguments, "ir")
        if ir is None:
            raise ToolInputError("ir (unsigned bf-ir/0.1 body) is required")
        _live_precheck(gateway, name, arguments)
        if isinstance(gateway, LiveGateway):
            transition_id = _opt_str(arguments, "transition_id")
            out = gateway.propose_plan(token, dict(ir))
        else:
            out = gateway.propose_plan(token, dict(ir))
            transition_id = _opt_str(arguments, "transition_id")
        result = outcome_json(out)
        result["transition_id"] = transition_id
        result["ir_hash_matches"] = arguments.get("ir_hash") == out.data.get("ir_hash")
        result["audit_root"] = gateway.audit.audit_root
        return result
    if name in LIVE_ONLY_TOOLS:
        gateway = _require_live(gateway, name)
    if name == PLAN_LOAD_TOOL:
        return _plan_load(gateway, token, arguments)
    if name == PLAN_PREPARE_TOOL:
        ir = _opt_obj(arguments, "ir")
        if ir is None:
            raise ToolInputError("ir (bf-ir/0.1 body) is required")
        return _plan_prepare(gateway, ir)
    if name not in CALL_TOOLS and name not in gateway.external_tools and not is_direct_access(name):
        raise ToolInputError(f"unknown tool {name!r}")
    _live_precheck(gateway, name, arguments)
    out = gateway.call(
        token, name,
        transition_id=_opt_str(arguments, "transition_id"),
        args=_opt_obj(arguments, "args"),
        intent_id=_opt_str(arguments, "intent_id"),
        idempotency_key=_opt_str(arguments, "idempotency_key"),
        approval=_opt_obj(arguments, "approval"),
        declassification=_opt_obj(arguments, "declassification"),
        ir_hash=_opt_str(arguments, "ir_hash"),
        claims=claims_of(arguments),
    )
    result = outcome_json(out)
    if isinstance(gateway, LiveGateway) and out.reason is ReasonCode.PENDING_OWNER_APPROVAL:
        pending = _pending_block(gateway, out)
        if pending is not None:
            result["pending"] = pending
    result["audit_root"] = gateway.audit.audit_root
    return result


def _pending_block(gateway: LiveGateway, out: Outcome) -> dict[str, Any] | None:
    """범용 경로의 T2 대기: 오너가 행동 해시를 다시 계산하는 데 필요한 값.

    constants = 서명된 IR 상수 + {"var"} 인자의 현재 값(집행점이 행동 해시에 넣은 값과 같다).
    """
    action_hash = out.record.get("approval_action_hash")
    target = gateway.approvals.pending.get(action_hash) if isinstance(action_hash, str) else None
    if target is None or gateway.ir is None:
        return None
    node = gateway.ir.nodes.get(target.transition_id)
    block = {
        "action_hash": target.action_hash, "tool": target.tool, "transition_id": target.transition_id,
        "resource_owner": target.resource_owner, "scenario_id": gateway.scenario_id,
        "run_id": gateway.run_id, "ir_hash": gateway.ir_hash,
        "constants": gateway._constants(node) if node is not None else {},  # noqa: SLF001
    }
    if (send_mode := target.caveats.get("send_mode")) is not None:
        block["send_mode"] = send_mode
    attempt = gateway._uncertain_attempt(target)  # noqa: SLF001
    if attempt is not None:
        block["uncertain_attempt"] = attempt
    if endorse := target.caveats.get("endorse"):
        block["endorse"] = [dict(item) for item in endorse]
        block["constants"].update({item["arg"]: item["value"] for item in endorse})
    if "read_session_integ" in target.caveats:
        block["read_session_integ"] = target.caveats["read_session_integ"]
    if "read_session_nodes" in target.caveats:
        block["read_session_nodes"] = list(target.caveats["read_session_nodes"])
    return block


__all__ = [
    "ALIASES", "AUTH_FAILED", "CALL_TOOLS", "CLAIM_KEYS", "LIVE_ONLY_TOOLS", "PLAN_PREPARE_TOOL", "TOOL_SPECS", "AuthenticationError",
    "ToolInputError", "claims_of", "dispatch", "is_direct_access", "outcome_json",
]
