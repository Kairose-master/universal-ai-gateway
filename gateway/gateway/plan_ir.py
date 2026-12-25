"""Validated gateway profile of bf-ir/0.1 and its compiled token transitions."""

from collections.abc import Iterable, Mapping
from copy import deepcopy
from dataclasses import dataclass
import json
from pathlib import Path
from types import MappingProxyType
from typing import Any

from .crypto import public_key_hex, sha256, verify
from .jcs import dumps
from .types import ReasonCode, RiskTier, risk_tier_of

TASKS = {"userTask", "serviceTask"}
GATEWAYS = {"xorSplit", "andSplit", "andJoin"}
KINDS = TASKS | GATEWAYS | {"startEvent", "endEvent"}
VAR_TYPES = {"bool", "uint256", "int256", "address", "bytes32"}


def _unique(rows: list[dict], key: str) -> dict[str, dict]:
    if not isinstance(rows, list):
        raise ValueError(f"Expected a list for {key}")
    indexed = {row[key]: row for row in rows}
    if len(indexed) != len(rows) or any(not isinstance(k, str) or not k for k in indexed):
        raise ValueError(f"Invalid or duplicate {key}")
    return indexed


def _read_json(path: str | Path) -> dict:
    def unique_object(pairs: list[tuple[str, Any]]) -> dict:
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("Duplicate JSON property")
        return result

    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def _out(node: dict) -> list[str]:
    if node["kind"] == "xorSplit":
        return [branch["flow"] for branch in node["branches"]] + [node["default"]]
    return node.get("out", [])


def _validate(raw: dict, *, allow_external: bool = False) -> None:
    if raw["version"] != "bf-ir/0.1" or not raw["process"]["id"]:
        raise ValueError("Expected bf-ir/0.1 and a process ID")
    nodes = _unique(raw["nodes"], "id")
    flows = _unique(raw["flows"], "id")
    roles = _unique(raw["roles"], "key")
    variables = _unique(raw["variables"], "name")
    if len(flows) > 256 or nodes.keys() & flows.keys():
        raise ValueError("Too many flows or overlapping IDs")
    bits = [flow["bit"] for flow in flows.values()]
    if any(type(bit) is not int or not 0 <= bit < 256 for bit in bits) or len(set(bits)) != len(bits):
        raise ValueError("Invalid or duplicate flow bit")
    if any(var["type"] not in VAR_TYPES for var in variables.values()):
        raise ValueError("Unsupported variable type")
    if any(flow["from"] not in nodes or flow["to"] not in nodes for flow in flows.values()):
        raise ValueError("Unknown flow endpoint")
    kinds = [node["kind"] for node in nodes.values()]
    if kinds.count("startEvent") != 1 or "endEvent" not in kinds:
        raise ValueError("Expected one start and at least one end")
    silent = raw["silent"]
    expected_silent = set()
    task_ids = set()
    for node_id, node in nodes.items():
        kind = node["kind"]
        incoming, outgoing = node.get("in", []), _out(node)
        for ids, endpoint in ((incoming, "to"), (outgoing, "from")):
            expected = {flow_id for flow_id, flow in flows.items() if flow[endpoint] == node_id}
            if not isinstance(ids, list) or len(ids) != len(expected) or set(ids) != expected:
                raise ValueError(f"Inconsistent flows for {node_id}")
        arity = len(incoming), len(outgoing)
        if kind not in KINDS:
            raise ValueError(f"Unknown node kind: {kind}")
        if kind in TASKS:
            task_id = node["taskId"]
            role, tool = node["role"], node.get("tool")
            if arity != (1, 1) or role not in roles or "timer" in node:
                raise ValueError(f"Invalid task structure: {node_id}")
            if type(task_id) is not int or task_id < 1 or task_id in task_ids:
                raise ValueError(f"Invalid or duplicate taskId: {node_id}")
            task_ids.add(task_id)
            if any(inp["variable"] not in variables for inp in node.get("inputs", [])):
                raise ValueError(f"Undeclared input variable: {node_id}")
            if kind == "serviceTask":
                if role != "Gateway" or tool != "gw.calendar.intersection":
                    raise ValueError(f"Unknown gateway service: {node_id}")
                expected_silent.add(node_id)
            else:
                tier = RiskTier.T0 if tool == "gw.browser.act" else risk_tier_of(tool)
                if allow_external and isinstance(tool, str) and tool.startswith("gw.external."):
                    tier = RiskTier(node.get("risk_tier"))
                if role == "Gateway" or tier is None or node.get("risk_tier") != tier:
                    raise ValueError(f"Invalid task tool, role or risk tier: {node_id}")
            args = node.get("args", {})
            if not isinstance(args, dict):
                raise ValueError(f"Invalid argument constraints: {node_id}")
            for value in args.values():
                if isinstance(value, dict) and "var" in value:
                    if set(value) != {"var"} or value["var"] not in variables:
                        raise ValueError(f"Undeclared argument variable: {node_id}")
        elif kind == "startEvent":
            if arity != (0, 1):
                raise ValueError("Invalid start arity")
        else:
            expected_silent.add(node_id)
            if kind == "endEvent" and (not incoming or outgoing):
                raise ValueError("Invalid end arity")
            if kind == "andSplit" and (not incoming or len(outgoing) < 2):
                raise ValueError("Invalid AND split arity")
            if kind == "andJoin" and (len(incoming) < 2 or len(outgoing) != 1):
                raise ValueError("Invalid AND join arity")
            if kind == "xorSplit":
                default = flows[node["default"]]
                if not incoming or not node["branches"] or default.get("default") is not True or "cond" in default:
                    raise ValueError("XOR requires a default and conditional branches")
                for branch in node["branches"]:
                    flow = flows[branch["flow"]]
                    cond = branch["cond"]
                    if (flow.get("default") or flow.get("cond") != cond
                            or variables.get(cond, {}).get("type") != "bool"):
                        raise ValueError("XOR conditions must name declared boolean variables")
    if not isinstance(silent, list) or len(silent) != len(expected_silent) or set(silent) != expected_silent:
        raise ValueError("Invalid silent transition list")
    for flow in flows.values():
        if ("cond" in flow or "default" in flow) and nodes[flow["from"]]["kind"] != "xorSplit":
            raise ValueError("Only XOR outputs may be conditional")


