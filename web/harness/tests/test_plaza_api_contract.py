"""(속성 ID 없음) LIVE-P657에 연결된 광장 API 계약 시험이다."""

import json
import re
from contextlib import contextmanager
from http.client import HTTPConnection
from pathlib import Path
from threading import Thread

import pytest

from mesh.common import KEY_RE, RULES
from mesh.verify_audit import verify_dir
from mesh.scenarios import m9_plaza as m9
from web.harness.api import API_ROUTES, RunStore
from web.harness.server import Server

LIVE_ENV = {
    "OMNIROUTE_API_KEY": "q810-inert-credential-000000000001",
    "GATEWAY_LLM_BASE_URL": "http://127.0.0.1:1/v1",
    "GATEWAY_LLM_MODEL": "q810-test-model",
}


@contextmanager
def plaza_server(directory):
    store = RunStore(directory)
    try:
        with Server(0, store) as server:
            worker = Thread(target=server.serve_forever)
            worker.start()
            try:
                yield server.server_port, store
            finally:
                server.shutdown()
                worker.join()
    finally:
        store.close()


def requester(port, snapshots):
    def request(case, method, path, body=b""):
        payload = body if isinstance(body, bytes) else json.dumps(body).encode()
        with_http = HTTPConnection("127.0.0.1", port, timeout=60)
        try:
            with_http.request(method, f"/plaza/api/{path}", body=payload)
            reply = with_http.getresponse()
            raw = reply.read()
            snapshots.append((case, method, path, reply.status, dict(reply.getheaders()), raw))
            return json.loads(raw)
        finally:
            with_http.close()

    return request


def replay_trace(request, store):
    request("state", "GET", "state")
    details = request("details", "GET", "state?mode=details")
    assert details["live_ai"] == {"enabled": False, "model": None}
    request("verify", "GET", "verify")
    request("audit", "GET", "audit")
    request("presentation", "GET", "presentation")
    request("blocked", "POST", "advance")
    request("wrong-owner", "POST", "confirm", {"owner": "owner-C"})
    request("attach-invalid", "POST", "attach", {"owner": "owner-A", "adapter": "missing"})
    request("attach-invalid", "POST", "attach", {"owner": "owner-Z", "adapter": "mcp"})
    request("json-error", "POST", "attach", b"{")
    request("json-error", "POST", "confirm", {"owner": 42})
    request("json-error", "POST", "attach", {"owner": "owner-A"})
    request("not-found", "GET", "missing")
    request("method-error", "POST", "state")
    request("body-error", "POST", "run", b" " * 4097)
    request("invalid-input", "POST", "run", {"assistant_mode": "missing"})
    request("invalid-input", "POST", "run", {"owners": True})
    request("invalid-input", "POST", "reset", {"owners": 4})
    request("run", "POST", "run")
    request("attach", "POST", "attach", {"owner": "owner-A", "adapter": "openai"})
    before = request("state", "GET", "state")
    request("live-unavailable", "POST", "run", {"assistant_mode": "live"})
    assert request("state", "GET", "state") == before

    roots = {}
    for owners in (2, 3):
        request("run", "POST", "run", {"assistant_mode": "replay", "owners": owners})
        state = request("reset", "POST", "reset", {"owners": owners})
        if owners == 2:
            request("unknown-owner", "POST", "attach", {"owner": "owner-C", "adapter": "mcp"})
            request("unknown-owner", "POST", "confirm", {"owner": "owner-C"})
        for owner in state["owners"]:
            request("attach", "POST", "attach", {"owner": owner, "adapter": "openai"})
        result = request("advance", "POST", "advance")
        request("advance", "POST", "advance")
        request("attach-invalid", "POST", "attach", {"owner": "owner-A", "adapter": "mcp"})
        request("wrong-owner", "POST", "confirm", {"owner": "owner-B"})
        for _ in range(100):
            state = result["state"]
            if state["done"]:
                break
            step = next(step for step in state["steps"] if step["n"] == state["next"])
            owner = step["confirm_by"]
            if owner:
                result = request("confirm", "POST", "confirm", {"owner": owner})
            else:
                result = request("advance", "POST", "advance")
        else:
            raise AssertionError("광장 실행이 끝나지 않았다.")
        request("advance", "POST", "advance")
        audit = request("audit", "GET", "audit")
        verified = request("verify", "GET", "verify")
        request("presentation", "GET", "presentation")
        request("export", "GET", "export")
        assert audit["summary"]["ok"] and verified["ok"]
        assert verified["pin"] == {"owners": owners, "matches": True}
        directory = store._run.audit_dir()
        checked = m9.verify_nodes(directory) if owners == 3 else verify_dir(directory)
        assert checked["ok"]
        roots[owners] = {node: info["audit_root"] for node, info in checked["nodes"].items()}
        assert roots[owners].keys() == set(m9.NODE_ORDER[:owners + 2])
        assert audit["summary"]["nodes"] == {node: root[:16] for node, root in roots[owners].items()}
        assert {node: chain["root"] for node, chain in verified["chains"].items()} == audit["summary"]["nodes"]
    request("reset", "POST", "reset")
    return roots


