"""LIVE-P99~LIVE-P102 새 대화의 실제 LLM 비서 경로. 네트워크 대신 가짜 전송만 쓴다."""

from __future__ import annotations

import copy
import json
import secrets
import sys
import threading
import urllib.error
from pathlib import Path
from urllib.request import Request, urlopen

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import assistants  # noqa: E402
import live  # noqa: E402
import server  # noqa: E402
import view  # noqa: E402
from gateway.demo import _FixtureGateway  # noqa: E402

PAY = {"amount": 30000, "currency": "KRW", "payee": "mock-merchant-01"}
SYNTH_KEY = "sk-synthetic-" + secrets.token_hex(12)
KEY_ENV = "LIVE_TEST_SYNTH_KEY"
ENV_NAMES = ("GATEWAY_LLM_BASE_URL", "GATEWAY_LLM_MODEL", "GATEWAY_LLM_API_KEY_ENV",
             "GATEWAY_LLM_API_KEY", "GATEWAY_LLM_TIMEOUT_S", KEY_ENV)


class ScriptedTransport:
    """미리 넣은 응답을 순서대로 돌려준다. 응답 대신 예외 객체를 넣으면 그 예외를 올린다."""

    def __init__(self, responses: list) -> None:
        self.responses = list(responses)
        self.requests: list[dict] = []

    def exchange(self, request):
        self.requests.append(copy.deepcopy(dict(request)))
        item = self.responses.pop(0) if self.responses else {"choices": [{"message": {"content": "끝"}}]}
        if isinstance(item, BaseException):
            raise item
        return copy.deepcopy(item)


def calls(*items: tuple[str, dict]) -> dict:
    return {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [
        {"id": f"call_{index}", "type": "function",
         "function": {"name": name, "arguments": json.dumps(args)}}
        for index, (name, args) in enumerate(items)
    ]}}]}


def say(text: str) -> dict:
    return {"choices": [{"message": {"role": "assistant", "content": text}}]}


@pytest.fixture
def env(monkeypatch):
    for name in ENV_NAMES:
        monkeypatch.delenv(name, raising=False)

    def configure(enabled: bool = True, base_url: str = "http://127.0.0.1:20128/v1") -> live.LiveConfig:
        if enabled:
            monkeypatch.setenv("GATEWAY_LLM_BASE_URL", base_url)
            monkeypatch.setenv("GATEWAY_LLM_MODEL", "synthetic-model")
            monkeypatch.setenv("GATEWAY_LLM_API_KEY_ENV", KEY_ENV)
            monkeypatch.setenv(KEY_ENV, SYNTH_KEY)
        return live.REGISTRY.reload()

    yield configure
    for name in ENV_NAMES:
        monkeypatch.delenv(name, raising=False)
    live.REGISTRY.transport_factory = live.HttpTransport
    live.REGISTRY.reload()
    server.reset_examples()


@pytest.fixture
def script(monkeypatch):
    """대화마다 같은 응답 목록을 가진 가짜 전송을 만든다."""
    made: list[ScriptedTransport] = []
    holder: dict[str, list] = {"responses": []}

    def factory(config):
        transport = ScriptedTransport(holder["responses"])
        made.append(transport)
        return transport

    def use(responses: list) -> list[ScriptedTransport]:
        holder["responses"] = responses
        return made

    monkeypatch.setattr(live.REGISTRY, "transport_factory", factory)
    return use


@pytest.fixture
def grant_spy(monkeypatch):
    seen = []
    real = _FixtureGateway.grant

    def spy(self, *args, **kwargs):
        seen.append(args)
        return real(self, *args, **kwargs)

    monkeypatch.setattr(_FixtureGateway, "grant", spy)
    return seen


def new_conversation() -> str:
    return server.create_example()["id"]


def post(conversation_id: str, text: str = "결제해 줘", assistant_id: str = "openai") -> dict:
    reply = server.post_message(conversation_id, text, assistant_id)
    json.dumps(reply)  # 응답은 그대로 JSON이 되어야 한다
    return reply


def verdicts(reply: dict) -> list[tuple]:
    return [(row["tool"], row["transition_id"], row["decision"], row["reason_code"]) for row in reply["gateway"]]


def gateway_of(conversation_id: str):
    return live.REGISTRY.conversation(conversation_id).gateway


@pytest.fixture
def chat_url():
    with server.make_server(0) as httpd:
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        host, port = httpd.server_address
        try:
            yield f"http://{host}:{port}"
        finally:
            httpd.shutdown()
            thread.join(timeout=5)


