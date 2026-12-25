"""(속성 ID 없음) LIVE-P619에 연결된 확인 화면과 감사 조회 경로를 확인한다."""

import asyncio
import json

import httpx
import pytest

from deploy.builder_app import DEMO_PATHS, MCP_PATHS, BuilderApp, build_app
from deploy.link_routes import (
    GatewayReader,
    LinkApp,
    MemoryReader,
    OfficialReader,
    PublicConfirm,
    official_reader,
    public_id,
    summarize_log,
)
from deploy.local_support import write_token_table
from gateway.host_check import HostCheck, allowed_hosts


_CLI = "주인 확인과 서명은 기존 명령줄 도구에서 진행돼요."


def _hash(prefix16: str, tail: str = "0") -> str:
    body = (prefix16 + tail * 64)[:64]
    return "sha256:" + body


@pytest.fixture
def builder_env(monkeypatch, tmp_path):
    token_path = tmp_path / "tokens.json"
    write_token_table(token_path)
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.setenv("GATEWAY_SCENARIO", "S3")
    monkeypatch.setenv("GATEWAY_CONNECTION_TOKEN", str(token_path))
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / "gateway.sqlite3"))
    monkeypatch.delenv("BUILDER_LINK_ROUTES", raising=False)
    # 링크 경로는 격리 끔에서만 기동한다(LIVE-P772).
    monkeypatch.setenv("BUILDER_SESSION_ISOLATION", "0")
    for name in (
        "GATEWAY_OWNER_PUBKEYS", "GATEWAY_EXTERNAL_TOOLS", "GATEWAY_AUDIT_PATH",
        "BUILDER_MAX_BODY_BYTES", "BUILDER_REQUEST_TIMEOUT_SECONDS",
        "BUILDER_SURFACE", "BUILDER_MCP_SERVER_NAME", "BUILDER_TOOL_NAME_ALIAS",
    ):
        monkeypatch.delenv(name, raising=False)
    return tmp_path


def request(app, method, path, **kwargs):
    async def send():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.request(method, path, **kwargs)

    return asyncio.run(send())


async def _boom(scope, receive, send):
    raise AssertionError("downstream")


def _headers(response, content_type):
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["content-type"] == content_type
    assert int(response.headers["content-length"]) == len(response.content)


def _no_controls(body: bytes):
    lowered = body.decode("utf-8").lower()
    for token in ("<script", "<form", "<button", "<input", "href=", "src=", "http://", "https://"):
        assert token not in lowered


def _app(reader) -> BuilderApp:
    return BuilderApp(_boom, MCP_PATHS, link_app=LinkApp(reader))


class _Pending:
    def __init__(self, rows):
        self.rows = rows

    def pending_snapshot(self):
        return list(self.rows)


class _Caps:
    def __init__(self, items):
        self.items = items

    def all(self):
        return list(self.items)


class _Audit:
    def __init__(self, records):
        self.records = records
        self.audit_root = "sha256:" + "0" * 64


class _Approvals:
    def __init__(self, rows, caps):
        self.pending = _Pending(rows)
        self.capabilities = _Caps(caps)


class _Gateway:
    def __init__(self, rows, caps=(), records=()):
        self.approvals = _Approvals(rows, caps)
        self.audit = _Audit(list(records))
        self.scenario_id = "S3"


class _Capability:
    def __init__(self, action_hash):
        self.action_hash = action_hash
        self.approver_id = "owner-A"
        self.action = "gw.payment.create"
        self.transition_id = "PAY"

    @property
    def record(self):
        raise AssertionError("record")


def _pending_row(action_hash, kind="t2", tool="gw.payment.create", step="PAY", owner="owner-A"):
    return {
        "action_hash": action_hash,
        "tool": tool,
        "transition_id": step,
        "resource_owner": owner,
        "kind": kind,
    }


