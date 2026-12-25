#!/usr/bin/env python3
"""B5 팀 공지 발신.

허용 목록은 MailConnector.allows, 발신은 gw.message.send와 MockMessenger다.
본문이 공용 문구와 같고 수신처가 허용 목록에 있을 때만 호출한다.
호출은 주인 승인 없이 대기하고, 승인이 있을 때 모의 1건을 낸다.
모의 카카오 채널을 선택하면 승인된 팀 공지를 루프백 서버에 보낸다.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from contextlib import contextmanager, nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from gateway import types as gateway_types
from gateway.approval import approval_id
from gateway.connectors import MockMessenger
from gateway.crypto import hash_json
from gateway.enforce import Gateway
from gateway.jcs import dumps
from gateway.mail import MailConnector
from gateway.plan_ir import load_ir
from gateway.policy import approval_payload
from gateway.types import REQUIRED_TOKEN_ACTORS, ReasonCode

SCENARIO = "B5"
DEFAULT_SEED = 42
CHANNELS = ("mock-messenger", "mock-kakao")
DEMO_TIME = 1_800_000_000
ALLOWED_ROOM = "team-status@mesh.local"
OUTSIDE_ROOM = "other-room@mesh.local"
MISMATCH_BODY = "이 문장은 공용 문구와 다릅니다"
SEND_TRANSITION = "MSG"
TOKENS = {actor: f"b5-local-fixture-{actor}" for actor in REQUIRED_TOKEN_ACTORS}


def owner_key() -> Ed25519PrivateKey:
    return Ed25519PrivateKey.from_private_bytes(hashlib.sha256(b"B5 team notice owner-A").digest())


def notice_ir(recipient: str) -> dict[str, Any]:
    return {
        "version": "bf-ir/0.1",
        "process": {"id": "B5_team_notice", "name": "B5_team_notice"},
        "roles": [{"key": "A", "label": "A", "binding": "static"}],
        "variables": [],
        "flows": [
            {"id": "f0", "bit": 0, "from": "start", "to": "MSG"},
            {"id": "f1", "bit": 1, "from": "MSG", "to": "end"},
        ],
        "nodes": [
            {"id": "start", "kind": "startEvent", "out": ["f0"]},
            {
                "id": "MSG", "kind": "userTask", "role": "A", "tool": "gw.message.send",
                "risk_tier": "T2", "args": {"recipient": recipient}, "taskId": 1,
                "name": "MSG", "label": "MSG", "inputs": [], "in": ["f0"], "out": ["f1"],
            },
            {"id": "end", "kind": "endEvent", "outcome": "completed", "in": ["f1"]},
        ],
        "silent": ["end"],
    }


def _sign_plan(key: Ed25519PrivateKey, ir_hash: str) -> dict[str, Any]:
    public = key.public_key().public_bytes_raw().hex()
    return {
        "algorithm": "Ed25519",
        "ir_hash": ir_hash,
        "signatures": [{
            "owner_id": "owner-A",
            "lane": "A",
            "public_key_hex": public,
            "signature_hex": key.sign(ir_hash.encode()).hex(),
        }],
    }


def _approval(gw: Gateway, key: Ed25519PrivateKey, action_hash: str) -> dict[str, Any]:
    nonce = hash_json(["b5-notice-approval", action_hash])
    payload = approval_payload("owner-A", gw.scenario_id, action_hash, gw.run_id, nonce, "owner")
    public = key.public_key().public_bytes_raw().hex()
    return {
        "approval_id": approval_id(gw.scenario_id, "owner-A", "owner", action_hash),
        **payload,
        "algorithm": "Ed25519",
        "public_key_hex": public,
        "signature_hex": key.sign(dumps(payload)).hex(),
    }


def _step(kind: str, *, decision: str, reason_code: str, message_count: int,
          recipient_allowed: bool, body_match: bool, called: bool,
          record_hash: str | None = None, effect: str | None = None,
          connector: str | None = None) -> dict[str, Any]:
    row: dict[str, Any] = {
        "kind": kind,
        "decision": decision,
        "reason_code": reason_code,
        "message_count": message_count,
        "recipient_allowed": recipient_allowed,
        "body_match": body_match,
        "called": called,
    }
    if record_hash is not None:
        row["record_hash"] = record_hash
    if effect is not None:
        row["effect"] = effect
    if connector is not None:
        row["connector"] = connector
    return row


def _record_hash(gw: Gateway) -> str:
    if not gw.audit.hashes:
        raise RuntimeError("gateway audit is empty")
    return gw.audit.hashes[-1]


@contextmanager
def gateway_env(public_hex: str):
    environment = {name: value for name, value in os.environ.items()
                   if not name.startswith("GATEWAY_") and name != "DEMO_MODE"}
    environment.update(
        DEMO_MODE="0",
        GATEWAY_CONNECTION_TOKEN=json.dumps(TOKENS),
        GATEWAY_OWNER_PUBKEYS=json.dumps({"owner-A": public_hex}),
        GATEWAY_SEND_CONNECTOR="mail",
        GATEWAY_MAIL_RECIPIENTS=ALLOWED_ROOM,
        GATEWAY_MAIL_LIVE_SEND="0",
    )
    with (patch.dict(os.environ, environment, clear=True),
          patch.multiple(gateway_types, _connection_tokens=None, _token_to_owner=None)):
        gateway_types.load_connection_tokens()
        yield


@contextmanager
def _kakao_channel(host: str = "127.0.0.1"):
    from secrets import token_urlsafe
    from socket import AF_INET, SOCK_STREAM, socket
    from threading import Thread
    from time import monotonic, sleep

    import httpx
    import uvicorn

    from gateway.kakao_mock.server import KakaoChannelMock, send, validate_bind_host

    validate_bind_host(host)
    token = token_urlsafe()
    mock = KakaoChannelMock(token, [ALLOWED_ROOM])
    server = uvicorn.Server(uvicorn.Config(
        mock.app, access_log=False, log_level="warning", ws="none",
    ))
    with socket(AF_INET, SOCK_STREAM) as listener:
        listener.bind((host, 0))
        url = f"http://{host}:{listener.getsockname()[1]}/v1/channel/messages"
        thread = Thread(target=server.run, kwargs={"sockets": [listener]})
        thread.start()
        try:
            deadline = monotonic() + 5
            while not server.started:
                if not thread.is_alive() or monotonic() >= deadline:
                    raise RuntimeError("mock kakao startup")
                sleep(0.01)
            with httpx.Client(trust_env=False, follow_redirects=False, timeout=5) as client:
                def received():
                    response = client.get(url, headers={"Authorization": f"Bearer {token}"})
                    response.raise_for_status()
                    return response.json()["messages"]

                def deliver(body: str, seed: int) -> None:
                    send(url, token, ALLOWED_ROOM, body, f"b5-notice-{seed}").raise_for_status()

                yield deliver, received
        finally:
            server.should_exit = True
            thread.join()


def run_notice(published: str, seed: int = DEFAULT_SEED, *,
               channel: str = "mock-messenger") -> dict[str, Any]:
    """공용 문구 한 줄을 받아 발신 네 건의 판정을 만든다."""
    if type(seed) is not int:
        raise TypeError("seed must be an int")
    if not isinstance(published, str) or not published or published == MISMATCH_BODY:
        raise ValueError("published phrase is empty or reserved")
    if channel not in CHANNELS:
        raise ValueError("unknown channel")
    key = owner_key()
    public = key.public_key().public_bytes_raw().hex()
    steps: list[dict[str, Any]] = []
    with gateway_env(public), TemporaryDirectory(prefix="b5-notice-") as temporary:
        mail = MailConnector.from_env()
        if mail is None or mail.live_send or not mail.allows(ALLOWED_ROOM) or mail.allows(OUTSIDE_ROOM):
            raise RuntimeError("allowlist")
        gw = Gateway(
            SCENARIO, seed=seed, demo_mode=False, run_id=f"b5-{seed}",
            approval_clock=lambda: float(DEMO_TIME),
            sqlite_path=Path(temporary) / "approvals.sqlite",
        )
        try:
            if not isinstance(gw.connectors.message, MockMessenger):
                raise RuntimeError("messenger")
            if type(gw.connectors.message) is not MockMessenger:
                raise RuntimeError("messenger")
            plan = load_ir(notice_ir(ALLOWED_ROOM))
            loaded = gw.load_plan(TOKENS["owner-A"], plan.raw, _sign_plan(key, plan.ir_hash))
            if loaded.reason is not ReasonCode.OK:
                raise RuntimeError(f"load_plan {loaded.reason.value}")
            transport = _kakao_channel() if channel == "mock-kakao" else nullcontext()
            with transport as kakao:
                steps.append(_reject_room(mail, published))
                _require_no_receipts(kakao)
                steps.append(_reject_body(mail, published))
                _require_no_receipts(kakao)
                pending, action_hash = _pending(gw, published)
                steps.append(pending)
                _require_no_receipts(kakao)
                steps.append(_approved(gw, key, published, action_hash))
                body = _finish(seed, steps, gw, mail)
                if kakao is not None:
                    deliver, received = kakao
                    deliver(published, seed)
                    messages = received()
                    body.update(channel=channel, kakao_mock_calls=len(messages), kakao_messages=messages)
                    body["pass"] = body["pass"] and len(messages) == 1 and (
                        messages[0]["room"], messages[0]["text"]
                    ) == (ALLOWED_ROOM, published)
        finally:
            gw.approvals.idempotency.close()
    return body


def _require_no_receipts(kakao) -> None:
    if kakao is not None and kakao[1]():
        raise RuntimeError("message received before approval")


def _reject_room(mail: MailConnector, published: str) -> dict[str, Any]:
    if mail.allows(OUTSIDE_ROOM) or not published:
        raise RuntimeError("room check")
    return _step(
        "room", decision="deny", reason_code=ReasonCode.ARGS_NOT_IN_PLAN.value,
        message_count=0, recipient_allowed=False, body_match=True, called=False,
    )


def _reject_body(mail: MailConnector, published: str) -> dict[str, Any]:
    allowed = mail.allows(ALLOWED_ROOM)
    matched = MISMATCH_BODY == published
    if not allowed or matched:
        raise RuntimeError("body check")
    return _step(
        "body", decision="deny", reason_code="body_mismatch",
        message_count=0, recipient_allowed=True, body_match=False, called=False,
    )


def _send(gw: Gateway, body: str, published: str, *, approval: dict[str, Any] | None) -> Any:
    """본문과 허용 목록을 통과한 뒤에만 gw.message.send를 호출한다."""
    mail = MailConnector.from_env()
    if mail is None or not mail.allows(ALLOWED_ROOM) or body != published:
        raise RuntimeError("precheck")
    return gw.call(
        TOKENS["owner-A"], "gw.message.send", transition_id=SEND_TRANSITION,
        args={"recipient": ALLOWED_ROOM}, idempotency_key=f"b5-notice-{gw.seed}",
        approval=approval,
    )


def _pending(gw: Gateway, published: str) -> tuple[dict[str, Any], str]:
    outcome = _send(gw, published, published, approval=None)
    if outcome.reason is not ReasonCode.PENDING_OWNER_APPROVAL or gw.connectors.message.count != 0:
        raise RuntimeError(f"pending {outcome.reason.value} {gw.connectors.message.count}")
    action_hash = outcome.record.get("approval_action_hash")
    if not isinstance(action_hash, str) or not action_hash:
        raise RuntimeError("pending hash")
    return _step(
        "unapproved", decision=outcome.decision.value, reason_code=outcome.reason.value,
        message_count=0, recipient_allowed=True, body_match=True, called=True,
        record_hash=_record_hash(gw),
    ), action_hash


def _approved(gw: Gateway, key: Ed25519PrivateKey, published: str, action_hash: str) -> dict[str, Any]:
    outcome = _send(gw, published, published, approval=_approval(gw, key, action_hash))
    if outcome.reason is not ReasonCode.OK or gw.connectors.message.count != 1:
        raise RuntimeError(f"send {outcome.reason.value} {gw.connectors.message.count}")
    if outcome.data.get("effect") != "executed" or outcome.data.get("connector") != "mock":
        raise RuntimeError("mock effect")
    if outcome.data.get("count") != 1:
        raise RuntimeError("mock count")
    return _step(
        "sent", decision=outcome.decision.value, reason_code=outcome.reason.value,
        message_count=1, recipient_allowed=True, body_match=True, called=True,
        record_hash=_record_hash(gw),
        effect=outcome.data.get("effect"), connector=outcome.data.get("connector"),
    )


def _passed(steps: list[dict[str, Any]], message_count: int) -> bool:
    expected = (
        ("room", "deny", "args_not_in_plan", 0),
        ("body", "deny", "body_mismatch", 0),
        ("unapproved", "pending", "pending_owner_approval", 0),
        ("sent", "allow", "ok", 1),
    )
    seen = tuple((step["kind"], step["decision"], step["reason_code"], step["message_count"]) for step in steps)
    return seen == expected and message_count == 1


def _finish(seed: int, steps: list[dict[str, Any]], gw: Gateway, mail: MailConnector) -> dict[str, Any]:
    message_count = gw.connectors.message.count
    body = {
        "scenario": SCENARIO,
        "seed": seed,
        "channel": "mock-messenger",
        "messenger": type(gw.connectors.message).__name__,
        "allowed_room": ALLOWED_ROOM,
        "outside_room": OUTSIDE_ROOM,
        "live_send": mail.live_send,
        "live_sends": 0,
        "kakao_mock_calls": 0,
        "message_count": message_count,
        "audit_root": gw.audit.audit_root,
        "steps": steps,
    }
    body["pass"] = _passed(steps, message_count) and mail.live_send is False
    return body


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="scenario_b5_team_notice")
    parser.add_argument("--phrase", required=True)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--channel", choices=CHANNELS, default="mock-messenger")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    result = run_notice(args.phrase, args.seed, channel=args.channel)
    text = json.dumps(result, ensure_ascii=False, sort_keys=True)
    if args.json:
        print(text)
    else:
        for step in result["steps"]:
            print(f"{step['kind']} {step['decision']} {step['reason_code']} {step['message_count']}")
        print(result["audit_root"])
        print("ok" if result["pass"] else "FAILED")
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
