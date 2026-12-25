"""LIVE-P61~P63 읽기·쓰기 세션 분리 계약."""

import json

import pytest

from gateway.approval import args_hash
from gateway.labels import Label
from gateway.live_plan import validate_live_ir
from gateway.plan_summary import summarize, summary_hash
from gateway.policy import action_hash
from gateway.types import ConfLevel
from gateway.types import IntegLevel, Provenance, ReasonCode as R

from . import test_live_review2 as fixtures
from .test_external_mcp import ACT, READ, load, peer, plan_for, trusted_path  # noqa: F401 - peer 고정 장치가 쓴다

from .test_generic_path_p0 import (
    LIVE_OWNER_PUBKEYS,  # noqa: F401 - tests/live/conftest.py 의 _live_env 가 이 모듈 상수를 읽는다
    PAY,
    _gw,
    _ir,
    _owner_approval,
    _pay_with_owner_approval,
    _signed_load,
    _tok,
    live_p,
)
from .test_live_endorse import (
    ENDORSE_EXAMPLE,
    _pending,
    _signed_record,
    flow,
    sign_t2,
)

SPLIT_IR = "live-split-quote-pay.json"
QUOTE_ARGS = {"url": "mock://merchant/quote"}


@live_p("LIVE-P61")
def test_p61_read_taint_stays_in_read_session():
    ir = _ir(SPLIT_IR)
    pay = next(node for node in ir["nodes"] if node["id"] == "PAY")
    pay["args"] = dict(PAY)
    gw = _gw()
    assert _signed_load(gw, ir) == R.OK.value

    quote = gw.call(_tok(), "gw.browser.act", transition_id="QUOTE", args=QUOTE_ARGS)
    assert quote.reason is R.OK
    assert gw.session_taint("owner-A", "read").integ is IntegLevel.LOW

    before_pay = len(gw.audit.records)
    assert _pay_with_owner_approval(gw).reason is R.OK
    assert gw.audit.records[before_pay]["reason_code"] == R.PENDING_OWNER_APPROVAL.value

    msg_args = {"recipient": "mock-room-A"}
    pending = gw.call(_tok(), "gw.message.send", transition_id="MSG", args=msg_args,
                      idempotency_key="k-msg")
    assert pending.reason is R.PENDING_OWNER_APPROVAL
    approval = _owner_approval(gw, pending.record["approval_action_hash"], nonce="appr-msg")
    sent = gw.call(_tok(), "gw.message.send", transition_id="MSG", args=msg_args,
                   idempotency_key="k-msg", approval=approval)
    assert sent.reason is R.OK
    assert gw.connectors.payment.count == gw.connectors.message.count == 1
    assert gw.session_taint("owner-A", "read").integ is IntegLevel.LOW
    assert gw.session_taint("owner-A", "write").integ is IntegLevel.HIGH


@live_p("LIVE-P61")
def test_p61_session_is_set_by_signed_node_only():
    gw = _gw()
    assert _signed_load(gw, _ir(SPLIT_IR)) == R.OK.value
    before = gw.marking
    injected = gw.call(_tok(), "gw.browser.act", transition_id="QUOTE",
                       args={**QUOTE_ARGS, "session": "write"})
    assert injected.reason is R.ARGS_NOT_IN_PLAN
    assert gw.marking == before

    quote = gw.call(_tok(), "gw.browser.act", transition_id="QUOTE", args=QUOTE_ARGS,
                    claims={"session": "write"})
    assert quote.reason is R.OK
    assert gw.session_taint("owner-A", "read").integ is IntegLevel.LOW
    assert gw.session_taint("owner-A", "write").integ is IntegLevel.HIGH


@live_p("LIVE-P61")
def test_p61_proposal_uses_joined_taint():
    ir = _ir(SPLIT_IR)
    gw = _gw()
    assert _signed_load(gw, ir) == R.OK.value
    assert gw.call(_tok(), "gw.browser.act", transition_id="QUOTE", args=QUOTE_ARGS).reason is R.OK

    proposal = gw.propose_plan(_tok(), ir)
    assert proposal.reason is R.OK
    assert proposal.data["integ"] == "LOW"
    assert gw.proposals[proposal.data["ir_hash"]]["integ"] == "LOW"