def test_live_p619_confirm_pages():
    """확인 상태, 이스케이프, 형식 404, 메서드 405."""
    waiting = _hash("abababababababab")
    approved = _hash("cdcdcdcdcdcdcdcd")
    rejected = _hash("efefefefefefefef")
    reader = MemoryReader({
        public_id(waiting): PublicConfirm(
            "대기", "own<er", "tool<name", "PAY", waiting.removeprefix("sha256:")[:8],
            "pending_owner_approval",
        ),
        public_id(approved): PublicConfirm(
            "확인됨", "owner-A", "gw.payment.create", "PAY", approved.removeprefix("sha256:")[:8], "ok",
        ),
        public_id(rejected): PublicConfirm(
            "거부됨", "owner-B", "gw.message.send", "MSG", rejected.removeprefix("sha256:")[:8],
            "bad_approval_signature",
        ),
    }, {"rows": 0, "ok": True, "nodes": {}})
    app = _app(reader)

    page = request(app, "GET", f"/link/confirm/{public_id(waiting)}")
    assert page.status_code == 200
    _headers(page, "text/html; charset=utf-8")
    text = page.text
    assert "own&lt;er" in text and "own<er" not in text
    assert "tool&lt;name" in text and "tool<name" not in text
    assert "대기" in text
    assert "이 단계는 주인 확인을 기다리고 있어요." in text
    assert waiting.removeprefix("sha256:")[:8] in text
    assert public_id(waiting) not in text
    assert "sha256:" not in text
    assert "pending_owner_approval" in text
    assert _CLI in text
    _no_controls(page.content)
    again = request(app, "GET", f"/link/confirm/{public_id(waiting)}")
    assert again.content == page.content
    assert again.headers["cache-control"] == page.headers["cache-control"]

    done = request(app, "GET", f"/link/confirm/{public_id(approved)}")
    assert done.status_code == 200
    assert "주인이 이 단계를 확인했어요." in done.text
    denied = request(app, "GET", f"/link/confirm/{public_id(rejected)}")
    assert "주인이 이 단계를 거부했어요." in denied.text
    assert "bad_approval_signature" in denied.text

    missing = request(app, "GET", "/link/confirm/missing1")
    assert missing.status_code == 404
    assert "없음" in missing.text and "missing1" not in missing.text
    _headers(missing, "text/html; charset=utf-8")
    bad = request(app, "GET", "/link/confirm/abcd.efg")
    assert bad.status_code == 404
    assert bad.content != missing.content
    assert "abcd.efg" not in bad.text and "없음" not in bad.text
    _headers(bad, "text/html; charset=utf-8")
    _no_controls(bad.content)
    short = request(app, "GET", "/link/confirm/abcdefg")
    assert short.content == bad.content
    too_long = request(app, "GET", "/link/confirm/" + "a" * 65)
    assert too_long.content == bad.content
    assert "a" * 65 not in too_long.text
    eight = request(app, "GET", "/link/confirm/" + "b" * 8)
    sixty_four = request(app, "GET", "/link/confirm/" + "c" * 64)
    assert eight.status_code == sixty_four.status_code == 404
    assert eight.content == sixty_four.content == missing.content

    for method in ("POST", "PUT", "HEAD"):
        rejected_method = request(app, method, "/link/audit", content=b"<script>CANARY_BODY</script>")
        assert rejected_method.status_code == 405
        assert rejected_method.headers["allow"] == "GET"
        assert rejected_method.headers["cache-control"] == "no-store"
        assert rejected_method.headers["x-content-type-options"] == "nosniff"
        assert rejected_method.headers["content-type"] == "text/html; charset=utf-8"
        assert b"CANARY_BODY" not in rejected_method.content
        if method != "HEAD":
            _headers(rejected_method, "text/html; charset=utf-8")
            _no_controls(rejected_method.content)

    shared = _hash("aaaaaaaaaaaaaaaa")
    other = _hash("aaaaaaaaaaaaaaaa", "f")
    cap_hash = _hash("1111111111111111")
    deny_hash = _hash("bbbbbbbbbbbbbbbb")
    hidden_hash = _hash("cccccccccccccccc")
    unsafe_hash = _hash("dddddddddddddddd")
    declass_hash = _hash("eeeeeeeeeeeeeeee")
    gateway = _Gateway(
        [
            _pending_row(shared),
            _pending_row(other, tool="gw.message.send", step="MSG"),
            _pending_row(cap_hash),
            _pending_row(declass_hash, kind="declassify", tool="gw.memory.write", step="WD"),
            _pending_row(unsafe_hash, tool="tool<secret"),
        ],
        [_Capability(cap_hash), _Capability(shared)],
        [{
            "decision": "deny",
            "reason_code": "bad_approval_signature",
            "approval_action_hash": deny_hash,
            "owner_id": "owner-C",
            "tool": "gw.payment.create",
            "transition_id": "PAY",
            "plaintext": "CANARY_PLAINTEXT",
            "signature": "CANARY_SIGNATURE_BYTES",
            "path": "/tmp/q772-secret-path",
        }, {
            "decision": "deny",
            "reason_code": "secret_reason_canary",
            "approval_action_hash": hidden_hash,
            "owner_id": "owner-A",
            "tool": "gw.payment.create",
            "transition_id": "PAY",
        }],
    )
    routed = _app(GatewayReader(gateway))
    ambiguous = request(routed, "GET", f"/link/confirm/{public_id(shared)}")
    assert ambiguous.status_code == 404 and "없음" in ambiguous.text
    held = request(routed, "GET", f"/link/confirm/{public_id(cap_hash)}")
    assert held.status_code == 200 and "이 단계는 주인 확인을 기다리고 있어요." in held.text
    assert "확인했어요." not in held.text
    declass = request(routed, "GET", f"/link/confirm/{public_id(declass_hash)}")
    assert "held_pending_declassification" in declass.text
    assert "gw.memory.write" in declass.text
    denied_page = request(routed, "GET", f"/link/confirm/{public_id(deny_hash)}")
    assert denied_page.status_code == 200
    assert "거부했어요." in denied_page.text
    assert "bad_approval_signature" in denied_page.text
    for canary in (b"CANARY_PLAINTEXT", b"CANARY_SIGNATURE_BYTES", b"/tmp/q772-secret-path"):
        assert canary not in denied_page.content
    hidden = request(routed, "GET", f"/link/confirm/{public_id(hidden_hash)}")
    assert hidden.status_code == 404
    assert b"secret_reason_canary" not in hidden.content
    unsafe = request(routed, "GET", f"/link/confirm/{public_id(unsafe_hash)}")
    assert unsafe.status_code == 404
    assert b"tool<secret" not in unsafe.content