def live_trace(request):
    details = request("details", "GET", "state?mode=details")
    assert details["live_ai"] == {"enabled": True, "model": LIVE_ENV["GATEWAY_LLM_MODEL"]}
    created = request("live-run", "POST", "run", {"assistant_mode": "live"})
    assert request("live-state", "GET", "state") == created
    assert request("live-state", "GET", "state?mode=details") == created
    assert request("live-blocked", "POST", "advance")["state"] == created
    assert request("live-export", "GET", "export")["state"] == created
    request("reset", "POST", "reset")


CONTRACT = Path(__file__).resolve().parents[3] / "handoff/plaza-api-contract.md"
OWNERS = set(m9.OWNERS)
NODES = set(m9.NODE_ORDER)
LITERALS = {
    "run-id": {"m9", "m9-2owner"},
    "owner": OWNERS,
    "node": NODES,
    "kind": {"read", "write", "declassify", "revoke"},
    "status": {"blocked", "ready", "waiting_confirm", "done"},
    "decision": {"allow", "deny", "pending"},
    "conf": {"L1_TEAM", "L3_PRIVATE"},
    "integ": {"HIGH"},
    "adapter": {"anthropic", "gemini", "mcp", "openai"},
    "replay": {"replay"},
    "live": {"live"},
    "blocked": {"blocked"},
    "notice": {"실제 AI: 재현 보장 없음"},
}
PATTERNS = {
    "step-id": r"[1-9][0-9]*",
    "audit-id": r"(?:gateway|shared|private-[ABC]):[0-9]+",
    "hex8": r"[0-9a-f]{8}",
    "hex64": r"[0-9a-f]{64}",
    "sha256": r"sha256:[0-9a-f]{64}",
    "root": r"sha256:[0-9a-f]{9}",
    "chain-root": r"(?:sha256:[0-9a-f]{9})?",
}


def read_contract():
    routes, shapes = {}, {}
    for line in CONTRACT.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) == 7 and cells[1] in {"GET", "POST"}:
            case, method, path, _, status, shape, reason = cells
            key = (case, method, path)
            assert key not in routes
            routes[key] = (int(status), shape, reason)
        if len(cells) == 2 and re.fullmatch(r"[A-Z][A-Za-z]+", cells[0]):
            shape, spec = cells
            assert shape not in shapes
            shapes[shape] = spec.split()
    return routes, shapes


def fields_for(shapes, shape, value):
    fields = {}
    for token in shapes[shape]:
        if token.startswith("+"):
            fields.update(fields_for(shapes, token[1:], value))
            continue
        field, kind = token.split(":")
        field, _, steps = field.partition("@")
        if not steps or value["n"] in {int(n) for n in steps.split(",")}:
            fields[field] = kind
    return fields


def check_value(value, kind, shapes, location):
    if kind.endswith("?"):
        if value is not None:
            check_value(value, kind[:-1], shapes, location)
    elif kind.endswith("[]"):
        assert type(value) is list, location
        for i, child in enumerate(value):
            check_value(child, kind[:-2], shapes, f"{location}[{i}]")
    elif kind.startswith("map("):
        assert type(value) is dict, location
        key_kind, value_kind = kind[4:-1].split(",")
        for key, child in value.items():
            check_value(key, key_kind, shapes, location)
            check_value(child, value_kind, shapes, f"{location}.{key}")
    elif kind in shapes:
        assert type(value) is dict, location
        fields = fields_for(shapes, kind, value)
        assert value.keys() == fields.keys(), location
        for field, field_kind in fields.items():
            check_value(value[field], field_kind, shapes, f"{location}.{field}")
    elif kind in LITERALS:
        assert type(value) is str and value in LITERALS[kind], location
    elif kind in PATTERNS:
        assert type(value) is str and re.fullmatch(PATTERNS[kind], value), location
    elif kind in {"seed", "owner-count", "uint", "http"}:
        assert type(value) is int, location
        bounds = {"seed": (42, 42), "owner-count": (2, 3), "http": (100, 599)}
        low, high = bounds.get(kind, (0, float("inf")))
        assert low <= value <= high, location
    else:
        assert kind in {"str", "bool", "true", "false"}, kind
        assert type(value) is (str if kind == "str" else bool), location
        if kind in {"true", "false"}:
            assert value is (kind == "true"), location