@live_p("LIVE-P62")
def test_p62_variable_label_survives_session_boundary(flow):
    ir, key_path, start = flow
    for node in ir["nodes"]:
        if node["kind"] == "userTask":
            node.update(role="B", session="read" if node["risk_tier"] == "T0" else "write")

    gw, invoke, pay = start()
    assert gw.session_taint("owner-B", "read").integ is IntegLevel.LOW
    pending = _pending(invoke, pay)
    assert gw.session_taint("owner-B", "write").integ is IntegLevel.HIGH
    assert gw.variable_labels["v"] == Label(integ=IntegLevel.LOW, provenance=Provenance.EXTERNAL)
    assert gw.audit.records[-1]["labels"]["integ"] == "LOW"
    assert pending["endorse"] == [
        {"arg": "amount", "var": "v", "value": 30000, "source": "01_QUOTE:EXTERNAL/LOW",
         "source_currency": "KRW"},
    ]

    stale_amount = pay["args"]["amount"] + 1
    stale_args = {**pay["args"], "amount": stale_amount}
    stale_hash = action_hash(
        pay["tool"], pay["transition_id"], gw.ir_hash, pay["idempotency_key"],
        args_hash(stale_args), stale_args,
        endorsement=[{**item, "value": stale_amount} for item in pending["endorse"]],
    )
    stale = _signed_record(pending, key_path, hash_=stale_hash)
    assert invoke(pay, approval=stale)["reason_code"] == "approval_action_hash_mismatch"
    assert gw.connectors.payment.count == 0
    approval = sign_t2(pending, ir, key_path, call=pay, nonce=stale["nonce"])
    assert invoke(pay, approval=approval)["reason_code"] == "ok"
    assert gw.connectors.payment.count == 1


@live_p("LIVE-P63")
def test_p63_ir_without_session_keeps_single_session(flow):
    ir, _, start = flow
    next(node for node in ir["nodes"] if node["id"] == "01_QUOTE")["role"] = "B"
    gw, invoke, pay = start()
    assert invoke(pay)["reason_code"] == "low_integrity_t2"
    assert gw.session_taints == {}
    assert gw.connectors.payment.count == 0


@live_p("LIVE-P63")
@pytest.mark.parametrize(("node_id", "session", "expected"), [
    (None, None, R.OK),
    ("MSG", None, R.SCHEMA_VIOLATION),
    ("PAY", "read", R.SCHEMA_VIOLATION),
    ("QUOTE", "write", R.SCHEMA_VIOLATION),
    ("QUOTE", "rw", R.SCHEMA_VIOLATION),
    ("QUOTE", 1, R.SCHEMA_VIOLATION),
    ("SERVICE", "write", R.SCHEMA_VIOLATION),
], ids=["valid", "partial", "read-t2", "write-t0", "unknown", "number", "service-task"])
def test_p63_session_key_validation(node_id, session, expected):
    ir = _ir(SPLIT_IR)
    if node_id == "SERVICE":
        end = next(node for node in ir["nodes"] if node["id"] == "end")
        service = {
            "id": "SERVICE", "kind": "serviceTask", "role": "Gateway", "taskId": 4,
            "tool": "gw.message.send", "risk_tier": "T2", "args": {"recipient": "mock-room-A"},
            "in": ["F4"], "out": ["F5"],
        }
        ir["roles"].append({"key": "Gateway"})
        ir["nodes"].insert(ir["nodes"].index(end), service)
        ir["flows"][-1]["to"] = service["id"]
        ir["flows"].append({"id": "F5", "bit": 4, "from": service["id"], "to": "end"})
        end["in"] = ["F5"]
        assert validate_live_ir(ir) is R.OK
        service["session"] = session
    elif node_id is not None:
        node = next(node for node in ir["nodes"] if node["id"] == node_id)
        if session is None:
            del node["session"]
        else:
            node["session"] = session
    assert validate_live_ir(ir) is expected


@live_p("LIVE-P63")
def test_p63_summary_shows_session():
    ir = _ir(SPLIT_IR)
    summary = summarize(ir)
    assert [row["session"] for row in summary["nodes"] if row["kind"] == "userTask"] == [
        "read", "write", "write",
    ]
    assert ["세션 read" in line for line in summary["lines"]] == [True, False, False]
    assert ["세션 write" in line for line in summary["lines"]] == [False, True, True]
    split_hash = summary_hash(ir)
    for node in ir["nodes"]:
        node.pop("session", None)
    assert split_hash != summary_hash(ir)

    for path in (ENDORSE_EXAMPLE, ENDORSE_EXAMPLE.with_name("live-quote-pay-notify.json")):
        example = json.loads(path.read_text("utf-8"))
        assert all("session" not in row for row in summarize(example)["nodes"]), path.name


