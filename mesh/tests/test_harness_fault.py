"""(속성 ID 없음) LIVE-P612 노드 종료 뒤 하네스 응답을 확인한다."""

from __future__ import annotations

import json
import os
import signal
from pathlib import Path

import pytest

from mesh.scenarios import m9_plaza as m9
from web.harness.api import RunStore, handle

ADAPTERS = ("openai", "anthropic", "mcp")
NODES = {"private-A", "gateway", "shared", "private-B", "private-C"}
CSP = (
    "default-src 'self'; object-src 'none'; base-uri 'none'; "
    "frame-ancestors 'none'; form-action 'self'"
)
_PRIVATE_ADVANCE = (
    "private-B 종료 뒤 POST /plaza/api/advance가 RuntimeError"
    " 'M9 4단계 노드 요청 실패'를 handle 밖으로 낸다."
)
_SHARED_ADVANCE = (
    "shared 종료 뒤 POST /plaza/api/advance가 RuntimeError"
    " 'M9 10단계 노드 요청 실패'를 handle 밖으로 낸다."
)
_PRIVATE_CONFIRM = (
    "private-A 종료 뒤 POST /plaza/api/confirm이 RuntimeError"
    " 'M9 3단계 노드 요청 실패'를 handle 밖으로 낸다."
)


def _invoke(store, method, path, body=b""):
    try:
        status, headers, data = handle(method, path, body, store)
    except BaseException as exc:
        return {"raised": type(exc).__name__, "message": str(exc)}
    return {"status": status, "headers": dict(headers), "body": data, "payload": json.loads(data)}


def _kill_owned(store, node):
    """이 시험이 띄운 mesh.node 자식의 PID만 종료한다."""
    processes = store._run._nodes.processes
    proc = processes[node]
    pid = proc.pid
    if pid <= 0 or proc.poll() is not None:
        raise AssertionError(f"{node} 프로세스가 실행 중이 아니다.")
    status = Path(f"/proc/{pid}/status").read_text(encoding="utf-8")
    ppid = int(next(line.split()[1] for line in status.splitlines() if line.startswith("PPid:")))
    command = Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ").decode()
    root = str(store._run.audit_dir())
    if ppid != os.getpid() or "mesh.node" not in command or root not in command:
        raise AssertionError(f"pid {pid} 종료를 거부한다.")
    before = {name: item.poll() for name, item in processes.items()}
    os.kill(pid, signal.SIGKILL)
    waited = proc.wait(timeout=5)
    return {"node": node, "pid": pid, "wait": waited, "before": before}


def _attach_all(store):
    for owner, adapter in zip(m9.OWNERS, ADAPTERS, strict=True):
        result = _invoke(
            store, "POST", "/plaza/api/attach",
            json.dumps({"owner": owner, "adapter": adapter}).encode(),
        )
        if result.get("status") != 200:
            raise AssertionError(result.get("status"))


def _require_advance(result, label):
    if "raised" in result or result["status"] != 200 or result["payload"].get("ok") is not True:
        raise AssertionError(label)
    return result


def _boot(store):
    initial = _invoke(store, "GET", "/plaza/api/state")
    _attach_all(store)
    _require_advance(_invoke(store, "POST", "/plaza/api/advance"), "boot")
    return initial["payload"]


def _confirm(store, owner):
    return _invoke(store, "POST", "/plaza/api/confirm", json.dumps({"owner": owner}).encode())


def _reach_step4(store):
    result = _confirm(store, "owner-A")
    _require_advance(result, "confirm-A")
    return result


def _reach_step10(store):
    _reach_step4(store)
    _require_advance(_invoke(store, "POST", "/plaza/api/advance"), "advance-6")
    _require_advance(_confirm(store, "owner-B"), "confirm-B")
    _require_advance(_invoke(store, "POST", "/plaza/api/advance"), "advance-9")
    _require_advance(_confirm(store, "owner-C"), "confirm-C")


def _roots(store):
    checked = m9.verify_nodes(store._run.audit_dir())
    return {name: info["audit_root"] for name, info in checked["nodes"].items()}


def _rearm(store):
    _attach_all(store)
    return _invoke(store, "POST", "/plaza/api/advance")


def _finish(store, initial, killed, call, recover):
    after = _invoke(store, "GET", "/plaza/api/state")
    audit = _invoke(store, "GET", "/plaza/api/audit")
    roots = _roots(store)
    reset = _invoke(store, "POST", "/plaza/api/reset", b"")
    again = _rearm(store) if recover else None
    return {
        "initial": initial,
        "killed": killed,
        "call": call,
        "after": after,
        "audit": audit,
        "roots": roots,
        "reset": reset,
        "again": again,
    }


def _run(tmp, work):
    store = RunStore(tmp)
    try:
        return work(store)
    finally:
        store._run.close()


