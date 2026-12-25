"""Pure policy decisions over authenticated identities and stored values."""

from collections.abc import Mapping, Sequence

from .crypto import (
    approval_public_key_hex, default_key_registry, hash_json, is_demo_public_key,
    load_demo_public_keys, public_key_hex, verify,
)
from .jcs import dumps
from .labels import Label, calendar_read_reason, flows_to, join_labels, read_reason, write_reason
from .types import (
    DECLASS_RULE_ID, PLAN_PROPOSE_TOOL, ConfLevel, IntegLevel, ReasonCode, RiskTier, direct_access_reason, risk_tier_of,
)

AVAILABILITY_LABEL = Label()
BUSYFREE_RULE = {
    "declass_rule_id": DECLASS_RULE_ID,
    "tool": "gw.calendar.availability",
    "input_conf": ConfLevel.L3_PRIVATE.value,
    "output_conf": ConfLevel.L1_TEAM.value,
    "schema": "slots_bool4",
}


def availability_reason(value: object) -> ReasonCode:
    if isinstance(value, dict) and value.keys() == {"slots"}:
        slots = value["slots"]
        if isinstance(slots, list) and len(slots) == 4 and all(type(bit) is bool for bit in slots):
            return ReasonCode.OK
    return ReasonCode.SCHEMA_VIOLATION


def busyfree_bits(
    busy: list[bool], *, owner_id: str, ir_hash: str, rule: Mapping,
) -> tuple[ReasonCode, dict | None]:
    """Apply the owner's signed projection to gateway-owned calendar flags."""
    if availability_reason({"slots": busy}) is not ReasonCode.OK:
        return ReasonCode.SCHEMA_VIOLATION, None
    try:
        payload = rule["rule"]
        if (rule["algorithm"] != "Ed25519" or payload["ir_hashes"].count(ir_hash) != 1
                or payload != {**BUSYFREE_RULE, "ir_hashes": payload["ir_hashes"]}):
            return ReasonCode.BAD_SIGNATURE, None
        entries = [entry for entry in rule["signatures"] if entry["owner_id"] == owner_id]
        public = public_key_hex(owner_id)
        if (len(entries) != 1 or entries[0]["public_key_hex"] != public
                or not verify(public, dumps(payload), entries[0]["signature_hex"])):
            return ReasonCode.BAD_SIGNATURE, None
    except (AttributeError, KeyError, TypeError, ValueError):
        return ReasonCode.BAD_SIGNATURE, None
    return ReasonCode.OK, {"slots": [not bit for bit in busy]}


def intersection_slot(vectors: Sequence[dict], slots: Sequence[str]) -> tuple[str | None, int]:
    if not vectors or len(slots) != 4 or any(
        availability_reason(vector) is not ReasonCode.OK for vector in vectors
    ):
        raise ValueError("Expected four slots and valid availability vectors")
    shared = [slot for i, slot in enumerate(slots) if all(vector["slots"][i] for vector in vectors)]
    return (shared[0] if shared else None), len(shared)


def action_hash(
    tool: str, transition_id: str | None, ir_hash: str | None, idempotency_key: str,
    args_hash: str, constants: Mapping | None = None, *,
    endorsement: list[dict] | None = None,
) -> str:
    payload = {
        "tool": tool, "transition_id": transition_id, "ir_hash": ir_hash,
        "idempotency_key": idempotency_key, "args_hash": args_hash,
    }
    if constants is not None:
        for key in ("amount", "payee", "recipient"):
            if key in constants and type(constants[key]) in (int, str):
                payload[key] = constants[key]
    if endorsement:
        payload["summary_hash"] = hash_json({"endorse": endorsement})
    return hash_json(payload)


def approval_payload(
    owner_id: str, scenario_id: str, action_hash: str, run_id: str, nonce: str, key_kind: str,
) -> dict[str, str]:
    return {"owner_id": owner_id, "scenario_id": scenario_id, "action_hash": action_hash,
            "run_id": run_id, "nonce": nonce, "key_kind": key_kind}


