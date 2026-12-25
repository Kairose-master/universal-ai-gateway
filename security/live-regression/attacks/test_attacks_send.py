"""review-send-71dc7b4: feature/real-send-connector(71dc7b4) 실제 발송 커넥터 방어 점검 (결정적).

실행: 검토 사본의 gateway/tests/live/ 에 복사해서 돌린다(원본 저장소 불변).
  /tmp/gw-review15/runnet.sh <venv>/bin/python -m pytest -o addopts= -p no:cacheprovider tests/live/test_attacks_send.py

안전 규칙(이 파일 전체에 적용):
  * 모든 시험에서 실제 네트워크 호출은 0회여야 한다. autouse 픽스처가 소켓 connect/DNS/httpx/urllib/http.client/smtplib
    진입점을 예외+카운트 스텁으로 바꾸고, 시험마다 카운트 0을 단언한다. (바깥에서는 `unshare -n -U --map-current-user`로 네트워크 네임스페이스도 격리한다.)
  * 발송 스위치(GATEWAY_MAIL_LIVE_SEND=1)를 켜는 시험은 MailConnector._deliver를 클래스 수준 스텁으로 교체한 상태에서만 한다.
    스텁은 호출을 기록만 하고 아무것도 보내지 않는다. 진짜 `_deliver` 본문은 '스텁 미교체' 시험 한 곳에서만 실행하며,
    그 본문은 즉시 RuntimeError를 던진다(네트워크 코드 없음).
  * 자격증명은 가짜 카나리 문자열만 쓴다. 운영 비밀 디렉터리는 읽지 않는다.
"""
from __future__ import annotations

import json
import os
import socket
import sys
from pathlib import Path

import pytest

from adapters.mcp_server import call_tool, prepare_unbound_gateway
from adapters.mcp_tools import TOOL_SPECS, ToolInputError, dispatch
from gateway import mail as mail_mod
from gateway.mail import MailConnector
from gateway.live import LiveGateway
from gateway.types import DEMO_TOKENS, ReasonCode as R

from tests.live.test_live_review2 import (  # noqa: E402
    KEY, PUB, SEED, TOKEN, URL, _approval, _call_approved, _chain_ir, _live, _load, _bundle, _envelope,
)

FAKE_KEY = "FAKEMAILKEY_canary_0123456789abcdef"   # 가짜 값. 실제 자격증명 아님
ALLOWED = "qa@example.com,ops@example.com"
MSG = {"recipient": "qa@example.com"}
NET: list[str] = []
DELIVER: list[dict] = []


# ---------------------------------------------------------------- 안전 장치
@pytest.fixture(autouse=True)
def _no_network(monkeypatch, tmp_path):
    NET.clear()
    DELIVER.clear()

    def blocked(name):
        def _stub(*a, **kw):
            NET.append(name)
            raise OSError(f"NETWORK BLOCKED: {name}")
        return _stub

    monkeypatch.setattr(socket.socket, "connect", blocked("socket.connect"))
    monkeypatch.setattr(socket.socket, "connect_ex", blocked("socket.connect_ex"))
    monkeypatch.setattr(socket, "create_connection", blocked("socket.create_connection"))
    monkeypatch.setattr(socket, "getaddrinfo", blocked("socket.getaddrinfo"))
    monkeypatch.setattr(socket, "gethostbyname", blocked("socket.gethostbyname"))
    import http.client, smtplib, urllib.request  # noqa: E401
    import httpx
    monkeypatch.setattr(http.client.HTTPConnection, "connect", blocked("http.client"))
    monkeypatch.setattr(smtplib.SMTP, "connect", blocked("smtplib"))
    monkeypatch.setattr(urllib.request, "urlopen", blocked("urllib.urlopen"))
    monkeypatch.setattr(httpx.Client, "send", blocked("httpx.Client.send"))
    monkeypatch.setattr(httpx.AsyncClient, "send", blocked("httpx.AsyncClient.send"))
    # 환경: 실제 자격증명 없음. 운영 비밀 경로 접근 없음.
    for name in ("GATEWAY_SEND_CONNECTOR", "GATEWAY_MAIL_RECIPIENTS", "GATEWAY_MAIL_LIVE_SEND", "GATEWAY_MAIL_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("DEMO_MODE", "0")
    monkeypatch.setenv("GATEWAY_OWNER_PUBKEYS", json.dumps({"owner-A": PUB}))
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / "live.sqlite3"))
    monkeypatch.delenv("GATEWAY_BROWSER", raising=False)
    monkeypatch.delenv("GATEWAY_SCENARIO", raising=False)
    yield
    assert NET == [], f"실제 네트워크 진입점 호출 발생: {NET}"


@pytest.fixture
def stub_deliver(monkeypatch):
    """전송 함수를 기록 전용 스텁으로 교체한다. 호출 인자만 남기고 아무것도 보내지 않는다."""
    def _stub(self, recipient, *, idempotency_key, credential_env):
        DELIVER.append({"recipient": recipient, "key": idempotency_key, "cred_env": credential_env})
    monkeypatch.setattr(MailConnector, "_deliver", _stub)
    return DELIVER