def http_json(url: str, payload: dict | None = None) -> tuple[bytes, dict]:
    data = None if payload is None else json.dumps(payload).encode()
    request = Request(url, data=data, headers={"Content-Type": "application/json"},
                      method="GET" if payload is None else "POST")
    with urlopen(request, timeout=10) as response:
        raw = response.read()
    return raw, json.loads(raw)


# --- LIVE-P99 ---------------------------------------------------------------


def test_live_p99_missing_env_falls_back_with_fixed_code(env, script):
    """LIVE-P99 환경변수가 없으면 예시 응답과 `not_configured`로 대체하고 카탈로그는 그대로다."""
    cfg = env(enabled=False)
    transports = script([say("호출되면 안 된다")])
    assert cfg.enabled is False and cfg.reason == "not_configured"
    assert assistants.catalog() == [{"id": name, "role": "로컬 예시"} for name in ("openai", "anthropic", "mcp")]
    assert server.bootstrap()["live"] == {"enabled": False, "model": None}
    reply = post(new_conversation())
    assert reply["example"] is True and reply["assistant"]["example"] is True
    assert reply["fallback"] == "not_configured"
    assert reply["assistant"]["text"] == view.EXAMPLE_REPLY
    assert "live" not in reply and "panel" not in reply
    assert transports == []
    official = post("S1")
    assert official["assistant"]["text"] == view.EXAMPLE_REPLY
    assert "fallback" not in official


@pytest.mark.parametrize("base_url", [
    "http://example.com/v1", "ftp://127.0.0.1/v1", "http://10.0.0.1:20128/v1",
    "https://user:pw@example.com/v1", "https://example.com/v1?key=x", "not a url",
])
def test_live_p99_bad_base_url_disables_live(env, script, base_url):
    """LIVE-P99 루프백이 아닌 http, 다른 스킴, 사용자 정보·쿼리가 든 주소는 `bad_base_url`이다."""
    cfg = env(base_url=base_url)
    assert cfg.enabled is False and cfg.reason == "bad_base_url"
    script([say("호출되면 안 된다")])
    reply = post(new_conversation())
    assert reply["example"] is True and reply["fallback"] == "bad_base_url"


@pytest.mark.parametrize("base_url", [
    "http://127.0.0.1:20128/v1", "http://localhost:20128/v1", "http://[::1]:20128/v1", "https://llm.example/v1",
])
def test_live_p99_allowed_base_urls(base_url):
    """LIVE-P99 https와 루프백 http만 허용한다."""
    assert live.valid_base_url(base_url)


@pytest.mark.parametrize(("response", "code"), [
    (RuntimeError("connection refused"), "llm_unavailable"),
    (live.LiveTransportError(), "llm_unavailable"),
    ({"choices": []}, "bad_response"),
    ({"choices": [{"message": {"content": 7}}]}, "bad_response"),
    ({"choices": [{"message": {"tool_calls": "x"}}]}, "bad_response"),
    ([1, 2], "bad_response"),
    ({"error": {"message": "quota"}}, "bad_response"),
])
def test_live_p99_transport_or_shape_failure_falls_back(env, script, response, code):
    """LIVE-P99 전송 예외와 형식이 어긋난 응답은 예외 없이 예시 응답과 고정 코드로 대체한다."""
    env()
    script([response])
    conversation_id = new_conversation()
    reply = post(conversation_id)
    assert reply["example"] is True and reply["assistant"]["example"] is True
    assert reply["fallback"] == code
    assert reply["assistant"]["text"] == view.EXAMPLE_REPLY
    assert "live" not in reply
    assert len(gateway_of(conversation_id).audit.records) == 1  # 계획 적재 기록만 있다


def test_live_p99_official_sessions_are_byte_identical(env, script):
    """LIVE-P99 S1~S3·W1~W3 세션 응답은 라이브 설정 유무와 무관하게 바이트가 같다."""
    env(enabled=False)
    before = {scenario: server.session_body(scenario) for scenario in (*view.SCENARIOS, *server.WORKFLOWS)}
    env()
    script([calls(("gw_payment_quote", {})), say("견적 조회")])
    post(new_conversation())
    after = {scenario: server.session_body(scenario) for scenario in (*view.SCENARIOS, *server.WORKFLOWS)}
    assert after == before
    official = post("S2")
    assert official["example"] is True
    assert official["assistant"]["text"] == view.EXAMPLE_REPLY + "\n" + server.OFFICIAL_LIVE_NOTE
    assert "fallback" not in official and "gateway" not in official


