"""Compare real stdio MCP and direct HTTP against equivalent four-node runs."""

from __future__ import annotations

import json
import sys

import anyio
from mcp import Client
from mcp.client.stdio import StdioServerParameters

from conftest import REPO, ROLES, Net
from helpers import SCHEDULE, intent_request, write_schedule
from mesh.common import (
    approval_payload, proposal_hash, read_json, sign, verify_chain, write_private_json,
)
from mesh.mcp_adapter import invoke_tool
from mesh.run_demo import child_env, secret_values

PRIVATE_WRITE = {"key": "personal", "body": {"text": "개인 일정"}}
SHARED_WRITE = {"intent_id": "mcp-allow", "key": "notice", "text": "팀 공지"}
OVERWRITE = {"intent_id": "mcp-overwrite", "key": "notice", "text": "수정 공지", "expected_version": 1}
STALE_WRITE = {**OVERWRITE, "intent_id": "mcp-stale", "text": "이전 공지"}
DENIED_WRITE = {"intent_id": "mcp-deny", "key": "later", "text": "다음 공지"}


def run_mcp(net):
    # Use only the freshly generated test identity, without private-node credentials.
    key_file = net.dir / "assistant-mcp.json"
    write_private_json(key_file, net.secrets["machine-A"]["assistant"])
    env = child_env()
    for label, node in (("PRIVATE", "private-A"), ("SHARED", "shared"), ("GATEWAY", "gateway")):
        port = net.topo["nodes"][node]["port"]
        env[f"MESH_{label}_URL"] = f"http://127.0.0.1:{port}"
    env.update(MESH_ASSISTANT_KEY_FILE=str(key_file), MESH_RUN_ID=net.topo["run_id"])
    params = StdioServerParameters(command=sys.executable, args=["-m", "mesh.mcp_adapter"],
                                   env=env, cwd=str(REPO))

    async def exercise():
        with anyio.fail_after(45):
            async with Client(params) as client:
                listed = await client.list_tools()
                assert {t.name for t in listed.tools} == {
                    "private_write", "private_read", "shared_write", "shared_read",
                    "declass_request", "declass_commit",
                    "message_send", "message_inbox", "message_ack", "message_outbox",
                }
                results = []
                for name, args in (
                    ("private_write", PRIVATE_WRITE),
                    ("shared_write", SHARED_WRITE),
                    ("shared_read", {"keys": ["notice"]}),
                    ("shared_write", OVERWRITE),
                    ("shared_write", STALE_WRITE),
                    ("shared_read", {"keys": ["notice"]}),
                    ("private_read", {"keys": ["personal"]}),
                    ("shared_write", DENIED_WRITE),
                ):
                    response = await client.call_tool(name, args)
                    assert not response.is_error, response
                    results.append(response.structured_content)
                return results

    return anyio.run(exercise)


def run_http(net):
    def shared_intent(args):
        return intent_request(net, "A", args["intent_id"], args["key"], args["text"],
                              expected_version=args.get("expected_version"))

    responses = []
    for node, path, body in (
        ("private-A", "/v1/private/write", PRIVATE_WRITE),
        ("gateway", "/v1/memory/write", shared_intent(SHARED_WRITE)),
        ("shared", "/v1/shared/read", {"keys": ["notice"]}),
        ("gateway", "/v1/memory/write", shared_intent(OVERWRITE)),
        ("gateway", "/v1/memory/write", shared_intent(STALE_WRITE)),
        ("shared", "/v1/shared/read", {"keys": ["notice"]}),
        ("private-A", "/v1/private/read", {"keys": ["personal"]}),
        ("gateway", "/v1/memory/write", shared_intent(DENIED_WRITE)),
    ):
        status, response = net.req(node, path, body, "assistant-A")
        responses.append({**response, "http": status})
    return responses


