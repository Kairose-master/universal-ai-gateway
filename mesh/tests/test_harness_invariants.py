"""LIVE-P600. 실제 하네스와 광장 노드의 보안 경계를 확인한다."""

import json
import re
import subprocess
import sys

import pytest

from mesh import harness_plaza
from mesh.common import L1, L3, load_records, rule_key, token_digest
from mesh.meetup import check_meetup_approvals
from mesh.scenarios import m9_plaza as m9
from sdk.assistant_adapters.plaza_attach import attach_record
from web.harness.api import RunStore, handle


def _exercise(workdir):
    store = RunStore(workdir)
    run = store._run
    responses = []
    steps = {}

    def request(method, path, *, payload=None, body=b""):
        if payload is not None:
            body = json.dumps(payload).encode()
        status, headers, data = handle(method, "/plaza/" + path, body, store)
        responses.append((status, headers, data))
        assert headers["Cache-Control"] == "no-store"
        assert headers["X-Content-Type-Options"] == "nosniff"
        assert headers["Referrer-Policy"] == "no-referrer"
        assert headers["Content-Security-Policy"] == (
            "default-src 'self'; object-src 'none'; base-uri 'none'; "
            "frame-ancestors 'none'; form-action 'self'"
        )
        return status, json.loads(data) if headers["Content-Type"].startswith("application/json") else data

    def reject(method, path, status, verdict, **kwargs):
        assert request(method, path, **kwargs) == (status, verdict)
        print(method, path, status, verdict)

    def snapshot():
        return request("GET", "api/state"), request("GET", "api/audit")

    def update(path, **kwargs):
        status, result = request("POST", path, **kwargs)
        assert status == 200 and result["ok"]
        for step in result["steps"]:
            assert step["n"] not in steps
            steps[step["n"]] = step
        return result["state"]

    denied = {"ok": False, "reason": "not_your_confirmation"}
    try:
        assert request("POST", "api/reset")[0] == 200
        run = store._run
        directory = run.audit_dir()
        for path in ("", "static/index.html", "static/harness.js", "static/harness.css"):
            assert request("GET", path)[0] == 200

        before = snapshot()
        reject("POST", "api/confirm", 200, denied, payload={"owner": "owner-A"})
        for payload in (
            {"owner": "owner-A", "adapter": "unknown-adapter"},
            {"owner": "owner-z", "adapter": "openai"},
        ):
            reject("POST", "api/attach", 400, {"error": "invalid_input"}, payload=payload)
        reject("POST", "api/confirm", 413, {"error": "body_too_large"}, body=b" " * 4097)
        reject("POST", "api/confirm", 400, {"error": "invalid_json"}, body=b"plain text")
        for segment in ("..", "%2e%2e"):
            reject("GET", f"static/{segment}/index.html", 404, {"error": "not_found"})
        assert snapshot() == before

        for owner, adapter in zip(m9.OWNERS, ("openai", "anthropic", "mcp"), strict=True):
            payload = {"owner": owner, "adapter": adapter}
            expected = (200, attach_record(owner, adapter))
            assert request("POST", "api/attach", payload=payload) == expected
            attached_state, attached_audit = snapshot()
            assert attached_state[1]["attached"][owner] == expected[1]
            assert attached_audit == before[1]
            assert request("POST", "api/attach", payload=payload) == expected
            assert snapshot() == (attached_state, attached_audit)

        state = update("api/advance")
        assert state["steps"][state["next"] - 1]["confirm_by"] == "owner-A"
        shared_store = directory / m9.NODE_DIRS["shared"] / "store.json"
        if shared_store.exists():
            assert not json.loads(shared_store.read_bytes())["entries"]
        before = snapshot()
        for owner in ("owner-B", "owner-z", " owner-A ", "owner-a", "a" * 4000):
            reject("POST", "api/confirm", 200, denied, payload={"owner": owner})
            assert snapshot() == before
        assert not list((directory / "work").glob("approval-*.json"))

        while not state["done"]:
            owner = state["steps"][state["next"] - 1]["confirm_by"]
            if owner:
                state = update("api/confirm", payload={"owner": owner})
            else:
                state = update("api/advance")

        assert [(n, step["decision"], step["reason_code"], step["http"]) for n, step in steps.items()] == [
            (spec[0], *spec[7:10]) for spec in harness_plaza._steps(3)
        ]
        assert steps[13]["signed_by"] == list(m9.OWNERS)
        assert (steps[15]["decision"], steps[15]["reason_code"], steps[15]["http"]) == (
            "deny", "missing_owner_signature", [403]
        )
        for n in (15, 17, 18):
            assert steps[n]["shared_unchanged"]
        for n, step in steps.items():
            label = L3 if step["op"].startswith("private.") else L1
            assert step["label"] == label.as_dict()
            print(n, step["http"], step["decision"], step["reason_code"])
        assert steps[12]["taint_after"]["owner-A"] == L1.as_dict()
        assert steps[16]["taint_after"]["owner-A"] == L3.as_dict()

        entries = json.loads(shared_store.read_bytes())["entries"]
        meetup_key = rule_key(m9.MEETUP_RULE_ID, m9.MEETUP_SLOT)
        assert set(entries) == {*m9.PROFILE_KEYS, meetup_key}
        assert all(entry["label"] == L1.as_dict() for entry in entries.values())
        private_audit = load_records(directory / m9.NODE_DIRS["private-A"] / "audit.jsonl")
        assert [record["label"] for record in private_audit
                if record["op"] == "private.read" and record["decision"] == "allow"] == [L3.as_dict()]

        topology = json.loads((directory / "topology.json").read_bytes())
        work = directory / "work"
        intent = json.loads((work / "meetup-sat.json").read_bytes())["intent"]
        approvals = {
            owner: json.loads((work / f"meetup-sat-approval-{owner[-1]}.json").read_bytes())["approval_sig"]
            for owner in m9.OWNERS
        }
        keys = topology["keys"]["approval"]
        assert check_meetup_approvals(intent, approvals, keys) == "ok"
        altered = dict(approvals, **{"owner-C": approvals["owner-B"]})
        assert check_meetup_approvals(intent, altered, keys) == "bad_approval_signature"

        status, audit = request("GET", "api/audit")
        assert status == 200 and audit["summary"]["links"] > 0
        exported = subprocess.run(
            [sys.executable, "-m", "mesh.harness_audit", str(directory), "--json"],
            capture_output=True, timeout=10, check=False,
        )
        export = exported.stdout
        assert json.loads(export) == audit
        checked = m9.verify_nodes(directory)
        assert checked["ok"] and len(checked["nodes"]) == len(m9.NODE_ORDER)
        assert all(info["records"] > 0 for info in checked["nodes"].values())

        signed_documents = [json.loads(path.read_bytes()) for path in work.glob("*.json")]
        signatures = {
            doc[key] for doc in signed_documents for key in ("approval_sig", "intent_sig") if key in doc
        }
        assert set(approvals.values()) <= signatures
        public_files = [
            *directory.rglob("audit.jsonl"),
            *(directory / "logs").glob("*.log"),
            shared_store,
        ]
        published = [data for _, _, data in responses]
        published.extend(json.dumps(headers).encode() for _, headers, _ in responses)
        published.extend(path.read_bytes() for path in public_files)
        published.append(export)
        public_text = b"\n".join(published)
        for value in (*m9.PRIVATE_TEXTS.values(), *sorted(signatures)):
            assert value.encode() not in public_text, "공개 자료에 개인 원문 또는 서명값이 있다."
            assert json.dumps(value)[1:-1].encode() not in public_text
        token_hashes = {actor["token_sha256"] for actor in topology["actors"].values()}
        # 공개 위상의 해시로 대조하여 토큰 파일을 읽지 않는다.
        candidates = set(re.findall(rb"(?=([A-Za-z0-9_-]{43}))", public_text))
        assert token_hashes.isdisjoint(token_digest(value.decode()) for value in candidates)
        print("공개 원문·서명·토큰 0건", len(responses), "응답", audit["summary"])
        roots = {node: info["audit_root"] for node, info in checked["nodes"].items()}
        print("감사 루트", roots)
        return responses, export, roots, audit, exported.returncode
    finally:
        run.close()


@pytest.fixture(scope="module")
def first_run(tmp_path_factory):
    return _exercise(tmp_path_factory.mktemp("plaza-first"))


def test_live_p600_harness_invariants(first_run, tmp_path):
    assert _exercise(tmp_path / "second") == first_run


def test_live_p600_public_audit_covers_three_owners(first_run):
    _, _, roots, audit, export_status = first_run
    assert (audit["summary"]["ok"], set(audit["summary"]["nodes"]), export_status) == (
        True, set(roots), 0
    )