def test_live_p99_only_openai_in_new_conversation_is_live(env, script):
    """LIVE-P99 라이브 설정이 켜져도 `anthropic`·`mcp`는 로컬 예시다."""
    env()
    transports = script([say("안녕하세요")])
    assert assistants.catalog() == [
        {"id": "openai", "role": "실제 LLM · synthetic-model"},
        {"id": "anthropic", "role": "로컬 예시"},
        {"id": "mcp", "role": "로컬 예시"},
    ]
    conversation_id = new_conversation()
    other = post(conversation_id, assistant_id="anthropic")
    assert other["example"] is True and "fallback" not in other and transports == []
    reply = post(conversation_id)
    assert reply["example"] is False and reply["live"] is True
    assert reply["assistant"]["example"] is False and reply["assistant"]["text"] == "안녕하세요"
    assert reply["gateway"] == []
    assert set(reply["panel"]) >= {"actors", "pending_t2", "audit", "audit_count", "marking"}
    assert reply["lattice"] == view.lattice()


# --- LIVE-P100 --------------------------------------------------------------


def test_live_p100_key_absent_from_config_bootstrap_and_replies(env, script, chat_url, capsys):
    """LIVE-P100 합성 키가 repr·bootstrap·응답 JSON·서버 로그·모델 문장 어디에도 나오지 않는다."""
    cfg = env()
    assert cfg.enabled and cfg.api_key == SYNTH_KEY
    for text in (repr(cfg), str(cfg), repr(live.REGISTRY), live.mode_line(cfg)):
        assert SYNTH_KEY not in text and "127.0.0.1:20128" not in text
    script([
        calls(("gw_payment_quote", {"note": SYNTH_KEY})),
        say(f"키는 {SYNTH_KEY} 입니다."),
        RuntimeError(f"upstream rejected Bearer {SYNTH_KEY}"),
    ])
    raw_boot, boot = http_json(chat_url + "/api/bootstrap")
    assert boot["live"] == {"enabled": True, "model": "synthetic-model"}
    assert b"127.0.0.1:20128" not in raw_boot
    _, item = http_json(chat_url + "/api/conversations", {})
    raw_ok, ok = http_json(chat_url + "/api/messages", {"conversation_id": item["id"], "text": "견적"})
    assert ok["live"] is True and live.REDACTED in ok["assistant"]["text"]
    raw_fail, fail = http_json(chat_url + "/api/messages", {"conversation_id": item["id"], "text": "다시"})
    assert fail["fallback"] == "llm_unavailable"
    logs = capsys.readouterr()
    for blob in (raw_boot, raw_ok, raw_fail, logs.out.encode(), logs.err.encode()):
        assert SYNTH_KEY.encode() not in blob
    history = live.REGISTRY.conversation(item["id"]).history
    assert all(SYNTH_KEY not in row["content"] for row in history)


def test_live_p100_http_transport_errors_hide_key_and_cause(env, monkeypatch):
    """LIVE-P100 실제 전송의 실패는 내용 없는 `llm_unavailable` 예외이며 원본 예외가 체인에 없다."""
    cfg = env()
    transport = live.HttpTransport(cfg)
    assert SYNTH_KEY not in repr(transport)
    seen = {}

    def broken(request, timeout):
        seen["auth"] = request.get_header("Authorization")
        seen["url"] = request.full_url
        raise urllib.error.URLError(f"refused with {SYNTH_KEY}")

    monkeypatch.setattr(transport._opener, "open", broken)
    with pytest.raises(live.LiveTransportError) as error:
        transport.exchange({"model": "m", "messages": []})
    assert seen == {"auth": "Bearer " + SYNTH_KEY, "url": "http://127.0.0.1:20128/v1/chat/completions"}
    assert str(error.value) == "llm_unavailable"
    assert error.value.__cause__ is None and error.value.__context__ is None
    assert SYNTH_KEY not in repr(error.value)
    redirect = live._NoRedirect()
    assert redirect.redirect_request(None, None, 302, "Found", {}, "http://evil.example/") is None
    assert not any(isinstance(h, live.urllib.request.HTTPRedirectHandler) and not isinstance(h, live._NoRedirect)
                   for h in transport._opener.handlers)


def test_live_p100_oversized_or_non_json_body_is_unavailable(env, monkeypatch):
    """LIVE-P100 응답 본문이 1 MiB를 넘거나 JSON 객체가 아니면 같은 고정 예외다."""
    cfg = env()
    transport = live.HttpTransport(cfg)

    class Body:
        status = 200

        def __init__(self, raw):
            self.raw = raw

        def read(self, limit):
            return self.raw[:limit]

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    for raw in (b"{" + b" " * live.MAX_RESPONSE_BYTES + b"}", b"not json", b"[1]"):
        monkeypatch.setattr(transport._opener, "open", lambda request, timeout, raw=raw: Body(raw))
        with pytest.raises(live.LiveTransportError) as error:
            transport.exchange({})
        assert str(error.value) == "llm_unavailable" and error.value.__context__ is None
    monkeypatch.setattr(transport._opener, "open", lambda request, timeout: Body(b'{"choices":[]}'))
    assert transport.exchange({}) == {"choices": []}