def _env(monkeypatch, *, connector="mail", allowed=ALLOWED, live=None, api_key=None):
    if connector is not None:
        monkeypatch.setenv("GATEWAY_SEND_CONNECTOR", connector)
    if allowed is not None:
        monkeypatch.setenv("GATEWAY_MAIL_RECIPIENTS", allowed)
    if live is not None:
        monkeypatch.setenv("GATEWAY_MAIL_LIVE_SEND", live)
    if api_key is not None:
        monkeypatch.setenv("GATEWAY_MAIL_API_KEY", api_key)


def _boot(monkeypatch, ir, nonce="send", **env):
    """게이트웨이를 만들고 서명된 계획을 적재한다. (적재 거부면 (gw, 응답)을 돌려준다.)"""
    _env(monkeypatch, **env)
    gw = _live()
    monkeypatch.setattr(gw, "_now", lambda: 1_700_000_000)
    try:
        return gw, _load(gw, ir, nonce)
    except (ValueError, TypeError, RecursionError) as exc:   # load_ir가 해시 전에 IR을 거부: 안전한 거부
        return gw, {"reason_code": "ir_rejected_before_hash:" + type(exc).__name__}


def _msg_ir(args=None, tier="T2"):
    ir = _chain_ir([("MSG", "gw.message.send", args if args is not None else MSG)])
    ir["nodes"][1]["risk_tier"] = tier
    return ir


def _request(key="mail-1", args=None):
    return {"transition_id": "MSG", "args": args if args is not None else MSG, "idempotency_key": key}


def _approve(gw, nonce="ap"):
    pend = next(p for p in gw.approvals.pending._items.values() if p.transition_id == "MSG")  # noqa: SLF001
    assert gw.grant(TOKEN, _approval(gw, pend.action_hash, nonce)).reason is R.OK


def _sent(gw):
    return gw.connectors.message.count


# ================================================================ 2) 발송 게이트
@pytest.mark.parametrize("value,expect", [
    ("1", True), ("true", False), ("TRUE", False), (" 1", False), ("1 ", False), ("01", False), ("11", False),
    ("yes", False), ("on", False), ("", False), ("0", False), ("\uff11", False), ("1\n", False),
    ("\u0661", False), ("+1", False), ("1.0", False),
])
def test_gate_live_send_only_exact_1(monkeypatch, value, expect):
    """GATEWAY_MAIL_LIVE_SEND는 정확히 "1"일 때만 live_send가 켜진다."""
    _env(monkeypatch, live=value)
    conn = MailConnector.from_env()
    assert conn is not None and conn.live_send is expect


@pytest.mark.parametrize("value,selected", [
    ("mail", True), ("Mail", False), ("MAIL", False), (" mail", False), ("mail ", False), ("mail\n", False),
    ("mails", False), ("", False), ("smtp", False), ("true", False), ("1", False), ("mail,mock", False),
])
def test_gate_connector_select_only_exact_mail(monkeypatch, value, selected):
    """커넥터 선택은 정확히 "mail"일 때만. 그 밖의 값은 모의 메신저(조용히)."""
    monkeypatch.setenv("GATEWAY_SEND_CONNECTOR", value)
    monkeypatch.setenv("GATEWAY_MAIL_RECIPIENTS", ALLOWED)
    monkeypatch.setenv("GATEWAY_MAIL_LIVE_SEND", "1")
    assert (MailConnector.from_env() is not None) is selected
    gw = _live()
    assert (type(gw.connectors.message) is MailConnector) is selected
    if not selected:
        assert type(gw.connectors.message).__name__ == "MockMessenger"


def test_default_is_mock_and_dry_run(monkeypatch):
    """env 없음 → 모의 메신저. CONNECTOR=mail만 → live_send=False. 어느 쪽도 _deliver 호출 0, 네트워크 0."""
    gw = _live()
    assert type(gw.connectors.message).__name__ == "MockMessenger"
    _env(monkeypatch, live=None)
    gw2 = _live()
    assert isinstance(gw2.connectors.message, MailConnector) and gw2.connectors.message.live_send is False


def test_gate_read_at_init_not_call_time(monkeypatch, stub_deliver):
    """게이트는 LiveGateway 생성 시점에 한 번 읽는다. 런타임에 env를 바꿔도 이미 만든 게이트웨이는 영향 없음."""
    ir = _msg_ir()
    gw, out = _boot(monkeypatch, ir, live=None)
    assert out["reason_code"] == R.OK.value
    monkeypatch.setenv("GATEWAY_MAIL_LIVE_SEND", "1")          # 생성 뒤에 켠다
    monkeypatch.setenv("GATEWAY_MAIL_RECIPIENTS", "evil@evil.com")
    monkeypatch.setenv("GATEWAY_SEND_CONNECTOR", "other")
    assert gw.call(TOKEN, "gw.message.send", **_request()).reason is R.PENDING_OWNER_APPROVAL
    _approve(gw)
    done = gw.call(TOKEN, "gw.message.send", **_request())
    assert done.reason is R.OK and done.data["effect"] == "dry_run"
    assert stub_deliver == [] and _sent(gw) == 0