def test_live_p619_confirm_real_pending(builder_env, monkeypatch):
    """S3 결제 대기의 공개 요약."""
    monkeypatch.setenv("BUILDER_LINK_ROUTES", "1")
    app = build_app()
    from gateway.demo import PAY_ARGS, intent_id, s3_keys
    from gateway.types import DEMO_TOKENS, ReasonCode

    gateway = app.app.gateway
    actor = DEMO_TOKENS["owner-A"]
    quote = gateway.call(
        actor, "gw.payment.quote", transition_id="QUOTE",
        intent_id=intent_id("S3", "s3.quote"),
    )
    assert quote.reason is ReasonCode.OK
    key_pay, _key_msg = s3_keys()
    pay = gateway.call(
        actor, "gw.payment.create", transition_id="PAY", args=PAY_ARGS,
        idempotency_key=key_pay,
    )
    assert pay.reason is ReasonCode.PENDING_OWNER_APPROVAL
    row = gateway.approvals.pending.pending_snapshot()[0]
    ident = public_id(row["action_hash"])

    async def boom(scope, receive, send):
        raise AssertionError("downstream")

    app.app = boom
    page = request(app, "GET", f"/link/confirm/{ident}")
    assert page.status_code == 200
    assert row["resource_owner"] in page.text
    assert row["tool"] in page.text
    assert row["transition_id"] in page.text
    assert row["action_hash"].removeprefix("sha256:")[:8] in page.text
    assert ident not in page.text
    assert "sha256:" not in page.text
    assert "pending_owner_approval" in page.text
    assert "이 단계는 주인 확인을 기다리고 있어요." in page.text
    for hidden in (b"mock-merchant-01", b"30000", actor.encode(), row["action_hash"].encode(),
                   str(builder_env).encode()):
        assert hidden not in page.content
    _no_controls(page.content)
    _headers(page, "text/html; charset=utf-8")