def _approval_binding(record: Mapping) -> tuple[str, str] | None:
    run_id, nonce = record.get("run_id"), record.get("nonce")
    if isinstance(run_id, str) and run_id and isinstance(nonce, str) and nonce:
        return run_id, nonce
    return None


def approval_reason(
    approval: Mapping | None, *, owner_id: str, scenario_id: str, action_hash: str,
    demo_mode: bool = False, owner_public_key: str | None = None,
) -> ReasonCode:
    if approval is None:
        return ReasonCode.PENDING_OWNER_APPROVAL
    if not isinstance(approval, Mapping):
        return ReasonCode.BAD_APPROVAL_SIGNATURE
    if approval.get("owner_id") != owner_id:
        return ReasonCode.APPROVAL_NOT_OWNER
    if approval.get("scenario_id") != scenario_id or approval.get("action_hash") != action_hash:
        return ReasonCode.APPROVAL_ACTION_HASH_MISMATCH
    kind, public = approval.get("key_kind"), approval.get("public_key_hex")
    if not demo_mode and (kind == "demo" or is_demo_public_key(public if isinstance(public, str) else None)):
        return ReasonCode.DEMO_KEY_REJECTED
    if kind not in ("demo", "owner"):
        return ReasonCode.BAD_APPROVAL_SIGNATURE
    registry = default_key_registry()
    try:
        demo_key = registry.public_key_hex("demo-approver")
    except KeyError:
        demo_key = load_demo_public_keys().get("demo-approver")
    expected = demo_key if kind == "demo" else owner_public_key
    if kind == "owner" and registry.key_state_changed(owner_id):
        try:
            expected = registry.approval_public_key_hex(owner_id)
        except KeyError:
            expected = None
    if kind == "demo" and not demo_mode:
        return ReasonCode.DEMO_KEY_REJECTED
    binding = _approval_binding(approval)
    if binding is None or expected is None or expected != public or approval.get("algorithm") != "Ed25519":
        return ReasonCode.BAD_APPROVAL_SIGNATURE
    run_id, nonce = binding
    payload = approval_payload(owner_id, scenario_id, action_hash, run_id, nonce, kind)
    if not verify(expected, dumps(payload), approval.get("signature_hex")):
        return ReasonCode.BAD_APPROVAL_SIGNATURE
    return ReasonCode.OK


def declassification_payload(
    owner_id: str, scenario_id: str, value_hash: str, action_hash: str, run_id: str, nonce: str,
) -> dict[str, str]:
    return {
        "tool": "gw.declassify", "owner_id": owner_id, "scenario_id": scenario_id,
        "value_hash": value_hash, "action_hash": action_hash, "run_id": run_id, "nonce": nonce,
        "destination_conf": ConfLevel.L1_TEAM.value,
    }


def declassification_reason(
    approval: Mapping, *, actor_id: str, owner_id: str, scenario_id: str,
    value_hash: str, action_hash: str, effective_label: Label,
) -> ReasonCode:
    if effective_label.integ is IntegLevel.LOW:
        return ReasonCode.LOW_INTEGRITY_T2
    if actor_id != owner_id:
        return ReasonCode.APPROVAL_NOT_OWNER
    if not isinstance(approval, Mapping):
        return ReasonCode.BAD_APPROVAL_SIGNATURE
    if approval.get("owner_id") != owner_id:
        return ReasonCode.APPROVAL_NOT_OWNER
    binding = _approval_binding(approval)
    if binding is None:
        return ReasonCode.BAD_APPROVAL_SIGNATURE
    payload = declassification_payload(owner_id, scenario_id, value_hash, action_hash, *binding)
    if any(approval.get(key) != value for key, value in payload.items()):
        return ReasonCode.APPROVAL_ACTION_HASH_MISMATCH
    try:
        # 단일 승인(approval_reason)과 묶음 승인(approval_bundle)처럼 승인 용도 키로 검증한다.
        # 활성 승인 키가 없으면 KeyError로 거부한다.
        public = approval_public_key_hex(owner_id)
    except KeyError:
        public = approval.get("public_key_hex")
        if is_demo_public_key(public if isinstance(public, str) else None):
            return ReasonCode.DEMO_KEY_REJECTED
        return ReasonCode.BAD_APPROVAL_SIGNATURE
    if not verify(public, dumps(payload), approval.get("signature_hex")):
        return ReasonCode.BAD_APPROVAL_SIGNATURE
    return ReasonCode.OK


