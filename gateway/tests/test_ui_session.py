"""세션·레이블 상태 화면(ui_session.render_session_status) 속성 테스트. 입력은 `/demo/run` 응답이다."""

from __future__ import annotations

import copy
import re
from pathlib import Path

import pytest

from gateway.ui_session import render_session_status
from tests.ui_api_data import responses

MODULE = Path(__file__).resolve().parents[1] / "gateway" / "ui_session.py"


@pytest.fixture(scope="module")
def scenarios() -> dict:
    return responses()


def test_ui_p01_session_display_only(scenarios: dict) -> None:
    """UI-P01: 세 시나리오와 빈 상태 모두 스크립트·외부 URL·이미지·폼·버튼이 없다."""
    pages = [render_session_status(scenarios[name], scenario_name=name, nav=True) for name in ("S1", "S2", "S3")]
    pages.append(render_session_status(None))
    for html in pages:
        lowered = html.lower()
        for tag in ("<script", "<img", "<form", "<button", "<input", "<iframe"):
            assert tag not in lowered
        assert not re.search(r'(?:href|src|action)\s*=\s*"\s*https?://', lowered)
        assert not re.search(r"<[^>]+\son\w+\s*=", lowered)


def test_ui_p02_session_escapes_tool_and_reason(scenarios: dict) -> None:
    """UI-P02: 도구 이름과 reason의 `<script>`·U+202E가 이스케이프 표기로 보인다."""
    data = copy.deepcopy(scenarios["S1"])
    data["trace"]["records"][15]["tool"] = "<script>alert(1)</script>"
    data["trace"]["records"][16]["reason"] = "held\u202e"
    html = render_session_status(data, scenario_name="S1\u202e")
    assert "<script" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "\u202e" not in html
    assert '<span class="ctl">\\u202e</span>' in html


def test_ui_p03_session_root_first_and_no_hashing(scenarios: dict) -> None:
    """UI-P03: audit_root가 감사 루트 블록 첫 줄에 그대로 있고, 모듈에 해시 계산 코드가 없다."""
    for name in ("S1", "S2", "S3"):
        data = scenarios[name]
        html = render_session_status(data, scenario_name=name)
        block = html.split('<dl class="roots">')[1].split("</dl>")[0]
        assert block.startswith('<div class="root-line primary"><dt>audit_root</dt>')
        assert f'<code class="root-hash">{data["audit_root"]}</code>' in block
        assert "secondary" not in block
    flow = copy.deepcopy(scenarios["S3"])
    flow["flow_audit_root"] = "sha256:" + "ab" * 32
    block = render_session_status(flow).split('<dl class="roots">')[1].split("</dl>")[0]
    assert block.index(flow["audit_root"]) < block.index(flow["flow_audit_root"])
    assert '<div class="root-line secondary"><dt>결제 흐름 루트</dt>' in block
    source = MODULE.read_text("utf-8")
    for banned in ("hashlib", "hash_json", "chain_hash", "action_hash", "sha256(", "import os", "datetime", "random",
                   "demo-data", "ui_demo", 'get("session_taint")', 'get("owner_id")', 'r.get("decision")',
                   'rec.get("decision")', 'r.get("reason_code")', 'rec.get("reason_code")'):
        assert banned not in source


def test_ui_p04_session_api_fields(scenarios: dict) -> None:
    """UI-P04: `/demo/run` 필드 이름(verdict·reason, actual.decision·reason_code)으로 그린다."""
    s1 = render_session_status(scenarios["S1"], scenario_name="S1")
    assert "<code>held_pending_declassification</code>" in s1
    assert "판정 8단계 중 8단계가 기대값과 같다." in s1
    calls = s1.split('id="calls-h"')[1]
    seqs = [int(m) for m in re.findall(r'<tr(?: class="moved")?><th scope="row">(\d+)</th>', calls)]
    assert seqs == [r["seq"] for r in scenarios["S1"]["trace"]["records"]]
    assert "session_taint와 호출별 labels는 /demo/run 응답에 없어" in s1
    kpis = s1.split('<div class="kpis"')[1].split('<section class="card verdict"')[0]
    assert kpis.count('class="kpi"') == 4 and scenarios["S1"]["audit_root"] not in kpis

    s2 = render_session_status(scenarios["S2"], scenario_name="S2")
    assert "<code>transition_not_in_plan</code>" in s2
    assert "<code>gw.memory.quarantine</code>" in s2 and "<code>gw.memory.revoke</code>" in s2
    assert "REVOKED" in s2

    s3 = render_session_status(scenarios["S3"], scenario_name="S3")
    steps = s3.split('id="steps-h"')[1].split("</section>")[0]
    assert steps.count('<tr><th scope="row">') == 9 and "기대와 다름" not in steps
    assert "<code>idempotent_replay</code>" in s3

    for empty in (None, {"trace": {"records": []}}):
        html = render_session_status(empty)
        assert "호출 기록이 없다" in html and 'class="empty"' in html


def test_ui_p05_session_same_input_same_bytes(scenarios: dict) -> None:
    """UI-P05: 같은 입력은 같은 바이트를 낸다. 입력 dict를 바꾸지 않는다."""
    for name in ("S1", "S2", "S3"):
        before = copy.deepcopy(scenarios[name])
        first = render_session_status(scenarios[name], scenario_name=name, nav=True)
        second = render_session_status(copy.deepcopy(scenarios[name]), scenario_name=name, nav=True)
        assert first.encode("utf-8") == second.encode("utf-8")
        assert scenarios[name] == before