def test_live_p619_audit_representations(monkeypatch):
    """감사 HTML과 JSON, 캐시 없는 시드 조회, 깨진 체인."""
    calls = []
    sample = {
        "rows": 4,
        "ok": True,
        "nodes": {
            "S1": "sha256:aaaaaaaaa",
            "S2": "sha256:bbbbbbbbb",
            "S3": "sha256:ccccccccc",
            "secret/path": "sha256:ddddddddd",
            "S9": "sha256:" + "e" * 64,
        },
        "when": "2026-12-04T00:00:00Z",
        "path": "/tmp/q772-audit-path",
    }

    def fake(seed):
        calls.append(seed)
        return dict(sample)

    monkeypatch.setattr("deploy.link_routes.audit_summary_for_seed", fake)
    app = _app(official_reader())
    html = request(app, "GET", "/link/audit", headers={"Accept": "text/html"})
    listed = request(app, "GET", "/link/audit", headers={"Accept": "text/html, application/json"})
    typed = request(app, "GET", "/link/audit", headers={"Accept": "application/json;q=1"})
    plain = request(app, "GET", "/link/audit", headers={"Accept": "application/json"})
    near = request(app, "GET", "/link/audit", headers={"Accept": "application/jsonn"})
    assert calls == [42, 42, 42, 42, 42]
    assert html.status_code == near.status_code == 200
    _headers(html, "text/html; charset=utf-8")
    assert "행 수 4" in html.text and "감사 기록이 체인 검증을 통과했어요." in html.text
    assert "sha256:aaaaaaaaa" in html.text
    assert "secret/path" not in html.text
    assert ("e" * 64) not in html.text
    assert "2026-12-04" not in html.text and "/tmp/q772-audit-path" not in html.text
    _no_controls(html.content)
    again = request(app, "GET", "/link/audit", headers={"Accept": "text/html"})
    assert again.content == html.content
    for response in (listed, typed, plain):
        _headers(response, "application/json; charset=utf-8")
        assert json.loads(response.content) == {
            "rows": 4,
            "ok": True,
            "nodes": {
                "S1": "sha256:aaaaaaaaa",
                "S2": "sha256:bbbbbbbbb",
                "S3": "sha256:ccccccccc",
            },
        }
        assert response.content == plain.content
    assert near.headers["content-type"].startswith("text/html")

    broken = summarize_log(
        [{"plaintext": "CANARY_PLAINTEXT", "seq": "bad"}],
        "sha256:" + "0" * 64,
        "S3",
    )
    assert broken == {"rows": 0, "ok": False, "nodes": {}}
    failed = _app(MemoryReader({}, broken))
    body = request(failed, "GET", "/link/audit")
    assert "감사 기록이 체인 검증을 통과하지 못했어요." in body.text
    assert b"CANARY_PLAINTEXT" not in body.content
    raw = request(failed, "GET", "/link/audit", headers={"Accept": "application/json"})
    assert json.loads(raw.content) == {"nodes": {}, "ok": False, "rows": 0}


def test_live_p619_readonly_gateway(builder_env, monkeypatch):
    """확인과 감사 요청이 게이트웨이 상태를 유지한다."""
    monkeypatch.setenv("BUILDER_LINK_ROUTES", "1")
    app = build_app()
    from gateway.demo import PAY_ARGS, intent_id, s3_keys
    from gateway.types import DEMO_TOKENS, ReasonCode

    gateway = app.app.gateway
    actor = DEMO_TOKENS["owner-A"]
    gateway.call(actor, "gw.payment.quote", transition_id="QUOTE",
                 intent_id=intent_id("S3", "s3.quote"))
    key_pay, _key_msg = s3_keys()
    pay = gateway.call(actor, "gw.payment.create", transition_id="PAY", args=PAY_ARGS,
                       idempotency_key=key_pay)
    assert pay.reason is ReasonCode.PENDING_OWNER_APPROVAL
    sqlite_path = builder_env / "gateway.sqlite3"
    ident = public_id(gateway.approvals.pending.pending_snapshot()[0]["action_hash"])

    def snap():
        return (
            gateway.approvals.pending.pending_snapshot(),
            len(gateway.approvals.capabilities.all()),
            len(gateway.audit.records),
            gateway.audit.audit_root,
            gateway.marking,
            sqlite_path.read_bytes(),
        )

    before = snap()
    bodies = []
    for method, path, kwargs in (
        ("GET", f"/link/confirm/{ident}", {}),
        ("GET", f"/link/confirm/{ident}", {}),
        ("GET", "/link/audit", {}),
        ("GET", "/link/audit", {"headers": {"Accept": "application/json"}}),
        ("GET", "/link/confirm/missing1", {}),
        ("GET", "/link/confirm/abcd.efg", {}),
        ("POST", "/link/audit", {"content": b"q772-post-canary"}),
        ("PUT", "/link/confirm/" + ident, {"content": b"q772-put-canary"}),
        ("HEAD", "/link/audit", {}),
    ):
        response = request(app, method, path, **kwargs)
        bodies.append(response.content)
    assert snap() == before
    joined = b"".join(bodies)
    for hidden in (b"mock-merchant-01", b"30000", actor.encode(), b"q772-post-canary",
                   b"q772-put-canary", str(sqlite_path).encode()):
        assert hidden not in joined