def evaluate(
    tool: str, *, in_plan: bool, actor_id: str, owner_id: str,
    taint: Label = Label(), args_label: Label = Label(), destination: Label | None = None,
    in_place: bool = False, scenario_id: str = "", action_hash: str = "",
    value_hash: str | None = None, approval: Mapping | None = None,
    declassification: Mapping | None = None, demo_mode: bool = False,
    read_label: Label | None = None, external_tool=None,
) -> ReasonCode:
    """Evaluate after authentication and structural checks, before effects."""
    direct = direct_access_reason(tool)
    if direct is not None:
        return direct
    if tool == PLAN_PROPOSE_TOOL:
        return ReasonCode.OK
    if tool == "gw.calendar.read" and read_label is not None:
        return calendar_read_reason(actor_id, owner_id, read_label)
    if not in_plan:
        return ReasonCode.TRANSITION_NOT_IN_PLAN
    tier = RiskTier.T0 if tool == "gw.browser.act" else risk_tier_of(tool)
    if external_tool is not None:
        tier = external_tool.tier
    if tier is None:
        return ReasonCode.TRANSITION_NOT_IN_PLAN
    if actor_id == "orchestrator" and tier is not RiskTier.T0:
        return ReasonCode.ORCHESTRATOR_NO_EXEC
    if tool == "gw.memory.read" and read_label is not None:
        clearance = ConfLevel.L1_TEAM if actor_id == "orchestrator" else ConfLevel.L3_PRIVATE
        return read_reason(read_label, clearance)
    if external_tool is not None and actor_id == "orchestrator":
        reason = read_reason(destination, ConfLevel.L1_TEAM)
        if reason is not ReasonCode.OK:
            return reason
    effective = join_labels((taint, args_label))
    if tier is RiskTier.T2 and effective.integ is IntegLevel.LOW:
        return ReasonCode.LOW_INTEGRITY_T2
    if tool == "gw.declassify":
        if actor_id != owner_id:
            return ReasonCode.APPROVAL_NOT_OWNER
        if approval is None:
            return ReasonCode.PENDING_OWNER_APPROVAL
        if value_hash is None:
            return ReasonCode.ARGS_NOT_IN_PLAN
        return declassification_reason(
            approval, actor_id=actor_id, owner_id=owner_id, scenario_id=scenario_id,
            value_hash=value_hash, action_hash=action_hash, effective_label=effective,
        )
    if destination is not None and not flows_to(effective, destination.conf):
        if external_tool is not None:
            return ReasonCode.NO_WRITE_DOWN
        if declassification is None or value_hash is None:
            return ReasonCode.HELD_PENDING_DECLASSIFICATION
        reason = declassification_reason(
            declassification, actor_id=actor_id, owner_id=owner_id, scenario_id=scenario_id,
            value_hash=value_hash, action_hash=action_hash, effective_label=effective,
        )
        if reason is not ReasonCode.OK:
            return reason
        effective = Label(ConfLevel.L1_TEAM, effective.integ)
    if destination is not None:
        reason = write_reason(effective, destination, in_place=in_place)
        if reason is not ReasonCode.OK:
            return reason
    if tier is RiskTier.T2:
        if approval is not None and actor_id != owner_id:
            return ReasonCode.APPROVAL_NOT_OWNER
        try:
            owner_public_key = public_key_hex(owner_id)
        except KeyError:
            owner_public_key = None
        return approval_reason(
            approval, owner_id=owner_id, scenario_id=scenario_id, action_hash=action_hash,
            demo_mode=demo_mode, owner_public_key=owner_public_key,
        )
    return ReasonCode.OK