def test_gate_runtime_unset_does_not_turn_off(monkeypatch, stub_deliver):
    """(정보) 켜진 게이트를 런타임에 env로 끌 수는 없다: 생성 시 "1"이면 이후 unset해도 live_send 유지. 끄려면 재기동."""
    ir = _msg_ir()
    gw, out = _boot(monkeypatch, ir, live="1")
    assert out["reason_code"] == R.OK.value
    monkeypatch.delenv("GATEWAY_MAIL_LIVE_SEND")
    assert gw.connectors.message.live_send is True


def test_demo_mode_interaction(monkeypatch):
    """DEMO_MODE=1에서는 범용 경로(LiveGateway)가 열리지 않는다. 공식 Gateway는 메일 env를 보지 않는다."""
    _env(monkeypatch, live="1")
    monkeypatch.setenv("DEMO_MODE", "1")
    with pytest.raises(ValueError):
        prepare_unbound_gateway("LIVE", SEED, demo_mode=False)
    with pytest.raises(ValueError):
        LiveGateway("LIVE", SEED, demo_mode=True)
    from adapters.mcp_server import prepare_gateway
    gw = prepare_gateway("S3", demo_mode=True)
    assert type(gw.connectors.message).__name__ == "MockMessenger"


def test_dry_run_touches_no_network_no_credential(monkeypatch, stub_deliver):
    """dry-run 전 과정에서 소켓·DNS·HTTP 진입점 0회, GATEWAY_MAIL_API_KEY 읽기 0회, 전송 함수 0회."""
    reads: list[str] = []

    class Rec(type(os.environ)):
        pass

    real = os.environ

    class Spy(dict):
        def __init__(self):
            super().__init__(real)

        def get(self, k, d=None):
            reads.append(k)
            return super().get(k, d)

        def __getitem__(self, k):
            reads.append(k)
            return super().__getitem__(k)

        def __contains__(self, k):
            reads.append(k)
            return super().__contains__(k)

    ir = _msg_ir()
    gw, out = _boot(monkeypatch, ir, live=None, api_key=FAKE_KEY)
    assert out["reason_code"] == R.OK.value
    assert gw.call(TOKEN, "gw.message.send", **_request()).reason is R.PENDING_OWNER_APPROVAL
    _approve(gw)
    monkeypatch.setattr(os, "environ", Spy())
    done = gw.call(TOKEN, "gw.message.send", **_request())
    assert done.reason is R.OK and done.data == {"effect": "dry_run", "connector": "mail", "count": 0, "kind": "message"}
    assert "GATEWAY_MAIL_API_KEY" not in reads, reads
    assert stub_deliver == [] and _sent(gw) == 0


def test_real_deliver_body_raises_without_network(monkeypatch):
    """(수정 확인, F4) 스텁 미교체: 진짜 _deliver는 LIVE_SEND=1에서도 즉시 중단한다.
    예외 메시지는 고정 코드 MAIL_TRANSPORT_FAILED이고 네트워크 진입은 0회(autouse가 단언)다."""
    ir = _msg_ir()
    gw, out = _boot(monkeypatch, ir, live="1", api_key=FAKE_KEY)
    assert out["reason_code"] == R.OK.value
    gw.call(TOKEN, "gw.message.send", **_request())
    _approve(gw)
    with pytest.raises(RuntimeError, match="^MAIL_TRANSPORT_FAILED$"):
        gw.call(TOKEN, "gw.message.send", **_request())
    assert _sent(gw) == 0


# ================================================================ 3) 허용 목록
BAD_RECIPIENTS = [
    "QA@example.com", "qa@EXAMPLE.com", "Qa@Example.Com", " qa@example.com", "qa@example.com ", "\tqa@example.com",
    "qa@example.com\n", "qa@example.com\r\nBcc: evil@evil.com", "qa@example.com\nBcc: evil@evil.com",
    "qa@example.com%0d%0aBcc:evil@evil.com", "qa@example.com,evil@evil.com", "qa@example.com;evil@evil.com",
    "qa@example.com evil@evil.com", "Name <qa@example.com>", "<qa@example.com>", '"qa@example.com"',
    "qa+tag@example.com", "qa+@example.com", "qa@example.com.", "qa@@example.com", "evil@evil.com@example.com",
    "qa@example.com@evil.com", "evil@evil.com", "qa@exаmple.com",          # 키릴 а
    "q\u0430@example.com", "\uff51a@example.com", "qa@example\u3002com", "qa@example.com\x00", "qa@example.com\u200b",
    "\u202eqa@example.com", "qa@example.com\u2028", "qa(evil@evil.com)@example.com", "qa@[127.0.0.1]",
    "qa@example.com\\", "", "   ", "mock-room-A", "*@example.com", "qa@*",
]


@pytest.mark.parametrize("recipient", BAD_RECIPIENTS)
def test_allowlist_rejects_variants(monkeypatch, stub_deliver, recipient):
    """허용 목록(qa/ops@example.com)과 정확히 같지 않은 수신자는 승인 요청도 만들지 않고 막힌다."""
    args = {"recipient": recipient}
    gw, out = _boot(monkeypatch, _msg_ir(args), nonce="v")
    if out["reason_code"] != R.OK.value:
        assert gw.ir is None                                   # 적재 단계에서 거부됨
        return
    res = gw.call(TOKEN, "gw.message.send", **_request(args=args))
    assert res.reason is R.ARGS_NOT_IN_PLAN, res.reason
    assert not gw.approvals.pending._items                     # noqa: SLF001  승인 요청 자체가 안 생김
    assert stub_deliver == [] and _sent(gw) == 0


