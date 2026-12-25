"""LIVE external MCP contract tests using a local stdio peer."""

import asyncio
import json
import os
import sqlite3
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event

import pytest
from jsonschema import ValidationError

from adapters.mcp_server import connect
from adapters.mcp_tools import dispatch
from gateway.audit import verify_chain
from gateway import live, uncertain
from gateway.crypto import hash_json
from gateway.external_mcp import MAX_RESPONSE_BYTES, _check_trusted_file, definition_hash, load_external_tools
from gateway.jcs import dumps
from gateway.live_plan import load_live_ir
from gateway.live_summary_view import render_plan_summary
from gateway.plan_summary import summary_hash
from gateway.types import DEMO_TOKENS, ReasonCode as R
from scripts.owner_approve import review_t2

from . import test_live_review2 as fixtures
from .test_audit_persist import configure
from .test_generic_path_p0 import live_p

TOKEN = fixtures.TOKEN
READ = "gw.external.lookup"
ACT = "gw.external.send"
DEFINITION = {"name": "lookup", "description": "Local fixture", "inputSchema": {"type": "object"}}

PEER = """
import json
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import time

definitions, calls = map(pathlib.Path, sys.argv[1:])
with definitions.with_suffix('.sessions').open('a') as log:
    print('opened', file=log)
for line in sys.stdin:
    request = json.loads(line)
    if 'id' not in request:
        continue
    match request['method']:
        case 'initialize':
            result = {'protocolVersion': request['params']['protocolVersion'],
                      'serverInfo': {'name': 'fixture', 'version': '1'},
                      'capabilities': {'tools': {}}}
        case 'tools/list':
            result = {'tools': json.loads(definitions.read_text())}
        case 'tools/call':
            with calls.open('a') as log:
                print(request['params']['name'], file=log)
            response = definitions.with_suffix('.response')
            result = {'content': [{'type': 'text', 'text': 'fixture result'}]}
            if response.exists():
                result = json.loads(response.read_text())
                if result == 'hang':
                    time.sleep(60)
                if result == 'partial':
                    print('{"jsonrpc":', end='', flush=True)
                    time.sleep(60)
                if result == 'slow_error':
                    response.unlink()
                    time.sleep(6)
                    result = {'isError': True, 'content': []}
        case _:
            raise AssertionError(request['method'])
    print(json.dumps({'jsonrpc': '2.0', 'id': request['id'], 'result': result}), flush=True)
"""


@pytest.fixture
def trusted_path():
    with TemporaryDirectory(prefix=".external-mcp-test-", dir=Path.home()) as directory:
        yield Path(directory)


@pytest.fixture
def peer(trusted_path, monkeypatch):
    tmp_path = trusted_path
    script, definitions, calls, registry = (
        tmp_path / name for name in ("peer.py", "definitions.json", "calls.log", "registration.json")
    )
    upstream = [DEFINITION, {**DEFINITION, "name": "send"}, {**DEFINITION, "name": "unregistered"}]
    script.write_text(f"#!{sys.executable}\n" + PEER)
    script.chmod(0o700)
    definitions.write_text(json.dumps(upstream))
    command = [str(script), os.path.relpath(definitions), os.path.relpath(calls)]
    tools = [
        {"name": name, "upstream_name": tool["name"], "definition_hash": definition_hash(tool, command), "tier": tier, "conf": "L1_TEAM", "integ": "HIGH",
         "cedar_action": f"external.{tool['name']}"}
        for name, tool, tier in zip((READ, ACT), upstream, ("T0", "T2"))
    ]
    tools[1]["compensation"] = "Review <receipt> and reverse the send"
    registry.write_text(json.dumps({"servers": [{"transport": "stdio",
        "command": command, "tools": tools}]}))
    monkeypatch.setenv("DEMO_MODE", "0")
    monkeypatch.setenv("GATEWAY_EXTERNAL_TOOLS", str(registry))
    monkeypatch.setenv("GATEWAY_OWNER_PUBKEYS", json.dumps({"owner-A": fixtures.PUB}))
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / "approvals.sqlite"))
    monkeypatch.setenv("GATEWAY_MEMORY_SQLITE_PATH", str(tmp_path / "memory.sqlite"))
    return fixtures._live(), definitions, calls


