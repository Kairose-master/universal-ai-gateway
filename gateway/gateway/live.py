"""범용 적재 경로(LIVE). AI가 만든 IR을 오너가 서명한 봉투와 함께 적재한다.

`LiveGateway`는 `enforce.Gateway`를 상속하고 범용 경로에만 필요한 검사를 더한다.
공식 S1~S3 경로(`Gateway`)의 동작은 바꾸지 않는다.

적재 순서(`load_live_plan`): 인증 → 중복 적재 → IR 형식 → 범용 검증(`live_plan.validate_live_ir`)
→ 봉투 형식·바인딩 → 만료 → 봉투·코어 서명 → 침묵 진행 사전 실행 → 시나리오·레인 검사
→ (트랜잭션 안) 만료 재확인·nonce 소비 → 코어 `Gateway.load_plan`.
거부는 모두 감사 1건을 남기고 marking·커넥터 카운터·공용 메모리를 바꾸지 않는다.

봉투 서명 대상은 `jcs.dumps(envelope)`이고 키 집합은 `ENVELOPE_KEYS`와 정확히 같아야 한다.
"""

from __future__ import annotations

import hashlib
import os
import re
import time
from collections.abc import Mapping
from functools import lru_cache
from pathlib import Path
from typing import Any

from . import crypto, policy, uncertain
from .approval import ApprovalLimits, Capability, PendingAction, args_hash
from .connectors import MASK, mask_secrets
from .enforce import PLAN_LOAD_TOOL, ROOT, Gateway, Outcome, _Call, owner_of_role
from .external_mcp import (
    TOTAL_TIMEOUT_SECONDS, ExternalMCPConnector, ExternalMCPError, load_external_tools,
)
from .jcs import dumps
from .labels import Label
from .live_plan import load_live_ir, validate_live_ir
from .mail import MailConnector
from .memory_sqlite import SQLiteMemoryStore, same_database_file
from .machine import Machine
from .owner_keys import OwnerKeyError, OwnerKeyManager, plan_key_reason
from .plan_ir import PlanIR
from .plan_summary import summary_hash
from .types import CANARY_TOKEN, ConfLevel, IntegLevel, Provenance, ReasonCode, RiskTier, connection_tokens

ENVELOPE_DOMAIN = "kakao-ai-gateway/plan-load/v1"
ENVELOPE_KEYS = frozenset({
    "domain", "scenario_id", "core_commit", "ir_hash", "summary_hash", "run_id",
    "nonce", "not_after", "owner_id", "lane",
})
SIGNATURE_KEYS = frozenset({"owner_id", "public_key_hex", "signature_hex"})
ENVELOPE_MAX_LIFETIME_S = 900
_ENVELOPE_NONCE = re.compile(r"[A-Za-z0-9_-]{16,128}")
_AUDIT_TOOL_MAX_LEN = 64
_CONNECTION_TOKEN_PATTERN = re.compile(r"tok_(?:test|live)_[A-Za-z0-9_-]+")
# core_commit에 넣는 경로(패키지 루트 기준). gateway/·adapters/는 *.py, policies/는 모든 파일.
_CORE_PY_DIRS = ("gateway", "adapters")
_CORE_ALL_DIRS = ("policies",)
ENDORSE_AMOUNT_MAX = 10_000_000
EXTERNAL_LOW = Label(ConfLevel.L1_TEAM, IntegLevel.LOW, Provenance.EXTERNAL)


def _core_files(root: Path) -> list[tuple[str, bytes]]:
    files: list[Path] = []
    for rel in _CORE_PY_DIRS:
        files.extend((root / rel).rglob("*.py"))
    for rel in _CORE_ALL_DIRS:
        files.extend(p for p in (root / rel).rglob("*") if p.is_file())
    rows = [(p.relative_to(root).as_posix(), p) for p in files if "__pycache__" not in p.parts]
    return [(rel, p.read_bytes()) for rel, p in sorted(rows)]


