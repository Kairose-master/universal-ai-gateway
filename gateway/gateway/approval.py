"""T2 승인·멱등·capability. 계약 3.5–3.7, plan 14.1·14.3·14.5·14.9.

- 멱등 검사는 서명·레인 검증 뒤 enabled 검사 앞에서 진행한다.
  같은 런·키·호출자·레인·행동 해시에 저장된 실행 결과를 반환한다.
- 승인 레코드는 행동 해시, 런 식별자, 일회용 nonce를 Ed25519 서명에 담는다.
- 데모 승인 키는 DEMO_MODE에서 사용한다. capability는 1회 사용하며 현재 seq에서 만료를 확인한다.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from . import approval_bundle as _approval_bundle
from . import policy as _policy
from .crypto import hash_json, public_key_hex
from .persist import IdempotencyStore
from .types import ReasonCode

DEMO_APPROVER_ID = "demo-approver"
APPROVAL_NOTICE = "NOT A SECRET — DEMO APPROVAL"
DEFAULT_EXPIRES_SEQ = 1000
ACTION_CONSTANTS = ("amount", "payee", "recipient")


# ---- 해시 -------------------------------------------------------------------------
def opaque_handle(run_id: str, seq: int, slot: str) -> str:
    return "hdl:" + hash_json({"run_id": run_id, "seq": seq, "slot": slot}).removeprefix("sha256:")


def args_hash(args: Mapping[str, Any]) -> str:
    return hash_json(dict(args))


def idempotency_key(intent_id: str, actor: str, tool: str, params_hash: str) -> str:
    """계약 3.5: sha256(JCS({intent_id, actor, tool, params_hash}))."""
    return hash_json({"intent_id": intent_id, "actor": actor, "tool": tool, "params_hash": params_hash})


def action_hash(*, tool: str, transition_id: str | None, ir_hash: str | None,
                idempotency_key: str, args_hash: str,
                constants: Mapping[str, Any] | None = None) -> str:
    """계약 3.5. 정의는 `gateway.policy.action_hash` 하나뿐이다(여기는 키워드 래퍼)."""
    return _policy.action_hash(tool, transition_id, ir_hash, idempotency_key, args_hash, constants)


def approval_id(scenario_id: str, owner_id: str, key_kind: str, action_hash_: str) -> str:
    return hash_json({"scenario_id": scenario_id, "owner_id": owner_id,
                      "key_kind": key_kind, "action_hash": action_hash_})


# 승인 레코드 서명은 scripts/resign_fixtures.py만 수행한다.


# ---- 승인 검증 -----------------------------------------------------------------------
def verify_approval(record: Mapping[str, Any] | None, *, submitter_id: str, resource_owner: str,
                    scenario_id: str, expected_action_hash: str, demo_mode: bool) -> ReasonCode:
    """제출 연결의 신원(본문 아님)이 자원 오너인지 먼저 보고, 나머지는 `policy.approval_reason`.

    policy 순서: 오너 → scenario/행동 해시 → 데모 키 모드 → 서명.
    `key_kind`가 `bundle`이면 묶음 검증기가 서명 목록으로 판정한다.
    """
    from .crypto import is_demo_public_key

    if not isinstance(record, Mapping):
        return ReasonCode.BAD_APPROVAL_SIGNATURE
    if submitter_id != resource_owner:
        return ReasonCode.APPROVAL_NOT_OWNER
    try:
        owner_public_key = public_key_hex(resource_owner)
    except KeyError:
        public = record.get("public_key_hex")
        if not demo_mode and (record.get("key_kind") == "demo" or is_demo_public_key(public if isinstance(public, str) else None)):
            return ReasonCode.DEMO_KEY_REJECTED
        owner_public_key = None
    if record.get("key_kind") == "bundle":
        reason = _approval_bundle.bundle_item_reason(
            record, owner_id=resource_owner, scenario_id=scenario_id, action_hash=expected_action_hash,
        )
    else:
        reason = _policy.approval_reason(
            record, owner_id=resource_owner, scenario_id=scenario_id, action_hash=expected_action_hash,
            demo_mode=demo_mode, owner_public_key=owner_public_key,
        )
    if reason is ReasonCode.OK and record.get("approval_id") != approval_id(
            scenario_id, resource_owner, str(record.get("key_kind")), expected_action_hash):
        return ReasonCode.BAD_APPROVAL_SIGNATURE
    return reason


# ---- 대기 레코드 -------------------------------------------------------------------
@dataclass
class PendingAction:
    action_hash: str
    tool: str
    transition_id: str
    resource_owner: str
    caveats: dict[str, Any]
    kind: str  # "t2" | "declassify"
    args_hash: str | None = None


@dataclass(frozen=True)
class ApprovalLimits:
    max_pending: int | None = None
    ttl_seconds: int | None = None
    rate: tuple[int, int] | None = None  # window seconds, request count

    def __post_init__(self) -> None:
        values = [v for v in (self.max_pending, self.ttl_seconds) if v is not None]
        if self.rate is not None:
            if not isinstance(self.rate, tuple) or len(self.rate) != 2:
                raise ValueError("approval rate requires window seconds and request count")
            values.extend(self.rate)
        if any(type(v) is not int or v <= 0 for v in values):
            raise ValueError("approval limits must be positive integers")

    @property
    def enabled(self) -> bool:
        return any(v is not None for v in (self.max_pending, self.ttl_seconds, self.rate))


@dataclass
class PendingStore:
    """같은 행동(action_hash)의 중복 호출은 대기 레코드를 하나만 유지한다(S3-P04)."""

    _items: dict[str, PendingAction] = field(default_factory=dict)
    limits: ApprovalLimits = field(default_factory=ApprovalLimits)
    _started: dict[str, float] = field(default_factory=dict, init=False)
    # Signed approvals bind the action hash for the run. Retain expired hashes
    # so a retry cannot start a new TTL for a previously signed action.
    _expired: set[str] = field(default_factory=set, init=False)
    _requests: dict[str, deque[float]] = field(default_factory=dict, init=False)

    def expire(self, action_hash_: str, now: float) -> bool:
        started = self._started.get(action_hash_)
        ttl = self.limits.ttl_seconds
        if started is not None and ttl is not None and now - started >= ttl:
            self.pop(action_hash_)
            del self._started[action_hash_]
            self._expired.add(action_hash_)
        return action_hash_ in self._expired

    def allow_pending(self, action_hash_: str, owner: str, now: float) -> bool:
        for key in list(self._started):
            self.expire(key, now)
        maximum = self.limits.max_pending
        if (action_hash_ not in self._items and maximum is not None
                and sum(item.resource_owner == owner for item in self._items.values()) >= maximum):
            return False
        if self.limits.ttl_seconds is not None:
            self._started.setdefault(action_hash_, now)
        return True

    def allow_t2(self, owner: str, now: float) -> bool:
        if self.limits.rate is None:
            return True
        seconds, maximum = self.limits.rate
        requests = self._requests.setdefault(owner, deque())
        while requests and now - requests[0] >= seconds:
            requests.popleft()
        if len(requests) >= maximum:
            return False
        requests.append(now)
        return True

    def complete(self, action_hash_: str, transition_id: str) -> None:
        for key, item in list(self._items.items()):
            if item.transition_id == transition_id:
                self.pop(key)
        self._started.pop(action_hash_, None)

    def add(self, item: PendingAction) -> PendingAction:
        return self._items.setdefault(item.action_hash, item)

    def get(self, action_hash_: str) -> PendingAction | None:
        return self._items.get(action_hash_)

    def pending_snapshot(self) -> list[dict[str, str]]:
        """Return the stored pending approvals as detached, JSON-safe metadata."""
        return [{
            "action_hash": item.action_hash,
            "tool": item.tool,
            "transition_id": item.transition_id,
            "resource_owner": item.resource_owner,
            "kind": item.kind,
        } for item in sorted(self._items.copy().values(),
                             key=lambda item: (item.transition_id, item.action_hash))]

    def pop(self, action_hash_: str) -> PendingAction | None:
        return self._items.pop(action_hash_, None)

    def __len__(self) -> int:
        return len(self._items)


# ---- capability ------------------------------------------------------------------
@dataclass
class Capability:
    action: str
    resource: str | None
    amount: int | None
    transition_id: str
    approval_id: str
    action_hash: str
    approver_id: str
    expires_seq: int
    uses: int = 1
    kind: str = "t2"
    # 승인 원본. 집행점은 호출마다 `policy`로 이번 행동 해시와 다시 대조한다.
    record: dict[str, Any] = field(default_factory=dict, repr=False)

    def check(self, *, seq: int, tool: str, transition_id: str, resource: str | None,
              amount: int | None, action_hash_: str) -> ReasonCode:
        if self.uses <= 0:
            return ReasonCode.CAPABILITY_USED
        if seq >= self.expires_seq:
            return ReasonCode.CAPABILITY_EXPIRED
        if (self.action, self.transition_id, self.resource, self.amount) != (tool, transition_id, resource, amount):
            return ReasonCode.CAPABILITY_CAVEAT_MISMATCH
        if self.action_hash != action_hash_:
            return ReasonCode.APPROVAL_ACTION_HASH_MISMATCH
        return ReasonCode.OK

    def consume(self) -> None:
        if self.uses <= 0:
            raise ValueError("capability already used")
        self.uses -= 1


@dataclass
class CapabilityStore:
    _by_transition: dict[str, Capability] = field(default_factory=dict)

    def issue(self, cap: Capability) -> Capability:
        self._by_transition[cap.transition_id] = cap
        return cap

    def find(self, transition_id: str) -> Capability | None:
        return self._by_transition.get(transition_id)

    def restore(self, transition_id: str, cap: Capability | None) -> None:
        if cap is None:
            self._by_transition.pop(transition_id, None)
        else:
            self._by_transition[transition_id] = cap

    def all(self) -> list[Capability]:
        return list(self._by_transition.values())


# ---- 서비스 ------------------------------------------------------------------------
@dataclass
class ApprovalService:
    scenario_id: str
    demo_mode: bool = False
    expires_seq: int = DEFAULT_EXPIRES_SEQ
    run_id: str = ""
    idempotency: IdempotencyStore = field(default_factory=IdempotencyStore)
    pending: PendingStore = field(default_factory=PendingStore)
    capabilities: CapabilityStore = field(default_factory=CapabilityStore)

    def verify_for(self, record: Mapping[str, Any] | None, *, submitter_id: str,
                   target: PendingAction) -> ReasonCode:
        if target.kind == "declassify":
            if not isinstance(record, Mapping):
                return ReasonCode.BAD_APPROVAL_SIGNATURE
            if submitter_id != target.resource_owner:
                return ReasonCode.APPROVAL_NOT_OWNER
            return _policy.declassification_reason(
                record, actor_id=submitter_id, owner_id=target.resource_owner,
                scenario_id=self.scenario_id, value_hash=target.caveats["value_hash"],
                action_hash=target.action_hash, effective_label=target.caveats["label"],
            )
        return verify_approval(record, submitter_id=submitter_id, resource_owner=target.resource_owner,
                               scenario_id=self.scenario_id, expected_action_hash=target.action_hash,
                               demo_mode=self.demo_mode)

    def claim(self, record: Mapping[str, Any]) -> ReasonCode:
        """검증된 승인 레코드의 런과 일회용 nonce를 확인한다."""
        expected_id = approval_id(self.scenario_id, record["owner_id"],
                                  str(record.get("key_kind")), record["action_hash"])
        if record.get("approval_id") != expected_id:
            return ReasonCode.BAD_APPROVAL_SIGNATURE
        if record["run_id"] != self.run_id:
            return ReasonCode.APPROVAL_ACTION_HASH_MISMATCH
        if not self.idempotency.claim_nonce(record["nonce"]):
            return ReasonCode.CAPABILITY_USED
        return ReasonCode.OK

    def grant(self, record: Mapping[str, Any] | None, *, submitter_id: str,
              target: PendingAction) -> tuple[ReasonCode, Capability | None]:
        reason = self.verify_for(record, submitter_id=submitter_id, target=target)
        if reason is not ReasonCode.OK:
            return reason, None
        assert record is not None
        reason = self.claim(record)
        if reason is not ReasonCode.OK:
            return reason, None
        cap = self.capabilities.issue(Capability(
            action=target.tool, resource=target.caveats.get("resource"),
            amount=target.caveats.get("amount"), transition_id=target.transition_id,
            approval_id=record["approval_id"], action_hash=target.action_hash,
            approver_id=record["owner_id"], expires_seq=self.expires_seq, kind=target.kind,
            record=dict(record),
        ))
        self.pending.pop(target.action_hash)
        return ReasonCode.OK, cap


# 호출 경로의 `policy.approval_reason`도 같은 묶음 검증기를 쓴다. 단일 승인은 기존 함수로 간다.
_single_approval_reason = _policy.approval_reason


def _approval_reason_with_bundle(approval, *, owner_id, scenario_id, action_hash,
                                 demo_mode=False, owner_public_key=None):
    if isinstance(approval, Mapping) and approval.get("key_kind") == "bundle":
        return _approval_bundle.bundle_item_reason(
            approval, owner_id=owner_id, scenario_id=scenario_id, action_hash=action_hash,
        )
    return _single_approval_reason(
        approval, owner_id=owner_id, scenario_id=scenario_id, action_hash=action_hash,
        demo_mode=demo_mode, owner_public_key=owner_public_key,
    )


_policy.approval_reason = _approval_reason_with_bundle
