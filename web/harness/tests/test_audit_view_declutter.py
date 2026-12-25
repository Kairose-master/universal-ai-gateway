"""LIVE-P664 브라우저에서 감사 표의 가독성, 행 보존, 해시 복사를 확인한다."""

import json

import pytest

from scripts.harness_browser_smoke import Chromium, find_chromium, run_flow, serve


def test_live_p664_audit_view_declutter(tmp_path):
    executable = find_chromium()
    if not executable:
        pytest.skip("Chromium 실행 파일이 없다.")

    with serve(tmp_path) as url, Chromium(executable, tmp_path).open() as browser:
        browser.call("Emulation.setDeviceMetricsOverride", width=1440, height=900, deviceScaleFactor=1, mobile=False)
        run_flow(browser, url)
        audit = browser.evaluate("fetch('/plaza/api/audit').then(response => response.json())", await_promise=True)
        expected_rows = sorted(audit["rows"], key=lambda row: (row["seq"], row["node"], row["n"]))
        rows = "document.querySelectorAll('.av-table tbody tr[data-av-key]')"
        browser.wait(f"{rows}.length === {len(expected_rows)}", check_alert=False)

        keys = browser.evaluate(f"Array.from({rows}, row => row.dataset.avKey)")
        assert keys == [f"{row['node']}-{row['seq']}" for row in expected_rows]
        assert browser.evaluate("getComputedStyle(document.querySelector('#audit > .table-wrap')).display") == "none"
        assert browser.evaluate("getComputedStyle(document.querySelector('.av')).rowGap") == "24px"
        assert browser.evaluate("parseFloat(getComputedStyle(document.querySelector('.av-table')).fontSize)") >= 16
        assert browser.evaluate(f"Array.from({rows}).every(row => row.getBoundingClientRect().height >= 44)")

        selector = ".av-table tr[data-av-key] td:nth-child(10) .av-copy"
        assert browser.evaluate(f"Array.from(document.querySelectorAll({json.dumps(selector)}), button => button.dataset.avCopy)") == [
            row["hash8"] for row in expected_rows
        ]
        roots = browser.evaluate("""Object.fromEntries([...document.querySelectorAll('#audit .node-roots li')]
            .map(root => [root.querySelector('.node-name').textContent, root.querySelector('.av-copy').dataset.avCopy]))""")
        assert roots == {name: value.removeprefix("sha256:") for name, value in audit["summary"]["nodes"].items()}

        labels = browser.evaluate("""Object.fromEntries([...document.querySelectorAll('.av-table .av-decision')]
            .map(badge => [badge.dataset.decision, badge.textContent]))""")
        assert labels == {"allow": "✓ 허용", "deny": "✕ 거부", "pending": "⏳ 확인 대기"}

        folded = ".av-table td:nth-child(9) details"
        assert browser.evaluate(f"document.querySelector({json.dumps(folded)}).open") is False
        browser.evaluate(f"document.querySelector({json.dumps(folded + ' summary')}).click()")
        assert browser.evaluate(f"document.querySelector({json.dumps(folded)}).open") is True
        assert browser.evaluate(f"Array.from({rows}, row => row.dataset.avKey)") == keys

        browser.call("Browser.grantPermissions", origin=url.split("/plaza/", 1)[0],
                     permissions=["clipboardReadWrite", "clipboardSanitizedWrite"])
        browser.evaluate(f"document.querySelector({json.dumps(selector)}).click()")
        browser.wait("document.querySelector('.av-copy-status').textContent === '복사했다.'", check_alert=False)
        assert browser.evaluate("navigator.clipboard.readText()", await_promise=True) == expected_rows[0]["hash8"]
        browser.evaluate("document.querySelector('#audit .node-roots .av-copy').click()")
        browser.wait("document.querySelector('.av-copy-status').textContent === '복사했다.'", check_alert=False)
        assert browser.evaluate("navigator.clipboard.readText()", await_promise=True) == roots["gateway"]