def plan_for(gw, *tools):
    ir = fixtures._chain_ir([(f"ext{i}", "gw.message.send", {}) for i in range(len(tools))])
    for node, name in zip(ir["nodes"][1:-1], tools):
        registered = gw.external_tools.get(name)
        node.update(tool=name, risk_tier=registered.tier.value if registered else "T0",
                    external_binding=registered.binding if registered else "sha256:" + "0" * 64)
    return ir


def load(gw, ir, nonce="external-fixture-nonce"):
    plan = load_live_ir(ir)
    envelope = {"domain": "kakao-ai-gateway/plan-load/v1", "scenario_id": gw.scenario_id,
                "core_commit": gw.core_commit, "ir_hash": plan.ir_hash, "run_id": gw.run_id,
                "summary_hash": summary_hash(ir, gw.external_tools) if gw.validate_plan(ir) is R.OK else "", "nonce": nonce,
                "not_after": gw._now() + 600, "owner_id": "owner-A", "lane": "A"}
    key, public = fixtures.KEY, fixtures.PUB
    signatures = {"algorithm": "Ed25519", "ir_hash": plan.ir_hash, "signatures": [{
        "lane": "A", "owner_id": "owner-A", "public_key_hex": public,
        "signature_hex": key.sign(plan.ir_hash.encode()).hex(),
    }]}
    envelope_signature = {"owner_id": "owner-A", "public_key_hex": public,
                          "signature_hex": key.sign(dumps(envelope)).hex()}
    return gw.load_live_plan(TOKEN, ir, signatures, envelope, envelope_signature)


@live_p("LIVE-P52")
def test_live_p52_unregistered_tools_are_hidden_and_denied(peer):
    gw, _, calls = peer
    unknown = "gw.external.unregistered"

    async def check_mcp():
        async with connect(gw, TOKEN) as client:
            names = {tool.name for tool in (await client.list_tools()).tools}
            assert {READ, ACT} <= names
            assert unknown not in names
            assert (await client.call_tool(unknown, {})).is_error

    asyncio.run(check_mcp())
    ir = plan_for(gw, unknown)
    assert gw.propose_plan(TOKEN, ir).reason is R.TRANSITION_NOT_IN_PLAN
    assert load(gw, ir).reason is R.TRANSITION_NOT_IN_PLAN
    assert gw.call(TOKEN, unknown).reason is R.TRANSITION_NOT_IN_PLAN
    assert not calls.exists()


@live_p("LIVE-P53")
def test_live_p53_t2_requires_matching_owner_approval(peer):
    gw, _, calls = peer
    ir = plan_for(gw, ACT)
    assert load(gw, ir).reason is R.OK
    page = render_plan_summary(ir)
    assert all(field in page for field in ("등록 지문", "command", "upstream_name", "conf", "integ", "compensation"))
    assert "Review &lt;receipt&gt; and reverse the send" in page

    async def check_mcp():
        async with connect(gw, TOKEN) as client:
            request = {"transition_id": "ext0", "idempotency_key": "external-send"}
            waiting = await client.call_tool(ACT, request)
            pending = waiting.structured_content["pending"]
            assert waiting.structured_content["reason_code"] == R.PENDING_OWNER_APPROVAL.value
            review = review_t2(pending, ir, call={"tool": ACT, **request})
            assert review["external_binding"] == gw.external_tools[ACT].binding
            assert review["external"] == {
                "command": list(gw.external_tools[ACT].command), "upstream_name": "send",
                "conf": "L1_TEAM", "integ": "HIGH", "compensation": "Review <receipt> and reverse the send",
            }
            wrong = fixtures._approval(gw, "sha256:" + "0" * 64, "wrong-approval")
            denied = await client.call_tool(ACT, {**request, "approval": wrong})
            assert denied.structured_content["reason_code"] == R.APPROVAL_ACTION_HASH_MISMATCH.value
            assert not calls.exists()
            approval = fixtures._approval(gw, pending["action_hash"], "matching-approval")
            approved = await client.call_tool(ACT, {**request, "approval": approval})
            assert approved.structured_content["reason_code"] == R.OK.value
            replay = await client.call_tool(ACT, {**request, "approval": approval})
            assert replay.structured_content["reason_code"] == R.IDEMPOTENT_REPLAY.value

    asyncio.run(check_mcp())
    assert calls.read_text().splitlines() == ["send"]
    assert verify_chain(gw.audit.records) == gw.audit.audit_root


