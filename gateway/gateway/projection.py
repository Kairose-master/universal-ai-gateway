"""모델에게 돌려줄 결과에서 세션 허가 범위 밖의 값을 걸러 낸다."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

from .labels import Label, flows_to, join_labels
from .types import ConfLevel, Decision, IntegLevel, Provenance, ReasonCode

if TYPE_CHECKING:
    from .enforce import Outcome

_STRIPPED = frozenset({
    "session_taint",
    "signature_hex",
    "private_key_hex",
    "api_key",
    "authorization",
})
_VISIBLE_DECISIONS = frozenset({Decision.ALLOW, Decision.REPLAY})


def parse_label(value: object) -> Label | None:
    if not isinstance(value, Mapping):
        return None
    conf = value.get("conf")
    if not isinstance(conf, str) or conf not in ConfLevel._value2member_map_:
        return None
    integ = value.get("integ", IntegLevel.HIGH.value)
    provenance = value.get("provenance", Provenance.GATEWAY.value)
    try:
        return Label(conf, integ, provenance)
    except (TypeError, ValueError):
        try:
            return Label(conf, integ)
        except (TypeError, ValueError):
            return None


def effective_label(data: Any, record: Mapping[str, Any] | None) -> Label:
    """결과 라벨과 세션 taint를 합친 등급. 기록이 없으면 L1_TEAM이다."""
    found: list[Label] = []
    source = record or {}
    for key in ("labels", "session_taint"):
        parsed = parse_label(source.get(key))
        if parsed is not None:
            found.append(parsed)
    if isinstance(data, Mapping):
        parsed = parse_label(data)
        if parsed is not None:
            found.append(parsed)
        # The external result and its stored chunk carry the same classification.
        if "upstream_result" in data:
            found.append(parse_label(data.get("chunk")) or Label(ConfLevel.L3_PRIVATE))
    if not found:
        return Label()
    return join_labels(found)


def project_for_clearance(value: Any, *, clearance: ConfLevel, label: Label | None = None) -> Any:
    """허가 범위로 흐르는 값만 남긴다. session_taint 키는 결과에 넣지 않는다."""
    clearance = ConfLevel(clearance)
    if label is not None and not flows_to(label, clearance):
        return _withheld()
    return _project(value, clearance)


def project_outcome(outcome: Outcome, clearance: ConfLevel) -> dict[str, Any]:
    """판정을 모델 본문으로 바꾼다. deny와 pending 본문에는 결과 값이 없다."""
    body: dict[str, Any] = outcome.verdict
    if outcome.decision not in _VISIBLE_DECISIONS:
        return body
    label = effective_label(outcome.data, outcome.record)
    if outcome.decision is Decision.REPLAY and outcome.data and not outcome.record.get("labels"):
        # The idempotency store keeps the payload without its original audit labels.
        label = Label(ConfLevel.L3_PRIVATE)
    body["result"] = project_for_clearance(
        outcome.data,
        clearance=clearance,
        label=label,
    )
    return body


def _withheld() -> dict[str, str | bool]:
    return {"withheld": True, "reason_code": ReasonCode.NO_READ_UP.value}


def _project(value: Any, clearance: ConfLevel) -> Any:
    if isinstance(value, Mapping):
        parsed = parse_label(value)
        if parsed is not None and not flows_to(parsed, clearance):
            return _withheld()
        return {
            key: _project(item, clearance)
            for key, item in value.items()
            if key not in _STRIPPED
        }
    if isinstance(value, list):
        return [_project(item, clearance) for item in value]
    if value is None or isinstance(value, (str, int, bool)):
        return value
    raise TypeError(f"unsupported result value: {type(value).__name__}")
