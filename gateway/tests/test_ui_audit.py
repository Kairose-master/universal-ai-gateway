"""감사 타임라인 화면 속성."""

from __future__ import annotations

import ast
import copy
import re
from pathlib import Path

from gateway.ui_audit import render_audit_timeline
from tests.ui_api_data import responses


def _scenario(name: str) -> dict:
    """`POST /demo/run` 응답 본문."""
    return responses()[name]


def test_ui_p01_audit_display_only():
    """UI-P01: 감사 타임라인에 스크립트·외부 URL·폼·버튼·입력이 없다."""
    html = render_audit_timeline(_scenario("S1"), scenario_name="S1", nav=True).lower()
    for token in ("<script", "<form", "<button", "<input", "<img", "<iframe", "http://", "https://"):
        assert token not in html
    assert " src=" not in html


def test_ui_p02_audit_escapes_tool_and_reason():
    """UI-P02: tool·reason_code의 스크립트와 U+202E를 이스케이프해 드러낸다."""
    scenario = _scenario("S2")
    scenario["trace"]["records"][1]["tool"] = "gw.memory.read<script>alert(1)</script>"
    scenario["trace"]["records"][1]["reason"] = "bad\u202ereason"
    html = render_audit_timeline(scenario, scenario_name="S\u202e2")
    assert "<script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert '<span class="ctl">\\u202e</span>' in html
    assert "bad" in html and "reason" in html


def test_ui_p03_audit_hashes_and_root_check():
    """UI-P03: record_hash는 입력 그대로이고, 마지막 record_hash와 audit_root를 문자열로 대조한다."""
    source = Path(render_audit_timeline.__code__.co_filename).read_text(encoding="utf-8")
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all(alias.name != "hashlib" for alias in node.names)
        if isinstance(node, ast.ImportFrom):
            imported = {alias.name for alias in node.names}
            assert imported.isdisjoint({"hash_json", "chain_hash", "action_hash", "GENESIS_PREV", "hashlib", "AUDIT_FIELDS"})
    assert 'get("prev_hash")' not in source and 'get("decision")' not in source.replace('actual.get("decision")', "")
    scenario = _scenario("S1")
    records = scenario["trace"]["records"]
    html = render_audit_timeline(scenario, scenario_name="S1")
    for record in records:
        assert record["record_hash"] in html
    assert html.count("시작 기록") == 1
    assert html.count("seq 순서 일치") == len(records) - 2
    assert html.count("record_hash가 audit_root와 같다") == 1
    block = html.split('<dl class="roots">')[1].split("</dl>")[0]
    assert block.startswith('<div class="root-line primary"><dt>audit_root</dt>')
    assert f'<code class="root-hash">{scenario["audit_root"]}</code>' in block
    broken = _scenario("S1")
    broken["audit_root"] = "sha256:" + ("cd" * 32)
    broken_html = render_audit_timeline(broken, scenario_name="S1")
    assert broken_html.count("seq 순서 또는 audit_root가 맞지 않는다") == 1
    assert '<span class="badge s-ok">통과</span>' in html.split('aria-labelledby="distribution-title"')[0]
    assert '<span class="badge s-deny">실패</span>' in broken_html.split('aria-labelledby="distribution-title"')[0]


def test_ui_p04_audit_s3_badges_order_and_empty():
    """UI-P04: S3 승인 부여·상태 배지·배열 순서와 빈 상태를 표시한다."""
    scenario = _scenario("S3")
    records = scenario["trace"]["records"]
    html = render_audit_timeline(scenario, scenario_name="S3", nav=True)
    assert html.count("gw.approval.grant") >= 2
    assert "owner-A" in html
    for badge in ("s-ok", "s-pending", "s-deny", "s-replay"):
        assert f'class="badge {badge}"' in html
    assert ">11</strong>" in html
    assert 'aria-current="page"' in html
    for key in ("allow", "pending", "deny", "replay"):
        assert f'<span class="sym d-{key}" aria-hidden="true"></span>' in html
    assert html.count('<span class="avatar sm ok" aria-hidden="true">OW</span><strong>owner-A</strong>') == 2
    assert html.count('class="record-note"') == 3
    assert html.count('<summary>기록 내용</summary>') == len(records)
    seqs = re.findall(r'<span class="record-seq">(.*?)</span>', html)
    assert seqs == [str(record["seq"]) for record in records]
    assert scenario["trace"]["ir_hash"].removeprefix("sha256:")[:10] in html
    for value in (None, {}, {"trace": {"records": []}}, {"trace": {"records": [None]}}):
        empty = render_audit_timeline(value)
        assert "기록 0건, 루트는 제네시스 값" in empty
        assert 'class="record-list"' not in empty
        assert 'class="empty"' in empty


def test_ui_p05_audit_same_bytes():
    """UI-P05: 같은 감사 입력은 같은 바이트를 만든다."""
    scenario = _scenario("S3")
    kwargs = {"scenario_name": "S3", "nav": True}
    assert render_audit_timeline(scenario, **kwargs) == render_audit_timeline(scenario, **kwargs)
    again = _scenario("S2")
    assert render_audit_timeline(again, scenario_name="S2") == render_audit_timeline(again, scenario_name="S2")
    untouched = _scenario("S1")
    snapshot = copy.deepcopy(untouched)
    render_audit_timeline(untouched, scenario_name="S1", nav=False)
    assert untouched == snapshot