def _wait_case(tmp, node, recover):
    def work(store):
        initial = _boot(store)
        before = _invoke(store, "GET", "/plaza/api/state")["payload"]
        killed = _kill_owned(store, node)
        state = _invoke(store, "GET", "/plaza/api/state")
        advance = _invoke(store, "POST", "/plaza/api/advance")
        row = _finish(store, initial, killed, advance, recover)
        row["before"] = before
        row["state"] = state
        row["advance"] = advance
        return row
    return _run(tmp, work)


def _step_case(tmp, node, reach, recover):
    def work(store):
        initial = _boot(store)
        reach(store)
        killed = _kill_owned(store, node)
        advance = _invoke(store, "POST", "/plaza/api/advance")
        row = _finish(store, initial, killed, advance, recover)
        row["advance"] = advance
        return row
    return _run(tmp, work)


def _confirm_case(tmp, node):
    def work(store):
        initial = _boot(store)
        killed = _kill_owned(store, node)
        confirm = _confirm(store, "owner-A")
        row = _finish(store, initial, killed, confirm, recover=False)
        row["confirm"] = confirm
        return row
    return _run(tmp, work)


def _step4_roots(tmp):
    return _step_case(tmp, "private-B", _reach_step4, recover=False)


@pytest.fixture(scope="module")
def observed(tmp_path_factory):
    root = tmp_path_factory.mktemp("fault")
    return {
        "shared_wait": _wait_case(root / "shared-wait", "shared", recover=True),
        "private_wait": _wait_case(root / "private-wait", "private-A", recover=False),
        "step4": _step_case(root / "step4", "private-B", _reach_step4, recover=True),
        "step10": _step_case(root / "step10", "shared", _reach_step10, recover=False),
        "confirm_private": _confirm_case(root / "confirm-private", "private-A"),
        "confirm_shared": _confirm_case(root / "confirm-shared", "shared"),
    }


def _assert_public(result):
    assert result["status"] == 200
    headers = result["headers"]
    assert headers["Cache-Control"] == "no-store"
    assert headers["Content-Security-Policy"] == CSP
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["Referrer-Policy"] == "no-referrer"
    assert headers["Content-Type"].startswith("application/json")
    assert int(headers["Content-Length"]) == len(result["body"])
    for text in m9.PRIVATE_TEXTS.values():
        assert text.encode() not in result["body"]


def _assert_alive(killed):
    assert killed["wait"] == -signal.SIGKILL
    assert all(value is None for value in killed["before"].values())


def _status(state, n):
    return next(step["status"] for step in state["steps"] if step["n"] == n)


def _summary(row):
    audit = row["audit"]
    _assert_public(audit)
    summary = audit["payload"]["summary"]
    assert summary["ok"] is True
    assert set(summary["nodes"]) == NODES
    assert summary["rows"] == len(audit["payload"]["rows"])
    return summary


def test_live_p612_state_while_node_dead(observed):
    """LIVE-P612: 확인 대기 중 노드를 종료해도 state는 종료 전과 같다."""
    for key in ("shared_wait", "private_wait"):
        row = observed[key]
        _assert_alive(row["killed"])
        _assert_public(row["state"])
        assert "error" not in row["state"]["payload"]
        assert row["state"]["payload"] == row["before"]
        assert row["before"]["seed"] == 42
        assert row["before"]["next"] == 3
        assert _status(row["before"], 3) == "waiting_confirm"
        assert next(step["confirm_by"] for step in row["before"]["steps"] if step["n"] == 3) == "owner-A"


def test_live_p612_advance_while_waiting(observed):
    """LIVE-P612: 확인 대기 중 advance는 200과 종료 전 상태를 반환한다."""
    for key in ("shared_wait", "private_wait"):
        row = observed[key]
        advance = row["advance"]
        _assert_public(advance)
        assert advance["payload"]["ok"] is True
        assert advance["payload"]["status"] == "waiting_confirm"
        assert advance["payload"]["steps"] == []
        assert "error" not in advance["payload"]
        assert advance["payload"]["state"] == row["before"]


def test_live_p612_audit_after_node_dead(observed):
    """LIVE-P612: 노드 종료 뒤 audit는 200과 요약 JSON을 반환한다."""
    expected = {
        "shared_wait": (4, 0),
        "private_wait": (4, 0),
        "step4": (10, 4),
        "step10": (30, 12),
        "confirm_private": (4, 0),
        "confirm_shared": (9, 2),
    }
    for key, (rows, links) in expected.items():
        summary = _summary(observed[key])
        assert (summary["rows"], summary["links"]) == (rows, links)


