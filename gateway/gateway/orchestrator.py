"""비서 요청을 계획 초안으로 모으고 레인별 오너 확인을 받는다."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any

from . import crypto
from .confidential_ledger import contains_confidential
from .enforce import APPROVAL_TOOL, INTENT_TOOL, PLAN_LOAD_TOOL, Outcome
from .live import ENVELOPE_DOMAIN, ENVELOPE_MAX_LIFETIME_S, SIGNATURE_KEYS, LiveGateway, _ENVELOPE_NONCE
from .live_plan import load_live_ir
from .orchestrator_confirm_store import ConfirmStore, ConfirmStoreError
from .plan_ir import TASKS, PlanIR
from .plan_summary import summarize, summary_hash
from .types import PLAN_PROPOSE_TOOL, ReasonCode, RiskTier, risk_tier_of

PROPOSER = "orchestrator"
PROPOSAL_KEYS = frozenset({"ir", "lane_summaries"})
PROPOSAL_INTERFACE = frozenset({"gw.orchestrator.forward", "gw.orchestrator.submit"})
_FORWARD, _SUBMIT = "gw.orchestrator.forward", "gw.orchestrator.submit"
_CONFIRM, _RELEASE = "gw.orchestrator.confirm", "gw.orchestrator.release"


@dataclass(frozen=True)
class InputItem:
    ref: str
    owner_id: str
    conf: str | None
    value: Any


@dataclass(frozen=True)
class AssistantRequest:
    assistant_id: str
    intent: str
    tasks: tuple[dict, ...]
    items: tuple[InputItem, ...] = ()


def _lane_lines(raw: dict, summary: dict) -> dict[str, list[str]]:
    lines = {lane: [] for lane in summary["roles"]}
    tasks = sorted((node for node in raw["nodes"] if node["kind"] in TASKS),
                   key=lambda node: node["taskId"])
    for task, line in zip(tasks, summary["lines"], strict=True):
        lines[task["role"]].append(line)
    return lines


class Orchestrator:
    """전달받은 요청을 서명 전 계획으로 조합한다."""

    def compose(self, forwarded: Mapping) -> dict:
        tasks = [task for request in forwarded["requests"] for task in request["tasks"]]
        ids = ["start", *(task["id"] for task in tasks), "end"]
        flows = [{"id": f"F{i}", "bit": i, "from": source, "to": target}
                 for i, (source, target) in enumerate(zip(ids, ids[1:]))]
        nodes = [{"id": "start", "kind": "startEvent", "out": ["F0"]}]
        for i, task in enumerate(tasks, start=1):
            tool = task["tool"]
            tier = RiskTier.T0 if tool == "gw.browser.act" else risk_tier_of(tool)
            nodes.append({
                "id": task["id"], "kind": "userTask", "role": task["lane"],
                "tool": tool, "risk_tier": tier.value if tier is not None else None,
                "args": deepcopy(task["args"]), "taskId": i, "inputs": [],
                "in": [f"F{i - 1}"], "out": [f"F{i}"],
            })
        nodes.append({"id": "end", "kind": "endEvent", "in": [flows[-1]["id"]]})
        process_id = f'{forwarded["scenario_id"]}_c16.v1'
        lanes = sorted({task["lane"] for task in tasks})
        raw = {
            "version": "bf-ir/0.1", "process": {"id": process_id, "name": process_id},
            "roles": [{"key": lane, "label": lane, "binding": "static"} for lane in lanes],
            "variables": [], "nodes": nodes, "flows": flows, "silent": ["end"],
        }
        return {"ir": raw, "lane_summaries": _lane_lines(raw, summarize(raw))}


@dataclass
class _Proposal:
    ir: dict
    plan: PlanIR
    templates: dict[str, dict]
    integ: str
    confirmations: dict[str, tuple[dict, dict, dict]] = field(default_factory=dict)


_SNAPSHOT_KEYS = frozenset({"version", "scenario_id", "run_id", "core_commit", "proposals"})
_PROPOSAL_KEYS = frozenset({"ir", "integ", "confirmations"})
_CONFIRMATION_KEYS = frozenset({"envelope", "envelope_signature", "core_signature"})


class OrchestratedLiveGateway(LiveGateway):
    """제안 경로를 제공하고 제안자의 집행 권한을 차단한다."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        confirm_state_path = kwargs.pop("confirm_state_path", None)
        if confirm_state_path is not None and not str(confirm_state_path).strip():
            raise ValueError("confirm state path is empty")
        super().__init__(*args, **kwargs)
        self._confidential: list[tuple[str, str | None, Any]] = []
        self._proposals: dict[str, _Proposal] = {}
        # 경로가 없으면 제안·확인은 이 인스턴스 메모리에만 있다.
        self._confirm_store = None if confirm_state_path is None else ConfirmStore(confirm_state_path)
        # 복원 서명은 집행 경로와 같이 이 인스턴스의 키 레지스트리로만 검증한다.
        with self._key_scope():
            self._load_confirm_state()

    def _result(self, actor: str, tool: str, reason: ReasonCode, *,
                ir_hash: str | None = None, data: dict | None = None) -> Outcome:
        return self._done(None, reason, self.marking, actor=actor, tool=tool,
                          owner=actor, args_hash=ir_hash, data=data)

    def _confirmation_key_matches(self, template: Mapping, ir_hash: str,
                                  stored: tuple[dict, dict, dict]) -> bool:
        """현재 계획 키로 봉투 서명과 ir_hash 서명이 검증될 때 확인을 유지한다."""
        env, sig, core = stored
        if not isinstance(env, dict) or not isinstance(sig, dict) or not isinstance(core, dict):
            return False
        nonce = env.get("nonce")
        bound = (env.keys() == template.keys() and type(nonce) is str
                 and _ENVELOPE_NONCE.fullmatch(nonce) and type(env.get("not_after")) is int
                 and all(type(env[key]) is str and env[key] == value
                         for key, value in template.items() if value is not None))
        if not bound or not self._envelope_signed(env, sig):
            return False
        if (core.keys() != SIGNATURE_KEYS | {"lane"}
                or core["lane"] != template["lane"] or core["owner_id"] != template["owner_id"]
                or core["public_key_hex"] != sig["public_key_hex"]
                or type(core["signature_hex"]) is not str):
            return False
        try:
            return crypto.verify(sig["public_key_hex"], ir_hash.encode(), core["signature_hex"])
        except (TypeError, ValueError):
            return False

    def _review_templates(self, plan: PlanIR) -> tuple[str, dict[str, dict]]:
        raw = plan.raw
        digest = summary_hash(raw)
        common = {
            "domain": ENVELOPE_DOMAIN, "scenario_id": self.scenario_id,
            "core_commit": self.core_commit, "ir_hash": plan.ir_hash, "summary_hash": digest,
            "run_id": self.run_id, "nonce": None, "not_after": None,
        }
        templates = {lane: dict(common, lane=lane, owner_id=f"owner-{lane}") for lane in plan.owner_lanes}
        return digest, templates

    def _confirm_snapshot(self) -> dict:
        proposals = []
        for ir_hash in sorted(self._proposals):
            state = self._proposals[ir_hash]
            confirmations = []
            for lane in sorted(state.confirmations):
                env, sig, core = state.confirmations[lane]
                confirmations.append({
                    "envelope": env, "envelope_signature": sig, "core_signature": core,
                })
            proposals.append({"ir": state.ir, "integ": state.integ, "confirmations": confirmations})
        return {
            "version": 1, "scenario_id": self.scenario_id, "run_id": self.run_id,
            "core_commit": self.core_commit, "proposals": proposals,
        }

    def _commit_confirm_state(self, undo) -> bool:
        """경로가 있을 때 스냅샷을 남긴다. 쓰기가 실패하면 undo 후 거짓이다."""
        store = self._confirm_store
        if store is None:
            return True
        try:
            store.save(self._confirm_snapshot())
        except (OSError, ConfirmStoreError, TypeError, ValueError):
            undo()
            return False
        return True

    def _load_confirm_state(self) -> None:
        store = self._confirm_store
        if store is None:
            return
        snapshot = store.load()
        if snapshot is None:
            return
        if set(snapshot) != _SNAPSHOT_KEYS or snapshot.get("version") != 1 or not isinstance(
                snapshot.get("proposals"), list):
            raise ConfirmStoreError("confirm snapshot shape")
        if (snapshot.get("scenario_id") != self.scenario_id or snapshot.get("run_id") != self.run_id
                or snapshot.get("core_commit") != self.core_commit):
            return
        for item in snapshot["proposals"]:
            self._restore_proposal(item)

    def _restore_proposal(self, item: object) -> None:
        if not isinstance(item, dict) or set(item) != _PROPOSAL_KEYS:
            raise ConfirmStoreError("confirm snapshot proposal")
        integ = item["integ"]
        if integ not in ("HIGH", "LOW") or not isinstance(item["ir"], dict) or not isinstance(
                item["confirmations"], list):
            raise ConfirmStoreError("confirm snapshot proposal")
        try:
            plan = load_live_ir(item["ir"])
        except (ValueError, TypeError, KeyError, AttributeError, RecursionError) as exc:
            raise ConfirmStoreError("confirm snapshot proposal") from exc
        if plan.ir_hash in self._proposals:
            raise ConfirmStoreError("confirm snapshot duplicate proposal")
        _digest, templates = self._review_templates(plan)
        confirmations: dict[str, tuple[dict, dict, dict]] = {}
        for row in item["confirmations"]:
            env, sig, core = self._confirmation_row(row)
            lane = env.get("lane")
            if type(lane) is not str:
                raise ConfirmStoreError("confirm snapshot confirmation")
            if lane in confirmations:
                raise ConfirmStoreError("confirm snapshot duplicate lane")
            template = templates.get(lane)
            stored = (env, sig, core)
            if template is not None and self._confirmation_key_matches(template, plan.ir_hash, stored):
                confirmations[lane] = stored
        self._proposals[plan.ir_hash] = _Proposal(
            plan.raw, plan, templates, integ, confirmations=confirmations)

    @staticmethod
    def _confirmation_row(row: object) -> tuple[dict, dict, dict]:
        if not isinstance(row, dict) or set(row) != _CONFIRMATION_KEYS:
            raise ConfirmStoreError("confirm snapshot confirmation")
        env, sig, core = row["envelope"], row["envelope_signature"], row["core_signature"]
        if not isinstance(env, dict) or not isinstance(sig, dict) or not isinstance(core, dict):
            raise ConfirmStoreError("confirm snapshot confirmation")
        return dict(env), dict(sig), dict(core)

    def forward(self, token: str, requests: Sequence[AssistantRequest]) -> Outcome:
        actor = self.authenticate(token)
        with self._key_scope(), self.approvals.idempotency.lock:
            # LIVE-P97: L2·L3·미확인 항목이 있으면 묶음 전체를 차단한다.
            # 레인 주인의 전달은 장부에 남긴다. 제안자의 기밀 전달은 lane_mismatch로 끝난다.
            confidential = [item for request in requests for item in request.items
                            if item.conf != "L1_TEAM"]
            if confidential:
                if actor == PROPOSER:
                    return self._result(actor, _FORWARD, ReasonCode.LANE_MISMATCH)
                blocked = [(item.owner_id, item.conf, deepcopy(item.value)) for item in confidential]
                out = self._result(actor, _FORWARD, ReasonCode.NO_READ_UP)
                self._confidential.extend(blocked)
                return out
            data = {
                "scenario_id": self.scenario_id,
                "requests": [{
                    "assistant_id": request.assistant_id, "intent": request.intent,
                    "tasks": deepcopy(list(request.tasks)),
                    "items": [{"ref": item.ref, "owner_id": item.owner_id, "value": deepcopy(item.value)}
                              for item in request.items],
                } for request in requests],
            }
            return self._result(actor, _FORWARD, ReasonCode.OK, data=data)

    def register_confidential(self, owner_id: str, conf: str, value: Any) -> None:
        if conf not in ("L2_ACQUAINTANCE", "L3_PRIVATE"):
            raise ValueError("장부에는 L2 또는 L3 값을 등록한다")
        with self.approvals.idempotency.lock:
            self._confidential.append((owner_id, conf, deepcopy(value)))

    def _contains_confidential(self, raw: dict) -> bool:
        # LIVE-P97: 장부 대조는 confidential_ledger가 맡는다. 번역 변환과 장부 밖 값은 범위 밖이다.
        return contains_confidential((value for _, _, value in self._confidential), raw)

    def submit(self, token: str, proposal: Any) -> Outcome:
        actor = self.authenticate(token)
        with self._key_scope(), self.approvals.idempotency.lock:
            if actor != PROPOSER:
                return self._result(actor, _SUBMIT, ReasonCode.LANE_MISMATCH)
            if not isinstance(proposal, dict) or set(proposal) != PROPOSAL_KEYS:
                return self._result(actor, _SUBMIT, ReasonCode.SCHEMA_VIOLATION)
            try:
                plan = load_live_ir(proposal["ir"])
            except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
                return self._result(actor, _SUBMIT, ReasonCode.SCHEMA_VIOLATION)
            raw = plan.raw
            reason = self.validate_plan(raw)
            if reason is ReasonCode.OK:
                reason = self._plan_loader_reason(plan, actor)
            if reason is ReasonCode.OK and self._contains_confidential(raw):
                reason = ReasonCode.NO_WRITE_DOWN
            if reason is not ReasonCode.OK:
                return self._result(actor, _SUBMIT, reason, ir_hash=plan.ir_hash)

            # 같은 ir_hash 재제출은 현재 계획 키로 검증되는 확인을 유지한다.
            # 키 검증이 실패하는 레인 확인을 뺀다. LOW 표시는 한 번 붙으면 유지한다.
            previous = self._proposals.get(plan.ir_hash)
            integ = self.taint(PROPOSER).label.integ.value
            if previous is not None and previous.integ == "LOW":
                integ = "LOW"
            digest, templates = self._review_templates(plan)
            lines = _lane_lines(raw, summarize(raw))
            kept: dict[str, tuple[dict, dict, dict]] = {}
            if previous is not None:
                for lane, stored in previous.confirmations.items():
                    template = templates.get(lane)
                    if template is not None and self._confirmation_key_matches(
                            template, plan.ir_hash, stored):
                        kept[lane] = stored
            data = {
                "ir_hash": plan.ir_hash, "summary_hash": digest,
                "integ": integ,
                "owner_lanes": list(plan.owner_lanes),
                "views": {lane: {"lines": lines[lane], "summary_hash": digest}
                          for lane in plan.owner_lanes},
                "envelope_templates": templates,
            }
            state = _Proposal(raw, plan, templates, integ, confirmations=kept)
            if self._confirm_store is None:
                out = self._result(actor, _SUBMIT, ReasonCode.OK, ir_hash=plan.ir_hash, data=data)
                self._proposals[plan.ir_hash] = state
                return out
            self._proposals[plan.ir_hash] = state

            def undo() -> None:
                if previous is None:
                    self._proposals.pop(plan.ir_hash, None)
                else:
                    self._proposals[plan.ir_hash] = previous

            if not self._commit_confirm_state(undo):
                return self._result(actor, _SUBMIT, ReasonCode.AUDIT_SINK_FAILED, ir_hash=plan.ir_hash)
            return self._result(actor, _SUBMIT, ReasonCode.OK, ir_hash=plan.ir_hash, data=data)

    def confirm(self, token: str, ir_hash: str, lane: str, envelope: Mapping,
                envelope_signature: Mapping, core_signature: Mapping) -> Outcome:
        actor = self.authenticate(token)
        with self._key_scope(), self.approvals.idempotency.lock:
            state = self._proposals.get(ir_hash)
            if actor != f"owner-{lane}":
                reason = ReasonCode.APPROVAL_NOT_OWNER
            elif state is None:
                reason = ReasonCode.TRANSITION_NOT_IN_PLAN
            elif lane not in state.plan.owner_lanes:
                reason = ReasonCode.LANE_MISMATCH
            elif lane in state.confirmations:
                reason = ReasonCode.PLAN_NONCE_REUSED
            else:
                return self._confirm_owner(actor, state, lane, envelope, envelope_signature, core_signature)
            return self._result(actor, _CONFIRM, reason, ir_hash=ir_hash)

    def _confirm_owner(self, actor: str, state: _Proposal, lane: str, envelope: Mapping,
                       envelope_signature: Mapping, core_signature: Mapping) -> Outcome:
        ir_hash = state.plan.ir_hash
        env = dict(envelope) if isinstance(envelope, Mapping) else {}
        template = state.templates[lane]
        nonce = env.get("nonce")
        bound = (env.keys() == template.keys() and type(nonce) is str
                 and _ENVELOPE_NONCE.fullmatch(nonce) and type(env["not_after"]) is int
                 and all(type(env[key]) is str and env[key] == value
                         for key, value in template.items() if value is not None))
        if not bound:
            return self._result(actor, _CONFIRM, ReasonCode.PLAN_ENVELOPE_INVALID, ir_hash=ir_hash)
        now = self._now()
        if now > env["not_after"]:
            return self._result(actor, _CONFIRM, ReasonCode.PLAN_EXPIRED, ir_hash=ir_hash)
        if env["not_after"] > now + ENVELOPE_MAX_LIFETIME_S:
            return self._result(actor, _CONFIRM, ReasonCode.PLAN_ENVELOPE_INVALID, ir_hash=ir_hash)
        if any(other["nonce"] == nonce for other, _, _ in state.confirmations.values()):
            return self._result(actor, _CONFIRM, ReasonCode.PLAN_NONCE_REUSED, ir_hash=ir_hash)

        sig = dict(envelope_signature) if isinstance(envelope_signature, Mapping) else {}
        core = dict(core_signature) if isinstance(core_signature, Mapping) else {}
        # 봉투 서명에 레인이 있으면 확인한 뒤 기존 적재 형식으로 맞춘다.
        if ("lane" in sig and sig.pop("lane") != lane
                or not self._envelope_signed(env, sig)
                or core.keys() != SIGNATURE_KEYS | {"lane"}
                or core["lane"] != lane or core["owner_id"] != actor
                or core["public_key_hex"] != sig["public_key_hex"]
                or type(core["signature_hex"]) is not str
                or not crypto.verify(sig["public_key_hex"], ir_hash.encode(), core["signature_hex"])):
            return self._result(actor, _CONFIRM, ReasonCode.BAD_SIGNATURE, ir_hash=ir_hash)

        if self._confirm_store is None:
            out = self._result(actor, _CONFIRM, ReasonCode.OK, ir_hash=ir_hash)
            state.confirmations[lane] = (env, sig, core)
            return out
        state.confirmations[lane] = (env, sig, core)
        if not self._commit_confirm_state(lambda: state.confirmations.pop(lane, None)):
            return self._result(actor, _CONFIRM, ReasonCode.AUDIT_SINK_FAILED, ir_hash=ir_hash)
        return self._result(actor, _CONFIRM, ReasonCode.OK, ir_hash=ir_hash)

    def release(self, token: str, ir_hash: str) -> Outcome:
        actor = self.authenticate(token)
        with self._key_scope(), self.approvals.idempotency.lock:
            if actor == PROPOSER:
                return self._result(actor, _RELEASE, ReasonCode.ORCHESTRATOR_NO_EXEC, ir_hash=ir_hash)
            state = self._proposals.get(ir_hash)
            if state is None or actor not in {f"owner-{lane}" for lane in state.plan.owner_lanes}:
                reason = ReasonCode.LANE_MISMATCH
            elif self.ir is not None or self.machine is not None:
                reason = ReasonCode.PLAN_ALREADY_LOADED
            elif len(state.confirmations) != len(state.plan.owner_lanes):
                reason = ReasonCode.UNSIGNED_PLAN
            else:
                pairs = []
                signatures = []
                for lane in state.plan.owner_lanes:
                    env, sig, core = state.confirmations[lane]
                    pairs.append({"envelope": env, "envelope_signature": sig})
                    signatures.append(core)
                bundle = {"algorithm": "Ed25519", "ir_hash": ir_hash, "signatures": signatures}
                return super().load_live_plan(token, state.ir, bundle, pairs)
            return self._result(actor, _RELEASE, reason, ir_hash=ir_hash)

    def _execution_denial(self, token: str | None, tool: str) -> Outcome | None:
        actor = self.authenticate(token)
        if actor == PROPOSER:
            with self._key_scope(), self.approvals.idempotency.lock:
                return self._result(actor, tool, ReasonCode.ORCHESTRATOR_NO_EXEC)
        return None

    def call(self, token: str | None, tool: str, **kwargs: Any) -> Outcome:
        return self._execution_denial(token, tool) or super().call(token, tool, **kwargs)

    def load_live_plan(self, token: str, ir: Any, signatures: Any, envelope: Any = None,
                       envelope_signature: Any = None) -> Outcome:
        return self._execution_denial(token, PLAN_LOAD_TOOL) or super().load_live_plan(
            token, ir, signatures, envelope, envelope_signature)

    def load_plan(self, token: str, ir: Any, sigs: Any) -> Outcome:
        return self._execution_denial(token, PLAN_LOAD_TOOL) or super().load_plan(token, ir, sigs)

    def grant(self, token: str, record: Mapping[str, Any] | None) -> Outcome:
        return self._execution_denial(token, APPROVAL_TOOL) or super().grant(token, record)

    def verify_intent(self, token: str, intent: Any) -> Outcome:
        return self._execution_denial(token, INTENT_TOOL) or super().verify_intent(token, intent)

    def propose_plan(self, token: str, ir_raw: dict) -> Outcome:
        return self._execution_denial(token, PLAN_PROPOSE_TOOL) or super().propose_plan(token, ir_raw)
