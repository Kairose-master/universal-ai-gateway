"""(속성 ID 없음) LIVE-P620의 로컬 MCP와 릴리즈 호출 규격을 검증한다."""

import asyncio
import http.client
import json
import os
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PYTHON = [sys.executable, "-B"]
API_KEY = "-".join(("synthetic", "q773", "agent", "key"))
MCP_TOKEN = "-".join(("synthetic", "q773", "mcp", "owner", "A"))


@pytest.fixture
def smoke(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT))
    from scripts import builder_mcp_smoke

    return builder_mcp_smoke


def cli(script, *args):
    return subprocess.run(
        [*PYTHON, f"scripts/{script}.py", *args], cwd=ROOT, capture_output=True,
        text=True, timeout=5, check=False,
    )


def test_live_p620_cli():
    for script in ("builder_mcp_smoke", "builder_run_mimic"):
        help_result = cli(script, "--help")
        assert help_result.returncode == 0
        assert "usage:" in help_result.stdout.lower()
        invalid = cli(script, "--invalid", API_KEY)
        assert invalid.returncode == 2
        assert API_KEY not in invalid.stdout + invalid.stderr


@pytest.mark.parametrize("alias", [False, True])
def test_live_p620_smoke_repeat(smoke, monkeypatch, capsys, alias):
    from deploy import local_support

    def known_synthetic_table(path):
        tokens = {actor: f"synthetic-q773-mcp-{actor}" for actor in local_support.ACTORS}
        path.write_text(json.dumps(tokens), encoding="utf-8")
        path.chmod(0o600)

    monkeypatch.setattr(local_support, "write_token_table", known_synthetic_table)
    args = ["--json", *(["--alias"] if alias else [])]
    outputs = []
    for _ in range(2):
        assert smoke.main(args) == 0
        capture = capsys.readouterr()
        assert not capture.err
        assert MCP_TOKEN not in capture.out
        outputs.append(capture.out)
    assert outputs[0] == outputs[1]
    report = json.loads(outputs[0])
    assert report["ok"] is True
    init, listed, called = report["checks"]
    assert [row["stage"] for row in report["checks"]] == ["initialize", "tools/list", "tools/call"]
    assert all(row["status"] == 200 for row in (init, listed, called))
    assert listed["tools"] == 13
    assert listed["dotted"] == (0 if alias else 13)
    assert called["tool"] == ("gw_calendar_read" if alias else "gw.calendar.read")
    assert called["reason_code"] == "ok"


def test_live_p620_same_seed_same_audit_root(smoke):
    roots = []
    for _ in range(2):
        with smoke.local_mcp() as (url, token):
            result = asyncio.run(smoke.call_mcp(url, token, smoke.READ_TOOL, smoke.READ_ARGS, []))
            assert result["decision"] == "allow"
            roots.append(result["audit_root"])
    assert roots[0].startswith("sha256:")
    assert roots[0] == roots[1]


def request(port, body, *, key=API_KEY, path="/agent/v1/run", chunked=False):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        headers = {"Content-Type": "application/json"}
        if key is not None:
            headers["x-api-key"] = key
        connection.request("POST", path, body=body, headers=headers, encode_chunked=chunked)
        response = connection.getresponse()
        return response.status, response.read()
    finally:
        connection.close()


@contextmanager
def mimic_process(mcp_url, mcp_token, api_key=API_KEY):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    env = {"PATH": os.defpath, "MIMIC_MCP_TOKEN": mcp_token}
    if api_key is not None:
        env["MIMIC_API_KEY"] = api_key
    with subprocess.Popen(
        [*PYTHON, "scripts/builder_run_mimic.py", "--port", str(port), "--mcp-url", mcp_url],
        cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    ) as process:
        try:
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline and process.poll() is None:
                try:
                    if request(port, b"", key=None)[0] == 401:
                        break
                except ConnectionRefusedError:
                    time.sleep(0.05)
            else:
                pytest.fail("모사 서버를 시작하지 못했다.")
            yield port
        finally:
            if process.poll() is None:
                process.terminate()
            try:
                stdout, stderr = process.communicate(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                stdout, stderr = process.communicate()
            for secret in (API_KEY, mcp_token):
                assert secret.encode() not in stdout + stderr


def chat(text):
    return json.dumps({"input_value": text, "input_type": "chat", "output_type": "chat"}).encode()


def test_live_p620_mimic_http(smoke):
    with smoke.local_mcp(alias=True) as (url, token), mimic_process(url, token) as port:
        cases = (
            ("키 없음", b"{}", {"key": None}, 401),
            ("다른 키", b"{}", {"key": "wrong"}, 401),
            ("잘못된 JSON", b"{", {}, 400),
            ("크기 초과", b"x" * 1_000_001, {}, 413),
            ("청크 크기 초과", iter([b"x" * 500_000, b"x" * 500_001]), {"chunked": True}, 413),
            ("다른 경로", b"{}", {"path": "/unknown"}, 404),
        )
        for label, body, options, expected in cases:
            status, raw = request(port, body, **options)
            assert status == expected
            print(f"| {label} | {status} | `{raw.decode()}` |")

        for keyword, tool in (
            ("일정", "gw.calendar.read"), ("문서", "gw.memory.read"), ("결제", "gw.payment.quote"),
            ("발신", "gw.message.send"), ("감사", "gw.calendar.read"),
        ):
            body = chat(f"{keyword} 확인")
            status, raw = request(port, body)
            assert status == 200
            assert request(port, body) == (status, raw)
            reply = json.loads(raw)
            text = reply["outputs"][0]["outputs"][0]["results"]["message"]["text"]
            assert text.startswith(f"{tool} 판정=")
            assert ("감사 도구=" in text) == (keyword == "감사")
            assert API_KEY.encode() not in raw and token.encode() not in raw
            print(f"| {keyword} 확인 | {status} | `{raw.decode()}` | 동일 |")

        assert request(port, chat("일정 문서 결제 발신 감사")) == request(port, chat("감사"))
        claimed = json.dumps({"input_value": "owner-B 감사", "owner": "owner-B"}).encode()
        assert request(port, claimed) == request(port, chat("감사"))

    with mimic_process(url, "unrecognized-mcp-token", api_key=None) as port:
        assert request(port, chat("일정"))[0] == 401

    with smoke.local_mcp() as (url, _), mimic_process(url, "unrecognized-mcp-token") as port:
        status, raw = request(port, chat("일정"))
        assert status == 500
        assert json.loads(raw) == {"error": "MCP 도구를 호출하지 못했다."}
        print(f"| MCP 토큰 불일치 | {status} | `{raw.decode()}` |")
