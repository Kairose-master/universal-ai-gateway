"""LIVE-P567 녹화 상황판의 입력 격리와 HTTP 계약을 확인한다."""

import json
import subprocess
import sys
from contextlib import closing
from http.client import HTTPConnection

import pytest

from web.status import server


@pytest.fixture
def state_files(tmp_path):
    states = {
        "mesh": {
            "nodes": [{"id": "gateway"}, {"id": "shared"}],
            "stale_nodes": [{"node": "shared", "failures": 2}],
            "last_response_at": "fixture-clock",
        },
        "x402": {"x402": {"transactions": [
            {"id": "1", "amount": 1200, "unit": "KRW", "stages": {"retry": {"code": 200}}},
            {"id": "2", "amount": 300, "unit": "KRW", "stages": {"retry": {"code": 402}}},
            {"id": "3", "amount": 2, "unit": "USD", "stages": {"retry": {"code": 201}}},
        ]}},
        "chat": {"scenario": "W2", "run": {"steps_auto": 1, "steps_held": 2}},
    }
    paths = {key: tmp_path / f"{key}.json" for key in states}
    for key, state in states.items():
        paths[key].write_text(json.dumps(state), encoding="utf-8")
    return paths


@pytest.fixture
def live_board(state_files):
    args = [str(server.__file__), "--port", "0"]
    for key, path in state_files.items():
        args.extend([f"--{key}", str(path)])
    with subprocess.Popen([sys.executable, *args], stdout=subprocess.PIPE, text=True) as process:
        try:
            authority = process.stdout.readline().strip().removeprefix("http://").rstrip("/")
            host, port = authority.split(":")
            assert host == "127.0.0.1"
            yield int(port), args
        finally:
            if process.poll() is None:
                process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)


def request(port, method="GET", path="/api/board", hosts=None):
    with closing(HTTPConnection("127.0.0.1", port, timeout=5)) as conn:
        conn.putrequest(method, path, skip_host=hosts is not None)
        for host in hosts or ():
            conn.putheader("Host", host)
        conn.endheaders()
        response = conn.getresponse()
        assert response.getheader("Date") is None
        return response.status, response.read()


NORMAL = {
    "mesh": {"ok": True, "responding": 1, "total": 2},
    "x402": {"ok": True, "transactions": 3, "completed": 2, "totals": {"KRW": 1200, "USD": 2}},
    "chat": {"ok": True, "scenario": "W2", "automatic": 1, "held": 2},
}
LABELS = {"mesh": "메시 노드", "x402": "x402 거래", "chat": "채팅 단계"}
MISSING = ("상태 파일이 없다.", "상태를 지정한 경로에 저장한다.")
INVALID = ("상태 파일의 형식이 올바르지 않다.", "상태를 지정한 형식의 JSON으로 다시 저장한다.")


@pytest.mark.parametrize(("missing", "invalid"), [
    pytest.param((), None, id="normal"),
    pytest.param(("mesh",), None, id="one-missing"),
    pytest.param((), "x402", id="one-invalid"),
    pytest.param(("mesh", "x402", "chat"), None, id="all-missing"),
])
def test_live_p567_board_states(live_board, state_files, missing, invalid):
    port, _ = live_board
    for key in missing:
        state_files[key].unlink()
    if invalid:
        state_files[invalid].write_text(
            '{"x402":{"transactions":[{"id":"1","amount":false,"unit":"KRW","stages":{}}]}}',
            encoding="utf-8",
        )

    expected = dict(NORMAL)
    for key in missing + ((invalid,) if invalid else ()):
        reason, action = INVALID if key == invalid else MISSING
        expected[key] = {
            "ok": False,
            "reason": f"{LABELS[key]} {reason}",
            "action": f"{LABELS[key]} {action}",
        }

    status, body = request(port)
    assert status == 200
    assert request(port) == (status, body)
    assert json.loads(body) == expected
    assert b"fixture-clock" not in body

    status, body = request(port, path="/")
    assert status == 200
    assert request(port, path="/") == (status, body)
    page = body.decode("utf-8")
    for key, card in expected.items():
        if not card["ok"]:
            assert f'<section class="issue" aria-labelledby="{key}">' in page
            assert f'<p>{card["reason"]}</p><p>{card["action"]}</p>' in page
        else:
            assert f'<section class="ready" aria-labelledby="{key}">' in page
    for key, value in (("mesh", "1 / 2개"), ("x402", "1,200 KRW · 2 USD"), ("chat", "<dd>W2</dd>")):
        if expected[key]["ok"]:
            assert value in page


def test_live_p567_http_contract(live_board):
    port, _ = live_board
    for host in ("LOCALHOST", "127.0.0.1:12345"):
        assert request(port, hosts=[host])[0] == 200
    for method in ("HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "TRACE", "CONNECT", "OTHER"):
        assert request(port, method=method)[0] == 501
    for hosts in ([], ["localhost", "localhost"], ["localhost:bad"], ["example.invalid"]):
        assert request(port, hosts=hosts) == (400, b'{"error":"invalid_host"}')
        assert request(port, method="POST", hosts=hosts)[0] == 400
    assert request(port, path="/missing")[0] == 404


def test_live_p567_check_returns_zero(live_board):
    port, args = live_board
    run = subprocess.run(
        [sys.executable, *args, "--port", str(port), "--check"],
        capture_output=True, timeout=10,
    )
    assert run.returncode == 0
    assert run.stderr == b""
    _, page = request(port, path="/")
    _, board = request(port)
    assert run.stdout == f"GET / 200 {len(page)}\nGET /api/board 200 {len(board)}\n".encode()


def test_live_p567_check_returns_one(monkeypatch, state_files, tmp_path, capsys):
    args = ["server.py", "--check"]
    for key, path in state_files.items():
        args.extend([f"--{key}", str(path)])
    monkeypatch.setattr(sys, "argv", args)
    monkeypatch.setattr(server, "INDEX", tmp_path / "absent.html")

    assert server.main() == 1
    error_size = len("화면 파일을 읽을 수 없다.".encode())
    first, second = capsys.readouterr().out.splitlines()
    assert first == f"GET / 500 {error_size}"
    assert second.startswith("GET /api/board 200 ")
    assert int(second.split()[-1]) > 0