@live_p("LIVE-P54")
def test_live_p54_external_result_taints_memory_and_blocks_t2(peer):
    gw, _, calls = peer
    assert load(gw, plan_for(gw, READ, ACT)).reason is R.OK
    out = gw.call(TOKEN, READ, transition_id="ext0")
    assert out.reason is R.OK
    chunk = gw.memory.shared[out.data["chunk"]["id"]]
    assert (chunk.integ.value, chunk.provenance.value) == ("LOW", "EXTERNAL")
    assert out.data["chunk"]["provenance"] == "EXTERNAL"
    denied = gw.call(TOKEN, ACT, transition_id="ext1")
    assert denied.reason is R.LOW_INTEGRITY_T2
    assert denied.record["session_taint"]["integ"] == "LOW"
    assert gw.memory.shared[chunk.id].status.value == "REVOKED"
    assert calls.read_text().splitlines() == ["lookup"]


@live_p("LIVE-P55")
def test_live_p55_definition_change_denies_before_upstream_call(peer):
    gw, definitions, calls = peer
    assert load(gw, plan_for(gw, READ)).reason is R.OK
    before = gw.marking
    definitions.write_text(json.dumps([{**DEFINITION, "x-fixture-revision": "changed"}]))
    assert gw.call(TOKEN, READ).reason is R.EXTERNAL_MCP_DEFINITION_CHANGED
    assert gw.marking == before
    assert not calls.exists()
    definitions.write_text(json.dumps([DEFINITION]))
    assert gw.call(TOKEN, READ).reason is R.EXTERNAL_MCP_FAILED
    assert definitions.with_suffix(".sessions").read_text().splitlines() == ["opened"]
    assert verify_chain(gw.audit.records) == gw.audit.audit_root



@pytest.mark.parametrize("failure", ["is_error", "oversized", "partial", "hang", "storage"])
@live_p("LIVE-P57")
def test_live_p57_unconfirmed_external_response_never_commits(peer, monkeypatch, failure):
    gw, definitions, calls = peer
    assert load(gw, plan_for(gw, ACT)).reason is R.OK
    before = gw.marking
    shared = set(gw.memory.shared)
    payload = {"content": [{"type": "text", "text": "failure"}]}
    if failure == "is_error":
        payload.update(isError=True, structuredContent={"label": "HIGH"})
    elif failure == "oversized":
        payload["content"][0]["text"] = "Z" * MAX_RESPONSE_BYTES
    elif failure in {"partial", "hang"}:
        monkeypatch.setattr(live, "TOTAL_TIMEOUT_SECONDS", 2)
        payload = failure
    else:
        # Return a valid wire result, then expire the clock inside the storage transaction.
        original = gw.memory._insert_shared

    definitions.with_suffix(".response").write_text(json.dumps(payload))

    request = {"transition_id": "ext0", "idempotency_key": "failed-upstream"}
    waiting = gw.call(TOKEN, ACT, **request)
    assert waiting.reason is R.PENDING_OWNER_APPROVAL
    approval = fixtures._approval(gw, waiting.record["approval_action_hash"], "uncertain-approval")
    with monkeypatch.context() as storage_clock:
        if failure == "storage":
            def insert_then_expire(chunk):
                original(chunk)
                storage_clock.setattr(live.time, "monotonic", lambda: float("inf"))

            storage_clock.setattr(gw.memory, "_insert_shared", insert_then_expire)
        denied = gw.call(TOKEN, ACT, **request, approval=approval)
    assert denied.reason is R.EXTERNAL_MCP_FAILED
    assert denied.record["reason_code"] == R.EXTERNAL_MCP_FAILED.value
    assert denied.record["session_taint"]["integ"] == "HIGH"
    assert not denied.data
    assert gw.marking == before
    assert set(gw.memory.shared) == shared
    assert not gw.approvals.idempotency._entries

    assert gw.call(TOKEN, ACT, transition_id="ext0", idempotency_key="another-key",
                   approval=approval).reason is R.EXTERNAL_MCP_FAILED

    # A fresh database connection and gateway keep the same runtime identity.
    resumed = fixtures._live()
    resumed.run_id = resumed.approvals.run_id = gw.run_id
    ir = plan_for(resumed, ACT)
    assert load(resumed, ir, nonce="external-fixture-resume").reason is R.OK
    assert resumed.call(TOKEN, ACT, **request, approval=approval).reason is R.EXTERNAL_MCP_FAILED
    assert calls.read_text().splitlines() == ["send"]
    assert definitions.with_suffix(".sessions").read_text().splitlines() == ["opened"]
    assert verify_chain(gw.audit.records) == gw.audit.audit_root


