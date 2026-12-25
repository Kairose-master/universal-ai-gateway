"""(속성 ID 없음) LIVE-P608의 HTML 변환 계약을 확인한다."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "harness_audit_report.py"
PRIVATE_TEXT = "개인 일정 원문"
SIGNATURE = "fixture-owner-signature"
EXPORT = {
    "seed": 42,
    "state": {"done": True, "private_text": PRIVATE_TEXT, "signature": SIGNATURE},
    "audit": {
        "summary": {
            "ok": False,
            "nodes": {"private-A": "0123456789abcdef"},
            "links": 0,
            "rows": 1,
        },
        "rows": [{
            "n": 1,
            "node": "private-A",
            "seq": 1,
            "actor": "owner-A",
            "op": "write",
            "decision": "deny",
            "reason": '<script> & "확인"',
            "hash8": "01234567",
            "peer8": None,
            "private_text": PRIVATE_TEXT,
            "signature": SIGNATURE,
        }],
    },
}


@pytest.fixture
def source(tmp_path):
    path = tmp_path / "export.json"
    path.write_text(json.dumps(EXPORT, ensure_ascii=False), encoding="utf-8")
    return path


def convert(source, output):
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--in", str(source), "--out", str(output)],
        capture_output=True, text=True, encoding="utf-8",
    )


def test_live_p608_static_public_report(source, tmp_path):
    first = tmp_path / "first.html"
    second = tmp_path / "second.html"
    for output in (first, second):
        result = convert(source, output)
        assert result.returncode == 0, result.stderr

    assert first.read_bytes() == second.read_bytes()
    html = first.read_text(encoding="utf-8")
    assert "&lt;script&gt; &amp; &quot;확인&quot;" in html
    assert "<script" not in html.lower()
    assert "http" not in html.lower()
    assert PRIVATE_TEXT not in html
    assert SIGNATURE not in html
    assert str(tmp_path) not in html
    assert "<dt>체인 검증</dt><dd>fail</dd>" in html
    assert "<dt>교차 연결</dt><dd>0</dd>" in html
    assert "<code>0123456789abcdef</code>" in html
    columns = ("n", "node", "seq", "actor", "op", "decision", "reason", "hash8", "peer8")
    assert "".join(f'<th scope="col">{name}</th>' for name in columns) in html


def test_live_p608_refuses_existing_output(source, tmp_path):
    output = tmp_path / "existing.html"
    output.write_bytes(b"keep")
    result = convert(source, output)
    assert result.returncode == 2
    assert "출력 파일이 이미 있다." in result.stderr
    assert output.read_bytes() == b"keep"


@pytest.mark.parametrize("invalid", [None, "{", "{}", '{"seed":true,"state":{},"audit":{}}'])
def test_live_p608_invalid_input(tmp_path, invalid):
    source = tmp_path / "invalid.json"
    if invalid is not None:
        source.write_text(invalid, encoding="utf-8")
    output = tmp_path / "report.html"
    result = convert(source, output)
    assert result.returncode == 2
    reason, action = result.stderr.splitlines()
    assert reason.endswith(".")
    assert action == "/plaza/api/export에서 받은 UTF-8 JSON 파일을 지정한다."
    assert not output.exists()
