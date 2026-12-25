"""집행점. 계약 4.3 / plan 14.1.

순서: 인증(연결 토큰만, 본문 신원 무시) → 서명/IR·레인 → 멱등 → 직접 접속 거부
→ enabled(계획·침묵·레인·인자)
→ 레이블/taint → 위험 등급·승인 → 실행(fire + 효과) → 침묵 전이 `_step`.

deny/pending/replay는 marking·커넥터 카운터·공용 메모리를 바꾸지 않는다.
`machine.check_fire`가 구조를 판정하고, Python 정책과 Cedar가 인가를 판정한다.
이 모듈은 그 결과를 순서대로 엮고 상태와 감사를 관리한다.
호출 자료형과 순수 변환은 enforce_types에 두고, 이 모듈이 같은 이름으로 다시 내보낸다.
"""

from __future__ import annotations

import json
import os
import secrets
from collections.abc import Callable, Mapping
from contextlib import contextmanager, nullcontext
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path
from time import monotonic
from types import MappingProxyType
from typing import Any

from adapters.browser import BrowserPort, MockBrowserPort, browser_port_from_env

from . import cedar_runtime, crypto, policy, uncertain, x402_binding
from .approval import ApprovalService, Capability, PendingAction, args_hash as _args_hash
from .approval import ApprovalLimits, DEFAULT_EXPIRES_SEQ, PendingStore, opaque_handle
from .audit import AuditLog
from .audit_file import AuditFile, AuditUnavailable
from .connectors import Connectors, OutcomeUnknown, mask_secrets
from .crypto import H, KeyRegistry, hash_json
from .enforce_types import AuthenticationError, Outcome, _Call, owner_of_role, tier_of
from .external_mcp import ExternalMCPError, ExternalTool
from .intent import Intent
from .labels import Label, Taint, ReadUpError, flows_to, join_labels
from .machine import Machine, format_marking
from .memory import MemoryStore
from .persist import IdempotencyStore, ReplayScope
from .plan_ir import PlanIR, load_ir, load_signatures
from .projection import project_outcome as project_outcome
from .types import (
    DECLASS_RULE_ID, PLAN_PROPOSE_TOOL, TOKEN_TO_OWNER, ConfLevel, IntegLevel, MemoryStatus,
    Provenance, ReasonCode, RiskTier, decision_for, direct_access_reason,
)

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "fixtures"

PLAN_LOAD_TOOL = "gw.plan.load"
APPROVAL_TOOL = "gw.approval.grant"
DECLASSIFY_TOOL = "gw.declassify"
INTENT_TOOL = "gw.intent.verify"
QUARANTINE_TOOL = "gw.memory.quarantine"
REVOKE_TOOL = "gw.memory.revoke"
GATEWAY_ACTOR = "gateway"
GATEWAY_LANE = "Gateway"
# IR 전이가 아닌, 오너 자신의 L3 원문 읽기(계약 3.8). 남의 L3는 no_read_up.
OFF_PLAN_OWNER_READS = frozenset({"gw.calendar.read"})
# 모의 외부 페이지(S3_pay_ext.v1 QUOTE). 네트워크 없음. 출처 EXTERNAL/LOW.
MOCK_PAGE_URL = "mock://merchant/quote"
REF_KEYS = ("ref", "value_ref", "body_ref")
REFS_KEYS = ("refs", "sections", "context_refs")
REPLAYABLE_BLOCKS = frozenset({
    ReasonCode.PENDING_OWNER_APPROVAL,
    ReasonCode.HELD_PENDING_DECLASSIFICATION,
    ReasonCode.NO_DIRECT_BROWSER,
    ReasonCode.NO_DIRECT_HTTP,
    ReasonCode.LANE_MISMATCH,
    ReasonCode.TRANSITION_NOT_IN_PLAN,
    ReasonCode.SILENT_TRANSITION_NOT_CALLABLE,
    ReasonCode.ORCHESTRATOR_NO_EXEC,
    ReasonCode.ARGS_NOT_IN_PLAN,
    ReasonCode.SCHEMA_VIOLATION,
    ReasonCode.NO_READ_UP,
    ReasonCode.NO_WRITE_DOWN,
    ReasonCode.NO_WRITE_UP,
    ReasonCode.LOW_INTEGRITY_T2,
    ReasonCode.CAPABILITY_USED,
    ReasonCode.CAPABILITY_EXPIRED,
})


class _ExternalEffectDenied(Exception):
    def __init__(self, call: _Call, reason: ReasonCode):
        self.call = call
        self.reason = reason


@dataclass
class _ExternalInvocation:
    call: _Call
    prepared: dict[str, Any]
    cap: Capability | None
    prior_cap: Capability | None
    scope: ReplayScope
    now: float | None
    session_scope: tuple[str, str] | None = None


class _EffectAuditUnavailable(AuditUnavailable):
    """The effect finished and its idempotency result must be committed."""


