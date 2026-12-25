"""enforce가 enforce_types의 호출 자료형과 순수 변환을 같은 객체로 다시 내보낸다."""

from __future__ import annotations

from gateway import enforce, enforce_types, live, portable
from gateway.types import ReasonCode, RiskTier, risk_tier_of


def test_enforce_reexports_same_objects():
    """SEC-N2-P01, S1-P15, LIVE-P13 경로의 이름이 정의 모듈과 같은 객체다."""
    assert enforce.AuthenticationError is enforce_types.AuthenticationError
    assert enforce.Outcome is enforce_types.Outcome
    assert enforce._Call is enforce_types._Call
    assert enforce.tier_of is enforce_types.tier_of
    assert enforce.owner_of_role is enforce_types.owner_of_role
    assert live.Outcome is enforce.Outcome
    assert live._Call is enforce._Call
    assert live.owner_of_role is enforce.owner_of_role
    assert live.Gateway is enforce.Gateway
    assert portable.tier_of is enforce.tier_of


def test_outcome_defaults_and_verdict_strings():
    """Outcome 기본 필드와 판정 문자열이 유지된다."""
    first = enforce.Outcome(ReasonCode.OK, None)
    second = enforce.Outcome(ReasonCode.OK, None)
    first.data["k"] = 1
    first.record["k"] = 1
    first.followups.append(second)
    assert second.data == {}
    assert second.record == {}
    assert second.followups == []
    assert first.marking is None
    assert first.verdict == {"decision": "allow", "reason_code": "ok"}
    denied = enforce.Outcome(ReasonCode.LANE_MISMATCH, "0x0001")
    assert denied.marking == "0x0001"
    assert denied.verdict == {"decision": "deny", "reason_code": ReasonCode.LANE_MISMATCH.value}


def test_call_defaults_lane_and_owner():
    """_Call 기본 필드, 레인, 오너 정규화가 유지된다."""
    call = enforce._Call("owner-A", "gw.browser.act", {}, "h", "k")
    assert call.transition_id is None
    assert call.node is None
    assert call.action_hash is None
    assert call.labels is None
    assert call.approval_action_hash is None
    assert call.approver_id is None
    assert call.declass_rule_id is None
    assert call.endorsement is None
    assert call.endorsement_source is None
    assert call.external_attempt_taint is None
    assert call.lane is None
    assert call.owner == "owner-A"
    lane = enforce._Call("owner-A", "t", {}, "h", "k", node={"role": "B"})
    assert lane.lane == "B"
    assert lane.owner == "owner-B"
    already = enforce._Call("owner-A", "t", {}, "h", "k", node={"role": "owner-C"})
    assert already.owner == "owner-C"
    gateway_lane = enforce._Call("owner-A", "t", {}, "h", "k", node={"role": "Gateway"})
    assert gateway_lane.owner is None
    assert issubclass(enforce.AuthenticationError, Exception)


def test_tier_of_and_owner_of_role(monkeypatch):
    """브라우저 등급 고정과 레인 오너 정규화 결과가 유지된다."""
    assert enforce.tier_of(None) is None
    assert enforce.tier_of("gw.browser.act") is RiskTier.T0
    assert enforce.tier_of("gw.calendar.read") is risk_tier_of("gw.calendar.read")
    assert enforce.owner_of_role(None) is None
    assert enforce.owner_of_role("Gateway") is None
    assert enforce.owner_of_role("owner-A") == "owner-A"
    assert enforce.owner_of_role("A") == "owner-A"
    monkeypatch.setattr(enforce, "GATEWAY_LANE", "special")
    assert enforce.owner_of_role("special") is None
    assert enforce.owner_of_role("Gateway") == "owner-Gateway"
