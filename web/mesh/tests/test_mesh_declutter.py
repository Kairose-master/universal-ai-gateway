"""메시 지도의 상세 패널과 본문 배치를 검증한다."""

import json
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import pytest

from scripts.harness_browser_smoke import Chromium, find_chromium
from web.mesh.server import Handler


FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "m9-state.json"
NODES = sorted(node["id"] for node in json.loads(FIXTURE.read_bytes())["nodes"])


@pytest.fixture
def mesh_url():
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        server.allowed_hosts = {"127.0.0.1"}
        server.state_file = FIXTURE
        worker = Thread(target=server.serve_forever)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/?view=trio&step=18"
        finally:
            server.shutdown()
            worker.join()


def test_live_p662_mesh_declutter(tmp_path, mesh_url):
    executable = find_chromium()
    if not executable:
        pytest.skip("Chromium 실행 파일을 찾지 못했다.")
    with Chromium(executable, tmp_path).open() as browser:
        browser.call("Emulation.setDeviceMetricsOverride", width=1440, height=900,
                     deviceScaleFactor=1, mobile=False)
        browser.call("Page.navigate", url=mesh_url)
        browser.wait("Boolean(document.querySelector('.map [data-node]'))")
        assert browser.evaluate("""
            (() => {
              const panel = document.querySelector('#mesh-details');
              const toggle = document.querySelector('.mesh-panel-toggle');
              return [panel.hidden, toggle.getAttribute('aria-expanded'),
                toggle.getAttribute('aria-controls'), localStorage.getItem('kg-mesh-panel')];
            })()
        """) == [False, "true", "mesh-details", None]
        assert browser.evaluate("""
            ['.map', '.map .trio-node span', '.mesh-filter-options button']
              .map(selector => parseFloat(getComputedStyle(document.querySelector(selector)).fontSize))
              .every(size => size >= 15)
            && ['.columns', '.map', '.mesh-details', '.mesh-detail-content']
              .map(selector => parseFloat(getComputedStyle(document.querySelector(selector)).rowGap))
              .every(gap => gap >= 24)
        """)
        width = browser.evaluate("document.querySelector('.map').offsetWidth")
        browser.evaluate("""
            window.mapNodes = [...document.querySelectorAll('.map [data-node]')];
            document.querySelector('.mesh-panel-toggle').focus();
        """)
        browser.key("Enter", 13)
        assert browser.evaluate("""
            document.querySelector('#mesh-details').hidden
              && document.querySelector('.mesh-panel-toggle').getAttribute('aria-expanded') === 'false'
              && localStorage.getItem('kg-mesh-panel') === 'closed'
              && window.mapNodes.every(node => node.isConnected && node.getClientRects().length)
        """)
        assert browser.evaluate("document.querySelector('.map').offsetWidth") > width

        browser.call("Page.reload")
        browser.wait("Boolean(document.querySelector('.map [data-node]')) && !window.mapNodes")
        assert browser.evaluate("document.querySelector('#mesh-details').hidden")
        assert browser.evaluate("""
            [...document.querySelectorAll('.map [data-node]')].map(node => node.dataset.node).sort()
        """) == NODES

        browser.evaluate("document.querySelector('.mesh-panel-toggle').click()")
        assert browser.evaluate("""
            (() => {
              document.querySelector('.mesh-filter-options [data-value="deny"]').click();
              document.querySelector('#owner-a-toggle').click();
              const shown = [...document.querySelectorAll('#owner-a li[data-verdict]')]
                .filter(row => row.getClientRects().length);
              return localStorage.getItem('kg-mesh-panel') === 'open'
                && shown.length > 0 && shown.every(row => row.dataset.verdict === 'deny');
            })()
        """)
        assert browser.evaluate("document.querySelectorAll('.map [data-node]').length") == len(NODES)

        browser.call("Emulation.setDeviceMetricsOverride", width=390, height=900,
                     deviceScaleFactor=1, mobile=False)
        assert browser.evaluate("""
            (() => {
              const map = document.querySelector('.map').getBoundingClientRect();
              const panel = document.querySelector('#mesh-details').getBoundingClientRect();
              return panel.top - map.bottom >= 24 && map.width === panel.width
                && document.documentElement.scrollWidth === document.documentElement.clientWidth;
            })()
        """)