def check_storage_keys(value, location, path=(), known_key=None):
    prefixes = tuple(RULES[rule]["key_prefix"] for rule in (m9.PLAZA_RULE_ID, m9.MEETUP_RULE_ID))
    slots = {*m9.PROFILE_SLOTS.values(), m9.MEETUP_SLOT, m9.REJECT_SLOT}
    if isinstance(value, dict):
        known_steps = dict(zip((2, 5, 8), m9.PROFILE_KEYS, strict=True))
        known_hit = False
        for field, item in value.items():
            check_storage_keys(field, location)
            allowed_key = None
            if (path, field) in {
                (("steps", "[]"), "label"),
                (("state", "steps", "[]"), "label"),
                (("steps", "[]"), "summary_ko"),
            }:
                allowed_key = known_steps.get(value.get("n"))
            known_hit |= check_storage_keys(item, location, (*path, field), allowed_key)
        return known_hit
    if isinstance(value, list):
        known_hit = False
        for item in value:
            known_hit |= check_storage_keys(item, location, (*path, "[]"))
        return known_hit
    if isinstance(value, str):
        hits = {key for key in re.findall(r"[a-z0-9-]+", value)
                if KEY_RE.fullmatch(key) and (key in slots or key.startswith(prefixes))}
        assert hits <= ({known_key} if known_key else set()), (location, path)
        return bool(hits)
    return False


def check_responses(snapshots):
    routes, shapes = read_contract()
    assert set(routes) == {(case, method, path) for case, method, path, *_ in snapshots}
    observed = {f"/plaza/api/{path}" for (_, _, path), (status, _, _) in routes.items()
                if status == 200 and "?" not in path}
    assert observed == API_ROUTES.keys()

    forbidden = (*m9.PRIVATE_TEXTS.values(), LIVE_ENV["OMNIROUTE_API_KEY"],
                 LIVE_ENV["GATEWAY_LLM_BASE_URL"])
    credentials = re.compile(r"\b(?:sk-[A-Za-z0-9_-]{16,}|Bearer [A-Za-z0-9._-]+)|"
                             r"(?<![\w-])[A-Za-z0-9_-]{86}==")
    for case, method, path, status, headers, raw in snapshots:
        location = f"{method} {path} ({case})"
        expected_status, shape, reason = routes[case, method, path]
        assert status == expected_status, location
        assert headers["Content-Type"] == "application/json; charset=utf-8", location
        if status == 405:
            assert headers["Allow"] == "GET", location
        if path == "export":
            assert headers["Content-Disposition"] == 'attachment; filename="harness-plaza-run.json"'
        value = json.loads(raw)
        text = raw.decode()
        assert not any(item in text for item in forbidden), location
        assert not credentials.search(text), location
        check_storage_keys(value, location)
        check_value(value, shape, shapes, location)
        canonical = value
        if shape == "Presentation":
            # 단계 번호는 서비스에서 정수 키로 정렬한 뒤 JSON 문자열 키가 된다.
            canonical = {**value, "decisions": {int(n): item for n, item in value["decisions"].items()}}
        assert text == json.dumps(canonical, ensure_ascii=False, sort_keys=True, separators=(",", ":")), location
        if reason:
            assert value.get("error", value.get("reason")) == reason, location


@pytest.fixture(scope="module")
def observations(tmp_path_factory):
    directory = tmp_path_factory.mktemp("q810")
    first, second, live = [], [], []
    with pytest.MonkeyPatch.context() as env:
        env.delenv("HARNESS_ALLOWED_HOSTS", raising=False)
        for name in LIVE_ENV:
            env.delenv(name, raising=False)
        with plaza_server(directory / "first") as (port, store):
            first_roots = replay_trace(requester(port, first), store)
        with plaza_server(directory / "second") as (port, store):
            second_roots = replay_trace(requester(port, second), store)
            for name, value in LIVE_ENV.items():
                env.setenv(name, value)
            live_trace(requester(port, live))
    return first, second, live, first_roots, second_roots


def test_live_p657_contract_and_reproducibility(observations):
    first, second, live, first_roots, second_roots = observations
    check_responses(first + live)
    assert first == second
    assert first_roots == second_roots


class KnownProfileKeyExposure(AssertionError):
    pass


@pytest.mark.xfail(strict=True, raises=KnownProfileKeyExposure,
                   reason="2·5·8단계의 label과 summary_ko에 공용 프로필 키가 포함된다.")
def test_live_p657_step_text_excludes_profile_keys(tmp_path, monkeypatch):
    monkeypatch.delenv("HARNESS_ALLOWED_HOSTS", raising=False)
    with plaza_server(tmp_path) as (port, _):
        request = requester(port, [])
        state = request("state", "GET", "state")
        for owner in state["owners"]:
            request("attach", "POST", "attach", {"owner": owner, "adapter": "openai"})
        progress = request("advance", "POST", "advance")
    state_exposes_key = check_storage_keys(state, "GET state")
    progress_exposes_key = check_storage_keys(progress, "POST advance")
    if state_exposes_key or progress_exposes_key:
        raise KnownProfileKeyExposure("기밀 해제 단계 설명에 공용 프로필 키가 포함된다.")