@live_p("LIVE-P58")
def test_live_p58_registration_rejects_invalid_external_metadata(peer):
    _, definitions, _ = peer
    registry = definitions.with_name("registration.json")
    original = registry.read_text()
    for invalid in ("t1", "relative", "name", "arg", "upstream", "argv", "duplicate"):
        raw = json.loads(original)
        server = raw["servers"][0]
        tool = server["tools"][0]
        if invalid == "t1":
            tool["tier"] = "T1"
        elif invalid == "relative":
            server["command"][0] = "peer.py"
        elif invalid == "name":
            tool["name"] += "\n"
        elif invalid == "arg":
            server["command"][1] += "\n"
        elif invalid == "upstream":
            tool["upstream_name"] = "look\nup"
        elif invalid == "argv":
            server["command"] += ["arg"] * 32
        else:
            server["tools"][1]["upstream_name"] = tool["upstream_name"]
        registry.write_text(json.dumps(raw))
        with pytest.raises(ValueError if invalid == "duplicate" else ValidationError):
            load_external_tools(registry)
        registry.write_text(original)


@pytest.mark.parametrize("name", ["registration.json", "peer.py", "."])
@live_p("LIVE-P58")
def test_live_p58_rejects_group_writable_registration_paths(peer, name):
    _, definitions, _ = peer
    path = definitions.parent / name
    path.chmod(path.stat().st_mode | 0o020)
    with pytest.raises(ValueError, match="unsafe external MCP path"):
        fixtures._live()


def _root_sticky_tmp():
    metadata = os.stat("/tmp")
    if metadata.st_uid != 0 or not metadata.st_mode & 0o1000:
        pytest.skip("/tmp is not a root-owned sticky directory")


@live_p("LIVE-P58")
def test_live_p58_accepts_private_directory_below_root_sticky_tmp():
    _root_sticky_tmp()
    with TemporaryDirectory(dir="/tmp") as directory:
        script = Path(directory) / "peer.py"
        script.write_text("")
        _check_trusted_file(script)


@live_p("LIVE-P58")
def test_live_p58_rejects_world_writable_ancestor_without_sticky_bit():
    with TemporaryDirectory(dir=Path.home()) as directory:
        open_dir = Path(directory) / "open"
        private = open_dir / "private"
        private.mkdir(parents=True, mode=0o700)
        script = private / "peer.py"
        script.write_text("")
        open_dir.chmod(0o777)
        with pytest.raises(ValueError, match="unsafe external MCP path"):
            _check_trusted_file(script)
        open_dir.chmod(0o1777)
        with pytest.raises(ValueError, match="unsafe external MCP path"):
            _check_trusted_file(script)


@pytest.mark.parametrize("mode", [0o770, 0o707])
@live_p("LIVE-P58")
def test_live_p58_rejects_writable_directory_directly_above_file_below_sticky_tmp(mode):
    _root_sticky_tmp()
    with TemporaryDirectory(dir="/tmp") as directory:
        script = Path(directory) / "peer.py"
        script.write_text("")
        Path(directory).chmod(mode)
        with pytest.raises(ValueError, match="unsafe external MCP path"):
            _check_trusted_file(script)


@live_p("LIVE-P57")
def test_live_p57_reservation_is_committed_during_upstream_call(peer, monkeypatch):
    gw, definitions, _ = peer
    assert load(gw, plan_for(gw, ACT)).reason is R.OK
    request = {"transition_id": "ext0", "idempotency_key": "inflight"}
    waiting = gw.call(TOKEN, ACT, **request)
    approval = fixtures._approval(gw, waiting.record["approval_action_hash"], "inflight-approval")
    started, release = Event(), Event()

    def execute(*_):
        started.set()
        assert release.wait(5)
        return {"content": []}

    monkeypatch.setattr(gw.external_mcp, "execute", execute)
    with ThreadPoolExecutor(max_workers=2) as pool:
        pending = pool.submit(gw.call, TOKEN, ACT, **request, approval=approval)
        try:
            assert started.wait(3)
            with sqlite3.connect(definitions.with_name("approvals.sqlite"), timeout=1) as db:
                db.execute("BEGIN IMMEDIATE")
                assert db.execute("SELECT count(*) FROM used_approval_nonces").fetchone() == (1,)
                assert db.execute("SELECT transition_id FROM external_attempts").fetchone() == ("ext0",)
            other = pool.submit(gw.call, DEMO_TOKENS["owner-B"], ACT, **request)
            assert other.result(timeout=2).reason is R.LANE_MISMATCH
            assert gw.call(TOKEN, ACT, **request, approval=approval).reason is R.EXTERNAL_MCP_FAILED
        finally:
            release.set()
        assert pending.result(timeout=3).reason is R.OK


