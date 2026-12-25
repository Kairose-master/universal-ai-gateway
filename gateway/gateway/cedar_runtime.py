"""Translate gateway authorization inputs into Cedar requests."""

import json
from collections.abc import Mapping
from functools import cache
from pathlib import Path

import cedarpy

from . import policy
from .crypto import public_key_hex
from .labels import Label, flows_to, join_labels
from .types import ReasonCode, RiskTier, risk_tier_of

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "policies/schema.cedarschema"
POLICIES = ROOT / "policies/gateway.cedar"
TUPLES = ROOT / "fixtures/tuples/project-members.json"


def uid(kind, name):
    return {"type": kind, "id": name}


def entity(kind, name, attrs=None, parents=()):
    return {"uid": uid(kind, name), "attrs": attrs or {}, "parents": list(parents)}


def case_inputs(case, relations):
    project = relations["project"]
    subjects = {
        subject["id"]: entity("User", subject["id"], {"can_approve": [], "can_declassify": []},
                              [uid("Role", subject["role"])])
        for subject in relations["subjects"]
    }
    lanes = {}
    for relation in relations["tuples"]:
        subject, target = relation["subject"], relation["object"]
        user = subjects[subject]
        match relation["relation"]:
            case "member":
                if target != project:
                    raise ValueError(f"Unknown project {target}")
                user["parents"].append(uid("Project", target))
            case "lane_owner":
                if target in lanes:
                    raise ValueError(f"Duplicate ownership for lane {target}")
                lanes[target] = subject
            case "can_approve" | "can_declassify" as permission:
                if subject != target:
                    raise ValueError(f"Expected a self-bound {permission} relation for {subject}")
                user["attrs"][permission].append(uid("User", target))
            case other:
                raise ValueError(f"Unknown relation {other}")

    resource = case["resource"]
    attrs = {key: resource[key] for key in ("kind", "confidentiality", "ir_hash")}
    attrs["project"] = uid("Project", project)
    if resource["lane"] in lanes:
        attrs["lane_owner"] = uid("User", lanes[resource["lane"]])
    entities = [
        entity("Project", project),
        *subjects.values(),
        entity("Resource", resource["id"], attrs),
    ]

    context = case["context"].copy()
    for key in ("approval", "declassification"):
        if key in context:
            proof = context[key]
            context[key] = {**proof, "owner": uid("User", proof["owner"])}
    request = {
        "principal": f'User::{json.dumps(case["principal"])}',
        "action": f'Action::{json.dumps(case["action"])}',
        "resource": f'Resource::{json.dumps(resource["id"])}',
        "context": context,
    }
    return request, entities


@cache
def load_relations(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


@cache
def _artifacts(external_action=None, external_tier=None):
    policies = POLICIES.read_text(encoding="utf-8")
    schema = SCHEMA.read_text(encoding="utf-8")
    if external_action is not None:
        # Registry validation restricts action names to the external namespace.
        schema += (
            f'\naction {json.dumps(external_action)} in ["{external_tier}", "read"] '
            'appliesTo { principal: User, resource: Resource, context: RequestContext };'
        )
    validation = cedarpy.validate_policies(policies, schema)
    if not validation.validation_passed:
        raise ValueError("\n".join(map(str, validation.errors)))
    return cedarpy.PolicySet.from_str(policies), schema


def evaluate(request: dict, entities: list[dict], *, external_tool=None) -> str:
    policies, schema = (_artifacts() if external_tool is None
                        else _artifacts(external_tool.cedar_action, external_tool.tier.value))
    store = cedarpy.Entities.from_json_str(json.dumps(entities), schema)
    result = cedarpy.is_authorized(request, policies, store, schema)
    if result.diagnostics.errors:
        raise RuntimeError(f"Cedar evaluation failed: {result.diagnostics.errors}")
    return result.decision.value.lower()


def authorize(
    tool: str, *, in_plan: bool, actor_id: str, owner_id: str, ir_hash: str,
    lane: str | None = None, taint: Label = Label(), args_label: Label = Label(),
    destination: Label | None = None, in_place: bool = False,
    scenario_id: str = "", action_hash: str = "", value_hash: str | None = None,
    approval: Mapping | None = None, declassification: Mapping | None = None,
    demo_mode: bool = False, read_label: Label | None = None, external_tool=None,
) -> str:
    """Supply trusted labels and cryptographically verified proof bindings."""
    action = external_tool.cedar_action if external_tool else tool.removeprefix("gw.")
    tier = external_tool.tier if external_tool else risk_tier_of(tool)
    kind = action.partition(".")[0]
    if kind not in {"calendar", "memory", "payment", "message"}:
        kind = "plan"
    resource_label = destination or read_label or Label()
    context = {
        "in_plan": in_plan,
        "session_conf": taint.conf.value,
        "session_integrity": taint.integ.value,
        "args_conf": args_label.conf.value,
        "args_integrity": args_label.integ.value,
        "ir_hash": ir_hash,
        "action_hash": action_hash,
        "writes": destination is not None,
    }
    if destination is not None and in_place:
        context["destination_integrity"] = destination.integ.value

    effective = join_labels((taint, args_label))
    proof = {"owner": owner_id, "ir_hash": ir_hash, "action_hash": action_hash}
    if tool == "gw.declassify":
        if approval is not None and value_hash is not None and policy.declassification_reason(
            approval, actor_id=actor_id, owner_id=owner_id, scenario_id=scenario_id,
            value_hash=value_hash, action_hash=action_hash, effective_label=effective,
        ) is ReasonCode.OK:
            context["approval"] = proof
    elif tier is RiskTier.T2 and approval is not None:
        try:
            owner_public_key = public_key_hex(owner_id)
        except KeyError:
            owner_public_key = None
        if policy.approval_reason(
            approval, owner_id=owner_id, scenario_id=scenario_id, action_hash=action_hash,
            demo_mode=demo_mode, owner_public_key=owner_public_key,
        ) is ReasonCode.OK:
            context["approval"] = proof

    if (destination is not None and not flows_to(effective, destination.conf)
            and declassification is not None and value_hash is not None):
        if policy.declassification_reason(
            declassification, actor_id=actor_id, owner_id=owner_id, scenario_id=scenario_id,
            value_hash=value_hash, action_hash=action_hash, effective_label=effective,
        ) is ReasonCode.OK:
            context["declassification"] = proof

    case = {
        "principal": actor_id,
        "action": action,
        "resource": {
            "id": "request",
            "kind": kind,
            "lane": lane,
            "confidentiality": resource_label.conf.value,
            "ir_hash": ir_hash,
        },
        "context": context,
    }
    return evaluate(*case_inputs(case, load_relations(TUPLES)), **(
        {"external_tool": external_tool} if external_tool is not None else {}))
