import hashlib
import importlib.util
import json
import subprocess
import sys
from contextlib import closing
from http.client import HTTPConnection
from pathlib import Path
from threading import Thread
from xml.etree import ElementTree

import pytest

VIEW = Path(__file__).resolve().parents[1]
SCENARIO = VIEW.parents[1] / "gateway/scripts/scenario_b3_copurchase.py"
SPEC = importlib.util.spec_from_file_location("x402view_server", VIEW / "server.py")
server = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(server)


def request(port, host):
    with closing(HTTPConnection("127.0.0.1", port, timeout=5)) as connection:
        connection.request("GET", "/", headers={"Host": host})
        response = connection.getresponse()
        return response.status, response.read()


def run_scenario():
    command = [sys.executable, str(SCENARIO), "--seed", "42", "--payment", "x402", "--json"]
    return json.loads(subprocess.check_output(command, timeout=60))


@pytest.fixture
def recording_view(tmp_path, monkeypatch):
    monkeypatch.delenv("X402VIEW_ALLOWED_HOSTS", raising=False)
    result = run_scenario()

    required = "synthetic-payment-required-header"
    signature = "synthetic-payment-signature-header"
    response = "synthetic-payment-response-header"
    key = hashlib.sha256(b"synthetic-key").hexdigest()
    result["x402"]["headers"] = {
        "payment-required": required,
        "payment-signature": signature,
        "payment-response": response,
    }
    result["x402"]["keys"] = {"public_key_hex": key}
    result_file = tmp_path / "result.json"
    result_file.write_text(json.dumps(result), encoding="utf-8")

    with server.Server(0, result_file) as httpd:
        worker = Thread(target=httpd.serve_forever)
        worker.start()
        try:
            status, page = request(httpd.server_port, "localhost")
            blocked_status, blocked = request(httpd.server_port, "outside.example")
        finally:
            httpd.shutdown()
            worker.join()

    return status, page, blocked_status, blocked, (required, signature, response, key)


def test_live_p450_p451_p361_p362_recording_view(recording_view):
    """LIVE-P450, LIVE-P451."""
    status, page, blocked_status, blocked, _ = recording_view
    assert status == 200
    assert blocked_status == 400
    assert blocked == server.INVALID_HOST_BODY

    html = page.decode()
    assert "모의 결제, 테스트넷 이름만 사용" in html


def test_live_p361_recording_view(recording_view):
    """LIVE-P361."""
    _, page, _, blocked, values = recording_view
    for value in values:
        assert value.encode() not in page + blocked
        digest = hashlib.sha256(value.encode()).hexdigest()[:8]
        assert f"{len(value)}바이트 · SHA-256 {digest}".encode() in page

    html = page.decode()
    assert "40,126,000 USDC" in html
    positions = [
        html.index(label) for label in
        ("첫 요청", "HTTP 402", "전원 서명 · 완료", "붙인 재요청", "HTTP 200")
    ]
    assert positions == sorted(positions)


def test_live_p362_recording_audit_root():
    """LIVE-P362."""
    result = run_scenario()
    repeat = run_scenario()
    assert result["audit_root"].startswith("sha256:")
    assert result["audit_root"] == repeat["audit_root"]