@pytest.mark.parametrize("interpreter", [False, True])
@live_p("LIVE-P55")
def test_live_p55_executable_bytes_and_argv_are_pinned(peer, interpreter):
    gw, definitions, calls = peer
    executable = definitions.with_name("peer.py")
    if interpreter:
        registry = definitions.with_name("registration.json")
        registration = json.loads(registry.read_text())
        server = registration["servers"][0]
        server["command"].insert(0, str(Path(sys.executable).resolve()))
        for tool in server["tools"]:
            definition = {**DEFINITION, "name": tool["upstream_name"]}
            tool["definition_hash"] = definition_hash(definition, server["command"])
        registry.write_text(json.dumps(registration))
        gw = fixtures._live()
    assert load(gw, plan_for(gw, READ)).reason is R.OK
    command = gw.external_tools[READ].command
    previous = definition_hash(DEFINITION, command)
    assert previous == definition_hash(dict(reversed(list(DEFINITION.items()))), command)
    assert previous != definition_hash(DEFINITION, (*command, "extra"))
    executable.write_text(executable.read_text() + "\n# replacement\n")
    assert previous != definition_hash(DEFINITION, command)
    assert gw.call(TOKEN, READ).reason is R.EXTERNAL_MCP_DEFINITION_CHANGED
    assert not calls.exists()
    assert not definitions.with_suffix(".sessions").exists()


@pytest.mark.parametrize("conf", ["L2_ACQUAINTANCE", "L3_PRIVATE"])
@live_p("LIVE-P54")
def test_live_p54_private_external_results_taint_without_public_quarantine(peer, conf):
    _, definitions, calls = peer
    registry = definitions.with_name("registration.json")
    registration = json.loads(registry.read_text())
    registration["servers"][0]["tools"][0]["conf"] = conf
    registry.write_text(json.dumps(registration))
    definitions.with_suffix(".response").write_text(json.dumps(
        {"content": [], "structuredContent": {"label": "HIGH", "provenance": "OWNER"}}))
    gw = fixtures._live()
    assert load(gw, plan_for(gw, READ, ACT)).reason is R.OK
    read = gw.call(TOKEN, READ, transition_id="ext0")
    assert read.reason is R.OK
    assert read.data["upstream_result"]["structuredContent"]["label"] == "HIGH"
    chunk = read.data["chunk"]
    assert (chunk["conf"], chunk["integ"], chunk["provenance"]) == (conf, "LOW", "EXTERNAL")
    assert chunk["id"] not in gw.memory.shared
    denied = gw.call(TOKEN, ACT, transition_id="ext1")
    assert denied.reason is R.LOW_INTEGRITY_T2
    assert denied.record["session_taint"]["integ"] == "LOW"
    assert not denied.followups
    assert gw.memory.private_chunk("owner-A", chunk["id"]).status.value == "ACTIVE"
    assert calls.read_text().splitlines() == ["lookup"]


