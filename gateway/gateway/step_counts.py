"""실행 로그에서 무승인 통과 단계와 대기·차단 단계를 집계한다."""

from .types import HELD_REASON_CODES, ReasonCode, RiskTier


def count_steps(events: list[dict]) -> tuple[int, int]:
    """도구·전이 결과를 순회해 (steps_auto, steps_held)를 반환한다."""
    steps_auto = steps_held = 0
    pending_actions = set()
    for event in events:
        tool = event.get("tool")
        transition_id = event.get("transition_id")
        if (tool or "").startswith("shared_memory_") or (
            transition_id or ""
        ).startswith("shared_memory_"):
            continue

        reason = event.get("reason_code")
        action_hash = event.get("approval_action_hash")
        if reason in HELD_REASON_CODES:
            if reason != ReasonCode.LOW_INTEGRITY_T2:
                action = action_hash
                if action is None and (transition_id or event.get("idempotency_key")):
                    action = (
                        event.get("scenario_id"), event.get("ir_hash"),
                        transition_id, tool, event.get("args_hash"),
                        event.get("idempotency_key"),
                    )
                if action is not None:
                    if action in pending_actions:
                        continue
                    pending_actions.add(action)
            steps_held += 1
            continue

        if reason != ReasonCode.OK or action_hash or event.get("approver_id"):
            continue

        tier = event.get("risk_tier")
        in_signed_plan = transition_id and event.get("ir_hash")
        has_standing_rule = event.get("declass_rule_id")
        is_intersection = tool == "gw.calendar.intersection" and transition_id
        if is_intersection or tier == RiskTier.T0 or (
            tier == RiskTier.T1 and (in_signed_plan or has_standing_rule)
        ):
            steps_auto += 1

    return steps_auto, steps_held
