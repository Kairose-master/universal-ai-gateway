import csv
import hashlib
import io
import json
from collections import Counter
from http.client import HTTPConnection
from threading import Thread
from xml.etree import ElementTree

import pytest

from .test_host_network import recording  # noqa: F401
from .test_receipt_timeline import transaction
from .test_view import server


def fetch(port, path="/export.csv", method="GET", host="LOCALHOST:8768"):
    connection = HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        connection.request(method, path, headers={"Host": host})
        response = connection.getresponse()
        return response.status, dict(response.getheaders()), response.read()
    finally:
        connection.close()


@pytest.mark.parametrize("count", [0, 1, 5, 20])
def test_live_p561_filter_export(recording, tmp_path, monkeypatch, count):
    """LIVE-P561."""
    monkeypatch.delenv("X402VIEW_ALLOWED_HOSTS", raising=False)
    entries = [transaction(i) for i in range(count, 0, -1)]
    expected_results = ["success"] * count
    if count == 5:
        del entries[0]["stages"]["proof"]
        del entries[0]["stages"]["retry"]
        del entries[1]["stages"]["request"]
        entries[2].update(id='mock,"3"', unit='K,"RW"')
        expected_results[:2] = ["challenge-only", "missing"]
    recording["x402"]["transactions"] = entries
    result = tmp_path / "result.json"
    result.write_text(json.dumps(recording), encoding="utf-8")

    bodies = []
    for run in range(2):
        with server.Server(0, result) as httpd:
            worker = Thread(target=httpd.serve_forever)
            worker.start()
            try:
                status, headers, body = fetch(httpd.server_port)
                assert status == 200
                assert headers["Content-Type"] == "text/csv; charset=utf-8"
                assert headers["Content-Disposition"] == 'attachment; filename="export.csv"'
                bodies.append(body)
                if run == 0:
                    status, _, page = fetch(httpd.server_port, "/")
                    assert status == 200
                    assert fetch(httpd.server_port, method="POST")[::2] == (
                        501, b"Request rejected",
                    )
                    assert fetch(httpd.server_port, method="HEAD")[::2] == (501, b"")
                    assert fetch(httpd.server_port, host="outside.example")[::2] == (
                        400, b'{"error":"invalid_host"}',
                    )
            finally:
                httpd.shutdown()
                worker.join()
    assert bodies[0] == bodies[1]
    heading, *rows = list(csv.reader(io.StringIO(bodies[0].decode("utf-8"), newline="")))
    assert heading == ["transaction_id", "stage_count", "amount", "unit", "result"]
    expected_order = sorted(zip(entries, expected_results), key=lambda pair: pair[0]["id"])
    assert rows == [
        [entry["id"], str(len(entry["stages"])), str(entry["amount"]), entry["unit"], outcome]
        for entry, outcome in expected_order
    ]
    if count == 5:
        assert b'"mock,""3"""' in bodies[0]
        assert b'"K,""RW"""' in bodies[0]

    start = '<section class="transactions"'
    markup = page.decode().split(start, 1)[1].split("</main>", 1)[0]
    section = ElementTree.fromstring(start + markup)
    for control, values in (
        ("transaction-filter", ["all", "success", "challenge-only", "missing"]),
        ("transaction-sort", ["record", "id", "amount-asc", "amount-desc"]),
    ):
        assert section.find(f".//label[@for='{control}']") is not None
        assert [option.get("value") for option in section.findall(f".//select[@id='{control}']/option")] == values
    assert section.find("a[@href='/export.csv']") is not None
    assert [article.get("data-result") for article in section.findall("article")] == expected_results
    assert section.findtext(".//span[@id='transaction-count']") == f"전체 {len(rows)}건"
    csv_totals = Counter()
    for _, _, amount, unit, _ in rows:
        csv_totals[unit] += int(amount)
    screen_totals = {}
    for total in section.findall(".//span[@class='transaction-total']"):
        amount, unit = total.text.split(" ", 1)
        screen_totals[unit] = int(amount.replace(",", ""))
    assert screen_totals == dict(csv_totals)
    print(f"{count}건 · CSV {len(bodies[0])}바이트 · SHA-256 {hashlib.sha256(bodies[0]).hexdigest()}"
          f" · 화면 및 CSV 합계 {screen_totals}")