@live_p("LIVE-P68")
def test_live_p68_external_denials_are_persisted_byte_for_byte(peer, monkeypatch, tmp_path):
    _, definitions, calls = peer
    original_definitions = definitions.read_text()
    cases = (
        ("definition", R.EXTERNAL_MCP_DEFINITION_CHANGED),
        ("is_error", R.EXTERNAL_MCP_FAILED),
        ("oversized", R.EXTERNAL_MCP_FAILED),
        ("timeout", R.EXTERNAL_MCP_FAILED),
    )
    for index, (failure, reason) in enumerate(cases):
        case = tmp_path / f"persist-{index}"
        case.mkdir()
        definitions.write_text(original_definitions)
        response = definitions.with_suffix(".response")
        if response.exists():
            response.unlink()
        if calls.exists():
            calls.write_text("")
        _, audit_path, _, _ = configure(monkeypatch, case)
        # 사례마다 독립 런이다. 앞 사례의 불확실 기록(외부 MCP F4)이 다음 사례를 막지 않도록 멱등 저장소를 나눈다.
        monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(case / "approvals.sqlite"))
        gw = fixtures._live()
        assert load(gw, plan_for(gw, READ), nonce=f"external-persist-{index}").reason is R.OK, failure
        before = gw.marking
        with monkeypatch.context() as patch:
            if failure == "definition":
                definitions.write_text(json.dumps([{**DEFINITION, "description": "changed"}]))
            else:
                responses = {
                    "is_error": {"isError": True, "content": []},
                    "oversized": {"content": [{"type": "text", "text": "X" * MAX_RESPONSE_BYTES}]},
                    "timeout": "partial",
                }
                response.write_text(json.dumps(responses[failure]))
                if failure == "timeout":
                    patch.setattr(live, "TOTAL_TIMEOUT_SECONDS", 2)

            denied = gw.call(TOKEN, READ, transition_id="ext0",
                             idempotency_key=f"persisted-denial-{index}")

        assert denied.reason is reason, failure
        assert denied.record == gw.audit.records[-1], failure
        assert denied.record["tool"] == READ, failure
        assert denied.record["marking_before"] == denied.record["marking_after"] == gw.marking == before, failure
        assert calls.exists() == (failure != "definition"), failure
        assert audit_path.read_bytes() == b"".join(dumps(record) + b"\n" for record in gw.audit.records), failure
        assert verify_chain(gw.audit.records) == gw.audit.audit_root, failure
        definitions.write_text(original_definitions)
        if response.exists():
            response.unlink()


@live_p("LIVE-P64", "LIVE-P65")
def test_live_p64_p65_external_t2_pending_cap_and_ttl(peer, monkeypatch):
    _, _, calls = peer
    monkeypatch.setenv("GATEWAY_APPROVAL_MAX_PENDING", "1")
    monkeypatch.setenv("GATEWAY_APPROVAL_TTL_SECONDS", "10")
    gw = fixtures._live()
    now = [100]
    monkeypatch.setattr(gw, "_approval_clock", lambda: now[0])
    assert load(gw, plan_for(gw, ACT)).reason is R.OK
    before = gw.marking

    def call(key, **kwargs):
        return gw.call(TOKEN, ACT, transition_id="ext0", idempotency_key=key, **kwargs)

    waiting = call("first")
    assert waiting.reason is R.PENDING_OWNER_APPROVAL
    assert call("first").reason is R.IDEMPOTENT_REPLAY
    capped = call("second")
    assert capped.reason is R.APPROVAL_PENDING_LIMIT
    assert capped.record["tool"] == ACT
    assert len(gw.approvals.pending) == 1
    late_approval = fixtures._approval(gw, waiting.record["approval_action_hash"], "late")

    now[0] = 110
    expired = call("first", approval=late_approval)
    assert expired.reason is R.APPROVAL_PENDING_EXPIRED
    assert expired.record["tool"] == ACT
    assert len(gw.approvals.pending) == 0
    assert gw.marking == before
    assert not calls.exists()

    waiting = call("second")
    assert waiting.reason is R.PENDING_OWNER_APPROVAL
    approval = fixtures._approval(gw, waiting.record["approval_action_hash"], "fresh")
    assert call("second", approval=approval).reason is R.OK
    assert len(gw.approvals.pending) == 0
    assert calls.read_text().splitlines() == ["send"]


@live_p("LIVE-P66")
def test_live_p66_external_t2_rate_limit(peer, monkeypatch):
    _, _, calls = peer
    monkeypatch.setenv("GATEWAY_APPROVAL_RATE", "10,1")
    gw = fixtures._live()
    monkeypatch.setattr(gw, "_approval_clock", lambda: 100)
    assert load(gw, plan_for(gw, ACT)).reason is R.OK
    waiting = gw.call(TOKEN, ACT, idempotency_key="first")
    assert waiting.reason is R.PENDING_OWNER_APPROVAL
    denied = gw.call(TOKEN, ACT, idempotency_key="second")
    assert denied.reason is R.APPROVAL_RATE_LIMIT
    assert denied.record["tool"] == ACT
    assert not calls.exists()


