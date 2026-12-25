from gateway.policy import evaluate
from gateway.types import ReasonCode, direct_access_reason


def test_live_p22_direct_access_normalizes_with_lower():
    assert direct_access_reason("HTTP.get") is ReasonCode.NO_DIRECT_HTTP
    assert direct_access_reason("ſocket.connect") is None
    assert direct_access_reason("ｆetch.get") is None


def test_live_p22_policy_rejects_direct_access():
    assert evaluate("Fetch.get", in_plan=True, actor_id="owner-A",
                    owner_id="owner-A") is ReasonCode.NO_DIRECT_HTTP