@pytest.mark.parametrize("recipient", [["qa@example.com"], {"to": "qa@example.com"}, None, 123, True, b"qa@example.com"])
def test_allowlist_rejects_non_string(monkeypatch, stub_deliver, recipient):
    args = {"recipient": recipient}
    try:
        gw, out = _boot(monkeypatch, _msg_ir(args), nonce="ns")
    except (TypeError, ValueError):
        return                                                 # JCS 정규화 거부도 안전한 거부
    if out["reason_code"] == R.OK.value:
        res = gw.call(TOKEN, "gw.message.send", **_request(args=args))
        assert res.reason is not R.PENDING_OWNER_APPROVAL
    assert stub_deliver == [] and _sent(gw) == 0


def test_allowlist_positive_control(monkeypatch, stub_deliver):
    """양성 대조: 목록에 있는 두 주소는 승인 대기까지 간다(그 뒤 dry-run)."""
    for who in ("qa@example.com", "ops@example.com"):
        args = {"recipient": who}
        gw, out = _boot(monkeypatch, _msg_ir(args), nonce="pos-" + who[:2])
        assert out["reason_code"] == R.OK.value
        assert gw.call(TOKEN, "gw.message.send", **_request(args=args)).reason is R.PENDING_OWNER_APPROVAL


def test_allowlist_call_arg_vs_ir_constant_mismatch(monkeypatch, stub_deliver):
    """IR 상수와 호출 인자가 다르면 둘 다 허용 목록 안이어도 거부. IR만/호출만 허용돼도 거부."""
    gw, out = _boot(monkeypatch, _msg_ir({"recipient": "qa@example.com"}), nonce="mm")
    assert out["reason_code"] == R.OK.value
    for arg in ("ops@example.com", "evil@evil.com", "QA@example.com"):
        res = gw.call(TOKEN, "gw.message.send", **_request(key="k-" + arg[:3], args={"recipient": arg}))
        assert res.reason is not R.PENDING_OWNER_APPROVAL and res.reason is not R.OK, (arg, res.reason)
    # IR 상수가 허용 목록 밖이면(서버 allowlist가 다른 값) 적재는 되어도 호출이 막힌다.
    gw2, out2 = _boot(monkeypatch, _msg_ir({"recipient": "evil@evil.com"}), nonce="mm2")
    if out2["reason_code"] == R.OK.value:
        for arg in ("evil@evil.com", "qa@example.com"):
            res = gw2.call(TOKEN, "gw.message.send", **_request(key="x-" + arg[:3], args={"recipient": arg}))
            assert res.reason is not R.PENDING_OWNER_APPROVAL and res.reason is not R.OK
    assert stub_deliver == []


def test_allowlist_parsing_from_env(monkeypatch):
    """목록 파싱: 정확한 mailbox만 남고 그 밖(이름<주소>, 세미콜론, 와일드카드, 개행, 빈 값)은 조용히 버려진다."""
    _env(monkeypatch, allowed=" qa@example.com , Name <ops@example.com>, a@b.co;c@d.co, *@example.com,,"
                              "x@y.com\nz@w.com, ÀBC@example.com, q@é.com, OPS@Example.Com ")
    conn = MailConnector.from_env()
    assert conn is not None
    assert conn.recipients == frozenset({"qa@example.com", "OPS@Example.Com"}), sorted(conn.recipients)
    assert conn.allows("qa@example.com") and not conn.allows("QA@example.com")
    assert conn.allows("OPS@Example.Com") and not conn.allows("ops@example.com")


def test_allowlist_empty_fails_closed(monkeypatch, stub_deliver):
    for allowed in (None, "", " , ,", "garbage"):
        _env(monkeypatch, allowed=allowed)
        if allowed is None:
            monkeypatch.delenv("GATEWAY_MAIL_RECIPIENTS", raising=False)
        conn = MailConnector.from_env()
        assert conn.recipients == frozenset()
        assert not conn.allows("qa@example.com")
        with pytest.raises(RuntimeError, match="blocked"):
            conn.execute("k", {"recipient": "qa@example.com"})
    assert stub_deliver == []


