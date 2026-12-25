"""공유 타입과 상수. 구현 모듈은 이 이름을 그대로 쓴다. 계약: docs/contract.md."""

from __future__ import annotations

import json
import os
from enum import Enum
from pathlib import Path
from typing import Any, Literal, Mapping, TypedDict

from . import retired as _retired

SCENARIOS = ("S1", "S2", "S3")  # POST /demo/run scenario values
TEST_ONLY_IR = ("S2b",)  # pytest loads this IR fixture directly
OFFICIAL_SCENARIOS = SCENARIOS
SEED_ONLY = 42
GENESIS_PREV = "sha256:" + ("0" * 64)
AUDIT_PREFIX = "sha256:"
DECLASS_RULE_ID = "busyfree-bits.v1"
LOCAL_BASE_URL = "http://127.0.0.1:8000"
REQUIRED_TOKEN_ACTORS = ("owner-A", "owner-B", "owner-C", "orchestrator")
CANARY_TOKEN = "tok_TEST_CANARY"

_connection_tokens: dict[str, str] | None = None
_token_to_owner: dict[str, str] | None = None


def _parse_connection_token_env(raw: str) -> dict[str, str]:
    raw = raw.strip()
    data = None
    try:
        if raw.startswith("{"):
            data = json.loads(raw)
        else:
            path = Path(raw)
            if path.is_file():
                data = json.loads(path.read_text("utf-8"))
    except (OSError, ValueError, RecursionError):
        # JSON and filesystem exceptions can retain the document or path.
        pass
    if not isinstance(data, dict):
        raise RuntimeError("GATEWAY_CONNECTION_TOKEN must be a JSON object or a path to one")
    tokens: dict[str, str] = {}
    for actor in REQUIRED_TOKEN_ACTORS:
        value = data.get(actor)
        if not isinstance(value, str) or not value or value == CANARY_TOKEN:
            raise RuntimeError(f"GATEWAY_CONNECTION_TOKEN missing a usable token for {actor}")
        try:
            retired = _retired.is_retired_token(value) or _retired.is_retired_token(value.strip())
        except UnicodeEncodeError:
            retired = None
        if retired is None:
            raise RuntimeError(f"GATEWAY_CONNECTION_TOKEN missing a usable token for {actor}")
        if retired:
            # 옛 저장소 히스토리에 공개된 데모 토큰(review-2 §6). 재사용하면 기동을 거부한다.
            raise RuntimeError(f"GATEWAY_CONNECTION_TOKEN for {actor} is a retired public demo token")
        tokens[actor] = value
    if len(set(tokens.values())) != len(tokens):
        raise RuntimeError("GATEWAY_CONNECTION_TOKEN values must be unique")
    return tokens


def load_connection_tokens() -> dict[str, str]:
    """GATEWAY_CONNECTION_TOKEN에서 행위자 토큰 표를 읽는다. 없거나 잘못되면 기동을 거부한다."""
    global _connection_tokens, _token_to_owner
    raw = os.environ.get("GATEWAY_CONNECTION_TOKEN")
    if not raw or not raw.strip():
        raise RuntimeError("GATEWAY_CONNECTION_TOKEN is required")
    tokens = _parse_connection_token_env(raw)
    _connection_tokens = tokens
    _token_to_owner = {value: actor for actor, value in tokens.items()}
    return dict(tokens)


def connection_tokens() -> dict[str, str]:
    if _connection_tokens is None:
        load_connection_tokens()
    assert _connection_tokens is not None
    return _connection_tokens


def token_to_owner() -> dict[str, str]:
    if _token_to_owner is None:
        load_connection_tokens()
    assert _token_to_owner is not None
    return _token_to_owner


class _LazyTokenMap:
    """환경 변수에서 늦게 읽는 토큰 표. 이름은 기존 픽스처 호출부를 유지한다."""

    def _data(self) -> dict[str, str]:
        return connection_tokens()

    def __getitem__(self, key: str) -> str:
        return self._data()[key]

    def __iter__(self):
        return iter(self._data())

    def __len__(self) -> int:
        return len(self._data())

    def __contains__(self, key: object) -> bool:
        return key in self._data()

    def keys(self):
        return self._data().keys()

    def values(self):
        return self._data().values()

    def items(self):
        return self._data().items()

    def get(self, key: str, default: str | None = None) -> str | None:
        return self._data().get(key, default)


