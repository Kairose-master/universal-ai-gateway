"""LIVE-P10, LIVE-P40: 보증(endorsement) 경로는 리소스 오너 본인 호출에만 열린다.

변이 재측정(r14 V-M1 수정 뒤)에서 N-E2(오너 일치 검사 제거)가 살아남았다. `_check_resolved_args`가 오너 본인에게만
`call.endorsement`를 채우므로 정상 경로에서 두 검사는 겹친다. 이 시험은 `_policy`의 검사를 직접 확인한다.
"""

import pytest

from gateway.enforce import _Call
from gateway.labels import Taint
from gateway.types import IntegLevel, ReasonCode
from tests.live.test_live_endorse import flow  # noqa: F401


def _foreign_actor_call(gw, pay):
    node = next(n for n in gw.ir.nodes.values() if n.get("tool") == "gw.payment.create")
    call = _Call(actor="owner-A", tool=pay["tool"], args=dict(pay["args"]), args_hash="sha256:" + "0" * 64,
                 idem_key="p10-guard", transition_id=node["id"], node=node)
    assert call.owner == "owner-B" and call.actor != call.owner
    return call


def test_live_p10_policy_endorsement_path_requires_resource_owner(flow, monkeypatch):  # noqa: F811
    """LIVE-P10, LIVE-P40: 리소스 오너가 아닌 호출자의 보증 레코드는 보증 경로로 판정되지 않는다."""
    _, _, start = flow
    gw, _, pay = start()
    call = _foreign_actor_call(gw, pay)
    owner_call = _Call(**{**call.__dict__, "actor": "owner-B"})
    owner_values = gw._endorsement_values(owner_call)
    assert owner_values and not isinstance(owner_values, ReasonCode)
    call.endorsement = owner_values
    call.action_hash = "sha256:" + "1" * 64
    monkeypatch.setattr(gw, "taint", lambda actor: Taint())
    assert gw.taint(call.actor).integ is IntegLevel.HIGH
    reason, cap = gw._policy(call, None, None, None)
    assert reason is ReasonCode.LOW_INTEGRITY_T2
    assert cap is None
    assert call.labels is not None and call.labels.integ is IntegLevel.LOW