@dataclass(frozen=True)
class Transition:
    node: str
    consume: int
    need_all: bool
    produce: int
    ends: bool = False
    condition: str | None = None

    def enabled(self, marking: int) -> bool:
        present = marking & self.consume
        return present == self.consume if self.need_all else bool(present)

    def advance(self, marking: int) -> int:
        if not self.enabled(marking):
            raise ValueError(f"Transition is disabled: {self.node}")
        remaining = marking & ~self.consume
        if remaining & self.produce:
            raise ValueError(f"1-safe violation at {self.node}")
        return remaining | self.produce


@dataclass(frozen=True, init=False)
class PlanIR:
    _snapshot: str
    ir_hash: str
    initial_marking: int
    transitions: tuple[Transition, ...]
    owner_lanes: tuple[str, ...]
    flow_bits: Mapping[str, int]
    silent: frozenset[str]

    def __init__(self, raw: dict, *, allow_external: bool = False) -> None:
        raw = deepcopy(raw)
        try:
            canonical = dumps(raw)
            _validate(raw, allow_external=allow_external)
        except (AttributeError, KeyError, TypeError) as exc:
            raise ValueError("Malformed bf-ir/0.1") from exc
        bits = {flow["id"]: flow["bit"] for flow in raw["flows"]}
        object.__setattr__(self, "_snapshot", json.dumps(raw, ensure_ascii=False))
        object.__setattr__(self, "ir_hash", sha256(canonical))
        object.__setattr__(self, "flow_bits", MappingProxyType(bits))
        object.__setattr__(self, "silent", frozenset(raw["silent"]))
        object.__setattr__(self, "owner_lanes", tuple(sorted(
            role["key"] for role in raw["roles"] if role["key"] != "Gateway"
        )))
        transitions = []
        for node in raw["nodes"]:
            node_id, kind = node["id"], node["kind"]
            outgoing = self.mask_of(_out(node))
            incoming = node.get("in", [])
            if kind == "startEvent":
                object.__setattr__(self, "initial_marking", outgoing)
            elif kind == "xorSplit":
                choices = [(branch["flow"], branch["cond"]) for branch in node["branches"]]
                choices.append((node["default"], None))
                transitions.extend(
                    Transition(node_id, self.mask_of(incoming), False, self.mask_of([flow]), condition=cond)
                    for flow, cond in choices
                )
            elif kind == "andJoin":
                transitions.append(Transition(node_id, self.mask_of(incoming), True, outgoing))
            else:
                transitions.extend(
                    Transition(node_id, self.mask_of([flow]), False, outgoing, kind == "endEvent")
                    for flow in incoming
                )
        object.__setattr__(self, "transitions", tuple(transitions))

    @property
    def raw(self) -> dict:
        return json.loads(self._snapshot)

    @property
    def nodes(self) -> dict[str, dict]:
        return {node["id"]: node for node in self.raw["nodes"]}

    def mask_of(self, ids: Iterable[str]) -> int:
        mask = 0
        for flow_id in ids:
            mask |= 1 << self.flow_bits[flow_id]
        return mask

    def verify_signatures(self, bundle: Mapping | None) -> ReasonCode:
        if not bundle or not bundle.get("signatures"):
            return ReasonCode.UNSIGNED_PLAN
        try:
            signatures = bundle["signatures"]
            by_lane = _unique(signatures, "lane")
            if not set(self.owner_lanes).issubset(by_lane):
                return ReasonCode.UNSIGNED_PLAN
            if set(by_lane) != set(self.owner_lanes):
                return ReasonCode.BAD_SIGNATURE
            if bundle.get("algorithm") != "Ed25519" or bundle.get("ir_hash") != self.ir_hash:
                return ReasonCode.BAD_SIGNATURE
            for lane, signature in by_lane.items():
                owner = "owner-" + lane
                public = public_key_hex(owner)
                if (signature["owner_id"] != owner or signature["public_key_hex"] != public
                        or not verify(public, self.ir_hash.encode(), signature["signature_hex"])):
                    return ReasonCode.BAD_SIGNATURE
        except (KeyError, TypeError, ValueError):
            return ReasonCode.BAD_SIGNATURE
        return ReasonCode.OK


def load_ir(source: str | Path | dict) -> PlanIR:
    return PlanIR(source if isinstance(source, dict) else _read_json(source))


def load_signatures(path: str | Path) -> dict:
    return _read_json(path)


def mask_of(ir: PlanIR, flow_ids: Iterable[str]) -> int:
    return ir.mask_of(flow_ids)


maskOf = mask_of