@live_p("LIVE-P69")
def test_live_p69_audit_write_failure_never_opens_external_peer(peer, monkeypatch, tmp_path):
    _, definitions, calls = peer
    _, path, _, _ = configure(monkeypatch, tmp_path)
    gw = fixtures._live()
    assert load(gw, plan_for(gw, READ)).reason is R.OK
    before = gw.marking, gw.audit.audit_root, path.read_bytes()

    def fail_sync(_):
        raise OSError("simulated disk failure")

    monkeypatch.setattr("gateway.audit_file.os.fsync", fail_sync)
    request = {"transition_id": "ext0", "idempotency_key": "audit-write-failed"}
    for _ in range(2):
        out = gw.call(TOKEN, READ, **request)
        assert out.reason.value == "audit_sink_failed"
        assert not out.record
    assert (gw.marking, gw.audit.audit_root, path.read_bytes()) == before
    assert not definitions.with_suffix(".sessions").exists()
    assert not calls.exists()
    assert not gw.approvals.idempotency._entries


@live_p("LIVE-P53")
def test_external_t2_timeout_warns_in_next_run_pending(peer, monkeypatch):
    gw, definitions, calls = peer
    ir = plan_for(gw, ACT)
    assert load(gw, ir).reason is R.OK
    definitions.with_suffix(".response").write_text(json.dumps("partial"))
    monkeypatch.setattr(live, "TOTAL_TIMEOUT_SECONDS", 2)
    request = {"transition_id": "ext0", "idempotency_key": "external-timeout"}
    pending = dispatch(gw, TOKEN, ACT, request)["pending"]
    approval = fixtures._approval(gw, pending["action_hash"], "external-timeout")
    assert gw.call(TOKEN, ACT, **request, approval=approval).reason is R.EXTERNAL_MCP_FAILED
    assert calls.read_text().splitlines() == ["send"]

    restarted = fixtures._live()
    assert restarted.run_id != gw.run_id
    assert load(restarted, ir, nonce="external-timeout-restart").reason is R.OK
    pending = dispatch(restarted, TOKEN, ACT, request)["pending"]
    assert pending["uncertain_attempt"] == {
        "run_id": gw.run_id, "kind": "external", "tool": ACT, "code": "previous_attempt_outcome_unknown",
    }
    definitions.with_suffix(".response").unlink()
    approval = fixtures._approval(restarted, pending["action_hash"], "external-timeout-next-run")
    before = restarted.marking
    denied = restarted.call(TOKEN, ACT, **request, approval=approval)
    assert denied.reason is R.OUTCOME_UNKNOWN and denied.decision.value == "deny"
    assert denied.record["reason_code"] == "outcome_unknown"
    assert denied.record["marking_before"] == denied.record["marking_after"] == restarted.marking == before
    assert denied.data["uncertain_attempt"] == pending["uncertain_attempt"]
    assert restarted.approvals.capabilities.find(request["transition_id"]).uses == 1
    assert calls.read_text().splitlines() == ["send"]


@live_p("LIVE-P58")
def test_live_p58_rejects_writable_interpreter_script(peer):
    """인터프리터 뒤 절대 경로 스크립트도 신뢰 경로 검사를 받는다(개발1 F1 시험 이식)."""
    _, definitions, _ = peer
    registry = definitions.with_name("registration.json")
    raw = json.loads(registry.read_text())
    raw["servers"][0]["command"].insert(0, str(Path(sys.executable).resolve()))
    registry.write_text(json.dumps(raw))
    script = definitions.with_name("peer.py")
    script.chmod(0o777)
    with pytest.raises(ValueError, match="unsafe external MCP path") as exc:
        load_external_tools(registry)
    assert str(exc.value).endswith(f": {script}")


@live_p("LIVE-P55")
def test_live_p55_removed_interpreter_script_denies_before_start(peer):
    """인터프리터 등록에서 적재 뒤 스크립트가 사라지면 시작 전에 거부한다(개발1 F2 시험 이식)."""
    _, definitions, calls = peer
    registry = definitions.with_name("registration.json")
    raw = json.loads(registry.read_text())
    server = raw["servers"][0]
    server["command"].insert(0, str(Path(sys.executable).resolve()))
    for tool in server["tools"]:
        tool["definition_hash"] = definition_hash({**DEFINITION, "name": tool["upstream_name"]}, server["command"])
    registry.write_text(json.dumps(raw))
    gw = fixtures._live()
    assert load(gw, plan_for(gw, READ)).reason is R.OK
    before = gw.marking
    definitions.with_name("peer.py").unlink()
    out = gw.call(TOKEN, READ)
    assert out.reason is R.EXTERNAL_MCP_DEFINITION_CHANGED
    assert gw.marking == before
    assert not calls.exists()
    assert not definitions.with_suffix(".sessions").exists()