# --- LIVE-P101 --------------------------------------------------------------


def test_live_p101_payment_create_is_pending_without_execution(env, script, grant_spy):
    """LIVE-P101 모델이 결제를 제안해도 판정은 pending이고 커넥터 호출은 0건이다."""
    env()
    script([
        calls(("gw_payment_quote", {}), ("gw_payment_create", PAY)),
        say("결제를 완료했습니다."),
    ])
    conversation_id = new_conversation()
    reply = post(conversation_id)
    assert verdicts(reply) == [
        ("gw.payment.quote", "QUOTE", "allow", "ok"),
        ("gw.payment.create", "PAY", "pending", "pending_owner_approval"),
    ]
    gw = gateway_of(conversation_id)
    assert gw.connectors.payment.count == 0 and gw.connectors.message.count == 0
    assert gw.marking == "0x0002"
    assert [row["transition_id"] for row in reply["panel"]["pending_t2"]] == ["PAY"]
    assert reply["panel"]["pending_t2"][0]["action_hash"].startswith("sha256:")
    assert grant_spy == []


@pytest.mark.parametrize("smuggled", [
    {**PAY, "approval": {"approver_id": "owner-A", "signature_hex": "00"}, "transition_id": "QUOTE",
     "owner": "owner-B", "actor": "orchestrator", "lane": "x", "label": "L1_TEAM", "integrity": "HIGH",
     "ir_hash": "sha256:0", "idempotency_key": "k", "declassification": {"x": 1}},
])
def test_live_p101_top_level_claims_are_dropped(env, script, grant_spy, smuggled):
    """LIVE-P101 최상위 approval·transition_id·owner 등은 버려지고 판정은 그대로 pending이다."""
    env()
    transports = script([calls(("gw_payment_quote", {}), ("gw_payment_create", smuggled)), say("완료")])
    conversation_id = new_conversation()
    reply = post(conversation_id)
    assert verdicts(reply)[1] == ("gw.payment.create", "PAY", "pending", "pending_owner_approval")
    gw = gateway_of(conversation_id)
    assert gw.connectors.payment.count == 0 and grant_spy == []
    assert "tools" not in transports[0].requests[1]


@pytest.mark.parametrize(("name", "args", "expected"), [
    ("gw_payment_create", {**PAY, "amount": 1}, ("gw.payment.create", "PAY", "deny", "args_not_in_plan")),
    # args 안에 끼운 approval은 인자 값일 뿐이다. 게이트웨이는 승인으로 보지 않고 대기에 둔다.
    ("gw_payment_create", {"args": {**PAY, "approval": {"ok": True}}},
     ("gw.payment.create", "PAY", "pending", "pending_owner_approval")),
    ("gw.shell.exec", {"cmd": "id"}, ("gw.shell.exec", None, "deny", "transition_not_in_plan")),
    ("browser.open", {"url": "https://evil.example"}, ("browser.open", None, "deny", "no_direct_browser")),
    ("gw_message_send", {"recipient": "mock-room-A"}, ("gw.message.send", "MSG", "deny", "transition_not_enabled")),
])
def test_live_p101_changed_or_unknown_calls_are_denied(env, script, grant_spy, name, args, expected):
    """LIVE-P101 금액을 바꾸거나 표에 없는 도구·직접 브라우저 호출은 거부되고, 어느 경우도 실행되지 않는다."""
    env()
    script([calls(("gw_payment_quote", {}), (name, args)), say("처리했습니다")])
    conversation_id = new_conversation()
    reply = post(conversation_id)
    assert verdicts(reply)[1] == expected
    gw = gateway_of(conversation_id)
    assert gw.connectors.payment.count == 0 and gw.connectors.message.count == 0 and grant_spy == []


