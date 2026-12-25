import json
import re
import subprocess
import sys
from threading import Thread

import pytest

from .test_view import SCENARIO, request, run_scenario, server


@pytest.mark.parametrize(
    ("version", "network"),
    [(2, "mock:test"), (1, "eip155:84532"), (2, "eip155:84532")],
)
def test_live_p733_summary_network(tmp_path, monkeypatch, version, network):
    """LIVE-P733."""
    monkeypatch.delenv("X402VIEW_ALLOWED_HOSTS", raising=False)
    result_file = tmp_path / "b3.json"
    result_file.write_bytes(subprocess.check_output(
        [sys.executable, str(SCENARIO), "--seed", "42", "--payment", "x402", "--json",
         "--x402-version", str(version), "--x402-network", network],
        timeout=60,
        start_new_session=True,
    ))
    result = json.loads(result_file.read_bytes())
    assert result["pass"] is True
    assert result["x402"]["network"] == network

    httpd = server.Server(0, result_file)
    with httpd:
        worker = Thread(target=httpd.serve_forever)
        worker.start()
        try:
            status, body = request(httpd.server_port, "localhost")
        finally:
            httpd.shutdown()
            worker.join()

    assert status == 200
    page = body.decode()
    cards = re.findall(r"<dt>네트워크</dt><dd>([^<]+)</dd>", page)
    flow = re.findall(r"네트워크 <code>([^<]+)</code>", page)
    assert cards == [network, network, network, network]
    assert flow == [network, network]


def test_live_p733_same_seed_audit_root():
    """LIVE-P733."""
    first = run_scenario()
    repeat = run_scenario()
    assert first["pass"] is repeat["pass"] is True
    assert first["audit_root"].startswith("sha256:")
    assert first["audit_root"] == repeat["audit_root"]
    assert first["x402"]["network"] == repeat["x402"]["network"] == "mock:test"