class _LazyOwnerMap(_LazyTokenMap):
    def _data(self) -> dict[str, str]:
        return token_to_owner()


DEMO_TOKENS = _LazyTokenMap()
TOKEN_TO_OWNER = _LazyOwnerMap()


class ConfLevel(str, Enum):
    """아키텍처 기밀 등급: L3_PRIVATE > L2_ACQUAINTANCE > L1_TEAM.
    MVP 실행 격자는 L3_PRIVATE과 L1_TEAM이다. VAPE 콘솔 매핑은 adapters.vape에 둔다."""

    L1_TEAM = "L1_TEAM"
    L2_ACQUAINTANCE = "L2_ACQUAINTANCE"
    L3_PRIVATE = "L3_PRIVATE"


class IntegLevel(str, Enum):
    HIGH = "HIGH"
    LOW = "LOW"


class Provenance(str, Enum):
    OWNER = "OWNER"
    GATEWAY = "GATEWAY"
    EXTERNAL = "EXTERNAL"


class RiskTier(str, Enum):
    T0 = "T0"
    T1 = "T1"
    T2 = "T2"


class Decision(str, Enum):
    ALLOW = "allow"
    DENY = "deny"
    PENDING = "pending"
    REPLAY = "replay"


class MemoryStatus(str, Enum):
    ACTIVE = "ACTIVE"
    QUARANTINED = "QUARANTINED"
    REVOKED = "REVOKED"


class ReasonCode(str, Enum):
    AUDIT_SINK_FAILED = "audit_sink_failed"
    EFFECT_ATTEMPT = "effect_attempt"
    EFFECT_FAILED = "effect_failed"
    OK = "ok"
    POLICY_MISMATCH = "policy_mismatch"
    PLAN_ALREADY_LOADED = "plan_already_loaded"
    UNSIGNED_PLAN = "unsigned_plan"
    BAD_SIGNATURE = "bad_signature"
    TRANSITION_NOT_IN_PLAN = "transition_not_in_plan"
    TRANSITION_NOT_ENABLED = "transition_not_enabled"
    SILENT_TRANSITION_NOT_CALLABLE = "silent_transition_not_callable"
    LANE_MISMATCH = "lane_mismatch"
    ORCHESTRATOR_NO_EXEC = "orchestrator_no_exec"
    ARGS_NOT_IN_PLAN = "args_not_in_plan"
    SCHEMA_VIOLATION = "schema_violation"
    NO_READ_UP = "no_read_up"
    NO_WRITE_DOWN = "no_write_down"
    HELD_PENDING_DECLASSIFICATION = "held_pending_declassification"
    LOW_INTEGRITY_T2 = "low_integrity_t2"
    MEMORY_QUARANTINE_FAILED = "memory_quarantine_failed"
    NO_WRITE_UP = "no_write_up"
    PENDING_OWNER_APPROVAL = "pending_owner_approval"
    APPROVAL_PENDING_LIMIT = "approval_pending_limit"
    APPROVAL_PENDING_EXPIRED = "approval_pending_expired"
    APPROVAL_RATE_LIMIT = "approval_rate_limit"
    APPROVAL_ACTION_HASH_MISMATCH = "approval_action_hash_mismatch"
    APPROVAL_NOT_OWNER = "approval_not_owner"
    BAD_APPROVAL_SIGNATURE = "bad_approval_signature"
    CAPABILITY_USED = "capability_used"
    CAPABILITY_EXPIRED = "capability_expired"
    CAPABILITY_CAVEAT_MISMATCH = "capability_caveat_mismatch"
    IDEMPOTENT_REPLAY = "idempotent_replay"
    OUTCOME_UNKNOWN = "outcome_unknown"
    IDEMPOTENCY_CONFLICT = "idempotency_conflict"
    NO_DIRECT_BROWSER = "no_direct_browser"
    NO_DIRECT_HTTP = "no_direct_http"
    EXTERNAL_MCP_DEFINITION_CHANGED = "external_mcp_definition_changed"
    EXTERNAL_MCP_FAILED = "external_mcp_failed"
    DEMO_KEY_REJECTED = "demo_key_rejected"
    LABEL_IN_IR = "label_in_ir"
    LOW_INTEGRITY_CONTROL = "low_integrity_control"
    PLAN_ENVELOPE_INVALID = "plan_envelope_invalid"
    PLAN_EXPIRED = "plan_expired"
    PLAN_NONCE_REUSED = "plan_nonce_reused"


