import re
from pathlib import Path

import httpx
import pytest

from deploy.endpoint_check import check_endpoints


RUNBOOK = Path(__file__).resolve().parents[2] / "docs" / "builder-endpoint-runbook.md"


def documented_checks(surface):
    heading = f"### `{surface}`\n"
    _, found, section = RUNBOOK.read_text(encoding="utf-8").partition(heading)
    assert found, f"절차서에 {surface} 점검 표가 없다"
    table = section.strip().split("\n\n", 1)[0].splitlines()
    assert table[:2] == ["| 항목 | 기대 상태 및 확인 내용 |", "| --- | --- |"]

    rows = []
    for row in table[2:]:
        _, endpoint, expectation, end = row.split("|", 3)
        assert not end.strip(), row
        endpoint = re.fullmatch(r"`([A-Z]+) (/[^ `]+)`(?: \([^)]+\))?", endpoint.strip())
        status = re.match(r"[0-9]{3}(?![0-9])", expectation.strip())
        assert endpoint and status, row
        rows.append((*endpoint.groups(), int(status[0])))
    return rows


@pytest.mark.parametrize("surface", ["demo", "mcp"])
def test_live_p494_runbook_matches_checks(surface):
    def reject_request(request):
        raise httpx.ConnectError("연결 거부", request=request)

    with httpx.Client(
        base_url="http://127.0.0.1",
        transport=httpx.MockTransport(reject_request),
        trust_env=False,
    ) as client:
        checks = check_endpoints(client, surface)

    assert documented_checks(surface) == [
        (check["method"], check["path"], check["expected_status"]) for check in checks
    ]
