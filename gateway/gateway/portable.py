"""Stateless JSON adapters for the Case C builder fallback."""

from __future__ import annotations

import json
from copy import deepcopy
from dataclasses import asdict
from typing import Any

from .audit import AuditLog, verify_chain
from .connectors import MockCalendar, MockConnector, MockFormEndpoint, MockPaymentEndpoint, _Request, mask_secrets
from .crypto import KeyRegistry, use_key_registry
from .enforce import tier_of
from .labels import Label, Taint, calendar_read_reason, join_labels, read_reason, write_reason
from .machine import Machine, format_marking
from .plan_ir import PlanIR
from .types import ConfLevel, ReasonCode

Payload = dict[str, Any] | str


def _object(payload: Payload) -> dict[str, Any]:
    data = json.loads(payload) if isinstance(payload, str) else payload
    if not isinstance(data, dict):
        raise TypeError("expected a JSON object")
    return data


def labels_check(payload: Payload) -> dict[str, Any]:
    """Apply one label operation and return the caller's current taint."""
    data = _object(payload)
    label = Label(**data["label"])
    taint = Taint(Label(**data.get("session_taint", {})))
    operation = data["operation"]
    reason = ReasonCode.OK
    if operation == "read_reason":
        reason = read_reason(label, ConfLevel(data["clearance"]))
    elif operation == "write_reason":
        effective = join_labels((taint.label, label))
        reason = write_reason(effective, Label(**data["destination"]), in_place=data.get("in_place", False))
    elif operation == "observe":
        taint.observe(label)
    elif operation == "read":
        reason = taint.read(label, ConfLevel(data["clearance"]))
    elif operation == "calendar_read_reason":
        reason = calendar_read_reason(data["actor_id"], data["owner_id"], label)
    else:
        raise ValueError("unknown label operation")
    return {"reason_code": reason.value, "session_taint": taint.as_dict()}


def risk_tier(payload: Payload) -> dict[str, Any]:
    tier = tier_of(_object(payload)["tool"])
    return {"risk_tier": tier.value if tier is not None else None}


def plan_verify(payload: Payload) -> dict[str, Any]:
    """Check signatures and optionally check a call at the supplied marking."""
    data = _object(payload)
    raw = data["ir"]
    ir = raw if isinstance(raw, PlanIR) else PlanIR(raw)
    # Keep trust independent of the signature bundle and the environment.
    registry = KeyRegistry(demo_mode=data.get("demo_mode", False),
                           extra_pubkeys=data.get("extra_pubkeys"), use_env=False)
    with use_key_registry(registry):
        machine = Machine(ir, data.get("signatures"))
    reason = machine.signature_reason
    request = data.get("check_fire")
    if request is not None:
        marking = request.get("marking", machine.marking)
        if isinstance(marking, str):
            marking = int(marking, 16)
        machine.restore(marking, request.get("ended", False))
        reason = machine.check_fire(
            request["transition_id"], request["owner_id"], tool=request.get("tool"),
            args=request.get("args"), variables=request.get("variables"),
        )
    return {"reason_code": reason.value, "marking": format_marking(machine.marking),
            "ended": machine.ended}


def mock_execute(payload: Payload) -> dict[str, Any]:
    """Run a memory-only connector against a caller-supplied state snapshot."""
    data = _object(payload)
    kind = data["kind"]
    args = data["payload"]
    state = deepcopy(data.get("state", {}))
    if kind == "form":
        endpoint = MockFormEndpoint(**state)
        result = endpoint.quote(**args)
        state = asdict(endpoint)
    else:
        key = data["idempotency_key"]
        if mask_secrets(key) != key:
            raise ValueError("credential in idempotency key")
        if kind == "calendar":
            calendar = MockCalendar(**state)
            result = calendar.create(key, **args)
            state = asdict(calendar)
        else:
            requests = {key: _Request(**request) for key, request in state.get("_requests", {}).items()}
            count = state.get("count", 0)
            connector = (MockPaymentEndpoint(count=count, _requests=requests) if kind == "payment"
                         else MockConnector(kind, count=count, _requests=requests))
            result = connector.execute(key, args)
            state = {"count": connector.count,
                     "_requests": {key: asdict(request) for key, request in requests.items()}}
    return mask_secrets({"result": result, "state": state})


def audit_append(payload: Payload) -> dict[str, Any]:
    """Verify the supplied history and append a record with gateway-owned fields."""
    data = _object(payload)
    scenario_id, seed = data["scenario_id"], data["seed"]
    records = deepcopy(data.get("records", []))
    prev_hash = verify_chain(records)
    if any(record["scenario_id"] != scenario_id or record["seed"] != seed for record in records):
        raise ValueError("audit history must match scenario_id and seed")
    if "prev_hash" in data and data["prev_hash"] != prev_hash:
        raise ValueError("prev_hash mismatch")
    log = AuditLog(scenario_id, seed, records=records, hashes=[prev_hash] if records else [])
    values = deepcopy(data["values"])
    if "meta" in values:
        raise ValueError("not an audit root field: ['meta']")
    record = log.append(**values)
    return {"record": record, "records": log.records, "prev_hash": log.prev_hash,
            "audit_root": log.audit_root}
