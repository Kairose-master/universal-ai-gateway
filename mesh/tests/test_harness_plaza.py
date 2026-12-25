"""LIVE-P571의 주인 확인, 실제 노드 판정과 재현성을 확인한다."""

import json
import subprocess
import sys

from mesh import harness_plaza
from mesh.scenarios import m9_plaza as m9


def test_live_p571_confirmation(monkeypatch, tmp_path):
    calls = []

    class MockNodes:
        def __init__(self, directory, seed):
            calls.append(("start", directory, seed))

        def execute(self, spec):
            calls.append(("execute", spec[0]))
            return {"n": spec[0], "decision": spec[7]}

        def prepare_meetup(self, n):
            calls.append(("intent", n))

        def confirm(self, n, owner):
            calls.append(("sign", n, owner))

        def close(self):
            calls.append(("close",))

    def mock_attach(owner, adapter):
        return {"owner": owner, "adapter": adapter, "adapter_class": "MockAdapter", "attach_hash": "a" * 64}

    monkeypatch.setattr(harness_plaza, "_M9Nodes", MockNodes)
    run = harness_plaza.HarnessPlazaRun(tmp_path, attach_record=mock_attach)
    for owner in m9.OWNERS:
        previous = run.state()
        assert run.advance()["status"] == "blocked"
        assert run.state() == previous
        record = run.attach(owner, "mock")
        assert run.state()["attached"][owner] == record
    assert calls == []

    expected = {
        3: ("owner-A",), 6: ("owner-B",), 9: ("owner-C",),
        13: ("owner-A", "owner-B", "owner-C"),
        15: ("owner-A", "owner-B"),
        18: ("owner-A", "owner-B", "owner-C"),
    }
    try:
        for n, owners in expected.items():
            update = run.advance()
            assert update["status"] == "waiting_confirm"
            for owner in owners:
                previous = run.state()
                assert previous["next"] == n
                assert previous["steps"][n - 1]["confirm_by"] == owner
                wrong = next(other for other in m9.OWNERS if other != owner)
                before_calls = calls[:]
                assert run.confirm(wrong) == {"ok": False, "reason": "not_your_confirmation"}
                assert run.advance()["steps"] == []
                assert run.state() == previous
                assert calls == before_calls
                assert run.confirm(owner)["ok"]
        trailing = run.advance()
        assert [step["n"] for step in trailing["steps"]] == [19]
        assert run.state()["done"]
        assert run.state()["next"] is None
        assert run.advance()["steps"] == []
        execution = [event for event in calls if event[0] in ("execute", "sign")]
        assert execution == [
            event for spec in harness_plaza._steps(3) for event in (
                [("sign", spec[0], owner) for owner in expected.get(spec[0], ())]
                + [("execute", spec[0])]
            )
        ]
    finally:
        run.close()
        run.close()
    assert calls.count(("close",)) == 1


def test_live_p571_nodes_reproducible(tmp_path):
    outputs = []
    for name in ("first", "second"):
        directory = tmp_path / name
        payload = subprocess.check_output(
            [sys.executable, "-m", "mesh.harness_plaza", "--dir", str(directory), "--auto", "--json"],
            timeout=120,
        )
        outputs.append(payload)
        result = json.loads(payload)
        assert result["ok"]
        assert result["state"]["done"]
        assert [(row["n"], row["decision"], row["reason_code"], row["http"]) for row in result["steps"]] == [
            (spec[0], *spec[7:10]) for spec in harness_plaza._steps(3)
        ]
        assert result["steps"][12]["signed_by"] == list(m9.OWNERS)
        assert all(result["steps"][n - 1]["shared_unchanged"] for n in (15, 17, 18))
        assert result["audit"]["ok"] and result["audit"]["links"] > 0
        public_files = [
            *directory.rglob("audit.jsonl"), *(directory / "logs").glob("*.log"),
            directory / m9.NODE_DIRS["shared"] / "store.json",
        ]
        scan = payload + b"".join(path.read_bytes() for path in public_files)
        assert all(text.encode() not in scan for text in m9.PRIVATE_TEXTS.values())
    assert outputs[0] == outputs[1]