def test_live_p612_state_after_unreachable_call(observed):
    """LIVE-P612: 노드 요청 실패 뒤 남은 단계는 blocked이고 완료되지 않는다."""
    step4 = observed["step4"]["after"]["payload"]
    _assert_public(observed["step4"]["after"])
    assert step4["next"] == 4 and step4["done"] is False
    assert _status(step4, 4) == "blocked"
    assert [_status(step4, n) for n in (1, 2, 3)] == ["done", "done", "done"]

    step10 = observed["step10"]["after"]["payload"]
    assert step10["next"] == 10 and step10["done"] is False
    assert _status(step10, 10) == "blocked"
    assert all(_status(step10, n) == "done" for n in range(1, 10))

    denied = observed["confirm_private"]["after"]["payload"]
    assert denied["next"] == 3 and denied["done"] is False
    assert _status(denied, 3) == "blocked"
    assert [_status(denied, 1), _status(denied, 2)] == ["done", "done"]


def test_live_p612_reset_recovers(observed):
    """LIVE-P612: reset은 연결 전 상태와 같고, 다시 advance하면 단계 3 확인 대기까지 간다."""
    for row in observed.values():
        _assert_public(row["reset"])
        assert row["reset"]["payload"] == row["initial"]
        assert row["initial"]["attached"] == {}
        assert row["initial"]["next"] == 1
        assert row["initial"]["done"] is False
    for key in ("shared_wait", "step4"):
        again = observed[key]["again"]
        _assert_public(again)
        assert again["payload"]["ok"] is True
        assert again["payload"]["status"] == "waiting_confirm"
        assert again["payload"]["state"]["next"] == 3
        assert [
            (step["n"], step["decision"], step["reason_code"], step["http"])
            for step in again["payload"]["steps"]
        ] == [
            (1, "allow", "ok", [200]),
            (2, "pending", "pending_owner_approval", [202]),
        ]


def test_live_p612_confirm_shared_unreachable(observed):
    """LIVE-P612: shared 종료 뒤 주인 A 확인은 노드 판정 deny/shared_unreachable을 전달한다."""
    row = observed["confirm_shared"]
    _assert_alive(row["killed"])
    confirm = row["confirm"]
    _assert_public(confirm)
    body = confirm["payload"]
    assert body["ok"] is True
    assert body["status"] == "ready"
    assert len(body["steps"]) == 1
    step = body["steps"][0]
    assert (step["n"], step["decision"], step["reason_code"], step["http"]) == (
        3, "deny", "shared_unreachable", [502],
    )
    assert body["state"]["next"] == 4
    assert _status(body["state"], 3) == "done"
    assert _status(body["state"], 4) == "ready"
    for text in m9.PRIVATE_TEXTS.values():
        assert text not in json.dumps(step, ensure_ascii=False)


@pytest.mark.xfail(strict=True, raises=AssertionError, reason=_PRIVATE_ADVANCE)
def test_live_p612_advance_private_dead_error(observed):
    """LIVE-P612: 죽은 private 노드를 호출하는 advance는 오류 JSON을 반환한다."""
    advance = observed["step4"]["advance"]
    assert "raised" not in advance, advance
    assert advance["status"] in {400, 409, 500, 502, 503}
    assert isinstance(advance["payload"].get("error"), str) and advance["payload"]["error"]
    _assert_public(advance)
    assert _status(advance["payload"]["state"], 4) != "done"


@pytest.mark.xfail(strict=True, raises=AssertionError, reason=_SHARED_ADVANCE)
def test_live_p612_advance_shared_dead_error(observed):
    """LIVE-P612: 죽은 shared 노드를 호출하는 advance는 오류 JSON을 반환한다."""
    advance = observed["step10"]["advance"]
    assert "raised" not in advance, advance
    assert advance["status"] in {400, 409, 500, 502, 503}
    assert isinstance(advance["payload"].get("error"), str) and advance["payload"]["error"]
    _assert_public(advance)
    assert _status(advance["payload"]["state"], 10) != "done"


@pytest.mark.xfail(strict=True, raises=AssertionError, reason=_PRIVATE_CONFIRM)
def test_live_p612_confirm_private_dead_error(observed):
    """LIVE-P612: 죽은 private 노드를 호출하는 confirm은 오류 JSON을 반환한다."""
    confirm = observed["confirm_private"]["confirm"]
    assert "raised" not in confirm, confirm
    assert confirm["status"] in {400, 409, 500, 502, 503}
    assert isinstance(confirm["payload"].get("error"), str) and confirm["payload"]["error"]
    _assert_public(confirm)
    assert _status(confirm["payload"]["state"], 3) != "done"


def test_live_p612_same_seed_audit_root(tmp_path):
    """LIVE-P612: 시드 42로 같은 시점에 private-B를 종료하면 다섯 노드의 감사 루트가 같다."""
    first = _step4_roots(tmp_path / "first")
    second = _step4_roots(tmp_path / "second")
    assert first["roots"] == second["roots"]
    assert set(first["roots"]) == NODES
    assert all(
        value.startswith("sha256:") and len(value) == len("sha256:") + 64
        for value in first["roots"].values()
    )
    assert first["audit"]["payload"]["summary"]["nodes"] == second["audit"]["payload"]["summary"]["nodes"]