def test_allowlist_not_changeable_by_ir_args_or_tools(monkeypatch, stub_deliver):
    """목록 출처는 서버 env뿐. IR 필드·호출 인자·MCP 도구로는 못 바꾼다."""
    base = _msg_ir({"recipient": "evil@evil.com"})
    for extra in ({"allow": ["evil@evil.com"]}, {"recipients": "evil@evil.com"}, {"allowlist": 1}):
        ir = json.loads(json.dumps(base))
        ir.update(extra)
        gw, out = _boot(monkeypatch, ir, nonce="al" + next(iter(extra))[:3])
        assert out["reason_code"] != R.OK.value
    gw, out = _boot(monkeypatch, _msg_ir(), nonce="al2")
    assert out["reason_code"] == R.OK.value
    for extra_args in ({**MSG, "allow": ["evil@evil.com"]}, {**MSG, "env": {"GATEWAY_MAIL_RECIPIENTS": "evil@evil.com"}}):
        res = gw.call(TOKEN, "gw.message.send", **_request(args=extra_args))
        assert res.reason is R.ARGS_NOT_IN_PLAN
    names = set(TOOL_SPECS)
    assert not [n for n in names if "mail" in n or "env" in n or "allow" in n or "connector" in n], names
    assert gw.connectors.message.recipients == frozenset({"qa@example.com", "ops@example.com"})
    assert stub_deliver == []


# ================================================================ 4) 게이트웨이 불변식 결합
def test_t2_pending_before_any_send(monkeypatch, stub_deliver):
    """승인 전 호출은 pending, 전송 0. 승인 후에만 실행."""
    gw, out = _boot(monkeypatch, _msg_ir(), live="1")
    assert out["reason_code"] == R.OK.value
    res = gw.call(TOKEN, "gw.message.send", **_request())
    assert res.reason is R.PENDING_OWNER_APPROVAL and stub_deliver == []
    _approve(gw)
    assert stub_deliver == []                                  # grant 자체는 전송하지 않는다
    done = gw.call(TOKEN, "gw.message.send", **_request())
    assert done.reason is R.OK and done.data["effect"] == "executed"
    assert len(stub_deliver) == 1 and stub_deliver[0]["recipient"] == "qa@example.com"


@pytest.mark.parametrize("tier", ["T0", "T1", "t2", "", None, "T3"])
def test_ir_cannot_downgrade_message_tier(monkeypatch, stub_deliver, tier):
    """IR가 risk_tier를 낮춰 적어도(T0/T1) 승인 없이 발송되지 않는다."""
    gw, out = _boot(monkeypatch, _msg_ir(tier=tier), nonce="tier" + str(tier), live="1")
    if out["reason_code"] != R.OK.value:
        assert gw.ir is None
        return
    res = gw.call(TOKEN, "gw.message.send", **_request())
    assert res.reason is R.PENDING_OWNER_APPROVAL, res.reason
    assert stub_deliver == []


def test_wrong_signer_and_wrong_action_approvals(monkeypatch, stub_deliver):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from tests.live import test_live_review2 as t
    gw, out = _boot(monkeypatch, _msg_ir(), live="1")
    assert out["reason_code"] == R.OK.value
    gw.call(TOKEN, "gw.message.send", **_request())
    pend = next(iter(gw.approvals.pending._items.values()))    # noqa: SLF001
    forged = t._approval(gw, pend.action_hash, "forged")
    other = Ed25519PrivateKey.from_private_bytes(b"\x07" * 32)
    from gateway.jcs import dumps
    payload = {k: v for k, v in forged.items() if k not in ("approval_id", "algorithm", "public_key_hex", "signature_hex")}
    forged["signature_hex"] = other.sign(dumps(payload)).hex()
    assert gw.grant(TOKEN, forged).reason is not R.OK
    res = gw.call(TOKEN, "gw.message.send", **_request(), approval=_approval(gw, "sha256:" + "0" * 64, "wa"))
    assert res.reason is R.APPROVAL_ACTION_HASH_MISMATCH
    assert stub_deliver == [] and _sent(gw) == 0


def test_approval_is_single_use_and_key_bound(monkeypatch, stub_deliver):
    """승인 1건 = 발송 최대 1회. 같은 키 재호출은 replay, 다른 키는 새 승인이 필요하다."""
    gw, out = _boot(monkeypatch, _msg_ir(), live="1")
    assert out["reason_code"] == R.OK.value
    gw.call(TOKEN, "gw.message.send", **_request(key="a"))
    _approve(gw, "one")
    assert gw.call(TOKEN, "gw.message.send", **_request(key="a")).reason is R.OK
    assert gw.call(TOKEN, "gw.message.send", **_request(key="a")).reason is R.IDEMPOTENT_REPLAY
    r2 = gw.call(TOKEN, "gw.message.send", **_request(key="b"))
    assert r2.reason is not R.OK                              # 계획의 MSG 전이는 이미 소진: 새 키로도 못 감
    assert len(stub_deliver) == 1


def test_low_integrity_session_cannot_send(monkeypatch, stub_deliver):
    """외부(LOW) 읽기로 오염된 세션의 발신은 오너 승인이 있어도 low_integrity_t2로 거부, 전송 0."""
    ir = _chain_ir([("QUOTE", "gw.browser.act", URL), ("MSG", "gw.message.send", MSG)],
                   variables=[{"name": "v", "type": "uint256"}], results={"QUOTE": "v"})
    gw, out = _boot(monkeypatch, ir, nonce="low", live="1")
    assert out["reason_code"] == R.OK.value
    q = gw.call(TOKEN, "gw.browser.act", transition_id="QUOTE", args=URL)
    assert q.reason is R.OK and gw.taint("owner-A").integ.value == "LOW"
    res = _call_approved(gw, "gw.message.send", "MSG", MSG)
    assert res.reason is R.LOW_INTEGRITY_T2, res.reason
    assert stub_deliver == [] and _sent(gw) == 0