@live_p("LIVE-P61")
@pytest.mark.parametrize("split", [True, False], ids=["split", "single"])
def test_p61_pending_block_records_read_session(split):
    ir = _ir(SPLIT_IR)
    next(node for node in ir["nodes"] if node["id"] == "PAY")["args"] = dict(PAY)
    if not split:
        for node in ir["nodes"]:
            node.pop("session", None)
    gw = _gw()
    assert _signed_load(gw, ir) == R.OK.value
    assert gw.call(_tok(), "gw.browser.act", transition_id="QUOTE", args=QUOTE_ARGS).reason is R.OK

    result = gw.call(_tok(), "gw.payment.create", transition_id="PAY", args=PAY, idempotency_key="k-pay")
    if split:
        assert result.reason is R.PENDING_OWNER_APPROVAL
        pending = gw.approvals.pending.get(result.record["approval_action_hash"])
        assert pending is not None
        assert pending.caveats["read_session_integ"] == "LOW"
        assert pending.caveats["read_session_nodes"] == ["QUOTE"]
    else:
        assert result.reason is R.LOW_INTEGRITY_T2
        assert len(gw.approvals.pending) == 0


@live_p("LIVE-P63")
def test_p61_unknown_session_value_denied_at_runtime(monkeypatch):
    ir = _ir(SPLIT_IR)
    next(node for node in ir["nodes"] if node["id"] == "PAY")["args"] = dict(PAY)
    gw = _gw()
    assert _signed_load(gw, ir) == R.OK.value
    assert gw.call(_tok(), "gw.browser.act", transition_id="QUOTE", args=QUOTE_ARGS).reason is R.OK
    # 노드 조회가 변경된 노드를 반환하도록 검증 우회 상황을 재현한다.
    nodes = gw.ir.nodes
    nodes["PAY"]["session"] = "admin"
    monkeypatch.setattr(type(gw.ir), "nodes", property(lambda _: nodes))

    result = gw.call(_tok(), "gw.payment.create", transition_id="PAY", args=PAY, idempotency_key="k-pay")
    assert result.reason is R.SCHEMA_VIOLATION
    assert gw.connectors.payment.count == 0
    assert gw._scope is None

    monkeypatch.setattr(gw, "_scope", ("owner-A", "read"))
    with pytest.raises(RuntimeError, match=r"^session scope leaked into call\(\)$"):
        gw.call(_tok(), "gw.payment.create", transition_id="PAY", args=PAY, idempotency_key="k-pay")


@live_p("LIVE-P61")
def test_p61_scope_restored_after_connector_exception(monkeypatch):
    ir = _ir(SPLIT_IR)
    next(node for node in ir["nodes"] if node["id"] == "PAY")["args"] = dict(PAY)
    gw = _gw()
    assert _signed_load(gw, ir) == R.OK.value
    assert gw.call(_tok(), "gw.browser.act", transition_id="QUOTE", args=QUOTE_ARGS).reason is R.OK

    def fail_payment(*args, **kwargs):
        raise RuntimeError("payment fixture failure")

    monkeypatch.setattr(gw.connectors.payment, "execute", fail_payment)
    with pytest.raises(RuntimeError, match="^payment fixture failure$"):
        _pay_with_owner_approval(gw)
    assert gw._scope is None
    assert gw.taint("owner-A").integ is IntegLevel.LOW


@live_p("LIVE-P61")
def test_p61_grant_and_scope_free_audit_use_joined_taint():
    ir = _ir(SPLIT_IR)
    next(node for node in ir["nodes"] if node["id"] == "PAY")["args"] = dict(PAY)
    gw = _gw()
    assert _signed_load(gw, ir) == R.OK.value
    assert gw.call(_tok(), "gw.browser.act", transition_id="QUOTE", args=QUOTE_ARGS).reason is R.OK

    result = gw.call(_tok(), "gw.payment.create", transition_id="PAY", args=PAY, idempotency_key="k-pay")
    assert result.reason is R.PENDING_OWNER_APPROVAL
    pending = gw.approvals.pending.get(result.record["approval_action_hash"])
    assert pending is not None
    assert gw.grant(_tok(), _owner_approval(gw, pending.action_hash)).reason is R.OK
    assert gw.audit.records[-1]["session_taint"]["integ"] == "LOW"


