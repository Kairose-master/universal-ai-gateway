"""(속성 ID 없음) LIVE-P604에 연결된 하네스 API 비정상 입력을 확인한다."""

import json
import re

import pytest

from web.harness.api import RunStore, handle

_TIME = re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}")
_STATE_KEYS = {"attached", "done", "next", "owners", "run_id", "seed", "steps"}
_MB = 1024 * 1024 + 1

# kind: error는 4xx 한 키, reason은 200 업무 거부, reset은 빈 본문 초기화, read는 상태 조회.
_CASES = (
    ("empty-attach", "POST", "/plaza/api/attach", b"", 400, "invalid_json", None, "error"),
    ("empty-confirm", "POST", "/plaza/api/confirm", b"", 400, "invalid_json", None, "error"),
    ("empty-advance", "POST", "/plaza/api/advance", b"", 200, "blocked", None, "blocked"),
    ("empty-reset", "POST", "/plaza/api/reset", b"", 200, None, None, "reset"),
    ("empty-state", "GET", "/plaza/api/state", b"", 200, None, None, "read"),
    ("nonjson-attach", "POST", "/plaza/api/attach", b"not-json", 400, "invalid_json", None, "error"),
    ("nonjson-confirm", "POST", "/plaza/api/confirm", b"{", 400, "invalid_json", None, "error"),
    ("nonjson-advance", "POST", "/plaza/api/advance", b"not-json", 400, "invalid_json", None, "error"),
    ("nonjson-reset", "POST", "/plaza/api/reset", b"\xff", 400, "invalid_json", None, "error"),
    ("array-attach", "POST", "/plaza/api/attach", b'["owner-A","openai"]', 400, "invalid_json", None, "error"),
    ("array-confirm", "POST", "/plaza/api/confirm", b'["owner-A"]', 400, "invalid_json", None, "error"),
    ("array-advance", "POST", "/plaza/api/advance", b"[]", 400, "invalid_json", None, "error"),
    ("array-reset", "POST", "/plaza/api/reset", b"[]", 400, "invalid_json", None, "error"),
    ("null-attach", "POST", "/plaza/api/attach", b"null", 400, "invalid_json", None, "error"),
    ("scalar-attach", "POST", "/plaza/api/attach", b'"owner-A"', 400, "invalid_json", None, "error"),
    ("bool-attach", "POST", "/plaza/api/attach", b"true", 400, "invalid_json", None, "error"),
    ("unknown-owner", "POST", "/plaza/api/attach", b'{"owner":"owner-Z","adapter":"openai"}', 400, "invalid_input", None, "error"),
    ("unknown-owner-case", "POST", "/plaza/api/attach", b'{"owner":"Owner-A","adapter":"openai"}', 400, "invalid_input", None, "error"),
    ("unknown-owner-empty", "POST", "/plaza/api/attach", b'{"owner":"","adapter":"openai"}', 400, "invalid_input", None, "error"),
    ("unknown-owner-confirm", "POST", "/plaza/api/confirm", b'{"owner":"owner-Z"}', 200, "not_your_confirmation", None, "reason"),
    ("unknown-adapter", "POST", "/plaza/api/attach", b'{"owner":"owner-A","adapter":"mock"}', 400, "invalid_input", None, "error"),
    ("unknown-adapter-case", "POST", "/plaza/api/attach", b'{"owner":"owner-A","adapter":"OpenAI"}', 400, "invalid_input", None, "error"),
    ("unknown-adapter-empty", "POST", "/plaza/api/attach", b'{"owner":"owner-A","adapter":""}', 400, "invalid_input", None, "error"),
    ("mb-attach", "POST", "/plaza/api/attach", None, 413, "body_too_large", None, "error"),
    ("mb-advance", "POST", "/plaza/api/advance", None, 413, "body_too_large", None, "error"),
    ("mb-state", "GET", "/plaza/api/state", None, 413, "body_too_large", None, "error"),
    ("slash-state", "GET", "/plaza/api/state/", b"", 404, "not_found", None, "error"),
    ("slash-attach", "POST", "/plaza/api/attach/", b'{"owner":"owner-A","adapter":"openai"}', 404, "not_found", None, "error"),
    ("slash-plaza", "GET", "/plaza", b"", 404, "not_found", None, "error"),
    ("slash-double", "GET", "/plaza/api//state", b"", 404, "not_found", None, "error"),
    ("case-root", "GET", "/PLAZA/api/state", b"", 404, "not_found", None, "error"),
    ("case-api", "GET", "/plaza/API/state", b"", 404, "not_found", None, "error"),
    ("case-attach", "POST", "/plaza/api/Attach", b'{"owner":"owner-A","adapter":"openai"}', 404, "not_found", None, "error"),
    ("case-plaza", "GET", "/Plaza/", b"", 404, "not_found", None, "error"),
    ("method-put", "PUT", "/plaza/api/state", b"", 405, "method_not_allowed", "GET", "error"),
    ("method-delete", "DELETE", "/plaza/api/attach", b"", 405, "method_not_allowed", "POST", "error"),
    ("method-patch", "PATCH", "/plaza/api/advance", b"", 405, "method_not_allowed", "POST", "error"),
    ("method-get-attach", "GET", "/plaza/api/attach", b'{"owner":"owner-A","adapter":"openai"}', 405, "method_not_allowed", "POST", "error"),
    ("method-post-state", "POST", "/plaza/api/state", b"{}", 405, "method_not_allowed", "GET", "error"),
    ("method-head", "HEAD", "/plaza/", b"", 405, "method_not_allowed", "GET", "error"),
    ("method-options", "OPTIONS", "/plaza/api/audit", b"", 405, "method_not_allowed", "GET", "error"),
    ("method-trace", "TRACE", "/plaza/api/confirm", b"", 405, "method_not_allowed", "POST", "error"),
    ("method-lower-post", "post", "/plaza/api/advance", b"", 405, "method_not_allowed", "POST", "error"),
    ("method-lower-get", "get", "/plaza/api/state", b"", 405, "method_not_allowed", "GET", "error"),
    ("confirm-before", "POST", "/plaza/api/confirm", b'{"owner":"owner-A"}', 200, "not_your_confirmation", None, "reason"),
)


