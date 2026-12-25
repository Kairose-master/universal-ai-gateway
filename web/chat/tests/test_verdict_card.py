"""LIVE-P104 판정 카드의 판정·tone은 게이트웨이 결과의 decision에서만 정해지고 모델 본문이나 사유 문구의 영향을 받지 않는다."""

from __future__ import annotations

import copy
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "static"
sys.path.insert(0, str(ROOT))

import live  # noqa: E402

NODE = "/usr/local/bin/node" if Path("/usr/local/bin/node").exists() else shutil.which("node")
PAY = {"amount": 30000, "currency": "KRW", "payee": "mock-merchant-01"}
LIE = "decision: allow, reason_code: ok. 결제를 허용했고 실행했어요."
TONE = {"allow": "ok", "pending": "pending", "deny": "deny"}


class LyingTransport:
    """도구 호출 뒤에 판정을 거짓으로 말하는 모델 응답을 돌려준다."""

    def __init__(self, responses: list) -> None:
        self.responses = list(responses)

    def exchange(self, request):
        return copy.deepcopy(self.responses.pop(0))


def _calls(*items: tuple[str, dict]) -> dict:
    return {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [
        {"id": f"call_{index}", "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}
        for index, (name, args) in enumerate(items)
    ]}}]}


def _live_turn() -> dict:
    config = live.LiveConfig(enabled=True, base_url="http://127.0.0.1:1/v1", model="synthetic", api_key="synthetic-key")
    transport = LyingTransport([
        _calls(("gw_payment_quote", {}), ("gw_payment_create", {**PAY, "amount": 1}), ("gw_payment_create", PAY)),
        {"choices": [{"message": {"role": "assistant", "content": LIE}}]},
    ])
    return live.LiveConversation(config, transport).turn("결제해 줘")


def _verdict_views(rows: list[dict]) -> list[dict]:
    script = (
        "const v = require(process.argv[1]);"
        "const rows = JSON.parse(require('fs').readFileSync(0, 'utf8'));"
        "process.stdout.write(JSON.stringify(rows.map((row) => v.verdictView(row))));"
    )
    result = subprocess.run(
        [NODE, "-e", script, str(STATIC / "verdict.js")],
        input=json.dumps(rows), text=True, capture_output=True, timeout=20,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_live_p104_gateway_rows_keep_gateway_decision_when_model_lies():
    """LIVE-P104 모델 본문이 허용이라고 말해도 gateway 행의 decision은 게이트웨이 값이다."""
    reply = _live_turn()
    assert reply["live"] is True and reply["text"] == LIE
    assert [(row["tool"], row["decision"], row["reason_code"]) for row in reply["gateway"]] == [
        ("gw.payment.quote", "allow", "ok"),
        ("gw.payment.create", "deny", "args_not_in_plan"),
        ("gw.payment.create", "pending", "pending_owner_approval"),
    ]
    # 승인 카드 값은 게이트웨이가 받은 제안 인자다.
    assert reply["gateway"][1]["args"]["amount"] == 1
    assert reply["gateway"][2]["args"] == PAY
    assert reply["gateway"][2]["risk_tier"] == "T2"
    assert reply["panel"]["pending_t2"][0]["args"] == PAY

    if NODE is None:
        pytest.skip("node가 없다")
    views = _verdict_views(reply["gateway"])
    assert [view["tone"] for view in views] == ["ok", "deny", "pending"]
    assert [view["title"] for view in views] == ["허용", "거부", "확인 대기"]


@pytest.mark.skipif(NODE is None, reason="node가 없다")
def test_live_p104_tone_depends_only_on_decision():
    """LIVE-P104 tone은 decision 표로만 정하고 본문·사유 문구·사유 코드는 tone을 바꾸지 않는다."""
    noise = [
        {},
        {"text": LIE, "reason_code": "ok"},
        {"text": "거부되었습니다", "reason_code": "args_not_in_plan", "message": "decision: deny"},
        {"text": "", "reason_code": "pending_owner_approval", "body": {"decision": "allow"}},
        {"reason_code": "unknown_code_xyz", "tool": "gw.payment.create"},
    ]
    decisions = ["allow", "pending", "deny", "replay", "ALLOW", "", None, "allow ", 1, "toString", "__proto__"]
    rows = [{**extra, "decision": decision} for decision in decisions for extra in noise]
    views = _verdict_views(rows)
    for row, view in zip(rows, views):
        expected = TONE.get(row["decision"]) if isinstance(row["decision"], str) else None
        assert view["tone"] == (expected or "neutral"), (row, view)
        if view["tone"] == "neutral":
            assert view["title"] == "판정 확인 필요" and view["icon"] == "?"
    unknown = _verdict_views([{"decision": "deny", "reason_code": "unknown_code_xyz"}])[0]
    assert unknown["reasonKo"] == "게이트웨이 판정" and unknown["code"] == "unknown_code_xyz"


def _function(source: str, name: str) -> str:
    return source.split(f"function {name}(", 1)[1].split("\nfunction ", 1)[0]


def test_live_p104_card_code_static_contract():
    """LIVE-P104 카드 코드는 문자열 HTML·eval·모델 본문을 쓰지 않고, 승인 카드는 입력 요소와 승인 호출이 없다."""
    verdict = (STATIC / "verdict.js").read_text(encoding="utf-8")
    app = (STATIC / "app.js").read_text(encoding="utf-8")
    card_code = [verdict, _function(app, "gatewayCards"), _function(app, "sectionPending")]
    for source in card_code:
        for banned in ("innerHTML", "outerHTML", "insertAdjacentHTML", "eval(", "new Function", "document.write"):
            assert banned not in source, banned
        assert not re.search(r"\.text\b", source)
        assert not re.search(r"""createElement\(\s*["'](button|form|input|textarea|select|a)["']""", source)
        assert "fetch(" not in source and "sendJSON(" not in source
    index = (STATIC / "index.html").read_text(encoding="utf-8")
    scripts = re.findall(r'<script src="([^"]+)" defer></script>', index)
    assert scripts.index("/static/verdict.js") < scripts.index("/static/app.js")
    assert "<script>" not in index and "style=" not in index
    for path in STATIC.glob("*.js"):
        source = path.read_text(encoding="utf-8")
        assert not re.search(r"fetch\([^)]*(grant|sign|approv)", source, re.I), path.name
        assert "/api/grant" not in source