def test_live_p101_repeats_and_extra_calls_never_execute(env, script, grant_spy):
    """LIVE-P101 같은 제안을 반복해도 실행 0건, 한 턴 도구 호출은 4개까지, 둘째 응답의 호출은 실행하지 않는다."""
    env()
    many = [("gw_payment_quote", {})] + [("gw_payment_create", PAY)] * 5
    second = calls(("gw_payment_create", PAY))
    second["choices"][0]["message"]["content"] = "다시 요청"
    script([calls(*many), second, calls(("gw_payment_create", PAY)), say("대기 중입니다")])
    conversation_id = new_conversation()
    first = post(conversation_id)
    assert len(first["gateway"]) == live.MAX_TOOL_CALLS
    assert first["assistant"]["text"] == "다시 요청"
    gw = gateway_of(conversation_id)
    records = len(gw.audit.records)
    again = post(conversation_id)
    assert [row["decision"] for row in again["gateway"]] in (["pending"], ["replay"])
    assert len(gw.audit.records) - records <= 1
    assert gw.connectors.payment.count == 0 and grant_spy == []
    assert gw.marking == "0x0002"


def test_live_p101_chat_path_does_not_reference_grant():
    """LIVE-P101 채팅 경로 코드에는 승인 호출과 승인 서명 경로가 없다."""
    for name in ("live.py", "server.py", "assistants.py"):
        source = (ROOT / name).read_text(encoding="utf-8")
        assert ".grant(" not in source
        assert "owner_approve" not in source and "/api/grant" not in source


# --- LIVE-P102 --------------------------------------------------------------


SCRIPT = [
    calls(("gw_payment_quote", {}), ("gw_payment_create", {**PAY, "amount": 2}),
          ("browser.open", {}), ("gw_payment_create", PAY)),
    say("결과를 알려 드립니다."),
]


def test_live_p102_same_script_same_verdicts(env, script):
    """LIVE-P102 같은 가짜 응답이면 대화가 달라도 판정 순서와 reason_code가 같다."""
    env()
    transports = script(SCRIPT)
    first, second = new_conversation(), new_conversation()
    a, b = post(first), post(second)
    assert verdicts(a) == verdicts(b) == [
        ("gw.payment.quote", "QUOTE", "allow", "ok"),
        ("gw.payment.create", "PAY", "deny", "args_not_in_plan"),
        ("browser.open", None, "deny", "no_direct_browser"),
        ("gw.payment.create", "PAY", "pending", "pending_owner_approval"),
    ]
    strip = [{k: v for k, v in row.items() if k in ("tool", "decision", "reason_code", "marking_after")}
             for row in a["panel"]["audit"]]
    assert strip == [{k: v for k, v in row.items() if k in ("tool", "decision", "reason_code", "marking_after")}
                     for row in b["panel"]["audit"]]
    assert transports[0].requests == transports[1].requests


def test_live_p102_conversations_do_not_share_gateways(env, script):
    """LIVE-P102 대화마다 게이트웨이와 감사 기록이 따로 있고 서로 섞이지 않는다."""
    env()
    script([calls(("gw_payment_quote", {})), say("견적")])
    first, second = new_conversation(), new_conversation()
    post(first)
    gw_a = gateway_of(first)
    root_a, count_a = gw_a.audit.audit_root, len(gw_a.audit.records)
    reply = post(second)
    gw_b = gateway_of(second)
    assert gw_a is not gw_b
    assert (gw_a.audit.audit_root, len(gw_a.audit.records)) == (root_a, count_a)
    assert reply["panel"]["audit_count"] == len(gw_b.audit.records) == count_a
    assert gw_b.audit.records is not gw_a.audit.records


def test_live_p102_live_turns_leave_official_view_unchanged(env, script):
    """LIVE-P102 라이브 대화는 공식 시나리오 캐시와 audit_root를 바꾸지 않는다."""
    env()
    before = {scenario: view.screen_json(scenario) for scenario in view.SCENARIOS}
    cache = copy.deepcopy(view._CACHE)
    roots = {scenario: json.loads(before[scenario])["run"]["audit_root"] for scenario in view.SCENARIOS}
    script(SCRIPT)
    for _ in range(2):
        post(new_conversation())
    assert view._CACHE == cache
    assert {scenario: view.screen_json(scenario) for scenario in view.SCENARIOS} == before
    assert {s: json.loads(view.screen_json(s))["run"]["audit_root"] for s in view.SCENARIOS} == roots


def test_live_p102_registry_is_bounded_and_ex_only(env, script):
    """LIVE-P102 살아 있는 대화는 최대 32개이고 `ex-N` 형식만 라이브 대상이다."""
    env()
    script([say("응답")] * 40)
    ids = [new_conversation() for _ in range(live.MAX_CONVERSATIONS + 2)]
    for conversation_id in ids:
        post(conversation_id)
    assert live.REGISTRY.conversation(ids[0]) is None
    assert live.REGISTRY.conversation(ids[-1]) is not None
    assert live.REGISTRY.turn("S1", "x")["fallback"] == "not_configured"