@live_p("LIVE-P61")
def test_p61_other_owner_read_does_not_taint_writer(flow):
    ir, key_path, start = flow
    nodes = {node["id"]: node for node in ir["nodes"]}
    nodes["01_QUOTE"]["session"] = "read"
    nodes["02_PAY"]["session"] = nodes["03_MSG"]["session"] = "write"
    nodes["02_PAY"]["args"]["amount"] = 30000

    gw, invoke, pay = start()
    pending = _pending(invoke, pay)
    assert "endorse" not in pending
    approval = sign_t2(pending, ir, key_path, call=pay)
    assert invoke(pay, approval=approval)["reason_code"] == R.OK.value
    assert gw.connectors.payment.count == 1
    assert gw.session_taint("owner-B", "write").integ is IntegLevel.HIGH
    assert gw.session_taint("owner-A", "read").integ is IntegLevel.LOW


@live_p("LIVE-P62")
def test_p62_duplicate_variable_producers_keep_last_source():
    ir = _ir(SPLIT_IR)
    quote, pay = ir["nodes"][1:3]
    ir["nodes"].insert(2, {**quote, "id": "QUOTE2", "taskId": 4, "in": ["F2"], "out": ["F5"]})
    ir["flows"][1]["to"] = "QUOTE2"
    ir["flows"].append({"id": "F5", "bit": 4, "from": "QUOTE2", "to": "PAY"})
    pay["in"] = ["F5"]
    assert validate_live_ir(ir) is R.OK
    gw = _gw()
    assert _signed_load(gw, ir) == R.OK.value

    for node_id in ("QUOTE", "QUOTE2"):
        assert gw.call(_tok(), "gw.browser.act", transition_id=node_id, args=QUOTE_ARGS).reason is R.OK
        assert gw.variable_labels["v"] == Label(integ=IntegLevel.LOW, provenance=Provenance.EXTERNAL)
        assert gw._variable_sources["v"] == node_id


@live_p("LIVE-P62")
def test_p62_confidential_ref_blocked_in_write_session(peer, monkeypatch):
    _, definitions, calls = peer
    registry = definitions.with_name("registration.json")
    registration = json.loads(registry.read_text())
    registration["servers"][0]["tools"][0]["conf"] = ConfLevel.L3_PRIVATE.value
    # T2는 무결성 검사가 먼저 걸리므로 기밀 축 판정은 T1 쓰기 도구로 확인한다.
    registration["servers"][0]["tools"][1].update(tier="T1", compensation="상류 처리 상태를 확인한다.")
    registry.write_text(json.dumps(registration))
    gw = fixtures._live()
    ir = plan_for(gw, READ, ACT)
    read, write = ir["nodes"][1:-1]
    read["session"], write["session"] = "read", "write"
    chunk_id = "external-private-quote"
    write["args"] = {"ids": [chunk_id]}
    assert validate_live_ir(ir, gw.external_tools) is R.OK

    # 서명된 계획에 참조를 미리 넣을 수 있도록 픽스처의 청크 ID를 고정한다.
    store_external = gw.memory.store_external

    def store_private_chunk(_generated_id, body, label, actor, *, deadline):
        return store_external(chunk_id, body, label, actor, deadline=deadline)

    monkeypatch.setattr(gw.memory, "store_external", store_private_chunk)
    assert load(gw, ir).reason is R.OK
    result = gw.call(fixtures.TOKEN, READ, transition_id=read["id"])
    assert result.reason is R.OK
    assert result.data["chunk"]["id"] == chunk_id
    assert result.data["chunk"]["conf"] == ConfLevel.L3_PRIVATE.value
    assert result.data["chunk"]["integ"] == IntegLevel.LOW.value
    assert gw.session_taint("owner-A", "read").conf is ConfLevel.L3_PRIVATE
    assert gw.session_taint("owner-A", "write").conf is ConfLevel.L1_TEAM

    denied = gw.call(fixtures.TOKEN, ACT, transition_id=write["id"], args=write["args"])
    assert calls.read_text().splitlines() == ["lookup"]
    assert denied.reason is R.NO_WRITE_DOWN


