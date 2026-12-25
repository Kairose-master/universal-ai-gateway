"""UI-P01, UI-P02: 화면은 허용 목록의 필드만 그린다. 변이 재측정(r14 V-M1 수정 뒤)에서 살아남은
N-U61b·N-U61e·N-U61g를 직접 검증한다."""

from __future__ import annotations

from pathlib import Path

import pytest

from gateway.demo_views import plan_view
from gateway.ui_audit import render_audit_timeline
from gateway.ui_review import render_plan_summary, render_plan_view
from gateway.ui_session import render_session_status
from tests.ui_api_data import responses

EXAMPLE = Path(__file__).resolve().parents[1] / "docs/examples/live-quote-pay-notify.json"
PROBE = "L3_PROBE_VALUE_7f3a"


def _example_ir() -> dict:
    import json

    return json.loads(EXAMPLE.read_text("utf-8"))


@pytest.mark.parametrize("run_id", ["run\u202e1", "run\u200b1", "r\u0435n-1", "run\n1"])
def test_ui_p02_plan_summary_rejects_unsafe_run_id(run_id):
    """UI-P02: 계획 서명 화면은 run_id에도 인쇄 가능 ASCII 규칙을 적용한다(N-U61b)."""
    with pytest.raises(ValueError, match="printable ASCII"):
        render_plan_summary(_example_ir(), run_id=run_id)


def test_ui_p02_plan_summary_accepts_printable_run_id():
    """UI-P02: 대조군. 인쇄 가능 ASCII run_id는 화면에 그대로 나온다."""
    page = render_plan_summary(_example_ir(), run_id="run-ok-1")
    assert "run-ok-1" in page


@pytest.mark.parametrize("field", ["scenario", "source", "process"])
def test_ui_p02_plan_view_rejects_unsafe_text(field):
    """UI-P02: 공식 plan_view 렌더도 표시 필드의 비ASCII·제어 문자를 거부한다(N-U61b)."""
    data = plan_view(None)
    data[field] = "x\u202ey"
    with pytest.raises(ValueError, match="printable ASCII"):
        render_plan_view(data)


def test_ui_p01_session_chunk_shows_content_hash_not_body():
    """UI-P01: 공용 청크 행은 content_hash만 보이고 body가 있어도 화면에 나오지 않는다(N-U61e)."""
    scenario = responses()["S2"]
    chunks = scenario["state"]["memory"]["shared"]
    assert chunks and chunks[0].get("content_hash")
    digest = chunks[0]["content_hash"]
    chunks[0]["body"] = PROBE
    html = render_session_status(scenario, scenario_name="S2")
    assert PROBE not in html
    assert digest[:16] in html


def test_ui_p01_audit_raw_fields_use_the_nine_key_allowlist():
    """UI-P01: 감사 타임라인의 '원본 필드 전체'는 trace.records[] 9개 키만 그린다(N-U61g)."""
    scenario = responses()["S2"]
    record = scenario["trace"]["records"][1]
    record["secret_probe"] = PROBE
    record["args"] = {"note": PROBE}
    html = render_audit_timeline(scenario, scenario_name="S2")
    assert PROBE not in html
    assert "secret_probe" not in html


def test_ui_p01_demo_run_rejects_unknown_scenario_before_request():
    """UI-P01: 화면용 demo_run은 허용 목록 밖 시나리오를 요청 전에 ValueError로 거부한다(N-U61n)."""
    import asyncio

    from gateway import ui_api
    from gateway.api import create_app

    app = create_app(warmup=False)
    for scenario in ("S9", "", "S1; S2", "../S1"):
        with pytest.raises(ValueError, match="unknown scenario"):
            asyncio.run(ui_api.demo_run(app, scenario))


def test_ui_p03_approval_pending_constants_hold_amount_and_currency_only():
    """UI-P03: 승인 대기 블록의 constants는 견적 판정의 amount·currency만 가져온다(N-U61o)."""
    from gateway.ui_api import approval_pending

    response = responses()["S3"]
    quote = next(v["actual"] for v in response["verdicts"] if "amount" in v["actual"])
    quote["secret_probe"] = PROBE
    pending = approval_pending(response)
    assert set(pending["constants"]) <= {"amount", "currency"}
    assert "amount" in pending["constants"]
    assert PROBE not in repr(pending)