def test_mcp_matches_http_decisions_and_audit(tmp_path):
    def exercise(directory, client):
        net = Net(tmp_path / directory)
        try:
            net.start()
            responses = client(net)
            return responses, {node: net.audit(node) for node in ROLES}
        finally:
            net.close()

    mcp_responses, mcp_audit = exercise("mcp", run_mcp)
    http_responses, http_audit = exercise("http", run_http)

    assert mcp_responses == http_responses
    assert [(r["http"], r["decision"], r["reason_code"]) for r in mcp_responses] == [
        (200, "allow", "ok"),
        (200, "allow", "ok"),
        (200, "allow", "ok"),
        (200, "allow", "ok"),
        (409, "deny", "version_conflict"),
        (200, "allow", "ok"),
        (200, "allow", "ok"),
        (403, "deny", "no_write_down"),
    ]
    assert mcp_responses[2]["entries"][0]["text"] == SHARED_WRITE["text"]
    updated = mcp_responses[5]["entries"][0]
    assert (updated["text"], updated["version"]) == (OVERWRITE["text"], 2)
    assert mcp_responses[6]["entries"][0]["body"] == PRIVATE_WRITE["body"]
    assert all(mcp_audit[node] for node in ("private-A", "gateway", "shared"))
    assert mcp_audit == http_audit


RULE = {"rule_id": "slot-availability.v1", "slot": "tue-pm"}
AM_RULE = {"rule_id": "slot-availability.v1", "slot": "tue-am"}
PRIVATE_TEXT = SCHEDULE[0]["body"]["text"]
STATUS_KEYS = {"http", "decision", "reason_code"}


def mcp_params(net, machine="A", private_node="private-A"):
    key_file = net.dir / f"assistant-mcp-{machine}.json"
    write_private_json(key_file, net.secrets[f"machine-{machine}"]["assistant"])
    env = child_env()
    for label, node in (("PRIVATE", private_node), ("SHARED", "shared"), ("GATEWAY", "gateway")):
        info = net.topo["nodes"][node]
        env[f"MESH_{label}_URL"] = f"{info.get('scheme', 'http')}://{info['host']}:{info['port']}"
    env.update(MESH_ASSISTANT_KEY_FILE=str(key_file), MESH_RUN_ID=net.topo["run_id"])
    return StdioServerParameters(command=sys.executable, args=["-m", "mesh.mcp_adapter"],
                                 env=env, cwd=str(REPO))


def adapter_topo(net):
    nodes = {}
    for label, node in (("private", "private-A"), ("shared", "shared"), ("gateway", "gateway")):
        info = net.topo["nodes"][node]
        nodes[label] = {"scheme": info.get("scheme", "http"), "host": info["host"], "port": info["port"]}
    return {"nodes": nodes, "run_id": net.topo["run_id"]}


def mcp_session(net, fn, machine="A", private_node="private-A"):
    params = mcp_params(net, machine, private_node)

    async def exercise():
        with anyio.fail_after(60):
            async with Client(params) as client:
                return await fn(client)

    return anyio.run(exercise)


def assert_clean(payload, secrets, texts):
    blob = json.dumps(payload, ensure_ascii=False)
    assert [text for text in texts if text and text in blob] == []
    assert [secret for secret in secrets if secret in blob] == []


def _audits(net):
    return {node: net.audit(node) for node in ROLES}