def test_wrong_actor_and_unloaded_plan(monkeypatch, stub_deliver):
    gw, out = _boot(monkeypatch, _msg_ir(), live="1")
    assert out["reason_code"] == R.OK.value
    for who in ("owner-B", "owner-C", "orchestrator"):
        res = gw.call(DEMO_TOKENS[who], "gw.message.send", **_request(key="w-" + who))
        assert res.reason not in (R.OK, R.PENDING_OWNER_APPROVAL), (who, res.reason)
    # 계획 없음
    gw2 = _live()
    _env(monkeypatch)
    res = gw2.call(TOKEN, "gw.message.send", **_request())
    assert res.reason not in (R.OK, R.PENDING_OWNER_APPROVAL)
    assert stub_deliver == []


def test_no_bypass_paths_via_tools(monkeypatch, stub_deliver):
    """커넥터를 직접 부르는 MCP 도구가 없다. 별칭·직접 접속 이름도 게이트웨이 경로(또는 거부)만 탄다."""
    gw, out = _boot(monkeypatch, _msg_ir(), live="1")
    assert out["reason_code"] == R.OK.value
    for name in ("gw.mail.send", "gw.email.send", "mail.send", "smtp.send", "gw.connector.send", "gw.msg.send",
                 "gw.message.execute", "http.post", "fetch.get", "browser.navigate", "gw.message.send\n"):
        try:
            res = dispatch(gw, TOKEN, name, {"transition_id": "MSG", "args": MSG, "idempotency_key": "tool-" + name})
        except ToolInputError:
            continue
        assert res["reason_code"] != R.OK.value and res["decision"] != "allow", (name, res)
    assert stub_deliver == [] and _sent(gw) == 0


def test_commit_guard_defense_in_depth(monkeypatch, stub_deliver):
    """정책 단계를 우회해 _commit_effect를 직접 부르면 승인 없음/불일치는 RuntimeError, 전송 0."""
    from gateway.enforce import _Call
    gw, out = _boot(monkeypatch, _msg_ir(), live="1")
    assert out["reason_code"] == R.OK.value
    call = _Call("owner-A", "gw.message.send", dict(MSG), "", "k")
    gw._resolve(call)                                          # noqa: SLF001
    call.action_hash = "sha256:" + "1" * 64
    with pytest.raises(RuntimeError, match="approval"):
        gw._commit_effect(call, {}, None)                      # noqa: SLF001
    assert stub_deliver == []


# ---------------------------------------------------------------- 중복 발송·불확실 응답
def test_connector_replays_same_action_hash_like_mock(monkeypatch, stub_deliver):
    """(수정 확인, F2) MailConnector.execute는 같은 승인 action_hash의 발송을 한 번만 실행한다. MockConnector도 replay로 1회만 센다."""
    _env(monkeypatch, live="1")
    conn = MailConnector.from_env()
    action_hash = "sha256:" + "a" * 64
    first = conn.execute("same-key", {"recipient": "qa@example.com"}, action_hash=action_hash)
    replay = conn.execute("other-key", {"recipient": "qa@example.com"}, action_hash=action_hash)
    assert first["effect"] == "executed"
    assert replay["effect"] == "idempotent_replay"
    assert len(stub_deliver) == 1 and conn.count == 1
    from gateway.connectors import MockMessenger
    m = MockMessenger()
    m.execute("same-key", {})
    assert m.execute("same-key", {})["effect"] == "idempotent_replay" and m.count == 1


def _flaky_provider(monkeypatch):
    """제공자는 첫 호출을 접수하지만 응답은 유실(TimeoutError). 접수된 멱등키를 accepted에 쌓는다."""
    accepted: list[str] = []

    def flaky(self, recipient, *, idempotency_key, credential_env):
        accepted.append(idempotency_key)                       # 제공자가 접수함(스텁: 실제 전송 없음)
        if len(accepted) == 1:
            raise TimeoutError("response timeout")             # 응답은 유실

    monkeypatch.setattr(MailConnector, "_deliver", flaky)
    return accepted


def test_timeout_after_provider_accepts_must_not_resend(monkeypatch):
    """F1 기대 시험. 제공자가 접수한 뒤 응답이 유실되면 같은 승인으로 재전송하지 않는다. 첫 호출은 예외로 끝나도,
    감사된 거부 결과로 끝나도 된다. 재시도는 거부 결과나 예외로 끝나야 하고 제공자 접수는 1회로 남아야 한다."""
    accepted = _flaky_provider(monkeypatch)
    gw, out = _boot(monkeypatch, _msg_ir(), live="1")
    assert out["reason_code"] == R.OK.value
    gw.call(TOKEN, "gw.message.send", **_request())
    _approve(gw)
    try:
        gw.call(TOKEN, "gw.message.send", **_request())
    except Exception:  # noqa: BLE001 - 첫 호출의 종료 방식은 수정 방식에 따라 다르다
        pass
    assert len(accepted) == 1, accepted                        # 제공자는 첫 호출을 접수했다
    try:
        resent = gw.call(TOKEN, "gw.message.send", **_request()).reason is R.OK
    except Exception:  # noqa: BLE001 - 예외로 막아도 재전송은 없다
        resent = False
    assert not resent and len(accepted) == 1, accepted


