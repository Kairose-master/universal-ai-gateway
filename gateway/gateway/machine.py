"""Bitmask execution for a signed plan.

The dispatcher evaluates label and approval policy before committing a task.
Silent steps are advanced explicitly by the gateway, between task calls.
"""

from collections.abc import Mapping

from .jcs import dumps
from .plan_ir import PlanIR, Transition
from .types import ReasonCode, RiskTier


def format_marking(marking: int) -> str:
    return f"0x{marking:04x}"


class Machine:
    def __init__(self, ir: PlanIR, signatures: Mapping | None = None) -> None:
        self._ir = ir
        self._signature_reason = ir.verify_signatures(signatures)
        self._marking = ir.initial_marking
        self._ended = False

    @property
    def ir(self) -> PlanIR:
        return self._ir

    @property
    def marking(self) -> int:
        return self._marking

    @property
    def ended(self) -> bool:
        return self._ended

    @property
    def signature_reason(self) -> ReasonCode:
        return self._signature_reason

    def enabled(self, transition_id: str) -> bool:
        return not self.ended and any(
            transition.node == transition_id and transition.enabled(self.marking)
            for transition in self.ir.transitions
        )

    def check_fire(
        self, transition_id: str, owner_id: str, *, tool: str | None = None,
        args: Mapping | None = None, variables: Mapping | None = None,
    ) -> ReasonCode:
        if self.signature_reason is not ReasonCode.OK:
            return self.signature_reason
        node = self.ir.nodes.get(transition_id)
        if node is None or node["kind"] == "startEvent":
            return ReasonCode.TRANSITION_NOT_IN_PLAN
        if transition_id in self.ir.silent:
            return ReasonCode.SILENT_TRANSITION_NOT_CALLABLE
        if tool is not None and node["tool"] != tool:
            return ReasonCode.TRANSITION_NOT_IN_PLAN
        if not self.enabled(transition_id):
            return ReasonCode.TRANSITION_NOT_ENABLED
        if owner_id == "orchestrator" and node["risk_tier"] in (RiskTier.T1, RiskTier.T2):
            return ReasonCode.ORCHESTRATOR_NO_EXEC
        if owner_id != "owner-" + node["role"]:
            return ReasonCode.LANE_MISMATCH
        for name, expected in node.get("args", {}).items():
            if isinstance(expected, dict) and set(expected) == {"var"}:
                var = expected["var"]
                if variables is None or var not in variables:
                    return ReasonCode.ARGS_NOT_IN_PLAN
                expected = variables[var]
            try:
                if args is None or name not in args or dumps(args[name]) != dumps(expected):
                    return ReasonCode.ARGS_NOT_IN_PLAN
            except (TypeError, ValueError):
                return ReasonCode.ARGS_NOT_IN_PLAN
        return ReasonCode.OK

    def fire(
        self, transition_id: str, owner_id: str, *, tool: str | None = None,
        args: Mapping | None = None, variables: Mapping | None = None,
    ) -> ReasonCode:
        reason = self.check_fire(transition_id, owner_id, tool=tool, args=args, variables=variables)
        if reason is ReasonCode.OK:
            transition = next(
                t for t in self.ir.transitions if t.node == transition_id and t.enabled(self.marking)
            )
            self._marking = transition.advance(self.marking)
        return reason

    def restore(self, marking: int, ended: bool) -> None:
        """fire 직전 마킹으로 되돌린다. 효과 커밋이 실패했을 때 집행점이 호출한다."""
        self._marking = marking
        self._ended = ended

    def _step(self, variables: Mapping[str, bool] | None = None) -> tuple[str, ...]:
        """Drain silent transitions using IR order and gateway-owned XOR values."""
        if self.signature_reason is not ReasonCode.OK:
            return ()
        marking, ended = self.marking, self.ended
        fired = []
        visited = set()
        while not ended:
            if marking in visited:
                raise ValueError("Silent transition cycle")
            visited.add(marking)
            transition = self._next_silent(marking, variables or {})
            if transition is None:
                break
            marking, ended = transition.advance(marking), transition.ends
            if ended and marking:
                raise ValueError("Tokens remain after end")
            fired.append(transition.node)
        self._marking, self._ended = marking, ended
        return tuple(fired)

    def _next_silent(self, marking: int, variables: Mapping[str, bool]) -> Transition | None:
        for transition in self.ir.transitions:
            if transition.node not in self.ir.silent or not transition.enabled(marking):
                continue
            if transition.condition is not None:
                value = variables.get(transition.condition)
                if type(value) is not bool:
                    raise ValueError(f"Missing boolean XOR value: {transition.condition}")
                if not value:
                    continue
            return transition
        return None


PlanMachine = Machine