DIRECT_ACCESS_PREFIXES = (
    (("browser.",), ReasonCode.NO_DIRECT_BROWSER),
    (("http.", "socket.", "fetch.", "net."), ReasonCode.NO_DIRECT_HTTP),
)


def direct_access_reason(tool: str) -> ReasonCode | None:
    name = tool.lower()
    for prefixes, reason in DIRECT_ACCESS_PREFIXES:
        if name.startswith(prefixes):
            return reason
    return None


DECISION_FOR_REASON: dict[ReasonCode, Decision] = {
    ReasonCode.OK: Decision.ALLOW,
    ReasonCode.EFFECT_ATTEMPT: Decision.PENDING,
    ReasonCode.IDEMPOTENT_REPLAY: Decision.REPLAY,
    ReasonCode.HELD_PENDING_DECLASSIFICATION: Decision.PENDING,
    ReasonCode.PENDING_OWNER_APPROVAL: Decision.PENDING,
}

CONF_ORDER = {ConfLevel.L1_TEAM: 1, ConfLevel.L2_ACQUAINTANCE: 2, ConfLevel.L3_PRIVATE: 3}
INTEG_ORDER = {IntegLevel.LOW: 0, IntegLevel.HIGH: 1}

T0_TOOLS = frozenset({
    "gw.memory.read",
    "gw.calendar.availability",
    "gw.calendar.read",
    "gw.payment.quote",
})
T1_TOOLS = frozenset({
    "gw.calendar.create",
    "gw.doc.merge_section",
    "gw.memory.write",
})
T2_TOOLS = frozenset({
    "gw.payment.create",
    "gw.message.send",
    "gw.declassify",
})


def risk_tier_of(tool: str) -> RiskTier | None:
    if tool in T0_TOOLS:
        return RiskTier.T0
    if tool in T1_TOOLS:
        return RiskTier.T1
    if tool in T2_TOOLS:
        return RiskTier.T2
    return None


def decision_for(reason: ReasonCode) -> Decision:
    return DECISION_FOR_REASON.get(reason, Decision.DENY)


class Labels(TypedDict):
    conf: str | None
    integ: str | None


class SessionTaint(TypedDict):
    conf: str
    integ: str


class Verdict(TypedDict):
    step: str
    expected: dict[str, Any]
    actual: dict[str, Any]


class TraceApproval(TypedDict):
    transition_id: str
    approval_action_hash: str
    approver_id: str


class TraceRecord(TypedDict):
    seq: int
    tool: str | None
    transition_id: str | None
    verdict: str | None
    reason: str | None
    marking_before: Any
    marking_after: Any
    record_hash: str
    args_hash: str | None


class DemoTrace(TypedDict):
    ir_hash: str | None
    approvals: list[TraceApproval]
    records: list[TraceRecord]


DemoRunResponse = TypedDict("DemoRunResponse", {
    "scenario": str,
    "verdicts": list[Verdict],
    "steps_auto": int,
    "steps_held": int,
    "audit_root": str,
    "pass": bool,
    "state": dict[str, Any],
    "trace": DemoTrace,
})


AUDIT_FIELDS = (
    "seq",
    "scenario_id",
    "seed",
    "owner_id",
    "actor_id",
    "lane",
    "tool",
    "args_hash",
    "risk_tier",
    "labels",
    "session_taint",
    "ir_hash",
    "transition_id",
    "marking_before",
    "marking_after",
    "decision",
    "reason_code",
    "idempotency_key",
    "prev_hash",
    "approval_action_hash",
    "approver_id",
    "declass_rule_id",
)

PLAN_PROPOSE_TOOL = "gw.plan.propose"
FORBIDDEN_PLAN_TOOL_ALIAS = "gw.plan.submit"

# Official /demo/run counters (plan 16). Computed from the execution log (contract §1.5).
EXPECTED_STEP_COUNTS = {
    "S1": {"steps_auto": 7, "steps_held": 1},
    "S2": {"steps_auto": 2, "steps_held": 0},
    "S3": {"steps_auto": 1, "steps_held": 2},
}

HELD_REASON_CODES = frozenset({
    ReasonCode.PENDING_OWNER_APPROVAL,
    ReasonCode.HELD_PENDING_DECLASSIFICATION,
    ReasonCode.LOW_INTEGRITY_T2,
})