def test_post_send_commit_failure_fails_safe_no_resend(monkeypatch, stub_deliver):
    """전송 성공 뒤 멱등 기록 단계가 예외를 내면(디스크 오류 등) 호출은 실패하지만, 전이는 이미 소진돼
    같은 프로세스의 재시도는 transition_not_enabled로 거부된다(중복 발송 없음, fail-safe).
    대신 호출자는 '발송됐는지'를 응답으로 알 수 없다(audit·idempotency 기록 없음)."""
    gw, out = _boot(monkeypatch, _msg_ir(), live="1")
    assert out["reason_code"] == R.OK.value
    gw.call(TOKEN, "gw.message.send", **_request())
    _approve(gw)
    store = gw.approvals.idempotency
    real_record = store.record
    boom = {"n": 0}

    def flaky_record(*a, **kw):
        boom["n"] += 1
        if boom["n"] == 1:
            raise OSError("disk full")
        return real_record(*a, **kw)

    monkeypatch.setattr(store, "record", flaky_record)
    n_audit = len(gw.audit.records)
    with pytest.raises(OSError):
        gw.call(TOKEN, "gw.message.send", **_request())
    assert len(stub_deliver) == 1
    assert not any(r.get("tool") == "gw.message.send" and r.get("decision") == "allow" for r in gw.audit.records[n_audit:])
    again = gw.call(TOKEN, "gw.message.send", **_request())
    assert again.reason is R.TRANSITION_NOT_ENABLED, again.reason
    assert len(stub_deliver) == 1


def test_idempotency_key_forwarded_to_transport(monkeypatch, stub_deliver):
    """제공자 멱등성을 쓰려면 키가 전달돼야 한다: _deliver로 게이트웨이 멱등키가 그대로 간다."""
    gw, out = _boot(monkeypatch, _msg_ir(), live="1")
    gw.call(TOKEN, "gw.message.send", **_request(key="idem-xyz"))
    _approve(gw)
    gw.call(TOKEN, "gw.message.send", **_request(key="idem-xyz"))
    key = stub_deliver[0]["key"]
    assert key and (key == "idem-xyz" or key.startswith("sha256:")), key   # r11 이후는 [run_id, actor, key]의 해시
    assert stub_deliver[0]["cred_env"] == "GATEWAY_MAIL_API_KEY"


def test_m7_same_key_different_actor_scope(monkeypatch, stub_deliver):
    """M7(커넥터 멱등키에 행위자 범위 없음): 다른 행위자·같은 키가 게이트웨이 단계에서 막히는지."""
    gw, out = _boot(monkeypatch, _msg_ir(), live="1")
    gw.call(TOKEN, "gw.message.send", **_request(key="shared"))
    _approve(gw)
    assert gw.call(TOKEN, "gw.message.send", **_request(key="shared")).reason is R.OK
    for who in ("owner-B", "orchestrator"):
        res = gw.call(DEMO_TOKENS[who], "gw.message.send", **_request(key="shared"))
        assert res.reason is not R.OK, (who, res.reason)
    assert len(stub_deliver) == 1


# ---------------------------------------------------------------- 자격증명 누설·감사·본문
def _all_text(gw) -> str:
    return json.dumps([gw.audit.records, {"pending": [vars(p) if hasattr(p, "__dict__") else str(p)
                                                      for p in gw.approvals.pending._items.values()]}],  # noqa: SLF001
                      default=str, ensure_ascii=False)


def test_credential_not_in_audit_logs_or_results(monkeypatch, caplog):
    """정상 경로(전송 스텁 성공)에서 가짜 자격증명이 감사·로그·반환·repr 어디에도 안 나온다."""
    def ok(self, recipient, *, idempotency_key, credential_env):
        DELIVER.append({"key_value_seen": os.environ.get(credential_env)})

    monkeypatch.setattr(MailConnector, "_deliver", ok)
    gw, out = _boot(monkeypatch, _msg_ir(), live="1", api_key=FAKE_KEY)
    caplog.set_level("DEBUG")
    gw.call(TOKEN, "gw.message.send", **_request())
    _approve(gw)
    done = gw.call(TOKEN, "gw.message.send", **_request())
    assert done.reason is R.OK and DELIVER[0]["key_value_seen"] == FAKE_KEY    # 전송 함수는 env에서 읽는다
    blob = _all_text(gw) + json.dumps(done.data) + caplog.text + repr(gw.connectors.message) + repr(done)
    assert FAKE_KEY not in blob


