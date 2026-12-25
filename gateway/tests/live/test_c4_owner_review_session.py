"""C4 조건 C2: 분리 IR의 쓰기 T2 대기 블록이 읽기 세션 무결성을 오너 검토 화면까지 전달한다(LIVE-P61).

대기 블록 캐비엇(live.py `_pend`)은 test_c4_session_split 이 본다. 이 파일은 그 값이 MCP 대기 블록
(`mcp_tools._pending_block`)과 `owner_approve.review_t2`의 검토 줄에 실리는지 본다.
"""

import pytest

from adapters.mcp_tools import dispatch
from gateway.types import ReasonCode as R

from .test_generic_path_p0 import (
    LIVE_OWNER_PUBKEYS,  # noqa: F401 - tests/live/conftest.py 의 _live_env 가 이 모듈 상수를 읽는다
    PAY,
    _gw,
    _ir,
    _signed_load,
    _tok,
    live_p,
)
from .test_live_endorse import review_t2

SPLIT_IR = "live-split-quote-pay.json"
QUOTE_ARGS = {"url": "mock://merchant/quote"}
READ_LINES = ["읽기 세션 무결성: LOW", "읽기 세션 노드: QUOTE"]


@live_p("LIVE-P61")
@pytest.mark.parametrize("split", [True, False], ids=["split", "single"])
def test_p61_owner_review_shows_read_session_integrity(split):
    ir = _ir(SPLIT_IR)
    next(node for node in ir["nodes"] if node["id"] == "PAY")["args"] = dict(PAY)
    if not split:
        for node in ir["nodes"]:
            node.pop("session", None)
    gw = _gw()
    assert _signed_load(gw, ir) == R.OK.value
    quote = dispatch(gw, _tok(), "gw.browser.act", {"transition_id": "QUOTE", "args": QUOTE_ARGS})
    assert quote["reason_code"] == R.OK.value

    call = {"tool": "gw.payment.create", "transition_id": "PAY", "args": dict(PAY), "idempotency_key": "k-pay"}
    result = dispatch(gw, _tok(), call["tool"], {key: value for key, value in call.items() if key != "tool"})
    if not split:
        # 세션 없는 IR은 기존 판정(저무결성 T2 승인 불가)을 유지한다.
        assert result["reason_code"] == R.LOW_INTEGRITY_T2.value
        assert "pending" not in result
        return
    assert result["reason_code"] == R.PENDING_OWNER_APPROVAL.value
    pending = result["pending"]
    assert (pending["read_session_integ"], pending["read_session_nodes"]) == ("LOW", ["QUOTE"])

    lines = review_t2(pending, ir, call=call)["endorsement_lines"]
    assert [line for line in lines if line.startswith("읽기 세션")] == READ_LINES
    assert gw.connectors.payment.count == 0
