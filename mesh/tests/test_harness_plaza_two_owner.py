"""LIVE-P593 광장 구성별 실행 판정과 감사 기록을 확인한다."""

import hashlib
import json

import pytest

from mesh.harness_audit import rows, summary
from mesh.harness_plaza import HarnessPlazaRun, _auto
from mesh.scenarios import m9_plaza as m9


def test_live_p593_two_owner_steps_and_decisions(tmp_path):
    run = HarnessPlazaRun(tmp_path, owners=2)
    try:
        initial = run.state()
        assert initial["owners"] == ["owner-A", "owner-B"]
        unknown = {"ok": False, "reason": "unknown_owner"}
        assert run.attach("owner-C", "mcp") == run.confirm("owner-C") == unknown
        assert run.state() == initial
        assert run.advance()["reason"] == "blocked"
        result = _auto(run)
        assert result["ok"]
        state, steps = result["state"], result["steps"]
        assert list(state["attached"]) == state["owners"] == initial["owners"]
        assert [step["n"] for step in steps] == [1, 2, 3, 4, 5, 6, 10, 11, 13, 14, 15, 16, 17, 18, 19]
        assert [step["n"] for step in state["steps"]] == [step["n"] for step in steps]
        assert all(step["status"] == "done" and step["confirm_by"] is None for step in state["steps"])
        by_number = {step["n"]: step for step in steps}
        assert by_number[13]["signed_by"] == state["owners"]
        assert by_number[15]["approvals"] == ["owner-A"]
        assert by_number[14]["texts_seen"] == [m9.MEETUP_TEXT]
        assert all(by_number[n]["shared_unchanged"] for n in (15, 17, 18))
        audit_rows = rows(tmp_path)
        audit = summary(tmp_path)
        assert audit["ok"] and audit["links"] == result["audit"]["links"] == 13
        assert set(audit["nodes"]) == {row["node"] for row in audit_rows} == set(m9.NODE_ORDER[:-1])
        assert audit["rows"] == len(audit_rows)
        output = json.dumps([result, audit_rows, audit], ensure_ascii=False)
        assert all(private not in output for private in m9.PRIVATE_TEXTS.values())
    finally:
        run.close()


@pytest.fixture(scope="module")
def three_owner_run(tmp_path_factory):
    directory = tmp_path_factory.mktemp("three-owner")
    run = HarnessPlazaRun(directory)
    try:
        result = _auto(run)
    finally:
        run.close()
    return directory, result


def test_live_p593_three_owner_bytes(three_owner_run):
    directory, result = three_owner_run
    assert result["ok"]
    payload = (json.dumps(result, ensure_ascii=False, sort_keys=True) + "\n").encode()
    assert hashlib.sha256(payload).hexdigest() == "c2256daefc4b3849ec18c41004c5ec7ccda20005e28dace1ea1f6ca929ff4486"
    audit = {"rows": rows(directory), "summary": summary(directory)}
    payload = (json.dumps(audit, ensure_ascii=False) + "\n").encode()
    assert hashlib.sha256(payload).hexdigest() == "88ae4fb776a9a6880296d91e7c03b2801a672e0dbca818784503f95dfb0ee86f"


def test_live_p593_three_owner_public_audit(three_owner_run):
    directory, _ = three_owner_run
    assert summary(directory)["ok"]