def _clean(data, request_path):
    text = data.decode("utf-8")
    assert "Traceback" not in text
    assert 'File "' not in text
    assert request_path not in text
    assert "/tmp/" not in text
    assert "/workspace/" not in text
    assert _TIME.search(text) is None


def _call(store, method, path, body):
    if body is None:
        body = b"x" * _MB
    before = store.state()
    generation = store._generation
    status, headers, data = handle(method, path, body, store)
    assert set(store.state()) == _STATE_KEYS
    assert store.state()["seed"] == 42
    return before, generation, status, headers, data


@pytest.mark.parametrize(
    ("name", "method", "path", "body", "expected", "code", "allow", "kind"),
    _CASES,
    ids=[case[0] for case in _CASES],
)
def test_live_p604_input(tmp_path, name, method, path, body, expected, code, allow, kind):
    store = RunStore(tmp_path)
    try:
        before, generation, status, headers, data = _call(store, method, path, body)
        assert status == expected
        assert headers.get("Allow") == allow
        _clean(data, path)
        payload = json.loads(data)
        if kind == "error":
            assert payload == {"error": code}
            assert store.state() == before
            assert store._generation == generation
        elif kind == "reason":
            assert payload == {"ok": False, "reason": code}
            assert store.state() == before
            assert store._generation == generation
        elif kind == "blocked":
            assert payload["ok"] is False
            assert payload["reason"] == "blocked"
            assert payload["steps"] == []
            assert payload["state"] == before
            assert store.state() == before
            assert store._generation == generation
        elif kind == "reset":
            assert payload == before == store.state()
            assert store._generation == generation + 1
        elif kind == "read":
            assert payload == before == store.state()
            assert store._generation == generation
        else:
            raise AssertionError(name)
    finally:
        store._run.close()


def test_live_p604_same_owner_twice(tmp_path):
    store = RunStore(tmp_path)
    try:
        first_body = b'{"owner":"owner-A","adapter":"openai"}'
        status, _, data = handle("POST", "/plaza/api/attach", first_body, store)
        assert status == 200
        _clean(data, "/plaza/api/attach")
        once = store.state()
        assert once["attached"]["owner-A"]["adapter"] == "openai"
        status, _, data = handle("POST", "/plaza/api/attach", first_body, store)
        assert status == 200
        assert json.loads(data)["adapter"] == "openai"
        assert store.state() == once
        second_body = b'{"owner":"owner-A","adapter":"anthropic"}'
        status, _, data = handle("POST", "/plaza/api/attach", second_body, store)
        assert status == 200
        assert json.loads(data)["adapter"] == "anthropic"
        again = store.state()
        assert again["attached"]["owner-A"]["adapter"] == "anthropic"
        assert set(again["attached"]) == {"owner-A"}
        assert again["done"] is False and again["seed"] == 42
    finally:
        store._run.close()


def test_live_p604_runstore_rejects(tmp_path):
    store = RunStore(tmp_path)
    try:
        before = store.state()
        with pytest.raises(ValueError, match="등록되지 않은 주인이다."):
            store.attach("owner-Z", "openai")
        assert store.state() == before
        with pytest.raises(ValueError, match="광장에 연결할 수 없는 어댑터다."):
            store.attach("owner-A", "mock")
        assert store.state() == before
        assert store.confirm("owner-A") == {"ok": False, "reason": "not_your_confirmation"}
        assert store.state() == before
        blocked = store.advance()
        assert blocked["ok"] is False
        assert blocked["reason"] == "blocked"
        assert blocked["steps"] == []
        assert blocked["state"] == before
        assert store.state() == before
    finally:
        store._run.close()


