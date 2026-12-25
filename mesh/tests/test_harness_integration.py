"""(속성 ID 없음) LIVE-P590의 실제 광장 단계와 응답 재현성을 확인한다."""

import json
from contextlib import contextmanager

import pytest

from mesh import harness_plaza
from mesh.scenarios import m9_plaza as m9
from sdk.assistant_adapters.plaza_attach import attach_record
from web.harness.api import RunStore, handle


def exercise_plaza(request, shared=None):
    """같은 요청 순서로 실제 API와 빌더 표면을 확인한다."""
    def get(route):
        return request("GET", "/plaza/api/" + route, b"")

    def post(route, **fields):
        return request("POST", "/plaza/api/" + route, json.dumps(fields).encode())

    initial = get("state")
    assert initial["seed"] == 42 and initial["owners"] == list(m9.OWNERS)
    assert initial["attached"] == {} and initial["next"] == 1 and not initial["done"]
    blocked = post("advance")
    assert blocked["status"] == blocked["reason"] == "blocked"
    assert not blocked["ok"] and blocked["state"] == initial and blocked["steps"] == []

    for owner, adapter in zip(m9.OWNERS, ("openai", "anthropic", "mcp"), strict=True):
        assert post("attach", owner=owner, adapter=adapter) == attach_record(owner, adapter)

    steps = []
    for number, owners in (
        (3, m9.OWNERS[:1]), (6, m9.OWNERS[1:2]), (9, m9.OWNERS[2:]),
        (13, m9.OWNERS), (15, m9.OWNERS[:2]), (18, m9.OWNERS),
    ):
        waiting = post("advance")
        steps.extend(waiting["steps"])
        assert waiting["status"] == "waiting_confirm"
        assert waiting["state"]["next"] == number
        before = shared() if shared is not None else None
        if number == 3 and before is not None:
            assert all(text not in before for text in (*m9.PROFILE_TEXTS, m9.MEETUP_TEXT))
        if number == 13 and before is not None:
            assert all(text in before for text in m9.PROFILE_TEXTS)
            assert m9.MEETUP_TEXT not in before

        for index, owner in enumerate(owners):
            state = waiting["state"]
            assert state["steps"][number - 1]["confirm_by"] == owner
            other = m9.OWNERS[(m9.OWNERS.index(owner) + 1) % len(m9.OWNERS)]
            assert post("confirm", owner=other) == {"ok": False, "reason": "not_your_confirmation"}
            assert get("state") == state
            if shared is not None:
                assert shared() == before

            waiting = post("confirm", owner=owner)
            assert waiting["ok"] is True
            if index < len(owners) - 1:
                assert waiting["status"] == "waiting_confirm" and waiting["steps"] == []
                if shared is not None:
                    assert shared() == before
            else:
                assert [step["n"] for step in waiting["steps"]] == [number]
                steps.extend(waiting["steps"])
                if number == 13 and shared is not None:
                    assert m9.MEETUP_TEXT in shared()

    trailing = post("advance")
    assert trailing["ok"] is True and [step["n"] for step in trailing["steps"]] == [19]
    steps.extend(trailing["steps"])
    assert get("state")["done"] is True
    assert [(s["n"], s["decision"], s["reason_code"], s["http"]) for s in steps] == [
        (spec[0], *spec[7:10]) for spec in harness_plaza._steps(3)
    ]
    assert steps[12]["signed_by"] == list(m9.OWNERS)
    assert steps[13]["texts_seen"] == [m9.MEETUP_TEXT]
    assert all(steps[number - 1]["shared_unchanged"] for number in (15, 17, 18))
    audit = get("audit")
    assert audit["summary"]["links"] > 0
    assert len(audit["rows"]) == audit["summary"]["rows"] > 0
    fields = {"n", "node", "seq", "actor", "op", "decision", "reason", "hash8", "peer8"}
    assert all(row.keys() == fields for row in audit["rows"])
    return audit, initial


def reset_plaza(request, initial):
    assert request("POST", "/plaza/api/reset", b"") == initial
    assert request("GET", "/plaza/api/state", b"") == initial
    assert request("GET", "/plaza/api/audit", b"")["rows"] == []


def assert_no_private_text(body):
    assert not any(text.encode() in body for text in m9.PRIVATE_TEXTS.values())


AUDIT_REASON = "공개 감사 검증기가 private-C 체인을 읽지 않아 gateway#12 교차 참조를 해석하지 못한다."


@contextmanager
def strict_xfail(subtests, pytestconfig, reason):
    # 알려진 단언만 xfail로 집계하고 통과하면 XPASS로 실패시킨다.
    with subtests.test(msg=reason):
        try:
            yield
        except AssertionError:
            if pytestconfig.getoption("runxfail"):
                raise
            pytest.xfail(reason)
        else:
            if not pytestconfig.getoption("runxfail"):
                pytest.fail(f"XPASS(strict=True) {reason}")


def test_live_p590_harness_integration(tmp_path, subtests, pytestconfig):
    transcripts = []
    roots = []
    reset_stopped = []
    for name in ("first", "second"):
        store = RunStore(tmp_path / name)
        run = store._run
        directory = run.audit_dir()
        shared_store = directory / m9.NODE_DIRS["shared"] / "store.json"
        transcript = []

        def request(method, path, body):
            response = handle(method, path, body, store)
            status, headers, data = response
            assert status == 200
            assert int(headers["Content-Length"]) == len(data)
            assert_no_private_text(data)
            transcript.append(response)
            return json.loads(data)

        def shared():
            if not shared_store.exists():
                return ""
            data = shared_store.read_bytes()
            assert_no_private_text(data)
            return data.decode()

        try:
            audit, initial = exercise_plaza(request, shared)
            checked = m9.verify_nodes(directory)
            assert checked["ok"], checked["errors"]
            assert all(node["records"] > 0 for node in checked["nodes"].values())
            roots.append({name: node["audit_root"] for name, node in checked["nodes"].items()})
            signatures = [
                json.loads(path.read_bytes())["approval_sig"].encode()
                for path in (directory / "work").glob("*approval-*.json")
            ]
            assert len(signatures) == 11
            audit_bytes = transcript[-1][2]
            assert not any(signature in audit_bytes for signature in signatures)
            reset_plaza(request, initial)
            reset_stopped.append(all(process.poll() is not None for process in run._nodes.processes.values()))
            transcripts.append(transcript)
        finally:
            run.close()
            store._run.close()

    assert transcripts[0] == transcripts[1]
    assert roots[0] == roots[1]
    assert audit["summary"]["ok"] is True
    assert all(reset_stopped)