@live_p("LIVE-P61")
def test_p61_write_t1_external_low_result_then_t2_denied(peer):
    _, definitions, calls = peer
    registry = definitions.with_name("registration.json")
    registration = json.loads(registry.read_text())
    registration["servers"][0]["tools"][0].update(
        tier="T1", compensation="상류 처리 상태를 확인한다.",
    )
    registry.write_text(json.dumps(registration))
    gw = fixtures._live()
    ir = plan_for(gw, READ, ACT)
    for node in ir["nodes"][1:-1]:
        node["session"] = "write"
    assert validate_live_ir(ir, gw.external_tools) is R.OK
    assert load(gw, ir).reason is R.OK

    first = gw.call(fixtures.TOKEN, READ, transition_id="ext0")
    assert first.reason is R.OK
    assert first.data["chunk"]["integ"] == "LOW"
    assert gw.session_taint("owner-A", "write").integ is IntegLevel.LOW
    assert gw.call(fixtures.TOKEN, ACT, transition_id="ext1").reason is R.LOW_INTEGRITY_T2
    assert calls.read_text().splitlines() == ["lookup"]


@live_p("LIVE-P61")
def test_p61_session_scope_survives_f5_lock_release(peer):
    """F5와 C4의 겹침. 외부 상류 호출은 멱등 잠금 밖에서 돈다. (a) 그동안 `_scope`는 None이라 다른 호출이
    이 호출의 범위를 보거나 덮지 않고 진입 검사(`session scope leaked`)를 통과한다. 잠금을 다시 잡은 구간에서만
    예약 때의 범위가 복원되고, 상류 예외로 끝난 뒤 `_scope`는 None이다. (b) 잠금은 `with` 구간으로만 잡고 놓아
    재획득은 경로마다 한 번이다. 종료 뒤 다른 스레드가 잠금을 잡을 수 있다."""
    import threading
    import time
    from concurrent.futures import ThreadPoolExecutor
    from contextlib import contextmanager

    gw, definitions, calls = peer
    ir = plan_for(gw, READ, READ)
    for node in ir["nodes"][1:-1]:
        node["session"] = "read"
    assert load(gw, ir).reason is R.OK
    response = definitions.with_suffix(".response")
    response.write_text(json.dumps("slow_error"))
    scopes, original = [], gw.external_mcp.execute

    def spy(*args, **kwargs):
        scopes.append(gw._scope)
        try:
            return original(*args, **kwargs)
        finally:
            scopes.append(gw._scope)

    gw.external_mcp.execute = spy
    resumed, original_resumed = [], gw._resumed_scope

    @contextmanager
    def watch(out):
        with original_resumed(out):
            resumed.append(gw._scope)
            yield

    gw._resumed_scope = watch
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(gw.call, _tok(), READ, transition_id="ext0", idempotency_key="first")
        deadline = time.monotonic() + 5
        while response.exists() and time.monotonic() < deadline:
            time.sleep(0.01)
        assert not response.exists()
        assert gw._scope is None
        second = pool.submit(gw.call, _tok(), READ, transition_id="ext1", idempotency_key="second").result(timeout=5)
        assert second.record is not None  # 진입 검사에서 RuntimeError 없이 감사 기록까지 돌아온다
        assert gw._scope is None and not first.done()
        failed = first.result(timeout=10)
    assert failed.reason is R.EXTERNAL_MCP_FAILED
    assert gw._scope is None
    assert scopes[:2] == [None, None]  # 상류 호출 동안 범위는 비어 있다
    assert resumed == [("owner-A", "read")]  # 실패 처리 구간에서만 예약 때 범위로 복원
    acquired = []

    def try_lock():
        lock = gw.approvals.idempotency.lock
        ok = lock.acquire(blocking=False)
        acquired.append(ok)
        if ok:
            lock.release()

    thread = threading.Thread(target=try_lock)
    thread.start()
    thread.join()
    assert acquired == [True]
    assert gw.session_taint("owner-A", "read").integ is IntegLevel.LOW
    assert gw.session_taint("owner-A", "write").integ is IntegLevel.HIGH