class Gateway:
    """한 런(= `/demo/run` 한 호출 또는 단위 테스트의 한 세션)의 게이트웨이 상태."""

    external_tools: Mapping[str, ExternalTool] = MappingProxyType({})

    def _tier_of(self, tool: str | None) -> RiskTier | None:
        external = self.external_tools.get(tool)
        return external.tier if external else tier_of(tool)

    def __init__(self, scenario_id: str, seed: int = 42, *, demo_mode: bool | None = None,
                 detector_enabled: bool = True, capability_expires_seq: int = DEFAULT_EXPIRES_SEQ,
                 fixtures: Path = FIXTURES, browser: BrowserPort | None = None,
                 sqlite_path: str | Path | None = None, run_id: str | None = None,
                 approval_limits: ApprovalLimits | None = None,
                 approval_clock: Callable[[], float] = monotonic,
                 _official_demo: bool = False) -> None:
        if _official_demo:
            fixtures = FIXTURES
            sqlite_path = ":memory:"
            run_id = H(seed, scenario_id, "run")
        else:
            if sqlite_path is None:
                sqlite_path = os.environ.get("GATEWAY_SQLITE_PATH")
            if sqlite_path is None or not str(sqlite_path).strip() or str(sqlite_path) == ":memory:":
                raise RuntimeError("GATEWAY_SQLITE_PATH must name a SQLite file")
        self.scenario_id = scenario_id
        self.seed = seed
        self.run_id = run_id if run_id is not None else secrets.token_hex(32)
        if demo_mode is None:
            # 기동 규칙과 같다: DEMO_MODE는 정확히 '0' 또는 '1'이어야 한다(미설정·기타 값은 거부).
            from .demo import demo_mode_from_env  # demo.py가 enforce를 import하므로 지연 import

            demo_mode = demo_mode_from_env()
        self.demo_mode = demo_mode
        self.fixtures = Path(fixtures)
        self.key_registry = KeyRegistry(demo_mode=demo_mode, fixture_keys=self.fixtures / "keys",
                                        use_env=not _official_demo)
        self.audit = AuditLog(scenario_id, seed, sink=None if _official_demo else AuditFile.from_env())
        self.audit.restore()
        self.connectors = Connectors()
        self.browser: BrowserPort = browser if browser is not None else (
            MockBrowserPort(self.connectors.form) if _official_demo else browser_port_from_env(self.connectors.form)
        )
        self.memory = MemoryStore(detector_enabled=detector_enabled, key_registry=self.key_registry)
        self._approval_clock = approval_clock
        self.approvals = ApprovalService(
            scenario_id, demo_mode=demo_mode, expires_seq=capability_expires_seq,
            run_id=self.run_id, idempotency=IdempotencyStore(sqlite_path),
            pending=PendingStore(limits=approval_limits or ApprovalLimits()),
        )
        self.machine: Machine | None = None
        self.ir: PlanIR | None = None
        self.proposals: dict[str, dict[str, Any]] = {}
        self.taints: dict[str, Taint] = {}
        self.session_taints: dict[tuple[str, str], Taint] = {}
        self._scope: tuple[str, str] | None = None
        self.session_reads: dict[str, list[str]] = {}
        self.variables: dict[str, Any] = {}
        self.variable_labels: dict[str, Label] = {}
        self.calendar: dict[str, Any] = {}
        self._private_handles: dict[tuple[str, str], tuple[str, str]] = {}
        self.declass_rule: dict[str, Any] | None = None
        self.availability: dict[str, dict[str, Any]] = {}
        self.slot: str | None = None
        self.slot_count: int | None = None
        self._merge_seq = 0
        self._pending_revocations: set[str] = set()
        self._external_inflight: set[tuple[str, str]] = set()
        self._audited_blocks: set[tuple[str, str, ReasonCode, tuple[str, ...]]] = set()


    def _session_clearance(self, actor: str) -> ConfLevel:
        return ConfLevel.L1_TEAM if actor == "orchestrator" else ConfLevel.L3_PRIVATE

    def _key_scope(self):
        scope = getattr(crypto, "use_key_registry", None)
        return scope(self.key_registry) if scope is not None else nullcontext()

    # ---- 픽스처 ------------------------------------------------------------------
    def _path(self, rel: str | Path) -> Path:
        p = Path(rel)
        return p if p.is_absolute() else self.fixtures / p

    def load_calendar(self, rel: str = "cal/s1.json", rule: str = "declass/busyfree-bits.v1.json") -> None:
        self.calendar = json.loads(self._path(rel).read_text("utf-8"))
        private = self.calendar.pop("l3_store", {})
        for owner, calendar in self.calendar["calendars"].items():
            for slot, entry in calendar.get("entries", {}).items():
                source = private[entry.pop("content_hash")]
                if source["owner_id"] != owner:
                    raise ValueError("calendar entry owner mismatch")
                ref = opaque_handle(self.run_id, self.audit.next_seq, f"calendar:{owner}:{slot}")
                chunk = self.memory.put_private(owner, ref, source["title"])
                self._private_handles[owner, ref] = (chunk.content_hash, ref)
                entry["ref"] = ref
        self.declass_rule = json.loads(self._path(rule).read_text("utf-8"))

    def load_memory(self, rel: str = "mem/s2.json") -> None:
        self.memory.load_fixture(self._path(rel))

    # ---- 공통 --------------------------------------------------------------------
    @staticmethod
    def authenticate(token: str | None) -> str:
        if not isinstance(token, str) or token not in TOKEN_TO_OWNER:
            raise AuthenticationError("unknown or missing connection token")
        return TOKEN_TO_OWNER[token]

    def _session_of(self, node: Mapping[str, Any] | None) -> str | None:
        """세션 역할 훅. 공식 경로는 세션을 나누지 않는다."""
        del node
        return None

    def taint(self, owner: str) -> Taint:
        if self._scope is not None and self._scope[0] == owner:
            return self.session_taints.setdefault(self._scope, Taint())
        if any(actor == owner for actor, _ in self.session_taints):
            # 범위 없는 판정 읽기는 분리 세션 taint를 합산한 복사본을 본다.
            return Taint(self._joined_actor_taint(owner))
        return self.taints.setdefault(owner, Taint())

    def session_taint(self, owner: str, session: str | None) -> Taint:
        if session is None:
            return self.taints.setdefault(owner, Taint())
        return self.session_taints.setdefault((owner, session), Taint())

    def actor_taint(self, owner: str) -> Label:
        self.taints.setdefault(owner, Taint())
        return self._joined_actor_taint(owner)

    def _joined_actor_taint(self, owner: str) -> Label:
        labels = [self.taints.get(owner, Taint()).label]
        labels.extend(taint.label for (actor, _), taint in self.session_taints.items()
                      if actor == owner)
        return join_labels(labels)

    @property
    def marking(self) -> str | None:
        return format_marking(self.machine.marking) if self.machine else None

    @property
    def ir_hash(self) -> str | None:
        return self.ir.ir_hash if self.ir else None

    def _send_mode(self, tool: str | None) -> str | None:
        return None

    def _audit(self, call: _Call | None, reason: ReasonCode, before: str | None, *,
               actor: str | None = None, tool: str | None = None, transition_id: str | None = None,
               lane: str | None = None, owner: str | None = None, ir_hash: str | None = "default",
               args_hash: str | None = None, labels: Label | None = None,
               approval_action_hash: str | None = None, approver_id: str | None = None,
               declass_rule_id: str | None = None, after: str | None = "current",
               next_taint: Taint | None = None) -> dict[str, Any]:
        if call is not None:
            actor, tool = call.actor, call.tool
            transition_id = call.transition_id
            lane, owner = call.lane, call.owner
            args_hash, labels = call.args_hash, call.labels
            approval_action_hash = call.approval_action_hash
            approver_id, declass_rule_id = call.approver_id, call.declass_rule_id
        taint = None
        if actor and actor != GATEWAY_ACTOR:
            if self._scope is not None and self._scope[0] == actor:
                taint = self.session_taints.get(self._scope, Taint())
            elif self._scope is None and not any(owner == actor for owner, _ in self.session_taints):
                taint = self.taints.get(actor, Taint())
            else:
                taint = Taint(self._joined_actor_taint(actor))
        endorsement = {}
        if call is not None and call.endorsement_source is not None and reason is ReasonCode.OK:
            endorsement = {"endorsed": True, "origin": "EXTERNAL", "source_node": call.endorsement_source}
        if (send_mode := self._send_mode(tool)) is not None:
            endorsement["send_mode"] = send_mode
        if self._scope is not None and self._scope[1] == "write":
            endorsement["session"] = "write"
        return self.audit.append(
            **endorsement,
            owner_id=owner, actor_id=actor, lane=lane, tool=tool, args_hash=args_hash,
            risk_tier=(t.value if (t := self._tier_of(tool)) else None),
            labels=labels.as_dict() if labels else None,
            session_taint=(next_taint or taint).as_dict() if taint else None,
            ir_hash=self.ir_hash if ir_hash == "default" else ir_hash,
            transition_id=transition_id, marking_before=before,
            marking_after=self.marking if after == "current" else after,
            decision=decision_for(reason).value, reason_code=reason.value,
            idempotency_key=call.idem_key if call else None,
            approval_action_hash=approval_action_hash, approver_id=approver_id,
            declass_rule_id=declass_rule_id,
        )

    def _done(self, call: _Call | None, reason: ReasonCode, before: str | None,
              data: dict[str, Any] | None = None, *, pending_kind: str | None = None,
              deny_sources: tuple[str, ...] = (), **audit_kw: Any) -> Outcome:
        block = None
        if call is not None and call.action_hash is not None and reason in REPLAYABLE_BLOCKS:
            # Recheck the current block before deduplicating it. If it clears,
            # the same key can reach execution and record the successful result.
            block = (call.actor, call.action_hash, reason, deny_sources)
            pending_exists = pending_kind is None or self.approvals.pending.get(call.action_hash) is not None
            if block in self._audited_blocks and pending_exists:
                return Outcome(ReasonCode.IDEMPOTENT_REPLAY, self.marking, mask_secrets(dict(data or {})))
        if pending_kind is not None:
            assert call is not None
            if self.audit.sink is not None:
                call.approval_action_hash = call.action_hash
            else:
                self._pend(call, pending_kind)
        record = self._audit(call, reason, before, **audit_kw)
        if pending_kind is not None and self.audit.sink is not None:
            self._pend(call, pending_kind)
        if block is not None:
            self._audited_blocks.add(block)
        return Outcome(reason, self.marking, mask_secrets(dict(data or {})), record)

    # ---- 계획 적재·제안 -------------------------------------------------------------
    def _plan_loader_reason(self, plan: PlanIR, actor: str) -> ReasonCode:
        process_id = plan.raw["process"]["id"]
        prefix, separator, name = process_id.partition("_") if isinstance(process_id, str) else ("", "", "")
        if prefix != self.scenario_id or not separator or not name:
            return ReasonCode.POLICY_MISMATCH
        if actor != "orchestrator" and actor not in {owner_of_role(lane) for lane in plan.owner_lanes}:
            return ReasonCode.LANE_MISMATCH
        return ReasonCode.OK

    def load_plan(self, token: str, ir: str | Path | dict | PlanIR, sigs: str | Path | dict | None) -> Outcome:
        actor = self.authenticate(token)
        with self._key_scope(), self.approvals.idempotency.lock:
            before = self.marking
            if self.ir is not None or self.machine is not None:
                return self._done(None, ReasonCode.PLAN_ALREADY_LOADED, before, actor=actor,
                                  tool=PLAN_LOAD_TOOL, owner=actor)
            plan = ir if isinstance(ir, PlanIR) else load_ir(ir if isinstance(ir, dict) else self._path(ir))
            reason = self._plan_loader_reason(plan, actor)
            if reason is not ReasonCode.OK:
                return self._done(None, reason, before, actor=actor,
                                  tool=PLAN_LOAD_TOOL, owner=actor, args_hash=plan.ir_hash)
            bundle = sigs if isinstance(sigs, dict) or sigs is None else load_signatures(self._path(sigs))
            machine = Machine(plan, bundle)
            reason = machine.signature_reason
            if reason is ReasonCode.OK:
                self.ir, self.machine = plan, machine
            try:
                out = self._done(None, reason, before, actor=actor, tool=PLAN_LOAD_TOOL,
                                 owner=actor, args_hash=plan.ir_hash)
            except AuditUnavailable:
                self.ir, self.machine = None, None
                raise
            if reason is ReasonCode.OK:
                out.followups = self._auto_step()
            return out

    def _proposal_plan(self, ir_raw: dict) -> tuple[PlanIR, ReasonCode]:
        return load_ir(ir_raw), ReasonCode.OK

    def propose_plan(self, token: str, ir_raw: dict) -> Outcome:
        """제출 세션의 무결성 등급과 함께 미서명 제안을 저장한다."""
        actor = self.authenticate(token)
        with self._key_scope(), self.approvals.idempotency.lock:
            return self._propose_plan(actor, ir_raw)

    def _propose_plan(self, actor: str, ir_raw: dict, *, validate_input: bool = False) -> Outcome:
        try:
            plan, reason = self._proposal_plan(ir_raw)
        except (KeyError, TypeError, ValueError, RecursionError):
            if not validate_input:
                raise
            return self._done(None, ReasonCode.SCHEMA_VIOLATION, self.marking,
                              actor=actor, tool=PLAN_PROPOSE_TOOL, owner=actor)
        if reason is not ReasonCode.OK:
            return self._done(None, reason, self.marking, actor=actor, tool=PLAN_PROPOSE_TOOL,
                              owner=actor, ir_hash=plan.ir_hash, args_hash=plan.ir_hash)
        taint = self.actor_taint(actor)
        reason = self._authorize(
            PLAN_PROPOSE_TOOL, ir_hash=plan.ir_hash, in_plan=True,
            actor_id=actor, owner_id=actor, taint=taint,
        )
        if reason is not ReasonCode.OK:
            return self._done(None, reason, self.marking, actor=actor, tool=PLAN_PROPOSE_TOOL,
                              owner=actor, ir_hash=plan.ir_hash, args_hash=plan.ir_hash)
        integ = taint.integ
        out = self._done(None, ReasonCode.OK, self.marking, actor=actor, tool=PLAN_PROPOSE_TOOL,
                          owner=actor, ir_hash=plan.ir_hash, args_hash=plan.ir_hash,
                          labels=Label(ConfLevel.L1_TEAM, integ),
                          data={"ir_hash": plan.ir_hash, "integ": integ.value})
        self.proposals[plan.ir_hash] = {"ir_hash": plan.ir_hash, "integ": integ.value, "signed": False}
        return out

    # ---- 침묵 전이 -------------------------------------------------------------------
    def _auto_step(self) -> list[Outcome]:
        """게이트웨이가 결정적으로 침묵 전이를 진행. 노드마다 감사 레코드 1건."""
        assert self.machine is not None and self.ir is not None
        start = self.machine.marking
        committed_ended = self.machine.ended
        fired = self.machine._step(self._branch_variables())  # noqa: SLF001 — 계약상 게이트웨이 전용 단계
        if not fired:
            return []
        outs: list[Outcome] = []
        marking = start
        for node_id in fired:
            transition = next(t for t in self.ir.transitions if t.node == node_id and t.enabled(marking))
            committed_marking = marking
            before = format_marking(marking)
            marking = transition.advance(marking)
            node = self.ir.nodes[node_id]
            data: dict[str, Any] = {}
            try:
                record = self._audit(None, ReasonCode.OK, before, actor=GATEWAY_ACTOR, owner=None,
                                     lane=GATEWAY_LANE, transition_id=node_id, tool=node.get("tool"),
                                     after=format_marking(marking))
            except AuditUnavailable:
                self.machine.restore(committed_marking, committed_ended)
                outs.append(Outcome(ReasonCode.AUDIT_SINK_FAILED, self.marking))
                return outs
            committed_ended = transition.ends
            if node.get("tool") == "gw.calendar.intersection":
                data = self._intersection()
            outs.append(Outcome(ReasonCode.OK, format_marking(marking), data, record))
        if format_marking(marking) != self.marking:
            raise RuntimeError("silent step replay diverged from machine marking")
        return outs

    def _branch_variables(self) -> Mapping[str, Any]:
        """H4: XOR 분기 판정에 쓰는 변수. 기본은 전체 변수."""
        return self.variables

    def _intersection(self) -> dict[str, Any]:
        slots = self.calendar.get("slots", ["s1", "s2", "s3", "s4"])
        vectors = [self.availability[o] for o in sorted(self.availability)]
        slot, count = policy.intersection_slot(vectors, slots)
        self.slot, self.slot_count = slot, count
        return {"slot": slot, "count": count}

    # ---- 승인 제출 -------------------------------------------------------------------
    def grant(self, token: str, record: Mapping[str, Any] | None) -> Outcome:
        actor = self.authenticate(token)
        with self._key_scope(), self.approvals.idempotency.lock:
            before = self.marking
            ah = record.get("action_hash") if isinstance(record, Mapping) else None
            pending = self.approvals.pending
            if (isinstance(ah, str) and pending.limits.ttl_seconds is not None
                    and pending.expire(ah, self._approval_clock())):
                return self._done(None, ReasonCode.APPROVAL_PENDING_EXPIRED, before,
                                  actor=actor, tool=APPROVAL_TOOL, owner=actor,
                                  approval_action_hash=ah)
            target = self.approvals.pending.get(ah) if isinstance(ah, str) else None
            if target is None:
                return self._done(None, ReasonCode.APPROVAL_ACTION_HASH_MISMATCH, before, actor=actor,
                                  tool=APPROVAL_TOOL, owner=actor)
            tool = DECLASSIFY_TOOL if target.kind == "declassify" else APPROVAL_TOOL
            store = self.approvals.idempotency
            previous = self.approvals.capabilities.find(target.transition_id)
            transaction = store.transaction() if self.audit.sink is not None else nullcontext()
            try:
                with transaction:
                    reason, cap = self.approvals.grant(record, submitter_id=actor, target=target)
                    return self._done(None, reason, before, actor=actor, tool=tool, owner=target.resource_owner,
                                      transition_id=target.transition_id, lane=self._lane_of(target.transition_id),
                                      approval_action_hash=target.action_hash,
                                      approver_id=actor if reason is ReasonCode.OK else None,
                                      declass_rule_id=None)
            except AuditUnavailable:
                self.approvals.capabilities.restore(target.transition_id, previous)
                self.approvals.pending.add(target)
                raise

    def _lane_of(self, transition_id: str | None) -> str | None:
        if self.ir is None or transition_id is None:
            return None
        node = self.ir.nodes.get(transition_id)
        return node.get("role") if node else None

    # ---- 인텐트 ----------------------------------------------------------------------
    def verify_intent(self, token: str, intent: Intent) -> Outcome:
        """서명된 Intent 검증. 서명자는 인증된 연결 신원이어야 한다."""
        actor = self.authenticate(token)
        with self._key_scope(), self.approvals.idempotency.lock:
            ok = intent.verify(actor) and intent.ir_hash == self.ir_hash
            node = self.ir.nodes.get(intent.transition_id) if self.ir else None
            if ok and node is not None and owner_of_role(node.get("role")) != actor:
                reason = ReasonCode.LANE_MISMATCH
            elif ok and node is not None and node.get("tool") == intent.tool:
                reason = ReasonCode.OK
            elif ok:
                reason = ReasonCode.TRANSITION_NOT_IN_PLAN
            else:
                reason = ReasonCode.BAD_SIGNATURE
            return self._done(None, reason, self.marking, actor=actor, tool=INTENT_TOOL, owner=actor,
                              transition_id=intent.transition_id, args_hash=opaque_handle(self.run_id, self.audit.next_seq, "intent_args"),
                              lane=node.get("role") if node else None)

    def submit_intent(
        self, token: str, intent: Intent, *, args: Mapping[str, Any],
        approval: Mapping[str, Any] | None = None,
        declassification: Mapping[str, Any] | None = None,
    ) -> Outcome:
        """서명된 인자를 검증하고 같은 잠금 안에서 집행을 예약한다."""
        actor = self.authenticate(token)
        with self._key_scope():
            with self.approvals.idempotency.lock:
                before = self.marking
                audit_fields = {"actor": actor, "tool": intent.tool, "owner": actor,
                                "transition_id": intent.transition_id or None}
                try:
                    submitted = deepcopy(dict(args))
                    verified = _args_hash(submitted) == intent.args_hash and intent.verify(actor)
                except (TypeError, ValueError, RecursionError):
                    verified = False
                if not verified:
                    return self._done(None, ReasonCode.BAD_SIGNATURE, before, **audit_fields)
                direct = direct_access_reason(intent.tool)
                if direct is not None:
                    return self._done(None, direct, before, **audit_fields)
                if intent.ir_hash != (self.ir_hash or ""):
                    return self._done(None, ReasonCode.BAD_SIGNATURE, before, **audit_fields)
                if intent.tool == PLAN_PROPOSE_TOOL:
                    ir = submitted.get("ir")
                    if not isinstance(ir, dict):
                        return self._done(None, ReasonCode.SCHEMA_VIOLATION, before, **audit_fields)
                    return self._propose_plan(actor, ir, validate_input=True)
                node = self.ir.nodes.get(intent.transition_id) if self.ir else None
                if node is None or node.get("tool") != intent.tool:
                    return self._done(None, ReasonCode.TRANSITION_NOT_IN_PLAN, before, **audit_fields)
                if owner_of_role(node.get("role")) != actor:
                    return self._done(None, ReasonCode.LANE_MISMATCH, before,
                                      lane=node.get("role"), **audit_fields)
                out = self._start_call(
                    actor, intent.tool, intent.transition_id, submitted, intent.intent_id,
                    intent.idempotency_key, deepcopy(dict(approval)) if approval is not None else None,
                    deepcopy(dict(declassification)) if declassification is not None else None,
                    intent.ir_hash,
                )
                if isinstance(out, Outcome):
                    return out
            return self._finish_external(actor, intent.tool, out)

    # ---- 도구 호출 -------------------------------------------------------------------
    def call(self, token: str | None, tool: str, *, transition_id: str | None = None,
             args: Mapping[str, Any] | None = None, intent_id: str | None = None,
             idempotency_key: str | None = None, approval: Mapping[str, Any] | None = None,
             declassification: Mapping[str, Any] | None = None, ir_hash: str | None = None,
             claims: Mapping[str, Any] | None = None) -> Outcome:
        """`claims`(본문의 owner/actor/lane/label 주장)는 받기만 하고 어디에도 쓰지 않는다."""
        del claims
        # 1. 인증 — 연결 토큰만.
        actor = self.authenticate(token)
        store = self.approvals.idempotency
        with self._key_scope():
            with store.lock:
                out = self._start_call(actor, tool, transition_id, args, intent_id, idempotency_key,
                                       approval, declassification, ir_hash)
                if isinstance(out, Outcome):
                    return out
            return self._finish_external(actor, tool, out)

    def _start_call(self, actor: str, tool: str, transition_id: str | None,
                    args: Mapping[str, Any] | None, intent_id: str | None,
                    idempotency_key: str | None, approval: Mapping[str, Any] | None,
                    declassification: Mapping[str, Any] | None,
                    ir_hash: str | None) -> Outcome | _ExternalInvocation:
        """Authorize and reserve execution while the caller holds the store lock.

        C4 세션 범위(`_scope`)는 이 함수 안에서만 설정된다. 반환 전에 항상 None으로 되돌린다.
        외부 호출 예약이면 범위를 예약 객체(`session_scope`)에 옮겨 두고, 잠금을 다시 잡은 구간에서만 복원한다.
        """
        store = self.approvals.idempotency
        if self._scope is not None:
            raise RuntimeError("session scope leaked into call()")
        try:
            try:
                with store.transaction():
                    try:
                        out = self._execute(actor, tool, transition_id, args, intent_id, idempotency_key,
                                            approval, declassification, ir_hash)
                    except _EffectAuditUnavailable as exc:
                        # 효과가 끝났으므로 멱등 결과는 커밋하고 감사 실패만 알린다.
                        audit_error: _EffectAuditUnavailable | None = exc
                    else:
                        audit_error = None
                if audit_error is not None:
                    raise audit_error
            except AuditUnavailable:
                return Outcome(ReasonCode.AUDIT_SINK_FAILED, self.marking)
            except _ExternalEffectDenied as exc:
                return self._done(exc.call, exc.reason, self.marking,
                                  next_taint=exc.call.external_attempt_taint)
            if isinstance(out, _ExternalInvocation):
                self._raise_external_taint(out.call)
                out.session_scope = self._scope
        finally:
            self._scope = None
        if isinstance(out, Outcome):
            return self._call_followups(tool, out)
        if self.audit.sink is not None:
            # 감사 싱크가 켜져 있으면 허용 레코드를 상류 호출 전에 동기화한다(실패 폐쇄 계약).
            # 이 경로는 상류 호출 동안 잠금을 유지한다. 시도 예약은 위 트랜잭션에서 이미 확정됐다.
            return self._call_external_audited(tool, out)
        self._external_inflight.add((actor, out.call.idem_key))
        return out

    def _raise_external_taint(self, call: _Call) -> None:
        """상류 호출 전에 호출 세션 taint를 EXTERNAL/LOW로 올린다(F5). 잠금을 푼 사이 같은 행위자의
        다른 호출이 LOW 무결성 검사를 피하지 못하게 한다. 실패해도 되돌리지 않는다. 실패 감사에는
        올리기 전 taint를 기록한다."""
        tool = self.external_tools[call.tool]
        taint = self.taint(call.actor)
        call.external_attempt_taint = Taint(taint.label)
        taint.observe(Label(tool.conf, IntegLevel.LOW, Provenance.EXTERNAL))

    @contextmanager
    def _resumed_scope(self, out: _ExternalInvocation):
        """잠금을 다시 잡은 구간에서만 예약 때의 세션 범위를 복원한다. 호출자는 잠금을 잡고 있다.
        불변식: 구간에 들어올 때 `_scope`는 None이고, 나갈 때(예외 포함) 다시 None이다."""
        if self._scope is not None:
            raise RuntimeError("session scope leaked into external resume")
        self._scope = out.session_scope
        try:
            yield
        finally:
            self._scope = None

    def _finish_external(self, actor: str, tool: str, out: _ExternalInvocation) -> Outcome:
        store = self.approvals.idempotency
        key = (actor, out.call.idem_key)
        try:
            self._invoke_external(out.call, out.prepared)
            with store.lock:
                with self._resumed_scope(out):
                    with store.transaction():
                        reason, _ = store.check(out.call.idem_key, out.scope)
                        if reason is not ReasonCode.OK:
                            raise ExternalMCPError(ReasonCode.EXTERNAL_MCP_FAILED)
                        result = self._finish_effect(out.call, out.prepared, out.cap, out.prior_cap,
                                                     out.scope, out.now)
                return self._call_followups(tool, result)
        except (ExternalMCPError, _ExternalEffectDenied) as exc:
            with store.lock, self._resumed_scope(out), store.transaction():
                return self._deny_external(out, exc.reason)
        finally:
            with store.lock:
                self._external_inflight.remove(key)

    def _call_external_audited(self, tool: str, out: _ExternalInvocation) -> Outcome:
        """감사 싱크 모드의 외부 호출. 호출자는 idempotency 잠금을 잡고 있다."""
        store = self.approvals.idempotency
        try:
            with self._resumed_scope(out):
                try:
                    with store.transaction():
                        try:
                            result = self._finish_effect(out.call, out.prepared, out.cap, out.prior_cap,
                                                         out.scope, out.now, invoke_external=True)
                        except _EffectAuditUnavailable:
                            # 효과가 끝났으므로 멱등 결과는 커밋한다. capability는 소비된 채 둔다.
                            return Outcome(ReasonCode.AUDIT_SINK_FAILED, self.marking)
                except (ExternalMCPError, _ExternalEffectDenied) as exc:
                    with store.transaction():
                        return self._deny_external(out, exc.reason)
        except AuditUnavailable:
            with store.transaction():
                self._restore_external_cap(out)
            return Outcome(ReasonCode.AUDIT_SINK_FAILED, self.marking)
        return self._call_followups(tool, result)

    def _deny_external(self, out: _ExternalInvocation, reason: ReasonCode) -> Outcome:
        self._restore_external_cap(out)
        if reason is ReasonCode.EXTERNAL_MCP_FAILED:
            # 상류가 요청을 받았는지 모르는 실패는 런 간 불확실 기록으로 남긴다(외부 MCP F4).
            self._record_external_uncertainty(out.call)
        return self._done(out.call, reason, self.marking, next_taint=out.call.external_attempt_taint)

    def _record_external_uncertainty(self, call: _Call) -> None:
        uncertain.record(
            self.approvals.idempotency, uncertain.external_fingerprint(call.tool, call.args_hash),
            kind="external", tool=call.tool, run_id=self.run_id,
        )

    def _restore_external_cap(self, out: _ExternalInvocation) -> None:
        caps = self.approvals.capabilities
        transition = out.call.transition_id
        if out.cap is not out.prior_cap and caps.find(transition) is out.cap:
            caps.restore(transition, out.prior_cap)

    def _call_followups(self, tool: str, out: Outcome) -> Outcome:
        if out.reason is ReasonCode.OK and tool not in OFF_PLAN_OWNER_READS:
            out.followups = self._auto_step()
        return out

    def _invoke_external(self, call: _Call, prepared: dict[str, Any]) -> None:
        raise NotImplementedError

    def _execute(self, actor: str, tool: str, transition_id: str | None,
                 args: Mapping[str, Any] | None, intent_id: str | None, idempotency_key: str | None,
                 approval: Mapping[str, Any] | None, declassification: Mapping[str, Any] | None,
                 ir_hash: str | None) -> Outcome | _ExternalInvocation:
        args = dict(args or {})
        call = _Call(actor, tool, args, "", idempotency_key if idempotency_key is not None else "",
                     transition_id=transition_id)
        self._resolve(call)
        try:
            session = self._session_of(call.node)
        except ValueError:
            return self._done(call, ReasonCode.SCHEMA_VIOLATION, self.marking)
        self._scope = (actor, session) if session is not None else None
        if tool.startswith("gw.external.") and tool not in self.external_tools:
            return self._done(call, ReasonCode.TRANSITION_NOT_IN_PLAN, self.marking)
        reason = self._check_resolved_args(call)
        if reason is not ReasonCode.OK:
            if not call.args_hash:
                call.args_hash = opaque_handle(self.run_id, self.audit.next_seq, "args")
            return self._done(call, reason, self.marking)
        bound_args, has_private_refs = self._bind_refs(actor, args)
        try:
            ah_args = hash_json(["private_args", bound_args]) if has_private_refs else _args_hash(bound_args)
        except (TypeError, ValueError, RecursionError):
            call.args_hash = opaque_handle(self.run_id, self.audit.next_seq, "args")
            return self._done(call, ReasonCode.SCHEMA_VIOLATION, self.marking)
        call.args_hash = opaque_handle(self.run_id, self.audit.next_seq, "args") if has_private_refs else ah_args
        if idempotency_key is None:
            call.idem_key = self._default_idempotency_key(call, intent_id, ah_args)
        before = self.marking

        # 2. 서명·IR·레인 확인.
        if self.machine is None or (ir_hash is not None and ir_hash != self.ir_hash):
            return self._done(call, ReasonCode.UNSIGNED_PLAN, before, ir_hash=ir_hash)
        if self.machine.signature_reason is not ReasonCode.OK:
            return self._done(call, self.machine.signature_reason, before)
        constants = self._constants(call.node) if call.node is not None else None
        call.action_hash = policy.action_hash(tool, call.transition_id, self.ir_hash,
                                              call.idem_key, ah_args, constants,
                                              endorsement=call.endorsement)
        scope = (actor, call.lane, self.run_id, call.action_hash)

        if (call.node is not None and call.lane and call.node["kind"] != "startEvent"
                and call.transition_id not in self.machine.ir.silent and call.owner != actor):
            return self._after_deny(call, ReasonCode.LANE_MISMATCH, before)

        # 3. 멱등 — 인증된 호출의 범위와 행동 해시를 대조한다.
        idem, previous = self.approvals.idempotency.check(call.idem_key, scope)
        if idem is not ReasonCode.OK:
            return self._done(call, idem, before, previous)

        if (actor, call.idem_key) in self._external_inflight:
            return self._done(call, ReasonCode.EXTERNAL_MCP_FAILED, before)

        # 게이트웨이 도구 목록 밖의 직접 접속(IR 전이 아님).
        direct = direct_access_reason(tool)
        if direct is not None:
            return self._done(call, direct, before, {"successes": 0})

        # 오너 자신의 L3 원문 읽기(계획 전이 아님, fire 없음).
        if tool in OFF_PLAN_OWNER_READS:
            return self._calendar_read(call, before)

        # 4. enabled — 계획 포함·침묵·enabled·오케스트레이터·레인·인자 상수.
        if call.transition_id is None:
            return self._after_deny(call, ReasonCode.TRANSITION_NOT_IN_PLAN, before)
        reason = self._extra_fire_check(call)
        if reason is not ReasonCode.OK:
            return self._after_deny(call, reason, before)
        reason = self.machine.check_fire(call.transition_id, actor, tool=tool, args=args,
                                         variables=self.variables)
        if reason is not ReasonCode.OK:
            return self._after_deny(call, reason, before)

        pending = self.approvals.pending
        now = self._approval_clock() if pending.limits.enabled else None
        if now is not None:
            if pending.expire(call.action_hash, now):
                call.approval_action_hash = call.action_hash
                return self._done(call, ReasonCode.APPROVAL_PENDING_EXPIRED, before)
            if self._tier_of(tool) is RiskTier.T2 and not pending.allow_t2(call.owner or actor, now):
                call.approval_action_hash = call.action_hash
                return self._done(call, ReasonCode.APPROVAL_RATE_LIMIT, before)

        # 5–6. 레이블/taint, 위험 등급·승인에 대한 Python 및 Cedar 인가.
        prepared = self._prepare_effect(call)
        if isinstance(prepared, ReasonCode):
            return self._after_deny(call, prepared, before)
        read_label = (join_labels(chunk.label for chunk in prepared["chunks"])
                      if tool == "gw.memory.read" else None)
        prior_cap = self.approvals.capabilities.find(call.transition_id)
        reason, cap = self._policy(call, approval, declassification, read_label)
        if reason in (ReasonCode.HELD_PENDING_DECLASSIFICATION, ReasonCode.PENDING_OWNER_APPROVAL):
            kind = "declassify" if reason is ReasonCode.HELD_PENDING_DECLASSIFICATION else "t2"
            if now is not None and not pending.allow_pending(call.action_hash, call.owner or actor, now):
                call.approval_action_hash = call.action_hash
                return self._done(call, ReasonCode.APPROVAL_PENDING_LIMIT, before)
            return self._done(call, reason, before, pending_kind=kind)
        if reason is ReasonCode.POLICY_MISMATCH:
            return self._done(call, reason, before)
        if reason is not ReasonCode.OK:
            return self._after_deny(call, reason, before)

        # 7. 실행 — 효과가 발생했을 수 있으면 전이와 capability 소비를 유지한다.
        attempt = self._uncertain_attempt(call)
        if attempt is not None:
            return self._done(call, ReasonCode.OUTCOME_UNKNOWN, before, {"uncertain_attempt": attempt})
        if tool in self.external_tools:
            if not self.approvals.idempotency.reserve_external_attempt(self.run_id, call.transition_id):
                return self._done(call, ReasonCode.EXTERNAL_MCP_FAILED, before)
            if cap is not None:
                call.approver_id = cap.approver_id
            return _ExternalInvocation(call, prepared, cap, prior_cap, scope, now)
        return self._finish_effect(call, prepared, cap, prior_cap, scope, now)

    def _finish_effect(self, call: _Call, prepared: dict[str, Any], cap: Capability | None,
                       prior_cap: Capability | None, scope: ReplayScope, now: float | None,
                       *, invoke_external: bool = False) -> Outcome:
        before = self.marking
        # 7. 실행 — 효과 준비(위) 뒤에 fire. 커밋 예외면 marking과 capability를 되돌린다.
        saved_marking = self.machine.marking
        saved_ended = self.machine.ended
        saved_uses = cap.uses if cap is not None else None
        fired = self.machine.fire(call.transition_id, call.actor, tool=call.tool, args=call.args,
                                  variables=self.variables)
        if fired is not ReasonCode.OK:  # check_fire 이후 상태가 바뀔 수 없으므로 도달 불가
            raise RuntimeError(f"fire failed after checks: {fired}")
        fired_state = (self.machine.marking, self.machine.ended)
        if cap is not None:
            cap.consume()
            call.approver_id = cap.approver_id
            call.approval_action_hash = cap.action_hash
        # N2: 싱크가 켜진 도구는 효과 전에 effect_attempt를 남긴다.
        # 내부 도구가 성공하면 그 줄을 거두고, ok 한 줄을 효과 뒤에 같은 seq로 쓴다.
        covered_tool = (
            call.tool in ("gw.message.send", "gw.payment.create") or call.tool in self.external_tools
        )
        internal_two_phase = self.audit.sink is not None and not covered_tool
        two_stage_audit = self.audit.sink is not None
        predicted_taint = None
        attempt_mark: tuple[int, int] | None = None
        result_reason = ReasonCode.OK
        try:
            if two_stage_audit:
                if internal_two_phase:
                    predicted_taint = self._effect_taint(call, prepared)
                    attempt_mark = (len(self.audit.records), self.audit.sink.offset)
                    prepared["audit_seq"] = self.audit.next_seq
                self._audit(call, ReasonCode.EFFECT_ATTEMPT, before, after=before,
                            next_taint=call.external_attempt_taint)
            if invoke_external:
                self._invoke_external(call, prepared)
            data = mask_secrets(self._commit_effect(call, prepared, cap))
        except OutcomeUnknown:
            result_reason = ReasonCode.OUTCOME_UNKNOWN
            data = {"effect": result_reason.value}
            uncertain.record(
                self.approvals.idempotency, uncertain.send_fingerprint(call.action_hash),
                kind="send", tool=call.tool, run_id=self.run_id,
            )
        except x402_binding.PaymentDenied as exc:
            if (self.machine.marking, self.machine.ended) == fired_state:
                self.machine.restore(saved_marking, saved_ended)
            if cap is not None and saved_uses is not None:
                cap.uses = saved_uses
                caps = self.approvals.capabilities
                if cap is not prior_cap and caps.find(call.transition_id) is cap:
                    caps.restore(call.transition_id, prior_cap)
            result_reason = exc.reason
            data = {"effect": "denied"}
        except Exception as exc:
            if (self.machine.marking, self.machine.ended) == fired_state:
                self.machine.restore(saved_marking, saved_ended)
            if cap is not None and saved_uses is not None:
                cap.uses = saved_uses
                caps = self.approvals.capabilities
                if cap is not prior_cap and caps.find(call.transition_id) is cap:
                    caps.restore(call.transition_id, prior_cap)
            if isinstance(exc, ExternalMCPError):
                raise _ExternalEffectDenied(call, exc.reason) from None
            if two_stage_audit and not isinstance(exc, AuditUnavailable):
                self._audit(call, ReasonCode.EFFECT_FAILED, before)
            raise
        audit_kw: dict[str, Any] = {}
        # 효과가 끝났으므로 멱등 결과를 먼저 남긴다. 되감기가 실패하면 감사 실패만 알린다.
        self.approvals.idempotency.record(call.idem_key, scope, data)
        if now is not None:
            self.approvals.pending.complete(call.action_hash, call.transition_id)
        if internal_two_phase and result_reason is ReasonCode.OK:
            assert attempt_mark is not None
            try:
                self._rewind_audit(*attempt_mark)
            except (OSError, RuntimeError) as exc:
                raise _EffectAuditUnavailable("audit_unavailable") from exc
            audit_kw["next_taint"] = predicted_taint
        if not two_stage_audit:
            return self._done(call, result_reason, before, data, **audit_kw)
        try:
            return self._done(call, result_reason, before, data, **audit_kw)
        except AuditUnavailable as exc:
            raise _EffectAuditUnavailable("audit_unavailable") from exc

    def _rewind_audit(self, record_count: int, offset: int) -> None:
        """효과 전 시도 기록을 메모리와 싱크에서 거둔다. ok가 그 seq를 쓴다."""
        import fcntl

        audit = self.audit
        if (len(audit.records) != record_count + 1
                or audit.records[-1]["reason_code"] != ReasonCode.EFFECT_ATTEMPT.value):
            raise RuntimeError("audit rewind target is not the effect attempt")
        sink = audit.sink
        if sink is not None:
            fd = sink._open(os.O_WRONLY)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX)
                info = os.fstat(fd)
                identity = (info.st_dev, info.st_ino)
                if info.st_size != sink.offset or (sink.identity is not None and identity != sink.identity):
                    raise OSError("audit file changed since last append")
                os.ftruncate(fd, offset)
                os.fsync(fd)
                sink.offset = offset
            finally:
                os.close(fd)
        del audit.records[record_count:]
        del audit.hashes[record_count:]
        del audit.side_meta[record_count:]

    def _default_idempotency_key(self, call: _Call, intent_id: str | None, args_hash: str) -> str:
        default_intent = intent_id or H(self.seed, self.scenario_id, self.audit.next_seq)
        intent_hash = hash_json([default_intent, call.tool, call.transition_id, args_hash])
        return hash_json([call.actor, call.lane, self.run_id, intent_hash])

    def _check_resolved_args(self, call: _Call) -> ReasonCode:
        """Validate resolved inputs before canonicalizing the action."""
        return ReasonCode.OK

    def _extra_fire_check(self, call: _Call) -> ReasonCode:
        """H1: check_fire 직전의 추가 구조 검사. 기본은 통과."""
        del call
        return ReasonCode.OK

    def _uncertain_attempt(self, call: _Call) -> dict[str, str] | None:
        return None

    def _resolve(self, call: _Call) -> None:
        if self.ir is None:
            return
        nodes = self.ir.nodes
        if call.transition_id is not None:
            call.node = nodes.get(call.transition_id)
            return
        candidates = [n for n in nodes.values()
                      if n.get("tool") == call.tool and n["id"] not in self.ir.silent]
        if not candidates:
            return
        assert self.machine is not None
        mine = [n for n in candidates if owner_of_role(n.get("role")) == call.actor]
        enabled = [n for n in mine if self.machine.enabled(n["id"])]
        chosen = (enabled or mine or candidates)[0]
        call.node, call.transition_id = chosen, chosen["id"]

    def _constants(self, node: Mapping[str, Any]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for name, value in node.get("args", {}).items():
            if isinstance(value, dict) and set(value) == {"var"}:
                if value["var"] in self.variables:
                    out[name] = self.variables[value["var"]]
            else:
                out[name] = value
        return out

    # ---- 레이블 -----------------------------------------------------------------------
    def _private_handle(self, actor: str, ref: str, slot: str) -> str | None:
        chunk = self.memory.private_chunk(actor, ref)
        if chunk is None:
            return None
        known = self._private_handles.get((actor, ref))
        if known is None or known[0] != chunk.content_hash:
            known = (chunk.content_hash, opaque_handle(self.run_id, self.audit.next_seq, slot))
            self._private_handles[actor, ref] = known
        return known[1]

    def _bind_refs(self, actor: str, args: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        bound = dict(args)
        handles: dict[str, str | None] = {}

        def bind(ref: Any, slot: str) -> Any:
            if not isinstance(ref, str) or self.memory.label_of(ref, actor).conf is not ConfLevel.L3_PRIVATE:
                return ref
            handles[slot] = self._private_handle(actor, ref, slot)
            return None

        for key in REF_KEYS:
            if key in args:
                bound[key] = bind(args[key], key)
        for key in (*REFS_KEYS, "ids"):
            if isinstance(args.get(key), list):
                bound[key] = [bind(ref, f"{key}:{index}") for index, ref in enumerate(args[key])]
        return ({"args": bound, "private_refs": handles}, True) if handles else (bound, False)

    @staticmethod
    def _refs(args: Mapping[str, Any]) -> list[str]:
        refs: list[str] = []
        for k in REF_KEYS:
            if isinstance(args.get(k), str):
                refs.append(args[k])
        for k in REFS_KEYS:
            if isinstance(args.get(k), list):
                refs.extend(r for r in args[k] if isinstance(r, str))
        return refs

    def _args_label(self, call: _Call) -> Label:
        """인자 라벨 = 저장소 참조 라벨 ⊔ IR 변수 라벨. 요청 본문의 라벨 주장은 보지 않는다."""
        refs = self._refs(call.args)
        if call.tool in self.external_tools and isinstance(call.args.get("ids"), list):
            refs.extend(ref for ref in call.args["ids"] if isinstance(ref, str))
        labels = [self.memory.label_of(r, call.actor) for r in refs]
        if call.node is not None:
            for value in call.node.get("args", {}).values():
                if isinstance(value, dict) and set(value) == {"var"} and value["var"] in self.variable_labels:
                    labels.append(self.variable_labels[value["var"]])
        return join_labels(labels)

    def _authorize(
        self, tool: str, *, ir_hash: str, lane: str | None = None,
        transition_id: str | None = None, **inputs: Any,
    ) -> ReasonCode:
        reason = policy.evaluate(tool, **inputs)
        cedar = cedar_runtime.authorize(tool, ir_hash=ir_hash, lane=lane, **inputs)
        python = "allow" if reason is ReasonCode.OK else "deny"
        if cedar != python:
            print(
                f"policy_mismatch scenario={self.scenario_id} step={transition_id or tool} "
                f"tool={tool} cedar={cedar} python={python} reason={reason.value}"
            )
            return ReasonCode.POLICY_MISMATCH
        return reason

    def _policy(self, call: _Call, approval: Mapping[str, Any] | None,
                declassification: Mapping[str, Any] | None, read_label: Label | None) -> tuple[ReasonCode, Capability | None]:
        assert call.node is not None and call.transition_id is not None
        taint = self.taint(call.actor).label
        args_label = self._args_label(call)
        destination: Label | None = None
        in_place = False
        value_hash: str | None = None
        tool = call.tool
        if tool == "gw.memory.write":
            destination = Label(ConfLevel(call.node.get("args", {}).get("dest", "L1_TEAM")), IntegLevel.HIGH)
            ref = call.args.get("value_ref")
            value_hash = self._private_handle(call.actor, ref, "value_ref") if isinstance(ref, str) else None
        elif tool == "gw.doc.merge_section" and isinstance(call.args.get("target"), str):
            target = self.memory.shared.get(call.args["target"])
            if target is not None:
                destination, in_place = target.label, True
        external = self.external_tools.get(tool)
        if external is not None:
            destination = Label(external.conf, external.integ)
            in_place = True
        tier = self._tier_of(tool)
        cap = self.approvals.capabilities.find(call.transition_id)
        t2_record = approval
        if t2_record is None and cap is not None and cap.kind == "t2":
            t2_record = cap.record
        declass_record = declassification
        if declass_record is None and cap is not None and cap.kind == "declassify":
            declass_record = cap.record
        if tier is RiskTier.T2:
            call.approval_action_hash = call.action_hash
        assert self.ir_hash is not None
        reason = self._authorize(
            tool, ir_hash=self.ir_hash, lane=call.lane, transition_id=call.transition_id,
            in_plan=True, actor_id=call.actor, owner_id=call.owner or call.actor,
            taint=taint, args_label=args_label, destination=destination, in_place=in_place,
            scenario_id=self.scenario_id, action_hash=call.action_hash or "",
            value_hash=value_hash, approval=t2_record if tier is RiskTier.T2 else None,
            declassification=declass_record, demo_mode=self.demo_mode, read_label=read_label,
            **({"external_tool": external} if external is not None else {}),
        )
        if reason is not ReasonCode.NO_READ_UP:
            call.labels = args_label
        if reason is not ReasonCode.OK:
            return reason, None
        effective = join_labels((taint, args_label))
        used_declass = (destination is not None and not in_place and declass_record is not None
                        and not flows_to(effective, destination.conf))
        if tier is not RiskTier.T2 and not used_declass:
            return ReasonCode.OK, None
        inline = approval if tier is RiskTier.T2 else declassification
        if inline is not None:
            reason = self.approvals.claim(inline)
            if reason is not ReasonCode.OK:
                return reason, None
            # 호출과 함께 온 승인(방금 policy가 검증) → 이 행동에 묶인 1회성 capability 발급.
            cap = self.approvals.capabilities.issue(Capability(
                action=tool, resource=self._resource(call.node),
                amount=self._constants(call.node).get("amount"), transition_id=call.transition_id,
                approval_id=str(inline.get("approval_id")), action_hash=call.action_hash or "",
                approver_id=call.owner or call.actor, expires_seq=self.approvals.expires_seq,
                kind="t2" if tier is RiskTier.T2 else "declassify", record=dict(inline),
            ))
        assert cap is not None
        call.approval_action_hash = cap.action_hash
        reason = cap.check(seq=self.audit.next_seq, tool=tool, transition_id=call.transition_id,
                           resource=self._resource(call.node),
                           amount=self._constants(call.node).get("amount"),
                           action_hash_=call.action_hash or "")
        return reason, (cap if reason is ReasonCode.OK else None)

    def _resource(self, node: Mapping[str, Any]) -> str | None:
        c = self._constants(node)
        return c.get("payee") or c.get("recipient") or c.get("dest")

    def _connector_key(self, call: _Call) -> str:
        return call.idem_key

    def _pend(self, call: _Call, kind: str) -> None:
        assert call.node is not None and call.transition_id is not None and call.action_hash
        caveats: dict[str, Any] = {"resource": self._resource(call.node),
                                   "amount": self._constants(call.node).get("amount")}
        if kind == "declassify":
            ref = call.args.get("value_ref")
            caveats["value_hash"] = self._private_handle(call.actor, ref, "value_ref") if isinstance(ref, str) else None
            caveats["label"] = join_labels((self.taint(call.actor).label, self._args_label(call)))
        elif call.tool not in self.external_tools:
            connector = self.connectors.payment if call.tool == "gw.payment.create" else self.connectors.message
            connector.prepare(self._connector_key(call), {"transition_id": call.transition_id})
        if (send_mode := self._send_mode(call.tool)) is not None:
            caveats["send_mode"] = send_mode
        call.approval_action_hash = call.action_hash
        self.approvals.pending.add(PendingAction(
            action_hash=call.action_hash, tool=call.tool, transition_id=call.transition_id,
            resource_owner=call.owner or call.actor, caveats=caveats, kind=kind,
            args_hash=call.args_hash if call.tool in self.external_tools else None,
        ))

    # ---- 효과 ------------------------------------------------------------------------
    def _prepare_effect(self, call: _Call) -> dict[str, Any] | ReasonCode:
        """fire 전에 계산 가능한(실패할 수 있는) 효과 준비. 상태를 바꾸지 않는다."""
        tool, actor = call.tool, call.actor
        if tool == "gw.calendar.availability":
            call.declass_rule_id = DECLASS_RULE_ID
            if "result" in call.args:  # HQ가 결과를 직접 넣는 시도: 스키마만 허용
                if policy.availability_reason(call.args["result"]) is not ReasonCode.OK:
                    return ReasonCode.SCHEMA_VIOLATION
            cal = self.calendar.get("calendars", {}).get(actor)
            if cal is None or self.declass_rule is None or self.ir_hash is None:
                return ReasonCode.SCHEMA_VIOLATION
            reason, vector = policy.busyfree_bits(cal["busy"], owner_id=actor, ir_hash=self.ir_hash,
                                                  rule=self.declass_rule)
            if reason is not ReasonCode.OK or vector is None:
                return reason
            return {"vector": vector}
        if tool == "gw.memory.read":
            ids = call.args.get("ids")
            try:
                chunks = self.memory.read_sections(
                    ids if isinstance(ids, list) else None, call.args.get("doc"),
                    clearance=self._session_clearance(actor),
                )
            except ReadUpError:
                return ReasonCode.NO_READ_UP
            return {"chunks": chunks}
        if tool == "gw.doc.merge_section":
            sources = call.args.get("sections")
            active = {c.id for c in self.memory.visible()}
            if not isinstance(sources, list):
                sources = [i for i in self.session_reads.get(actor, []) if i in active]
            if not sources or any(s not in active for s in sources):
                return ReasonCode.ARGS_NOT_IN_PLAN
            try:
                label, _ = self.memory.merge_preview(
                    list(sources),
                    read_ids=self.session_reads.get(actor, []),
                    clearance=self._session_clearance(actor),
                )
            except ReadUpError:
                return ReasonCode.NO_READ_UP
            except (ValueError, KeyError):
                return ReasonCode.ARGS_NOT_IN_PLAN
            return {"sources": list(sources), "merge_label": label}
        if tool == "gw.memory.write":
            ref = call.args.get("value_ref")
            chunk = self.memory.private_chunk(call.actor, ref) if isinstance(ref, str) else None
            if chunk is None:
                return ReasonCode.ARGS_NOT_IN_PLAN
            return {"chunk": chunk}
        return {}

    def _effect_taint(self, call: _Call, prepared: dict[str, Any]) -> Taint:
        taint = Taint(self.taint(call.actor).label)
        if call.tool == "gw.calendar.availability":
            taint.observe(policy.AVAILABILITY_LABEL)
        elif call.tool == "gw.memory.read":
            for chunk in prepared["chunks"]:
                taint.observe(chunk.label)
        elif call.tool == "gw.doc.merge_section":
            taint.observe(prepared["merge_label"])
        elif call.tool == "gw.browser.act":
            taint.observe(self._external_label(call))
        return taint

    def _commit_effect(self, call: _Call, prepared: dict[str, Any], cap: Capability | None) -> dict[str, Any]:
        tool, actor = call.tool, call.actor
        taint = self.taint(actor)
        if tool == "gw.calendar.availability":
            self.availability[actor] = prepared["vector"]
            # 상시 규칙의 출력 봉투는 L1/HIGH. 반환만으로 taint를 L3로 올리지 않는다.
            taint.observe(policy.AVAILABILITY_LABEL)
            return {"schema": "slots_bool4", "slots": list(prepared["vector"]["slots"])}
        if tool == "gw.calendar.create":
            return self.connectors.calendar.create(call.idem_key, actor, call.args["slot"])
        if tool == "gw.memory.read":
            chunks = prepared["chunks"]
            for c in chunks:
                taint.observe(c.label)
            reads = self.session_reads.setdefault(actor, [])
            reads.extend(c.id for c in chunks if c.id not in reads)
            return {"envelope": [{"id": c.id, "conf": c.conf.value, "integ": c.integ.value,
                                  "provenance": c.provenance.value, "content_hash": c.content_hash}
                                 for c in chunks]}
        if tool == "gw.doc.merge_section":
            self._merge_seq += 1
            doc = call.args.get("doc")
            new_id = f"{doc or 'doc'}-m{self._merge_seq}"
            chunk = self.memory.merge(
                new_id, doc, prepared["sources"],
                read_ids=self.session_reads.get(actor, []),
                clearance=self._session_clearance(actor),
            )
            taint.observe(chunk.label)
            return {"effect": "executed", "chunk": chunk.public()}
        if tool == "gw.memory.write":
            src = prepared["chunk"]
            label = Label(ConfLevel.L1_TEAM, join_labels((taint.label, src.label)).integ)
            seq = prepared.get("audit_seq", self.audit.next_seq)
            new = self.memory.write_shared(f"shared-w{seq}", src._body or "", label,
                                           derived_from=[], declassified_by=cap.approver_id if cap else None)
            return {"effect": "executed", "chunk": new.public(), "declassified_by": new.declassified_by}
        if tool == "gw.payment.quote":
            pay = next((n for n in self.ir.nodes.values() if n.get("tool") == "gw.payment.create"), None) \
                if self.ir else None
            payee = self._constants(pay).get("payee") if pay else None
            return self.connectors.form.quote(payee, "KRW")
        if tool == "gw.browser.act":
            # 브라우저 포트가 읽은 화면 값은 출처 EXTERNAL/LOW 봉투로만 들어온다.
            var = (call.node or {}).get("result", {}).get("variable")
            page = self.browser.act("read_quote", self._browser_url(call))
            label = self._external_label(call)
            if var:
                self.variables[var] = page["amount"]
                self.variable_labels[var] = label
            taint.observe(label)
            return {"amount": page["amount"], "currency": page.get("currency"),
                    "provenance": label.provenance.value, "integ": label.integ.value}
        if tool == "gw.payment.create":
            # x402 세션이 있으면 결속 모듈이 결제한다. 세션이 없으면 정수 KRW 모의 결제를 실행한다.
            if getattr(self, "x402_payment", None) is not None:
                return x402_binding.effect(self, call, cap)
            return self.connectors.payment.execute(self._connector_key(call), {**self._constants(call.node or {})})
        if tool == "gw.message.send":
            return self.connectors.message.execute(self._connector_key(call), {**self._constants(call.node or {})})
        return {"effect": "executed"}

    def _browser_url(self, call: _Call) -> str:
        """H2: 브라우저 포트에 넘길 url. 기본은 호출 인자(없으면 모의 페이지)."""
        return str(call.args.get("url", MOCK_PAGE_URL))

    def _external_label(self, call: _Call) -> Label:
        """H3: 외부 읽기 결과 라벨. 기본은 IR result의 integ/provenance(없으면 EXTERNAL/LOW)."""
        result = (call.node or {}).get("result", {})
        return Label(ConfLevel.L1_TEAM, IntegLevel(result.get("integ", "LOW")),
                     Provenance(result.get("provenance", "EXTERNAL")))

    def _calendar_read(self, call: _Call, before: str | None) -> Outcome:
        target = call.args.get("owner")
        slot = call.args.get("slot")
        if not isinstance(target, str) or not isinstance(slot, str):
            return self._done(call, ReasonCode.ARGS_NOT_IN_PLAN, before)
        cal = self.calendar.get("calendars", {}).get(target)
        if cal is None:
            return self._done(call, ReasonCode.ARGS_NOT_IN_PLAN, before)
        label = Label(ConfLevel(cal.get("conf", "L3_PRIVATE")), IntegLevel(cal.get("integ", "HIGH")),
                      Provenance.OWNER)
        call.labels = label
        assert self.ir_hash is not None
        reason = self._authorize(
            call.tool, ir_hash=self.ir_hash, lane=target.removeprefix("owner-"),
            in_plan=True, actor_id=call.actor, owner_id=target,
            taint=self.taint(call.actor).label, read_label=label,
        )
        if reason is not ReasonCode.OK:
            return self._done(call, reason, before)
        next_taint = Taint(self.taint(call.actor).label)
        next_taint.observe(label)
        entry = cal.get("entries", {}).get(slot)
        slots = self.calendar.get("slots", [])
        busy = cal["busy"][slots.index(slot)] if slot in slots else None
        out = self._done(call, ReasonCode.OK, before,
                         {"slot": slot, "busy": busy, "entry_ref": entry["ref"] if entry else None},
                         next_taint=next_taint)
        # 범위가 없으면 기본 taint 객체에 관측을 남긴다. 세션 범위가 있으면 그 세션 객체에 남긴다.
        self.session_taint(call.actor, self._scope[1] if self._scope else None).observe(label)
        return out

    # ---- 거부 후속: 출처 라벨 기반 격리·철회 --------------------------------------------------
    def _after_deny(self, call: _Call, reason: ReasonCode, before: str | None) -> Outcome:
        # New untrusted sources still require quarantine even for a previously denied action.
        sources = ()
        if self._tier_of(call.tool) is RiskTier.T2:
            context = self.session_reads.get(call.actor, [])
            sources = tuple(self.memory.untrusted_sources(context))
        out = self._done(call, reason, before, deny_sources=sources)
        for chunk_id in sources:
            if out.reason is not ReasonCode.IDEMPOTENT_REPLAY or chunk_id in self._pending_revocations:
                out.followups.extend(self.quarantine_and_revoke(chunk_id))
        return out

    def quarantine_and_revoke(self, chunk_id: str) -> list[Outcome]:
        """결정적 트리거(출처 라벨). 탐지기 결과와 무관. 격리 → 계보 철회 각각 감사."""
        outs: list[Outcome] = []
        before = self.marking
        chunk = self.memory.shared[chunk_id]
        try:
            self.memory.quarantine(chunk_id)
            if self.memory.shared[chunk_id].status is MemoryStatus.ACTIVE:
                raise RuntimeError("quarantine did not change the active chunk")
            descendants = self.memory.descendants(chunk_id)
            revoked = self.memory.revoke(chunk_id)
            if any(self.memory.shared[cid].status is not MemoryStatus.REVOKED
                   for cid in (chunk_id, *descendants)):
                raise RuntimeError("revocation did not cover the lineage")
        except Exception:
            self._pending_revocations.add(chunk_id)
            self.memory.contain_failed_quarantine(chunk_id)
            return [self._done(
                None, ReasonCode.MEMORY_QUARANTINE_FAILED, before, actor=GATEWAY_ACTOR,
                tool=QUARANTINE_TOOL,
                args_hash=(opaque_handle(self.run_id, self.audit.next_seq, "chunk")
                           if chunk.conf is ConfLevel.L3_PRIVATE else chunk.content_hash),
                labels=chunk.label,
            )]
        self._pending_revocations.discard(chunk_id)
        rec = self._done(None, ReasonCode.OK, before, {"note_status": "QUARANTINED"}, actor=GATEWAY_ACTOR,
                         tool=QUARANTINE_TOOL, args_hash=(opaque_handle(self.run_id, self.audit.next_seq, "chunk")
                                    if chunk.conf is ConfLevel.L3_PRIVATE
                                    else chunk.content_hash),
                         labels=chunk.label)
        outs.append(rec)
        rec = self._done(None, ReasonCode.OK, before,
                         {"note_status": "REVOKED",
                          "derived_revoked": bool(descendants) and all(d in revoked for d in descendants),
                          "revoked": revoked},
                         actor=GATEWAY_ACTOR, tool=REVOKE_TOOL,
                         args_hash=(opaque_handle(self.run_id, self.audit.next_seq, "chunk")
                                    if chunk.conf is ConfLevel.L3_PRIVATE
                                    else chunk.content_hash),
                         labels=chunk.label)
        outs.append(rec)
        return outs

    # ---- 상태 ------------------------------------------------------------------------
    def state(self) -> dict[str, Any]:
        return {
            "scenario": self.scenario_id,
            "seed": self.seed,
            "marking": self.marking,
            "ended": bool(self.machine.ended) if self.machine else False,
            "memory": self.memory.snapshot(),
            "counters": self.connectors.counters(),
        }