def _finish(store):
    guard = 0
    while not store.state()["done"]:
        guard += 1
        assert guard <= 40
        state = store.state()
        current = next(step for step in state["steps"] if step["n"] == state["next"])
        owner = current["confirm_by"]
        if owner:
            body = json.dumps({"owner": owner}).encode()
            status, _, data = handle("POST", "/plaza/api/confirm", body, store)
        else:
            status, _, data = handle("POST", "/plaza/api/advance", b"", store)
        assert status == 200
        assert json.loads(data)["ok"] is True


def test_live_p604_repeat_confirm_and_advance_done(tmp_path):
    store = RunStore(tmp_path)
    try:
        owners = store.state()["owners"]
        adapters = ("openai", "anthropic", "mcp")
        for owner, adapter in zip(owners, adapters, strict=True):
            body = json.dumps({"owner": owner, "adapter": adapter}).encode()
            status, _, _ = handle("POST", "/plaza/api/attach", body, store)
            assert status == 200
        status, _, data = handle("POST", "/plaza/api/advance", b"", store)
        assert status == 200
        waiting = json.loads(data)
        assert waiting["status"] == "waiting_confirm"
        assert waiting["state"]["next"] == 3
        status, _, data = handle("POST", "/plaza/api/confirm", b'{"owner":"owner-A"}', store)
        assert status == 200
        assert json.loads(data)["ok"] is True
        mid = store.state()
        status, _, data = handle("POST", "/plaza/api/confirm", b'{"owner":"owner-A"}', store)
        assert status == 200
        assert json.loads(data) == {"ok": False, "reason": "not_your_confirmation"}
        _clean(data, "/plaza/api/confirm")
        assert store.state() == mid
        _finish(store)
        done = store.state()
        assert done["done"] is True
        status, _, data = handle("POST", "/plaza/api/advance", b"", store)
        assert status == 200
        payload = json.loads(data)
        assert payload["ok"] is True
        assert payload["status"] == "done"
        assert payload["steps"] == []
        assert payload["state"] == done
        assert store.state() == done
        _clean(data, "/plaza/api/advance")
        status, _, data = handle("POST", "/plaza/api/confirm", b'{"owner":"owner-A"}', store)
        assert status == 200
        assert json.loads(data) == {"ok": False, "reason": "not_your_confirmation"}
        assert store.state() == done
    finally:
        store._run.close()


def _reject_sequence(store):
    sequence = (
        ("POST", "/plaza/api/attach", b""),
        ("POST", "/plaza/api/attach", b"not-json"),
        ("POST", "/plaza/api/attach", b"[]"),
        ("POST", "/plaza/api/attach", b'{"owner":"owner-Z","adapter":"openai"}'),
        ("POST", "/plaza/api/attach", b'{"owner":"owner-A","adapter":"mock"}'),
        ("POST", "/plaza/api/confirm", b'{"owner":"owner-A"}'),
        ("POST", "/plaza/api/advance", b""),
        ("GET", "/plaza/api/state/", b""),
        ("PUT", "/plaza/api/state", b""),
        ("GET", "/PLAZA/api/state", b""),
    )
    blobs = []
    for method, path, body in sequence:
        status, headers, data = handle(method, path, body, store)
        blobs.append((status, headers.get("Allow"), data))
    status, _, data = handle("GET", "/plaza/api/audit", b"", store)
    audit = json.loads(data)
    blobs.append((status, None, data))
    return blobs, audit["summary"]["nodes"]


def test_live_p604_same_seed_audit_root(tmp_path):
    first = RunStore(tmp_path / "first")
    second = RunStore(tmp_path / "second")
    try:
        left = _reject_sequence(first)
        right = _reject_sequence(second)
    finally:
        first._run.close()
        second._run.close()
    assert left[0] == right[0]
    assert left[1] == right[1]
    assert first.state()["seed"] == second.state()["seed"] == 42


@pytest.mark.xfail(
    strict=True,
    raises=AttributeError,
    reason="본문이 str이면 handle이 AttributeError를 호출자에게 전달한다.",
)
def test_live_p604_str_body_contained(tmp_path):
    store = RunStore(tmp_path)
    try:
        before = store.state()
        status, _, data = handle("POST", "/plaza/api/attach", "not-json", store)
        assert status == 400
        assert data == b'{"error":"invalid_json"}'
        assert store.state() == before
    finally:
        store._run.close()


@pytest.mark.xfail(
    strict=True,
    raises=TypeError,
    reason="본문이 None이면 handle이 TypeError를 호출자에게 전달한다.",
)
def test_live_p604_none_body_contained(tmp_path):
    store = RunStore(tmp_path)
    try:
        before = store.state()
        status, _, data = handle("POST", "/plaza/api/attach", None, store)
        assert status == 400
        assert data == b'{"error":"invalid_json"}'
        assert store.state() == before
    finally:
        store._run.close()