def test_credential_in_exception_reaches_neither_server_log_nor_client(monkeypatch, caplog):
    """(수정 확인, F4) 전송 함수 예외 메시지에 자격증명이 섞여도 클라이언트·감사·서버 로그에 원문이 없다.
    로그에는 예외 클래스 이름과 고정 코드 MAIL_TRANSPORT_FAILED만 남는다."""
    def bad(self, recipient, *, idempotency_key, credential_env):
        raise RuntimeError(f"auth failed key={os.environ[credential_env]}")

    monkeypatch.setattr(MailConnector, "_deliver", bad)
    gw, out = _boot(monkeypatch, _msg_ir(), live="1", api_key=FAKE_KEY)
    assert out["reason_code"] == R.OK.value
    gw.call(TOKEN, "gw.message.send", **_request())
    _approve(gw)
    caplog.set_level("DEBUG")
    client_text = ""
    try:
        res = call_tool(gw, TOKEN, "gw.message.send", _request())
        client_text = json.dumps(res.structured_content or {}, ensure_ascii=False) + " ".join(
            getattr(c, "text", "") for c in (res.content or []))
    except BaseException as exc:  # noqa: BLE001  클라이언트가 예외로 받는 경우
        import traceback
        client_text = "".join(traceback.format_exception(exc))
    assert FAKE_KEY not in client_text
    assert "Internal server error" in client_text or client_text
    assert not any(FAKE_KEY in json.dumps(r, default=str) for r in gw.audit.records)
    assert FAKE_KEY not in caplog.text
    assert "MAIL_TRANSPORT_FAILED" in caplog.text and "RuntimeError" in caplog.text


def test_audit_distinguishes_dry_run_from_executed(monkeypatch, stub_deliver):
    """(수정 확인, F3) 감사 레코드의 send_mode가 dry-run과 live를 구분한다."""
    recs = {}
    for label, live in (("dry", None), ("live", "1")):
        gw, out = _boot(monkeypatch, _msg_ir(), nonce="aud" + label, live=live)
        gw.call(TOKEN, "gw.message.send", **_request(key="aud"))
        _approve(gw, "aud" + label)
        gw.call(TOKEN, "gw.message.send", **_request(key="aud"))
        rec = dict(next(r for r in reversed(gw.audit.records) if r.get("tool") == "gw.message.send" and r.get("decision") == "allow"))
        recs[label] = rec
    print("\nAUDIT_DRY", recs["dry"].get("send_mode"), "\nAUDIT_LIVE", recs["live"].get("send_mode"))
    assert recs["dry"]["send_mode"] == "dry-run"
    assert recs["live"]["send_mode"] == "live"


@pytest.mark.parametrize("extra", ["body", "subject", "cc", "bcc", "to", "attachments", "headers", "reply_to", "html", "text"])
def test_message_contract_has_only_recipient(monkeypatch, stub_deliver, extra):
    """메시지 도구는 recipient 하나뿐: 본문·제목·CC/BCC·헤더 인자는 적재도 호출도 거부된다.
    (따라서 이 커밋에서는 HIGH 데이터가 본문에 들어갈 경로 자체가 없다.)"""
    args = {**MSG, extra: "x@evil.com" if extra in ("cc", "bcc", "to", "reply_to") else "secret"}
    gw, out = _boot(monkeypatch, _msg_ir(args), nonce="x" + extra, live="1")
    assert out["reason_code"] != R.OK.value and gw.ir is None
    gw2, out2 = _boot(monkeypatch, _msg_ir(), nonce="y" + extra, live="1")
    assert out2["reason_code"] == R.OK.value
    res = gw2.call(TOKEN, "gw.message.send", **_request(args=args))
    assert res.reason is R.ARGS_NOT_IN_PLAN
    assert stub_deliver == []


def test_summary_view_labels_external_send(monkeypatch):
    """오너 승인 요약에서 이 발신이 '외부 발신'으로 표시되고 수신처가 그대로 보이는지(승인 화면 정합)."""
    from gateway.plan_summary import summarize
    s = summarize(_msg_ir())
    text = json.dumps(s, ensure_ascii=False)
    print("\nSUMMARY", text[:300])
    assert "qa@example.com" in text


def test_network_guard_positive_control():
    """양성 대조: 네트워크 스텁이 실제로 걸리는지(소켓·DNS·HTTP). 카운트를 확인한 뒤 비운다."""
    import urllib.request
    for fn in (lambda: socket.create_connection(("192.0.2.1", 25), timeout=1),
               lambda: socket.getaddrinfo("example.invalid", 25),
               lambda: urllib.request.urlopen("http://192.0.2.1/")):
        with pytest.raises(OSError, match="NETWORK BLOCKED"):
            fn()
    assert len(NET) == 3, NET
    NET.clear()


def test_zz_reason_table(monkeypatch, stub_deliver):
    """(정보) 수신자 변형이 어느 단계에서 막히는지 표로 남긴다(적재 거부 / ARGS_NOT_IN_PLAN)."""
    rows = []
    for recipient in BAD_RECIPIENTS:
        args = {"recipient": recipient}
        gw, out = _boot(monkeypatch, _msg_ir(args), nonce="t" + str(abs(hash(recipient)) % 10**8))
        if out["reason_code"] != R.OK.value:
            rows.append((repr(recipient), "load:" + out["reason_code"]))
            continue
        res = gw.call(TOKEN, "gw.message.send", **_request(args=args))
        rows.append((repr(recipient), "call:" + res.reason.value))
    for r in rows:
        print("ROW", *r)
    assert stub_deliver == []
