"""(속성 ID 없음) LIVE-P601에 연결된 하네스 감사 재계산 시험이다."""

import json
from contextlib import contextmanager
from shutil import copyfile

from web.harness import api, server

VERIFY = "/plaza/api/verify"
ADAPTERS = ("openai", "anthropic", "mcp")
NODES = {"gateway", "shared", "private-A", "private-B", "private-C"}


@contextmanager
def run_store(directory, owners=3):
    store = api.RunStore(directory, owners=owners)
    try:
        yield store
    finally:
        store._run.close()


def request(store, operation, **fields):
    body = json.dumps(fields).encode() if fields else b""
    status, _, data = api.handle("POST", f"/plaza/api/{operation}", body, store)
    assert status == 200
    return json.loads(data)


def read_verify(store):
    status, headers, data = api.handle("GET", VERIFY, b"", store)
    assert status == 200
    assert headers["Content-Type"] == "application/json; charset=utf-8"
    assert int(headers["Content-Length"]) == len(data)
    result = json.loads(data)
    assert data == json.dumps(result, sort_keys=True, separators=(",", ":")).encode()
    assert result.keys() == {"chains", "links", "ok", "pin"}
    assert type(result["links"]) is int and result["links"] >= 0
    assert type(result["ok"]) is bool
    assert result["pin"].keys() == {"owners", "matches"}
    assert type(result["pin"]["owners"]) is int
    for chain in result["chains"].values():
        assert chain.keys() == {"records", "root", "ok"}
        assert type(chain["records"]) is int and chain["records"] >= 0
        assert type(chain["ok"]) is bool
        assert len(chain["root"]) == (16 if chain["ok"] else 0)
    return data, result


def trace(store):
    before = read_verify(store)
    owners = store.state()["owners"]
    for owner, adapter in zip(owners, ADAPTERS[:len(owners)], strict=True):
        request(store, "attach", owner=owner, adapter=adapter)
    state = request(store, "advance")["state"]
    assert any(step["status"] == "waiting_confirm" for step in state["steps"])
    during = read_verify(store)
    while not state["done"]:
        current = next(step for step in state["steps"] if step["n"] == state["next"])
        owner = current["confirm_by"]
        update = request(store, "confirm", owner=owner) if owner else request(store, "advance")
        assert update["ok"] is True
        state = update["state"]
    return before, during, read_verify(store)


def test_live_p601_method_and_support():
    store = server.MockStore()
    for method in ("POST", "PUT", "HEAD", "DELETE"):
        status, headers, data = api.handle(method, VERIFY, b"", store)
        assert (status, headers["Allow"], json.loads(data)) == (
            405, "GET", {"error": "method_not_allowed"},
        )
    status, _, data = api.handle("GET", VERIFY, b"", store)
    assert (status, json.loads(data)) == (501, {"error": "not_supported"})


def test_live_p601_recompute_and_reproduce(tmp_path):
    with run_store(tmp_path / "first") as first:
        observed = trace(first)
        for label, (_, result) in zip(("before", "during", "done"), observed, strict=True):
            print(label, json.dumps(result, sort_keys=True))
            assert result["chains"].keys() == NODES
            assert all(chain["ok"] for chain in result["chains"].values())
            assert result["ok"] is True
        before, during, done = (result for _, result in observed)
        assert before["pin"] == during["pin"] == {"owners": 3, "matches": None}
        assert done["pin"] == {"owners": 3, "matches": True}
        assert before["links"] == 0
        assert all(chain["records"] == 0 for chain in before["chains"].values())
        assert any(chain["records"] > 0 for chain in during["chains"].values())
        assert done["links"] > 0

        with run_store(tmp_path / "copy") as copied:
            source = first._run.audit_dir()
            target = copied._run.audit_dir()
            for audit in source.glob("*/*/audit.jsonl"):
                destination = target / audit.relative_to(source)
                destination.parent.mkdir(parents=True, exist_ok=True)
                copyfile(audit, destination)
            assert read_verify(copied)[1]["chains"] == done["chains"]
            gateway = target / "hub/gateway/audit.jsonl"
            lines = gateway.read_text(encoding="utf-8").splitlines(keepends=True)
            record = json.loads(lines[0])
            record["fields"]["seq"] += 1
            lines[0] = json.dumps(record) + "\n"
            gateway.write_text("".join(lines), encoding="utf-8")
            _, tampered = read_verify(copied)
            print("tampered", json.dumps(tampered, sort_keys=True))
            assert tampered["ok"] is False
            assert tampered["chains"]["gateway"]["ok"] is False

    with run_store(tmp_path / "second") as second:
        repeated = trace(second)
    assert [data for data, _ in observed] == [data for data, _ in repeated]


def test_live_p601_two_owners_without_pin(tmp_path):
    with run_store(tmp_path, owners=2) as store:
        observed = trace(store)
    for label, (_, result) in zip(("before-2", "during-2", "done-2"), observed, strict=True):
        print(label, json.dumps(result, sort_keys=True))
        assert result["pin"]["owners"] == 2
        assert result["pin"]["matches"] is (True if label == "done-2" else None)
        assert result["chains"].keys() == NODES - {"private-C"}
        assert result["ok"] is True