@lru_cache(maxsize=1)
def core_commit() -> str:
    """정렬된 (상대 posix 경로, 파일 바이트) 목록의 sha256. 파일마다 경로·길이·바이트를 순서대로 넣는다."""
    digest = hashlib.sha256()
    for rel, data in _core_files(ROOT):
        name = rel.encode("utf-8")
        digest.update(len(name).to_bytes(8, "big") + name)
        digest.update(len(data).to_bytes(8, "big") + data)
    return "sha256:" + digest.hexdigest()


class _NonceReused(Exception):
    """nonce 소비 트랜잭션을 되돌리기 위한 내부 신호."""


class _Expired(Exception):
    """트랜잭션 안에서 만료가 확인됐을 때 nonce 소비를 되돌리기 위한 내부 신호."""


class LiveGateway(Gateway):
    """범용 경로 게이트웨이. 계획은 `load_live_plan`으로만 적재한다."""

    def _session_of(self, node: Mapping[str, Any] | None) -> str | None:
        """서명된 노드의 `session`(read/write)만 세션 역할로 쓴다."""
        if not node or "session" not in node:
            return None
        session = node["session"]
        if type(session) is not str or session not in ("read", "write"):
            raise ValueError("unknown session role")
        return session

    def _connector_key(self, call: _Call) -> str:
        return crypto.hash_json([call.actor, call.idem_key])

    def __init__(self, scenario_id: str, seed: int = 42, *, demo_mode: bool | None = None,
                 memory_path: str | Path | None = None, sqlite_path: str | Path | None = None,
                 external_tools_path: str | Path | None = None,
                 approval_limits: ApprovalLimits | None = None, **kwargs: Any) -> None:
        if demo_mode is None:
            from .demo import demo_mode_from_env

            demo_mode = demo_mode_from_env()
        if demo_mode is not False:
            raise ValueError("LiveGateway requires demo_mode=False")
        if approval_limits is None:
            max_pending = os.environ.get("GATEWAY_APPROVAL_MAX_PENDING")
            ttl_seconds = os.environ.get("GATEWAY_APPROVAL_TTL_SECONDS")
            rate = os.environ.get("GATEWAY_APPROVAL_RATE")
            approval_limits = ApprovalLimits(
                max_pending=int(max_pending) if max_pending is not None else None,
                ttl_seconds=int(ttl_seconds) if ttl_seconds is not None else None,
                rate=tuple(map(int, rate.split(","))) if rate is not None else None,
            )
        if memory_path is None:
            memory_path = os.environ.get("GATEWAY_MEMORY_SQLITE_PATH")
        if sqlite_path is None:
            sqlite_path = os.environ.get("GATEWAY_SQLITE_PATH")
        if memory_path and sqlite_path and same_database_file(sqlite_path, memory_path):
            raise ValueError("idempotency and memory require separate SQLite files")
        self.external_tools = load_external_tools(external_tools_path)
        super().__init__(scenario_id, seed, demo_mode=demo_mode, sqlite_path=sqlite_path,
                         approval_limits=approval_limits, **kwargs)
        mail = MailConnector.from_env()
        if mail is not None:
            self.connectors.message = mail
        self.external_mcp = ExternalMCPConnector()
        if memory_path:
            self.memory = SQLiteMemoryStore(
                memory_path, detector_enabled=self.memory.detector_enabled,
                key_registry=self.key_registry, check_same_thread=False,
            )
        self._variable_sources: dict[str, str] = {}
        self._variable_currencies: dict[str, Any] = {}

    @staticmethod
    def _uses_external_tools(raw: dict) -> bool:
        return any(isinstance(node.get("tool"), str) and node["tool"].startswith("gw.external.")
                   for node in raw["nodes"])

    def _proposal_plan(self, ir_raw: dict) -> tuple[PlanIR, ReasonCode]:
        plan = load_live_ir(ir_raw)
        raw = plan.raw
        reason = self.validate_plan(raw) if self._uses_external_tools(raw) else ReasonCode.OK
        return plan, reason

    def validate_plan(self, raw: dict) -> ReasonCode:
        if self._uses_external_tools(raw):
            return validate_live_ir(raw, self.external_tools)
        return validate_live_ir(raw)

    def import_memory_chunk(self, raw: Mapping[str, Any]) -> None:
        """Import a shared source record through the server-side memory connector."""
        with self.approvals.idempotency.lock:
            self.memory.import_shared_source(raw)

    @property
    def core_commit(self) -> str:
        return core_commit()

    def _now(self) -> int:
        return int(time.time())

    def owner_key_manager(self, clock=None, sqlite_path=None) -> OwnerKeyManager:
        lock = self.approvals.idempotency.lock
        with lock:
            manager = getattr(self, "_owner_key_manager", None)
            if manager is None:
                manager = self._owner_key_manager = OwnerKeyManager(
                    self.key_registry, clock=self._now if clock is None else clock,
                    lock=lock, sqlite_path=sqlite_path,
                )
            elif ((sqlite_path is not None and manager.sqlite_path != Path(sqlite_path).resolve())
                  or (clock is not None and manager.clock != clock)):
                raise OwnerKeyError("owner key manager already configured")
            return manager

    # ---- 적재 -------------------------------------------------------------------------
    def load_plan(self, token: str, ir: Any, sigs: Any) -> Outcome:
        """기본 적재 진입점은 범용 경로에서 쓰지 않는다. 봉투가 없으므로 거부한다."""
        del ir, sigs
        actor = self.authenticate(token)
        with self._key_scope(), self.approvals.idempotency.lock:
            return self._deny_load(actor, ReasonCode.PLAN_ENVELOPE_INVALID, self.marking, None)

    def _deny_load(self, actor: str, reason: ReasonCode, before: str | None,
                   ir_hash: str | None) -> Outcome:
        return self._done(None, reason, before, actor=actor, tool=PLAN_LOAD_TOOL, owner=actor,
                          args_hash=ir_hash)

    def load_live_plan(self, token: str, ir: Any, signatures: Any, envelope: Any = None,
                       envelope_signature: Any = None) -> Outcome:
        """서명 봉투와 함께 IR을 적재한다.

        `envelope`는 봉투 하나(그때 `envelope_signature`도 하나)이거나,
        `[{"envelope": …, "envelope_signature": …}, …]` 목록(오너 레인마다 하나)이다.
        """
        actor = self.authenticate(token)
        store = self.approvals.idempotency
        with self._key_scope(), store.lock:
            before = self.marking
            if self.ir is not None or self.machine is not None:
                return self._deny_load(actor, ReasonCode.PLAN_ALREADY_LOADED, before, None)
            if not isinstance(ir, dict) or (signatures is not None and not isinstance(signatures, Mapping)):
                return self._deny_load(actor, ReasonCode.SCHEMA_VIOLATION, before, None)
            try:
                plan = load_live_ir(ir)
            except (ValueError, TypeError, KeyError, AttributeError):
                return self._deny_load(actor, ReasonCode.SCHEMA_VIOLATION, before, None)
            raw = plan.raw
            reason = self.validate_plan(raw)
            if reason is not ReasonCode.OK:
                return self._deny_load(actor, reason, before, plan.ir_hash)
            pairs = self._envelope_pairs(envelope, envelope_signature)
            if pairs is None or not self._envelopes_bound(pairs, plan, raw):
                return self._deny_load(actor, ReasonCode.PLAN_ENVELOPE_INVALID, before, plan.ir_hash)
            now = self._now()
            if any(now > env["not_after"] for env, _ in pairs):
                return self._deny_load(actor, ReasonCode.PLAN_EXPIRED, before, plan.ir_hash)
            if any(env["not_after"] > now + ENVELOPE_MAX_LIFETIME_S for env, _ in pairs):
                return self._deny_load(actor, ReasonCode.PLAN_ENVELOPE_INVALID, before, plan.ir_hash)
            if not all(self._envelope_signed(env, sig) for env, sig in pairs):
                return self._deny_load(actor, ReasonCode.BAD_SIGNATURE, before, plan.ir_hash)
            bundle = dict(signatures) if signatures is not None else None
            machine = Machine(plan, bundle)
            if machine.signature_reason is not ReasonCode.OK:
                return self._deny_load(actor, machine.signature_reason, before, plan.ir_hash)
            # 두 번째 방어선: 버리는 Machine으로 첫 침묵 진행을 미리 돌려 본다(nonce 소비 전).
            try:
                machine._step(self._branch_variables())  # noqa: SLF001
            except ValueError:
                return self._deny_load(actor, ReasonCode.SCHEMA_VIOLATION, before, plan.ir_hash)
            reason = self._plan_loader_reason(plan, actor)
            if reason is not ReasonCode.OK:
                return self._deny_load(actor, reason, before, plan.ir_hash)
            try:
                with store.transaction():
                    # 쓰기 잠금을 기다리는 동안 만료될 수 있으므로 트랜잭션 안에서 다시 본다.
                    now = self._now()
                    if any(now > env["not_after"] for env, _ in pairs):
                        raise _Expired
                    if any(env["not_after"] > now + ENVELOPE_MAX_LIFETIME_S for env, _ in pairs):
                        return self._deny_load(actor, ReasonCode.PLAN_ENVELOPE_INVALID, before, plan.ir_hash)
                    for env, _ in pairs:
                        if not store.claim_plan_nonce(env["nonce"]):
                            raise _NonceReused
                    if self.audit.sink is not None:
                        outcome = Gateway.load_plan(self, token, plan, bundle)
            except _Expired:
                return self._deny_load(actor, ReasonCode.PLAN_EXPIRED, before, plan.ir_hash)
            except _NonceReused:
                return self._deny_load(actor, ReasonCode.PLAN_NONCE_REUSED, before, plan.ir_hash)
            # nonce는 이미 소비됐다. 코어가 거부해도 되돌리지 않는다(fail-closed).
            if self.audit.sink is None:
                outcome = Gateway.load_plan(self, token, plan, bundle)
            if outcome.reason is ReasonCode.OK:
                self._plan_signing_keys = tuple(
                    (sig["owner_id"], sig["public_key_hex"])
                    for sig in (*bundle["signatures"], *(sig for _, sig in pairs))
                )
            return outcome

    @staticmethod
    def _envelope_pairs(envelope: Any, envelope_signature: Any) -> list[tuple[Mapping, Mapping]] | None:
        if isinstance(envelope, list):
            if envelope_signature is not None or not envelope:
                return None
            items = envelope
        else:
            items = [{"envelope": envelope, "envelope_signature": envelope_signature}]
        pairs: list[tuple[Mapping, Mapping]] = []
        for item in items:
            if not isinstance(item, Mapping) or set(item) != {"envelope", "envelope_signature"}:
                return None
            env, sig = item["envelope"], item["envelope_signature"]
            if not isinstance(env, Mapping) or not isinstance(sig, Mapping):
                return None
            pairs.append((dict(env), dict(sig)))
        return pairs

    def _envelopes_bound(self, pairs: list[tuple[Mapping, Mapping]], plan: PlanIR, raw: dict) -> bool:
        """봉투 형식과 이 런·이 IR·이 코어에 대한 바인딩. 레인 집합은 계획의 오너 레인과 같아야 한다."""
        expected = {
            "domain": ENVELOPE_DOMAIN, "scenario_id": self.scenario_id, "core_commit": self.core_commit,
            "ir_hash": plan.ir_hash, "summary_hash": summary_hash(raw, self.external_tools), "run_id": self.run_id,
        }
        lanes: list[str] = []
        for env, _ in pairs:
            if set(env) != ENVELOPE_KEYS:
                return False
            if any(type(env[k]) is not str or env[k] != v for k, v in expected.items()):
                return False
            nonce, not_after, lane = env["nonce"], env["not_after"], env["lane"]
            if type(nonce) is not str or not _ENVELOPE_NONCE.fullmatch(nonce):
                return False
            if type(not_after) is not int:
                return False
            if type(lane) is not str or env["owner_id"] != "owner-" + lane:
                return False
            lanes.append(lane)
        return len(lanes) == len(set(lanes)) and set(lanes) == set(plan.owner_lanes)

    @staticmethod
    def _envelope_signed(env: Mapping, sig: Mapping) -> bool:
        if set(sig) != SIGNATURE_KEYS or sig["owner_id"] != env["owner_id"]:
            return False
        public, signature = sig["public_key_hex"], sig["signature_hex"]
        if type(public) is not str or type(signature) is not str:
            return False
        try:
            if public != crypto.public_key_hex(env["owner_id"]):
                return False
            return crypto.verify(public, dumps(dict(env)), signature)
        except (KeyError, TypeError, ValueError):
            return False

    def audit_malformed_tool_input(self, actor: str, tool: str) -> None:
        """인증된 MCP 호출에서 형식 오류를 기록한다."""
        tool_hash = "sha256:" + hashlib.sha256(tool.encode("utf-8", "surrogatepass")).hexdigest()
        tokens = connection_tokens().values()
        # Mask all token forms before truncation when they can cross the preview
        # boundary or overlap. Short inputs with only the canary use the default mask.
        if (len(tool) > _AUDIT_TOOL_MAX_LEN or _CONNECTION_TOKEN_PATTERN.search(tool)
                or any(token in tool for token in tokens)):
            secrets = (CANARY_TOKEN, *tokens)
            tool = mask_secrets(tool, tuple(sorted(secrets, key=len, reverse=True)))
            tool = _CONNECTION_TOKEN_PATTERN.sub(MASK, tool)
        preview = ""
        for char in mask_secrets(tool[:_AUDIT_TOOL_MAX_LEN]):
            escaped = char
            if not char.isprintable() or char == "\\":
                escaped = char.encode("unicode_escape").decode("ascii")
            if len(preview) + len(escaped) > _AUDIT_TOOL_MAX_LEN:
                break
            preview += escaped
        with self.approvals.idempotency.lock:
            self._audit(None, ReasonCode.SCHEMA_VIOLATION, self.marking,
                        actor=actor, owner=actor, tool=preview, args_hash=tool_hash)

    # ---- 집행 훅 -----------------------------------------------------------------------
    def _extra_fire_check(self, call: _Call) -> ReasonCode:
        """H1: 호출 인자 키 집합은 서명된 노드의 인자 키 집합과 같아야 한다."""
        if call.tool.startswith("gw.external."):
            tool = self.external_tools[call.tool]
            node = call.node or {}
            if node.get("external_binding") != tool.binding or node.get("risk_tier") != tool.tier.value:
                return ReasonCode.ARGS_NOT_IN_PLAN
            if self.approvals.idempotency.external_attempt_exists(self.run_id, call.transition_id):
                return ReasonCode.EXTERNAL_MCP_FAILED
        if call.node is not None and set(call.args) != set(call.node.get("args", {})):
            return ReasonCode.ARGS_NOT_IN_PLAN
        if self._tier_of(call.tool) is RiskTier.T2:
            return plan_key_reason(self.key_registry, getattr(self, "_plan_signing_keys", None))
        return ReasonCode.OK

    def _uncertain_attempt(self, call: _Call | PendingAction) -> dict[str, str] | None:
        if call.tool == "gw.message.send" and call.action_hash is not None:
            fingerprint = uncertain.send_fingerprint(call.action_hash)
        elif call.tool in self.external_tools and call.args_hash is not None:
            fingerprint = uncertain.external_fingerprint(call.tool, call.args_hash)
        else:
            return None
        attempt = uncertain.lookup(self.approvals.idempotency, fingerprint)
        if attempt is None or attempt["run_id"] == self.run_id:
            return None
        return {**attempt, "code": "previous_attempt_outcome_unknown"}

    def _browser_url(self, call: _Call) -> str:
        """H2: 서명된 노드의 url 상수만 연다(호출 인자의 url은 check_fire에서 이미 같다고 확인됨)."""
        assert call.node is not None
        url = call.node.get("args", {}).get("url")
        if type(url) is not str:
            raise ValueError("external-read node has no pinned url")
        return url

    def _external_label(self, call: _Call) -> Label:
        """H3: 외부 읽기 결과는 IR·커넥터 응답과 무관하게 EXTERNAL/LOW."""
        del call
        return EXTERNAL_LOW

    def _branch_variables(self) -> Mapping[str, Any]:
        """H4: 라벨이 HIGH인 변수만 분기 판정에 쓴다. LOW 변수는 분기를 정할 수 없다."""
        return {name: value for name, value in self.variables.items()
                if (label := self.variable_labels.get(name)) is not None and label.integ is IntegLevel.HIGH}

    def _invoke_external(self, call: _Call, prepared: dict[str, Any]) -> None:
        deadline = time.monotonic() + TOTAL_TIMEOUT_SECONDS
        prepared["external_result"] = self.external_mcp.execute(
            self.external_tools[call.tool], call.args, deadline)
        prepared["external_deadline"] = deadline

    def _default_idempotency_key(self, call: _Call, intent_id: str | None, args_hash: str) -> str:
        if self._send_mode(call.tool) is not None:
            return crypto.hash_json([
                call.actor, call.lane, self.ir_hash, intent_id, call.tool, call.transition_id, args_hash,
            ])
        return super()._default_idempotency_key(call, intent_id, args_hash)

    def _send_mode(self, tool: str | None) -> str | None:
        if tool == "gw.message.send" and isinstance(self.connectors.message, MailConnector):
            return self.connectors.message.send_mode
        return super()._send_mode(tool)

    def _commit_effect(self, call: _Call, prepared: dict[str, Any],
                       cap: Capability | None) -> dict[str, Any]:
        external = self.external_tools.get(call.tool)
        if external is not None:
            deadline = prepared["external_deadline"]
            label = Label(external.conf, IntegLevel.LOW, Provenance.EXTERNAL)
            try:
                payload = mask_secrets(prepared["external_result"])
                body = dumps(payload).decode("utf-8")
                chunk_id = "external-" + crypto.hash_json([self.run_id, call.action_hash]).removeprefix("sha256:")
                chunk = self.memory.store_external(chunk_id, body, label, call.actor, deadline=deadline)
            except ExternalMCPError:
                raise
            except Exception:
                raise ExternalMCPError(ReasonCode.EXTERNAL_MCP_FAILED) from None
            if label.conf is ConfLevel.L1_TEAM:
                self.session_reads.setdefault(call.actor, []).append(chunk.id)
            return {"upstream_result": payload, "chunk": {**chunk.public(), "provenance": label.provenance.value}}
        if call.tool == "gw.message.send" and isinstance(self.connectors.message, MailConnector):
            if (cap is None or cap.kind != "t2" or cap.approver_id != call.owner
                    or cap.action_hash != call.action_hash):
                raise RuntimeError("mail approval missing or mismatched")
            return self.connectors.message.execute(
                self._connector_key(call), self._constants(call.node or {}), action_hash=cap.action_hash,
            )
        result = super()._commit_effect(call, prepared, cap)
        if call.tool == "gw.browser.act" and call.node is not None:
            var = call.node.get("result", {}).get("variable")
            if var:
                self._variable_sources[var] = call.node["id"]
                self._variable_currencies[var] = result["currency"]
        return result

    def _check_resolved_args(self, call: _Call) -> ReasonCode:
        mail = self.connectors.message
        if call.tool == "gw.message.send" and isinstance(mail, MailConnector):
            if (not mail.allows(call.args.get("recipient")) or call.node is None
                    or not mail.allows(self._constants(call.node).get("recipient"))):
                return ReasonCode.ARGS_NOT_IN_PLAN
        if call.tool == "gw.payment.create" and call.node is not None:
            node_tool = call.node.get("tool")
            if node_tool is None:
                return ReasonCode.TRANSITION_NOT_IN_PLAN
            if node_tool == call.tool and call.owner == call.actor:
                values = self._endorsement_values(call)
                if isinstance(values, ReasonCode):
                    return values
                call.endorsement = values
        return ReasonCode.OK

    def _endorsement_values(self, call: _Call) -> list[dict[str, Any]] | ReasonCode:
        if any(self.memory.label_of(ref, call.actor).integ is IntegLevel.LOW
               for ref in self._refs(call.args)):
            return []
        assert call.node is not None
        values = []
        for arg, binding in sorted(call.node.get("args", {}).items()):
            if not isinstance(binding, dict) or set(binding) != {"var"}:
                continue
            var = binding["var"]
            label = self.variable_labels.get(var)
            if label is None or label.integ is IntegLevel.HIGH:
                continue
            if label != EXTERNAL_LOW or var not in self._variable_sources:
                return []
            value = self.variables[var]
            if arg == "amount" and (type(value) is not int or not 1 <= value <= ENDORSE_AMOUNT_MAX):
                return ReasonCode.SCHEMA_VIOLATION
            source_currency = self._variable_currencies.get(var)
            entry = {"arg": arg, "var": var, "value": value,
                     "source": f"{self._variable_sources[var]}:EXTERNAL/LOW"}
            if source_currency is not None:
                if source_currency != call.node["args"].get("currency"):
                    return ReasonCode.ARGS_NOT_IN_PLAN
                entry["source_currency"] = source_currency
            else:
                if call.args.keys() <= call.node["args"].keys():
                    # Hash a public denial marker without request or quote values.
                    call.args_hash = args_hash({"live_endorsement_denial": "missing_source_currency"})
                return ReasonCode.SCHEMA_VIOLATION
            values.append(entry)
        return values

    def _args_label(self, call: _Call) -> Label:
        if call.labels is not None:
            return call.labels
        return super()._args_label(call)

    def _policy(self, call: _Call, approval: Mapping[str, Any] | None,
                declassification: Mapping[str, Any] | None,
                read_label: Label | None) -> tuple[ReasonCode, Capability | None]:
        label = self._args_label(call)
        if (self._tier_of(call.tool) is not RiskTier.T2 or label.integ is not IntegLevel.LOW
                or self.taint(call.actor).integ is not IntegLevel.HIGH
                or call.owner != call.actor or not call.endorsement):
            return super()._policy(call, approval, declassification, read_label)

        # check_fire has matched the caller's arguments to the resolved values.
        # The action hash binds those arguments and the endorsement summary.
        assert call.action_hash is not None
        call.approval_action_hash = call.action_hash
        record = approval
        if record is None:
            cap = self.approvals.capabilities.find(call.transition_id)
            if cap is not None and cap.kind == "t2" and cap.action_hash == call.action_hash:
                record = cap.record
        try:
            public_key = self.key_registry.public_key_hex(call.actor)
        except KeyError:
            public_key = None
        reason = policy.approval_reason(
            record, owner_id=call.actor, scenario_id=self.scenario_id,
            action_hash=call.action_hash, owner_public_key=public_key,
        )
        if reason is not ReasonCode.OK:
            call.labels = label
            return reason, None

        call.labels = Label(label.conf, IntegLevel.HIGH, Provenance.OWNER)
        reason, cap = super()._policy(call, approval, declassification, read_label)
        if reason is not ReasonCode.OK:
            call.labels = label
        else:
            binding = call.node["args"].get("amount")
            if isinstance(binding, dict):
                call.endorsement_source = self._variable_sources.get(binding["var"])
        return reason, cap

    def _pend(self, call: _Call, kind: str) -> None:
        super()._pend(call, kind)
        if kind == "t2" and call.labels is not None and call.labels.integ is IntegLevel.LOW:
            target = self.approvals.pending.get(call.action_hash)
            assert target is not None
            target.caveats["endorse"] = call.endorsement
        if kind == "t2" and call.node is not None and call.node.get("session") == "write":
            target = self.approvals.pending.get(call.action_hash)
            assert target is not None and self.ir is not None
            read = self.session_taints.get((call.actor, "read"))
            target.caveats["read_session_integ"] = (read.integ if read else IntegLevel.HIGH).value
            target.caveats["read_session_nodes"] = sorted(
                node_id for node_id, node in self.ir.nodes.items()
                if node.get("session") == "read" and owner_of_role(node.get("role")) == call.actor)


__all__ = ["ENDORSE_AMOUNT_MAX", "ENVELOPE_DOMAIN", "ENVELOPE_KEYS", "ENVELOPE_MAX_LIFETIME_S", "LiveGateway", "core_commit"]