def test_live_p619_default_mode(builder_env, monkeypatch):
    """플래그가 1이 아니면 기존 404를 유지한다."""
    app = build_app()
    missing = request(app, "GET", "/no-such-path")
    assert app.link_app is None and app.paths == MCP_PATHS
    for path in ("/link/audit", "/link/confirm/abcdefgh"):
        got = request(app, "GET", path)
        assert got.status_code == 404
        assert got.content == missing.content
        assert got.json() == {"error": "not_found"}
    health = request(app, "GET", "/healthz").content

    for value in ("0", "true", "1 "):
        monkeypatch.setenv("BUILDER_LINK_ROUTES", value)
        held = build_app()
        assert held.link_app is None
        assert request(held, "GET", "/link/audit").content == missing.content

    monkeypatch.setenv("BUILDER_LINK_ROUTES", "1")
    opened = build_app()
    assert opened.paths == MCP_PATHS
    assert isinstance(opened.link_app, LinkApp)
    assert isinstance(opened.link_app.reader, GatewayReader)
    assert request(opened, "GET", "/healthz").content == health

    monkeypatch.setenv("BUILDER_SURFACE", "demo")
    demo = build_app()
    assert demo.paths == DEMO_PATHS
    assert isinstance(demo.link_app.reader, OfficialReader)
    assert demo.link_app.matches("/link/audit") is True
    assert request(demo, "GET", "/demo/health").status_code == 200


def test_live_p619_limits():
    """본문 상한, Host 검사, POST 시간 상한이 읽기 경로 앞에서도 유지된다."""
    app = _app(MemoryReader({}, {"rows": 1, "ok": True, "nodes": {"S3": "sha256:012345678"}}))
    large = request(app, "POST", "/link/audit", content=b"x" * 65537)
    assert large.status_code == 413
    assert large.json() == {"error": "body_too_large"}
    canary = request(app, "POST", "/link/confirm/abcdefgh", content=b"<script>CANARY_BODY</script>")
    assert canary.status_code == 405
    assert b"CANARY_BODY" not in canary.content

    guarded = HostCheck(app, allowed_hosts(None))
    rejected = request(guarded, "GET", "/link/audit", headers={"Host": "evil.example"})
    assert (rejected.status_code, rejected.content) == (400, b'{"error":"invalid_host"}')
    allowed = request(guarded, "GET", "/link/audit", headers={"Host": "127.0.0.1"})
    assert allowed.status_code == 200
    assert "행 수 1" in allowed.text

    class Slow:
        def matches(self, path):
            return path == "/link/audit"

        async def __call__(self, scope, receive, send):
            await asyncio.sleep(1)

    slow = BuilderApp(_boom, MCP_PATHS, timeout_seconds=0.01, link_app=Slow())
    timed = request(slow, "POST", "/link/audit", content=b"{}")
    assert timed.status_code == 504
    assert timed.json() == {"error": "request_timeout"}


def test_live_p619_same_seed_same_audit_root(builder_env, monkeypatch):
    """시드 42 감사 요약을 두 번 만들면 노드별 루트 앞 16자가 같다."""
    monkeypatch.delenv("GATEWAY_AUDIT_PATH", raising=False)
    from deploy.link_routes import audit_summary_for_seed
    from deploy.smoke_local import EXPECTED_V3

    sqlite_path = builder_env / "official.sqlite3"
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(sqlite_path))
    first = audit_summary_for_seed(42)
    second = audit_summary_for_seed(42)
    assert first == second
    assert first["ok"] is True
    assert set(first["nodes"]) == set(EXPECTED_V3)
    for scenario, root in EXPECTED_V3.items():
        assert first["nodes"][scenario] == root[:16]
        assert len(first["nodes"][scenario]) == 16
    assert not sqlite_path.exists()


@pytest.mark.parametrize("host", ["0.0.0.0", "::", "192.0.2.1", "localhost:8765"])
def test_live_p767_links_reject_non_loopback(monkeypatch, host):
    """LIVE-P767. 링크 경로를 켜면 외부 리스너 설정을 기동 전에 거부한다."""
    from deploy.builder_app import build_app

    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.setenv("GATEWAY_SCENARIO", "S1")
    monkeypatch.setenv("BUILDER_LINK_ROUTES", "1")
    monkeypatch.setenv("GATEWAY_MCP_HTTP_HOST", host)
    with pytest.raises(SystemExit, match="BUILDER_LINK_ROUTES.*루프백"):
        build_app()


@pytest.mark.parametrize("host", ["127.0.0.1", "::1", "localhost"])
def test_live_p767_links_allow_loopback(builder_env, monkeypatch, host):
    """LIVE-P767. 링크 경로를 켜도 루프백 바인드 주소에서는 기동한다."""
    monkeypatch.setenv("BUILDER_LINK_ROUTES", "1")
    monkeypatch.setenv("GATEWAY_MCP_HTTP_HOST", host)
    assert isinstance(build_app().link_app, LinkApp)