def test_live_p210_declass_request_matches_http_and_repeats(tmp_path):
    """LIVE-P210: 어댑터 declass_request의 판정·감사 항목은 직접 HTTP와 같다. 같은 시드 두 번의 감사 루트는 같다."""

    def once(name, kind):
        net = Net(tmp_path / name)
        try:
            net.start()
            if kind == "mcp":
                async def ask(client):
                    response = await client.call_tool("declass_request", RULE)
                    assert not response.is_error, response
                    return response.structured_content

                payload = mcp_session(net, ask)
            else:
                status, response = net.req(
                    "private-A", "/v1/private/declassify/request", RULE, "assistant-A")
                payload = (status, response)
            return payload, _audits(net)
        finally:
            net.close()

    first, audit_a = once("mcp-a", "mcp")
    second, audit_b = once("mcp-b", "mcp")
    http_pair, audit_http = once("http", "http")
    status, response = http_pair
    assert set(first) == {"http", "decision", "reason_code", "proposal_hash"}
    assert (first["http"], first["decision"], first["reason_code"]) == (
        status, response["decision"], response["reason_code"])
    assert (status, response["decision"], response["reason_code"]) == (202, "pending", "pending_owner_approval")
    assert first["proposal_hash"] == response["proposal"]["proposal_hash"]
    assert "output_text" not in json.dumps(first, ensure_ascii=False)
    assert first == second
    assert audit_a == audit_b == audit_http
    assert verify_chain(audit_a["private-A"]) == verify_chain(audit_b["private-A"])
    assert verify_chain(audit_a["private-A"]) == verify_chain(audit_http["private-A"])