@pytest.mark.parametrize("network", [None, "eip155:84532"])
def test_live_p521_summary_cards(tmp_path, network):
    """LIVE-P521."""
    result = {
        "scenario": "B3",
        "pass": True,
        "plan": {"currency": "KRW", "payee": "mock-merchant-01", "total": 7654},
        "payment_amount": 7654,
        "steps": [
            {"step_id": "b3.submit"},
            {"step_id": "b3.confirm_A", "decision": "allow"},
            {"step_id": "b3.confirm_B", "decision": "allow"},
            {"step_id": "b3.confirm_C", "decision": "allow"},
            {"step_id": "b3.release"},
            {"step_id": "b3.payment"},
        ],
        "x402": {
            "payment_required": 1,
            "headers_built": 1,
            "status": 200,
            "payment_response": True,
            "verify": 1,
            "settle": 1,
        },
    }
    if network is not None:
        result["x402"]["network"] = network
    result_file = tmp_path / "result.json"
    result_file.write_text(json.dumps(result), encoding="utf-8")

    page = server.render(result_file)
    assert page == server.render(result_file)

    html = page.decode("utf-8")
    _, opening, contents = html.partition('<nav class="summary"')
    assert opening
    nav = ElementTree.fromstring(opening + contents.split("</nav>", 1)[0] + "</nav>")
    cards = nav.findall("a")
    assert len(cards) == 4
    step_ids = [step["step_id"] for step in result["steps"]]
    payment_step = step_ids.index("b3.payment") + 1
    signing_step = step_ids.index("b3.confirm_C") + 1
    expected = (
        ("challenge", "402 요구", 402, payment_step),
        ("signature", "서명", "미기록", signing_step),
        ("retry", "재요청", "미기록", payment_step),
        ("response", "응답", result["x402"]["status"], payment_step),
    )
    for card, (target, title, status, step) in zip(cards, expected, strict=True):
        assert card.get("href") == f"#{target}"
        assert f'<li id="{target}">' in html
        assert card.findtext("h2") == title
        assert [node.text for node in card.findall("dl/dd")] == [
            f'{result["payment_amount"]:,} {result["plan"]["currency"]}',
            result["x402"].get("network", "미기록"),
            str(status),
            str(step),
        ]


@pytest.mark.parametrize("step_count", [7, 8, 12])
def test_live_p530_recording_layout(tmp_path, monkeypatch, step_count):
    """LIVE-P530."""
    monkeypatch.delenv("X402VIEW_ALLOWED_HOSTS", raising=False)
    step_ids = [f"step-{number}" for number in range(1, step_count + 1)]
    step_ids[0] = "step-<1>"
    result = {
        "scenario": "B3",
        "pass": True,
        "plan": {"currency": "KRW", "payee": "mock-merchant-01", "total": 7654},
        "payment_amount": 7654,
        "steps": [{"step_id": step_id} for step_id in step_ids],
        "x402": {
            "payment_required": 1,
            "headers_built": 1,
            "status": 200,
            "payment_response": True,
            "verify": 1,
            "settle": 1,
        },
    }
    result_file = tmp_path / "result.json"
    result_file.write_text(json.dumps(result), encoding="utf-8")

    pages = []
    for _ in range(2):
        with server.Server(0, result_file) as httpd:
            worker = Thread(target=httpd.serve_forever)
            worker.start()
            try:
                with closing(HTTPConnection("127.0.0.1", httpd.server_port, timeout=5)) as conn:
                    conn.request("GET", "/?layout=rec")
                    response = conn.getresponse()
                    assert response.status == 200
                    pages.append(response.read())
                    for path in ("/", "/index.html"):
                        conn.request("GET", f"{path}?layout=rec")
                        response = conn.getresponse()
                        assert response.status == 200
                        assert response.read() == pages[-1]
                        for query in ("layout=x", "x=1", "layout=rec&x=1", "layout=%72ec", ""):
                            conn.request("GET", f"{path}?{query}")
                            response = conn.getresponse()
                            assert response.status == 404
                            assert response.read() == b"Request rejected"
            finally:
                httpd.shutdown()
                worker.join()

    assert pages[0] == pages[1]
    html = pages[0].decode("utf-8")
    assert '<main class="rec">' in html
    _, opening, contents = html.partition('<ol class="audit"')
    audit = ElementTree.fromstring(opening + contents.split("</ol>", 1)[0] + "</ol>")
    hidden = max(0, len(step_ids) - 7)
    visible = step_ids[:6] + step_ids[-1:] if hidden else step_ids
    items = audit.findall("li[@value]")
    assert [item.findtext("code") for item in items] == visible
    assert [int(item.get("value")) for item in items] == [
        step_ids.index(step_id) + 1 for step_id in visible
    ]
    markers = audit.findall('li[@class="omitted"]')
    assert [marker.text for marker in markers] == ([f"+{hidden}단계"] if hidden else [])
    if hidden:
        assert audit[-2] is markers[0]