def test_live_p211_denial_responses_omit_private_body_token_and_keys(tmp_path, capfd):
    """LIVE-P211: not_owner, no_token, bad_output, replay 응답에 개인 본문·토큰·키 문자열이 0건."""
    net = Net(tmp_path / "p201")
    secrets: list[str] = []
    try:
        net.start()
        write_schedule(net)
        secrets = secret_values(net.dir)
        texts = [PRIVATE_TEXT, "병원"]

        async def read_own(client):
            response = await client.call_tool("private_read", {"keys": ["tue-1000"]})
            assert not response.is_error, response
            return response.structured_content

        own = mcp_session(net, read_own)
        assert own["entries"][0]["body"]["text"] == PRIVATE_TEXT
        watched = [json.dumps(net.audit(node), ensure_ascii=False) for node in ROLES]
        watched.append(json.dumps(net.shared_store(), ensure_ascii=False))
        watched.extend(path.read_text("utf-8", errors="replace") for path in (net.dir / "logs").glob("*.log"))
        leaked = "\n".join(watched)
        assert PRIVATE_TEXT not in leaked
        assert [secret for secret in secrets if secret in leaked] == []

        async def as_other(client):
            response = await client.call_tool("declass_request", RULE)
            assert not response.is_error, response
            read = await client.call_tool("private_read", {"keys": ["tue-1000"]})
            assert not read.is_error, read
            return response.structured_content, read.structured_content

        not_owner, read_denied = mcp_session(net, as_other, machine="B")
        assert (not_owner["http"], not_owner["decision"], not_owner["reason_code"]) == (403, "deny", "not_owner")
        assert set(not_owner) == STATUS_KEYS
        assert read_denied["reason_code"] == "not_owner"
        assert "entries" not in read_denied
        assert_clean(not_owner, secrets, texts)
        assert_clean(read_denied, secrets, texts)

        bare = dict(net.secrets["machine-A"]["assistant"])
        bare["token"] = None
        topo = adapter_topo(net)
        no_token, is_error = invoke_tool(topo, bare, "declass_request", RULE)
        assert not is_error
        assert (no_token["http"], no_token["decision"], no_token["reason_code"]) == (401, "deny", "no_token")
        assert set(no_token) == STATUS_KEYS
        read_anon, is_error = invoke_tool(topo, bare, "private_read", {"keys": ["tue-1000"]})
        assert not is_error and read_anon["reason_code"] == "no_token"
        assert "entries" not in read_anon
        rejected, is_error = invoke_tool(
            topo, net.secrets["machine-A"]["assistant"], "declass_request", {**RULE, "token": secrets[0]})
        assert is_error and rejected == {"error": "invalid_tool_input"}
        assert_clean(no_token, secrets, texts)
        assert_clean(read_anon, secrets, texts)
        assert_clean(rejected, secrets, texts)

        async def propose(client):
            response = await client.call_tool("declass_request", RULE)
            assert not response.is_error, response
            return response.structured_content

        pending = mcp_session(net, propose)
        store = read_json(net.dir / "machine-A" / "private-A" / "store.json")
        proposal = store["proposals"][pending["proposal_hash"]]
        proposal_path = tmp_path / "proposal.json"
        approval_path = tmp_path / "approval.json"
        write_private_json(proposal_path, {"proposal": proposal})
        signed = net.tool("mesh.owner_cli", "sign-declass", "--bundle", str(net.dir / "owner-A"),
                          "--proposal", str(proposal_path), "--out", str(approval_path))
        assert signed["ok"] is True and "approval_sig" not in signed

        async def commit_twice(client):
            args = {"proposal_hash": pending["proposal_hash"], "approval_file": str(approval_path)}
            first = await client.call_tool("declass_commit", args)
            second = await client.call_tool("declass_commit", args)
            assert not first.is_error and not second.is_error
            return first.structured_content, second.structured_content

        allowed, replay = mcp_session(net, commit_twice)
        assert (allowed["decision"], allowed["reason_code"]) == ("allow", "ok")
        assert (replay["http"], replay["decision"], replay["reason_code"]) == (409, "deny", "replay")
        assert set(replay) == STATUS_KEYS
        approval = read_json(approval_path)
        assert_clean(replay, secrets + [approval["approval_sig"]], texts)
        assert_clean(allowed, secrets + [approval["approval_sig"]], texts)

        async def propose_am(client):
            response = await client.call_tool("declass_request", AM_RULE)
            assert not response.is_error, response
            return response.structured_content

        morning = mcp_session(net, propose_am)
        net.stop("private-A")
        stored = read_json(net.dir / "machine-A" / "private-A" / "store.json")
        odd = stored["proposals"][morning["proposal_hash"]]
        odd["output_text"] = PRIVATE_TEXT
        odd["proposal_hash"] = proposal_hash(odd)
        stored["proposals"] = {odd["proposal_hash"]: odd, **{
            key: value for key, value in stored["proposals"].items() if key != morning["proposal_hash"]}}
        write_private_json(net.dir / "machine-A" / "private-A" / "store.json", stored)
        net.start("private-A")
        payload = approval_payload(odd)
        signature = sign(net.secrets["owner-A"]["owner"]["approval_key"], payload)

        async def commit_odd(client):
            response = await client.call_tool("declass_commit", {
                "proposal_hash": odd["proposal_hash"], "approval": payload, "approval_sig": signature})
            assert not response.is_error, response
            return response.structured_content

        bad_output = mcp_session(net, commit_odd)
        assert (bad_output["http"], bad_output["decision"], bad_output["reason_code"]) == (403, "deny", "bad_output")
        assert set(bad_output) == STATUS_KEYS
        assert_clean(bad_output, secrets + [signature, net.secrets["owner-A"]["owner"]["approval_key"]], texts)
    finally:
        net.close()
    err = capfd.readouterr().err
    assert PRIVATE_TEXT not in err
    assert [secret for secret in secrets if secret in err] == []


def test_live_p212_unsigned_declass_commit_does_not_grow_shared(tmp_path):
    """LIVE-P212: 서명 없는 declass_commit은 거부되고 공용 항목은 늘지 않는다."""
    net = Net(tmp_path / "p202")
    try:
        net.start()
        write_schedule(net)
        before = net.shared_store()["entries"]

        async def propose(client):
            response = await client.call_tool("declass_request", RULE)
            assert not response.is_error, response
            return response.structured_content

        pending = mcp_session(net, propose)

        async def commit(client):
            response = await client.call_tool("declass_commit", {"proposal_hash": pending["proposal_hash"]})
            assert not response.is_error, response
            return response.structured_content

        denied = mcp_session(net, commit)
        assert (denied["http"], denied["decision"], denied["reason_code"]) == (400, "deny", "bad_request")
        assert set(denied) == STATUS_KEYS
        assert net.shared_store()["entries"] == before
        assert_clean(denied, secret_values(net.dir), [PRIVATE_TEXT])
    finally:
        net.close()
