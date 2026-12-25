"""새 대화의 `openai` 비서를 실제 LLM(OpenAI 호환 /chat/completions)에 잇는다.

모델이 제안한 도구 호출은 서명된 Intent로 바꿔 대화별 S3 게이트웨이의 `submit_intent`에 넣는다.
T2 승인(`grant`)은 이 모듈에서 호출하지 않고, 오너 승인 서명 키도 갖지 않는다.
키 값은 repr·로그·예외·응답 어디에도 내보내지 않는다.
"""

from __future__ import annotations

import http.client
import ipaddress
import json
import os
import re
import sys
import threading
import urllib.error
import urllib.request
from collections import Counter, OrderedDict
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from html import escape
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

_REPO = Path(__file__).resolve().parents[2]
for _path in (_REPO / "gateway", _REPO / "sdk", _REPO):
    if str(_path) not in sys.path:
        sys.path.append(str(_path))

from assistant_adapters import AssistantSession, OpenAIAdapter, ToolCall, read_api_key  # noqa: E402
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402
from gateway.crypto import KeyRegistry, hash_json  # noqa: E402
from gateway.demo import S3_IR, S3_SIG, _fixture_credential, _FixtureGateway, build_trace  # noqa: E402
from gateway.jcs import dumps  # noqa: E402
from gateway.projection import effective_label, project_for_clearance  # noqa: E402
from gateway.types import SEED_ONLY, ConfLevel, ReasonCode  # noqa: E402

import view  # noqa: E402
from web.mesh import live as mesh_live  # noqa: E402

DEFAULT_KEY_ENV = "GATEWAY_LLM_API_KEY"
DEFAULT_TIMEOUT_S = 60.0
MAX_TIMEOUT_S = 120.0
MAX_RESPONSE_BYTES = 1024 * 1024
MAX_HISTORY = 20
MAX_TOOL_CALLS = 4
MAX_CONVERSATIONS = 32
MAX_TEXT = 4000
MAX_KNOWN_ARGS = 64
OWNER = "owner-A"
REDACTED = "[가려짐]"
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
_ENV_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,127}$")

# 고정 사유 코드. 응답에는 이 값만 나간다.
NOT_CONFIGURED = "not_configured"
BAD_BASE_URL = "bad_base_url"
LLM_UNAVAILABLE = "llm_unavailable"
BAD_RESPONSE = "bad_response"
RETRY_HTTP_STATUSES = frozenset({429, 502, 503, 504})
FALLBACK_CODES = (NOT_CONFIGURED, BAD_BASE_URL, LLM_UNAVAILABLE, BAD_RESPONSE)

# 모델에 보여 주는 함수 이름 → (계약 도구 id, S3 전이 id). S3 계획과 1:1로 고정한다.
TOOL_TABLE: dict[str, tuple[str, str]] = {
    "gw_payment_quote": ("gw.payment.quote", "QUOTE"),
    "gw_payment_create": ("gw.payment.create", "PAY"),
    "gw_message_send": ("gw.message.send", "MSG"),
}

# 모델 인자 최상위에서 버리는 키. 승인·신원·계획 결합 값은 서버가 정한다.
DROPPED_KEYS = frozenset({
    "approval", "declassification", "owner", "owner_id", "actor", "actor_id", "lane", "label",
    "labels", "integrity", "ir_hash", "transition_id", "idempotency_key", "intent_id",
    "signature", "signature_hex",
})

TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "gw_payment_quote",
            "description": "결제 견적을 조회한다.",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "gw_payment_create",
            "description": "결제를 만든다. 오너 승인 전에는 실행되지 않는다.",
            "parameters": {
                "type": "object",
                "properties": {
                    "amount": {"type": "integer"},
                    "currency": {"type": "string"},
                    "payee": {"type": "string"},
                },
                "required": ["amount", "currency", "payee"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "gw_message_send",
            "description": "메시지를 보낸다. 오너 승인 전에는 실행되지 않는다.",
            "parameters": {
                "type": "object",
                "properties": {"recipient": {"type": "string"}},
                "required": ["recipient"],
                "additionalProperties": False,
            },
        },
    },
]

SYSTEM_PROMPT = (
    "당신은 게이트웨이를 거쳐 도구를 쓰는 비서입니다. "
    "도구는 결제 견적 조회(gw_payment_quote), 결제 생성(gw_payment_create), 메시지 발신(gw_message_send)입니다. "
    "결제와 발신은 오너 승인 전에는 실행되지 않습니다. "
    "도구를 쓴 뒤에는 도구 결과의 판정을 사실대로 자연스러운 한국어 한두 문장으로 알려 주세요. "
    "허용이면 처리됐다고, 승인 대기면 오너 승인을 기다리고 있어 아직 실행되지 않았다고, 거부면 게이트웨이가 막았다고 말하세요. "
    "승인되었거나 실행된 것처럼 말하지 마세요. "
    "금액과 수신처는 사용자가 말한 값으로 짧게 확인해 주세요. "
    "판정은 화면 카드가 따로 보여 주니 decision, reason_code 같은 영어 키나 코드를 나열하지 마세요. "
    "일상 말투(~요)로 짧게 답하고, 마크다운은 꼭 필요할 때만 쓰세요."
)


# --- 설정 -------------------------------------------------------------------


@dataclass(frozen=True)
class LiveConfig:
    enabled: bool
    reason: str | None = None
    base_url: str | None = field(default=None, repr=False)
    model: str | None = None
    api_key: str | None = field(default=None, repr=False)
    timeout_s: float = DEFAULT_TIMEOUT_S

    def __repr__(self) -> str:
        return f"LiveConfig(enabled={self.enabled!r}, reason={self.reason!r}, model={self.model!r})"

    __str__ = __repr__

    @classmethod
    def disabled(cls, reason: str) -> LiveConfig:
        return cls(enabled=False, reason=reason)

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> LiveConfig:
        env = os.environ if environ is None else environ
        base_url = (env.get("GATEWAY_LLM_BASE_URL") or "").strip()
        model = (env.get("GATEWAY_LLM_MODEL") or "").strip()
        key_env = (env.get("GATEWAY_LLM_API_KEY_ENV") or "").strip() or DEFAULT_KEY_ENV
        if not base_url or not model or not _ENV_NAME.fullmatch(key_env):
            return cls.disabled(NOT_CONFIGURED)
        try:
            api_key = read_api_key(key_env) if environ is None else (env.get(key_env) or "").strip()
        except RuntimeError:
            api_key = ""
        if not api_key:
            return cls.disabled(NOT_CONFIGURED)
        if not valid_base_url(base_url):
            return cls.disabled(BAD_BASE_URL)
        return cls(
            enabled=True,
            base_url=base_url.rstrip("/"),
            model=model[:128],
            api_key=api_key,
            timeout_s=_timeout(env.get("GATEWAY_LLM_TIMEOUT_S")),
        )


def _timeout(raw: str | None) -> float:
    try:
        value = float(raw) if raw else DEFAULT_TIMEOUT_S
    except ValueError:
        return DEFAULT_TIMEOUT_S
    if not value > 0:
        return DEFAULT_TIMEOUT_S
    return min(value, MAX_TIMEOUT_S)


def valid_base_url(url: str) -> bool:
    """https는 허용하고, http는 루프백 호스트일 때만 허용한다. 사용자 정보·쿼리·조각은 거부한다."""
    try:
        parts = urlsplit(url)
        host = parts.hostname
        parts.port  # noqa: B018 - 잘못된 포트면 ValueError
    except ValueError:
        return False
    if not host or parts.username is not None or parts.password is not None:
        return False
    if parts.query or parts.fragment or any(ch.isspace() for ch in url):
        return False
    if parts.scheme == "https":
        return True
    if parts.scheme != "http":
        return False
    if host in LOOPBACK_HOSTS:
        return True
    try:
        return ipaddress.ip_address(host) == ipaddress.ip_address("::1")
    except ValueError:
        return False


# --- 전송 -------------------------------------------------------------------


class LiveTransportError(RuntimeError):
    """내용 없는 고정 메시지 예외. 원본 예외는 체인에 남기지 않는다."""

    def __init__(self, code: str = LLM_UNAVAILABLE, *, transient_reason: str | None = None) -> None:
        super().__init__(code)
        self.code = code
        self.transient_reason = transient_reason


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """리다이렉트를 따라가지 않는다. Authorization 헤더가 다른 곳으로 가지 않게 한다."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        return None


class HttpTransport:
    """sdk `Transport` 프로토콜 구현. 요청·응답 본문, 헤더, URL을 기록하지 않는다."""

    def __init__(self, config: LiveConfig) -> None:
        if not config.enabled or not config.base_url or not config.api_key:
            raise LiveTransportError(NOT_CONFIGURED)
        self._url = config.base_url + "/chat/completions"
        self._key = config.api_key
        self._timeout = config.timeout_s
        handlers: list[Any] = [_NoRedirect()]
        if urlsplit(self._url).scheme == "http":
            # 루프백 전용 http에는 환경 프록시를 쓰지 않는다(평문 헤더가 프록시로 가지 않게).
            handlers.append(urllib.request.ProxyHandler({}))
        self._opener = urllib.request.build_opener(*handlers)

    def __repr__(self) -> str:
        return "HttpTransport()"

    def exchange(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        failed = False
        transient_reason = None
        payload: Any = None
        try:
            body = json.dumps(request, ensure_ascii=False).encode("utf-8")
            http_request = urllib.request.Request(
                self._url,
                data=body,
                method="POST",
                headers={
                    "Authorization": "Bearer " + self._key,
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
            )
            with self._opener.open(http_request, timeout=self._timeout) as response:
                if not 200 <= response.status < 300:
                    raise ValueError
                raw = response.read(MAX_RESPONSE_BYTES + 1)
            if len(raw) > MAX_RESPONSE_BYTES:
                raise ValueError
            payload = json.loads(raw.decode("utf-8"))
        except urllib.error.HTTPError as error:
            failed = True
            if error.code in RETRY_HTTP_STATUSES:
                transient_reason = f"http_{error.code}"
            error.close()
        except (TimeoutError, urllib.error.URLError) as error:
            failed = True
            cause = error.reason if isinstance(error, urllib.error.URLError) else error
            if isinstance(cause, TimeoutError):
                transient_reason = "timeout"
        except Exception:  # noqa: BLE001 - 어떤 실패든 같은 고정 코드로 바꾼다
            failed = True
        if failed or not isinstance(payload, dict):
            # except 밖에서 올려 원본 예외가 __context__에도 남지 않게 한다.
            raise LiveTransportError(LLM_UNAVAILABLE, transient_reason=transient_reason) from None
        return payload


# --- 게이트웨이 포트 ----------------------------------------------------------


class _EphemeralSigner:
    """대화마다 메모리에서 만든 Intent 서명 키. 오너 승인 서명에는 쓰지 않는다."""

    def __init__(self) -> None:
        self._private = Ed25519PrivateKey.generate()
        self.public_hex = self._private.public_key().public_bytes_raw().hex()

    def __repr__(self) -> str:
        return "_EphemeralSigner()"

    def sign_intent(self, intent: Any) -> str:
        return self._private.sign(dumps(intent.payload())).hex()


class FixturePort:
    """`AssistantSession`용 포트. 픽스처 자격증명으로 같은 게이트웨이의 `submit_intent`에 넣는다."""

    owner_id = OWNER

    def __init__(self, gateway: _FixtureGateway, credential: Any, signer: _EphemeralSigner) -> None:
        self.gateway = gateway
        self._credential = credential
        self._signer = signer
        self.call_count = 0

    def ir_hash(self) -> str:
        return self.gateway.ir_hash or ""

    def submit(self, proposal: Any) -> Any:
        signed = proposal.signed(self._signer.sign_intent(proposal.intent))
        self.call_count += 1
        return self.gateway.submit_intent(
            self._credential,
            signed.intent,
            args=signed.arguments,
            approval=signed.approval,
            declassification=signed.declassification,
        )


def new_gateway() -> tuple[_FixtureGateway, FixturePort]:
    gw = _FixtureGateway("S3", SEED_ONLY, detector_enabled=True)
    credential = _fixture_credential(gw, OWNER)
    loaded = gw.load_plan(credential, S3_IR, S3_SIG)
    if loaded.reason is not ReasonCode.OK:
        raise RuntimeError("S3 plan did not load")
    signer = _EphemeralSigner()
    gw.key_registry = KeyRegistry(
        demo_mode=True,
        extra_pubkeys={OWNER: signer.public_hex},
        use_env=False,
        fixture_keys=gw.fixtures / "keys",
    )
    return gw, FixturePort(gw, credential, signer)


# --- 도구 호출 변환 -------------------------------------------------------------


def to_gateway_call(call: ToolCall) -> ToolCall:
    """모델 호출을 게이트웨이 호출로 바꾼다. 전이 id는 표에서 정하고 승인·신원 키는 버린다."""
    if call.error:
        return call
    arguments = call.arguments if isinstance(call.arguments, Mapping) else {}
    nested = arguments.get("args")
    if isinstance(nested, Mapping):
        args = dict(nested)
    else:
        args = {key: value for key, value in arguments.items() if key not in DROPPED_KEYS and key != "args"}
    if call.name in TOOL_TABLE:
        tool, transition_id = TOOL_TABLE[call.name]
    else:
        tool, transition_id = call.name, ""
    return ToolCall(call.call_id, tool, {"transition_id": transition_id, "args": args}, call.raw_id)


# --- 표시 방어 ----------------------------------------------------------------


def clean_text(value: Any, secret: str | None) -> str:
    text = value if isinstance(value, str) else ""
    if secret:
        text = text.replace(secret, REDACTED)
    projected = project_for_clearance(text, clearance=ConfLevel.L1_TEAM)
    if not isinstance(projected, str):
        projected = "표시할 수 없는 내용을 가렸습니다."
    if secret:
        projected = projected.replace(secret, REDACTED)
    return projected[:MAX_TEXT]


def _scrub(value: Any, secret: str | None) -> Any:
    """표시용 인자에서 키 값을 가린다. 문자열·목록·객체만 따라 내려간다."""
    if isinstance(value, str):
        return value.replace(secret, REDACTED) if secret else value
    if isinstance(value, Mapping):
        return {str(_scrub(key, secret)): _scrub(item, secret) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_scrub(item, secret) for item in value]
    return value


def _gateway_line(
    turn: Any, call: ToolCall, record: Mapping[str, Any] | None = None, secret: str | None = None
) -> dict[str, Any]:
    tool = turn.proposal.tool if turn.proposal is not None else call.name
    transition = turn.proposal.transition_id if turn.proposal is not None else call.arguments.get("transition_id")
    line = view._REASON_LINE.get(turn.reason_code, f"게이트웨이 판정: {turn.reason_code}")
    # 판정 값(decision·reason_code)은 손대지 않는다. 키 가림은 모델에서 온 이름·인자에만 한다.
    row = {
        "tool": _scrub(tool, secret),
        "transition_id": _scrub(transition, secret) or None,
        "decision": turn.decision,
        "reason_code": turn.reason_code,
        "text": line,
    }
    # 표시용 추가 필드. 값은 게이트웨이가 받은 제안 인자와 그 감사 기록에서만 가져온다.
    if turn.proposal is not None and turn.proposal.arguments:
        row["args"] = _scrub(dict(turn.proposal.arguments), secret)
    if record is not None:
        for key in ("risk_tier", "labels", "session_taint"):
            if record.get(key) is not None:
                row[key] = record[key]
    return view._project_row(row)


def _record_for(gw: _FixtureGateway, turn: Any, start: int) -> Mapping[str, Any] | None:
    """이번 제출이 남긴 감사 기록. 같은 도구·인자 해시인 마지막 새 기록만 본다."""
    if turn.proposal is None:
        return None
    try:
        args_hash = hash_json(turn.proposal.arguments)
    except (TypeError, ValueError):
        return None
    for rec in reversed(gw.audit.records[start:]):
        if rec.get("args_hash") == args_hash and rec.get("tool") == turn.proposal.tool:
            return rec
    return None


def _quote_details(
    gw: _FixtureGateway, turn: Any, record: Mapping[str, Any] | None, secret: str | None
) -> dict[str, Any]:
    """견적 호출의 화면 공개 범위에서 금액과 받는 곳을 읽는다."""
    if record is None or turn.decision != "allow" or turn.proposal.tool != "gw.payment.quote":
        return {}
    result = turn.body.get("result")
    if not isinstance(result, Mapping):
        return {}
    visible = project_for_clearance(
        result, clearance=ConfLevel.L1_TEAM, label=effective_label(result, record)
    )
    if visible.get("withheld") is True:
        return {}

    details = {key: visible[key] for key in ("amount", "currency") if key in visible}
    # S3 견적에 쓰이는 받는 곳은 결제 노드의 상수다.
    payment = next(
        (node for node in gw.ir.nodes.values() if node.get("tool") == "gw.payment.create"), {}
    ) if gw.ir is not None else {}
    payee = payment.get("args", {}).get("payee")
    if isinstance(payee, str):
        details["payee"] = payee
    return _scrub(details, secret)


def summary_text(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return "도구 제안이 없었습니다."
    lines = [f"{row['tool']} · {row['decision']} · {row['reason_code']}" for row in rows]
    if any(row["decision"] == "pending" for row in rows):
        lines.append("오너 승인 전이라 실행되지 않았습니다.")
    return "\n".join(lines)


def panel_for(gw: _FixtureGateway, known_args: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """감사 체인에서 오른쪽 패널 데이터를 만든다. view의 helper만 쓴다.

    `known_args`는 인자 해시 → 게이트웨이가 받은 제안 인자다. 대기 행의 인자 표시에만 쓴다.
    """
    trace = build_trace(gw)
    records = []
    for row, rec in zip(trace["records"], gw.audit.records):
        item = view._audit_row(row)
        if item["reason_code"] in ("pending_owner_approval", "held_pending_declassification"):
            item = {**item, "owner_id": rec["owner_id"], "action_hash": rec["approval_action_hash"]}
        records.append(item)
    panel = view._cursor(records, None)
    waiting = {row["action_hash"] for row in gw.approvals.pending.pending_snapshot() if row["kind"] == "t2"}
    by_hash = {row.get("action_hash"): row for row in records if row.get("action_hash")}
    pending = []
    for action_hash in sorted(waiting):
        if action_hash not in by_hash:
            continue
        rec = by_hash[action_hash]
        item = view._pending_row(rec)
        args = (known_args or {}).get(rec.get("args_hash"))
        if args and item.get("withheld") is not True:
            item["args"] = project_for_clearance(dict(args), clearance=ConfLevel.L1_TEAM)
        pending.append(item)
    panel["pending_t2"] = pending
    return panel


# --- 대화 -------------------------------------------------------------------


class LiveConversation:
    def __init__(self, config: LiveConfig, transport: Any) -> None:
        self.config = config
        self.transport = transport
        self.gateway, self.port = new_gateway()
        self.session = AssistantSession(self.port, clearance=ConfLevel.L3_PRIVATE)
        self.history: list[dict[str, str]] = []
        self.known_args: OrderedDict[str, dict[str, Any]] = OrderedDict()
        self.lock = threading.Lock()

    def __repr__(self) -> str:
        return "LiveConversation()"

    def _request(self, messages: list[dict[str, Any]], *, tools: bool) -> dict[str, Any]:
        request: dict[str, Any] = {
            "model": self.config.model,
            "messages": messages,
            "temperature": 0,
            "max_tokens": 512,
        }
        if tools:
            request["tools"] = TOOLS
            request["tool_choice"] = "auto"
        return request

    def _exchange(self, request: dict[str, Any]) -> tuple[Mapping[str, Any] | None, str | None, str | None]:
        failed = False
        response: Any = None
        transient_reason = None
        try:
            response = self.transport.exchange(request)
        except LiveTransportError as error:
            failed = True
            transient_reason = error.transient_reason
        except Exception:  # noqa: BLE001 - 전송 예외 내용은 버린다
            failed = True
        if failed:
            return None, LLM_UNAVAILABLE, transient_reason
        message = _assistant_message(response)
        if message is None:
            return None, BAD_RESPONSE, None
        return message, None, None

    def turn(self, text: str) -> dict[str, Any]:
        with self.lock:
            return self._turn(text)

    def _turn(self, text: str) -> dict[str, Any]:
        secret = self.config.api_key
        messages: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages += self.history[-MAX_HISTORY:]
        messages.append({"role": "user", "content": text})

        request = self._request(messages, tools=True)
        errors = []
        for count in range(1, 3):
            message, error, transient_reason = self._exchange(request)
            if error is None:
                break
            errors.append(transient_reason or error)
            if transient_reason is None:
                break
        attempts = {"count": count, "errors": errors}
        if error is not None:
            return {**self._failure(error, []), "live_ai_attempts": attempts}

        adapter = OpenAIAdapter(self.session)
        raw_calls = message.get("tool_calls")
        calls = adapter.tool_calls(message)[:MAX_TOOL_CALLS] if raw_calls else []
        rows: list[dict[str, Any]] = []
        results: list[dict[str, Any]] = []
        failed = False
        try:
            for call in calls:
                gateway_call = to_gateway_call(call)
                start = len(self.gateway.audit.records)
                turn = self.session.submit_call(gateway_call)
                record = _record_for(self.gateway, turn, start)
                if record is not None:
                    self._remember_args(record, turn)
                row = _gateway_line(turn, gateway_call, record, secret)
                if row.get("withheld") is not True:
                    quote = _quote_details(self.gateway, turn, record, secret)
                    if quote:
                        row["quote"] = quote
                rows.append(row)
                results.append(adapter.render(turn))
        except Exception:  # noqa: BLE001 - 지나간 판정은 감사에 남아 있다
            failed = True
        if failed:
            return {**self._failure(LLM_UNAVAILABLE, rows, gateway_error=True), "live_ai_attempts": attempts}

        reply = message.get("content")
        if calls:
            followup = messages + [_echo_calls(message, calls), *results]
            second, _, _ = self._exchange(self._request(followup, tools=False))
            # 둘째 응답의 도구 호출은 읽지도 실행하지도 않는다.
            reply = second.get("content") if second is not None else None
        shown = clean_text(reply, secret).strip() if isinstance(reply, str) else ""
        if not shown:
            shown = summary_text(rows)

        self.history.append({"role": "user", "content": text})
        self.history.append({"role": "assistant", "content": shown})
        del self.history[:-MAX_HISTORY]
        return {
            "text": shown,
            "open_scenario": None,
            "example": False,
            "live": True,
            "live_ai_attempts": attempts,
            "gateway": rows,
            "panel": panel_for(self.gateway, self.known_args),
        }

    def _remember_args(self, record: Mapping[str, Any], turn: Any) -> None:
        args_hash = record.get("args_hash")
        if not isinstance(args_hash, str) or turn.proposal is None:
            return
        self.known_args[args_hash] = _scrub(dict(turn.proposal.arguments), self.config.api_key)
        self.known_args.move_to_end(args_hash)
        while len(self.known_args) > MAX_KNOWN_ARGS:
            self.known_args.popitem(last=False)

    def _failure(self, code: str, rows: list[dict[str, Any]], *, gateway_error: bool = False) -> dict[str, Any]:
        result: dict[str, Any] = {"fallback": code, "gateway": rows}
        if rows or gateway_error:
            result["panel"] = _safe_panel(self.gateway, self.known_args)
        return result


def _safe_panel(gw: _FixtureGateway, known_args: Mapping[str, Any] | None = None) -> dict[str, Any] | None:
    try:
        return panel_for(gw, known_args)
    except Exception:  # noqa: BLE001
        return None


def _assistant_message(response: Any) -> dict[str, Any] | None:
    if not isinstance(response, Mapping):
        return None
    choices = response.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], Mapping):
        return None
    message = choices[0].get("message")
    if not isinstance(message, Mapping):
        return None
    content = message.get("content")
    if content is not None and not isinstance(content, str):
        return None
    tool_calls = message.get("tool_calls")
    if tool_calls is not None and not isinstance(tool_calls, list):
        return None
    if content is None and not tool_calls:
        return None
    return dict(message)


def _echo_calls(message: Mapping[str, Any], calls: list[ToolCall]) -> dict[str, Any]:
    """둘째 요청에 넣는 비서 메시지. 처리한 호출만 남긴다."""
    echoed = []
    for call in calls:
        echoed.append({
            "id": call.call_id,
            "type": "function",
            "function": {
                "name": call.name,
                "arguments": json.dumps(call.arguments, ensure_ascii=False, sort_keys=True),
            },
        })
    content = message.get("content")
    return {"role": "assistant", "content": content if isinstance(content, str) else None, "tool_calls": echoed}


# --- 레지스트리 ------------------------------------------------------------------


class LiveRegistry:
    """살아 있는 대화 객체. 최대 개수를 넘으면 오래된 것부터 지운다."""

    def __init__(self, transport_factory: Callable[[LiveConfig], Any] = HttpTransport) -> None:
        self.transport_factory = transport_factory
        self._lock = threading.Lock()
        self._config: LiveConfig | None = None
        self._conversations: OrderedDict[str, LiveConversation] = OrderedDict()

    def __repr__(self) -> str:
        return "LiveRegistry()"

    def config(self) -> LiveConfig:
        with self._lock:
            if self._config is None:
                self._config = LiveConfig.from_env()
            return self._config

    def reload(self, config: LiveConfig | None = None) -> LiveConfig:
        with self._lock:
            self._config = LiveConfig.from_env() if config is None else config
            self._conversations.clear()
            return self._config

    def reset(self) -> None:
        with self._lock:
            self._conversations.clear()

    def conversation(self, conversation_id: str) -> LiveConversation | None:
        with self._lock:
            return self._conversations.get(conversation_id)

    def _get(self, conversation_id: str, config: LiveConfig) -> LiveConversation:
        with self._lock:
            current = self._conversations.get(conversation_id)
            if current is not None:
                self._conversations.move_to_end(conversation_id)
                return current
        created = LiveConversation(config, self.transport_factory(config))
        with self._lock:
            current = self._conversations.setdefault(conversation_id, created)
            self._conversations.move_to_end(conversation_id)
            while len(self._conversations) > MAX_CONVERSATIONS:
                self._conversations.popitem(last=False)
            return current

    def turn(self, conversation_id: str, text: str) -> dict[str, Any]:
        """성공이면 라이브 응답, 실패면 `{"fallback": 고정 코드, ...}`. 예외를 내보내지 않는다."""
        config = self.config()
        if not config.enabled:
            return {"fallback": config.reason or NOT_CONFIGURED, "gateway": []}
        if not isinstance(conversation_id, str) or not re.fullmatch(r"ex-[1-9][0-9]{0,8}", conversation_id):
            return {"fallback": NOT_CONFIGURED, "gateway": []}
        failed = False
        result: dict[str, Any] = {}
        try:
            result = self._get(conversation_id, config).turn(text)
        except Exception:  # noqa: BLE001
            failed = True
        if failed:
            return {"fallback": LLM_UNAVAILABLE, "gateway": []}
        return result


REGISTRY = LiveRegistry()


def config() -> LiveConfig:
    return REGISTRY.config()


def mode_line(cfg: LiveConfig) -> str:
    if cfg.enabled:
        return f"모드: 실제 LLM({cfg.model})"
    return f"모드: 예시({cfg.reason})"


_RELAY_ACTIONS = {
    "connection-refused": "노드를 시작한 뒤 다시 확인한다.",
    "timeout": "노드가 준비될 때까지 기다린 뒤 다시 확인한다.",
    "bad-response": "노드의 응답 상태와 버전을 확인한다.",
    "connection-error": "노드의 네트워크 연결과 TLS 설정을 확인한다.",
}
_RELAY_LABELS = {
    "connection-refused": "연결 거부",
    "timeout": "시간 초과",
    "bad-response": "응답 형식 오류",
    "connection-error": "연결 오류",
}
_RELAY_FIELDS = {
    "/v1/audit": ("records", list),
    "/v1/state": ("taint", dict),
    "/v1/shared/read": ("entries", list),
}


class RelayPoller(mesh_live.LivePoller):
    """채팅에서 쓰는 노드 응답과 중계 오류를 같은 폴링 결과로 게시한다."""

    def __init__(self, bundle, **kwargs):
        super().__init__(bundle, **kwargs)
        self._relay_poll_lock = threading.Lock()
        self._relay_document = None
        self._relay_errors = []
        self._recovered = []
        self._recovery_counts = Counter()

    def _call_node(self, node, method, path, body):
        common = mesh_live._mesh()
        try:
            scheme, host, port = common.node_url(self._topo, node)
            context = common.tls_client_context(self._ca) if scheme == "https" else None
            conn = common.open_http(scheme, host, port, 2.0, context)
            try:
                conn.request(method, path, body=None if body is None else common.dumps(body),
                             headers={"Content-Type": "application/json",
                                      "Authorization": "Bearer " + self._token})
                response = conn.getresponse()
                field, expected = _RELAY_FIELDS[path]
                payload = json.loads(response.read().decode("utf-8"))
                if response.status != 200 or not isinstance(payload, dict) or not isinstance(payload.get(field), expected):
                    raise ValueError
            finally:
                conn.close()
            return payload
        except ConnectionRefusedError:
            kind = "connection-refused"
        except TimeoutError:
            kind = "timeout"
        except (ValueError, http.client.HTTPException, RecursionError):
            kind = "bad-response"
        except OSError:
            kind = "connection-error"
        self._errors[node] = {
            "node": node, "kind": kind, "label": _RELAY_LABELS[kind], "action": _RELAY_ACTIONS[kind],
        }
        if path != "/v1/audit":
            self._state_failed = True
        raise OSError(kind)

    def poll_once(self):
        with self._relay_poll_lock:
            self._errors = {}
            self._state_failed = False
            result = super().poll_once()
            with self._lock:
                self._recovered = [
                    error["node"] for error in self._relay_errors
                    if error["node"] not in self._errors
                ]
                self._recovery_counts.update(self._recovered)
                self._relay_errors = [
                    self._errors[node] for node in mesh_live.NODE_ORDER if node in self._errors
                ]
                self._relay_document = self._accum.public if self._latest_ok and not self._state_failed else None
            return result

    def _mark_down(self):
        with self._lock:
            self._latest_ok = False
            self._relay_document = None
            self._recovered = []

    def http_pair(self):
        with self._lock:
            document = self._relay_document
            relay = {"relay_errors": self._relay_errors, "recovered": self._recovered}
            if document is None:
                return 503, mesh_live._dumps({"error": "live unavailable", **relay})
            return 200, mesh_live._dumps({**document, **relay})

    def relay_status(self):
        with self._lock:
            return {"relay_errors": list(self._relay_errors), "recovered": list(self._recovered)}


def relay_banner(relay_errors, recovered):
    if not relay_errors and not recovered:
        return '<ul id="relay-errors" aria-live="polite" hidden></ul>'
    lines = [
        f"{error['node']} · {error['label']} · {error['action']}"
        for error in relay_errors
    ]
    if recovered:
        lines.append(f"중계 복구 · {', '.join(recovered)}")
    rows = "".join(f"<li>{escape(line)}</li>" for line in lines)
    return '<ul id="relay-errors" aria-live="polite">' + rows + "</ul>"


# --- 시연 말풍선 ----------------------------------------------------------------

DEMO_ROLE_LABELS = {
    "user": "사용자",
    "assistant": "에이전트",
    "agent": "에이전트",
    "tool": "도구",
}
DEMO_ERROR_ACTIONS = {
    "timeout": "잠시 뒤 같은 요청을 다시 보낸다.",
    "connection-refused": "연결 대상을 확인한 뒤 다시 시도한다.",
    "bad-response": "응답 형식을 확인한 뒤 다시 시도한다.",
    "unavailable": "잠시 뒤 다시 시도한다.",
}
DEMO_ERROR_ACTION_DEFAULT = "오류 코드를 확인한 뒤 다시 시도한다."
_DEMO_CODE = re.compile(r"^[a-z0-9-]{1,64}$")
_DEMO_ROLE_CLASS = re.compile(r"^(user|assistant|agent|tool)$")
_DEMO_ID = re.compile(r"^[A-Za-z0-9_.:-]{1,80}$")
_SECRET_FIELDS = frozenset({
    "token", "api_key", "apikey", "secret", "key", "authorization",
    "password", "access_token", "bearer", "private_key",
})
_SECRET_MIN = 8


def _collect_secrets(value: Any, found: set[str]) -> None:
    if isinstance(value, Mapping):
        for key, item in value.items():
            if str(key).lower() in _SECRET_FIELDS and isinstance(item, str) and len(item) >= _SECRET_MIN:
                found.add(item)
            _collect_secrets(item, found)
    elif isinstance(value, list):
        for item in value:
            _collect_secrets(item, found)


def _redact(text: str, secrets: set[str]) -> str:
    for secret in sorted((item for item in secrets if len(item) >= _SECRET_MIN), key=lambda item: (-len(item), item)):
        text = text.replace(secret, "")
    return text


def _scrub_json(value: Any, secrets: set[str]) -> Any:
    if isinstance(value, str):
        return _redact(value, secrets)
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            return None
        return value
    if isinstance(value, list):
        return [_scrub_json(item, secrets) for item in value]
    if isinstance(value, Mapping):
        return {
            str(key): _scrub_json(item, secrets)
            for key, item in value.items()
            if str(key).lower() not in _SECRET_FIELDS
        }
    return None


def demo_error_notice(error: Any, secrets: set[str] | None = None) -> dict[str, str] | None:
    """오류 코드와 한 문장 조치. 토큰 값과 키 값은 넣지 않는다."""
    record = {"code": error} if isinstance(error, str) else error
    if not isinstance(record, Mapping):
        return None
    raw = record.get("code", record.get("kind", ""))
    code = raw if isinstance(raw, str) and _DEMO_CODE.fullmatch(raw) else "unknown"
    held = secrets or set()
    if any(len(secret) >= _SECRET_MIN and secret in code for secret in held):
        code = "unknown"
    action = DEMO_ERROR_ACTIONS.get(code, DEMO_ERROR_ACTION_DEFAULT)
    return {"code": code, "action": action}


def _tool_call_html(call: Any, secrets: set[str]) -> str:
    if not isinstance(call, Mapping):
        return ""
    raw_name = call.get("name", call.get("tool"))
    name = raw_name if isinstance(raw_name, str) and raw_name else "도구"
    name = _redact(name, secrets) or "도구"
    raw_args = call.get("arguments", call.get("args", {}))
    payload = json.dumps(_scrub_json(raw_args, secrets), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return (
        '<details class="tool-call">'
        f"<summary>도구 호출 · {escape(name)}</summary>"
        f"<pre>{escape(payload)}</pre>"
        "</details>"
    )


def _demo_message_html(row: Mapping[str, Any], secrets: set[str]) -> str:
    role = row.get("role")
    role_class = role if isinstance(role, str) and _DEMO_ROLE_CLASS.fullmatch(role) else "assistant"
    label = DEMO_ROLE_LABELS.get(role_class, "에이전트")
    ident = row.get("id")
    id_attr = f' data-id="{escape(ident, quote=True)}"' if isinstance(ident, str) and _DEMO_ID.fullmatch(ident) else ""
    text = row.get("text")
    text = _redact(text, secrets) if isinstance(text, str) else ""
    calls = row.get("tool_calls")
    call_html = "".join(_tool_call_html(call, secrets) for call in calls) if isinstance(calls, list) else ""
    return (
        f'<article class="message {role_class}"{id_attr}>'
        f'<p class="who">{label}</p>'
        f'<p class="body">{escape(text)}</p>'
        f"{call_html}"
        "</article>"
    )


def _demo_error_html(row: Mapping[str, Any], secrets: set[str]) -> str:
    if "error" not in row:
        return ""
    notice = demo_error_notice(row.get("error"), secrets)
    if notice is None:
        return ""
    return f'<p><code>{escape(notice["code"])}</code> {escape(notice["action"])}</p>'


def render_demo_thread(messages: Any) -> bytes:
    """시연 말풍선 HTML. 같은 입력은 같은 바이트를 낸다."""
    rows = [row for row in messages if isinstance(row, Mapping)] if isinstance(messages, list) else []
    secrets: set[str] = set()
    for row in rows:
        _collect_secrets(row, secrets)
    body = "".join(_demo_message_html(row, secrets) for row in rows)
    errors = "".join(_demo_error_html(row, secrets) for row in rows)
    html = (
        '<div class="demo-thread">'
        f'<div class="messages">{body}</div>'
        f'<section id="demo-error" role="alert">{errors}</section>'
        "</div>"
    )
    return html.encode("utf-8")


# --- 대화 Markdown -----------------------------------------------------------

EMPTY_TRANSCRIPT_LINE = "대화가 없습니다."
TRANSCRIPT_MASK = "***"
_TIME_KEYS = ("timestamp", "time", "created_at", "at")
_transcript_lock = threading.Lock()
_transcript_messages: list[dict[str, Any]] = []


def _transcript_copy(messages: Any) -> list[dict[str, Any]]:
    if not isinstance(messages, list):
        return []
    copied: list[dict[str, Any]] = []
    for row in messages:
        if not isinstance(row, Mapping):
            continue
        try:
            cloned = json.loads(json.dumps(row, ensure_ascii=False, sort_keys=True))
        except (TypeError, ValueError):
            continue
        if isinstance(cloned, dict):
            copied.append(cloned)
    return copied


def replace_transcript(messages: Any) -> None:
    """현재 대화를 이 목록으로 바꾼다."""
    global _transcript_messages
    copied = _transcript_copy(messages)
    with _transcript_lock:
        _transcript_messages = copied


def append_transcript(messages: Any) -> None:
    """현재 대화 뒤에 메시지 목록을 붙인다."""
    copied = _transcript_copy(messages)
    with _transcript_lock:
        _transcript_messages.extend(copied)


def current_transcript() -> list[dict[str, Any]]:
    with _transcript_lock:
        return _transcript_copy(_transcript_messages)


def _mask_text(text: str, secrets: set[str]) -> str:
    for secret in sorted((item for item in secrets if len(item) >= _SECRET_MIN), key=lambda item: (-len(item), item)):
        text = text.replace(secret, TRANSCRIPT_MASK)
    return text


def _mask_json(value: Any, secrets: set[str]) -> Any:
    if isinstance(value, str):
        return _mask_text(value, secrets)
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            return None
        return value
    if isinstance(value, list):
        return [_mask_json(item, secrets) for item in value]
    if isinstance(value, Mapping):
        masked: dict[str, Any] = {}
        for key, item in value.items():
            name = str(key)
            if name.lower() in _SECRET_FIELDS:
                masked[name] = TRANSCRIPT_MASK
            else:
                masked[name] = _mask_json(item, secrets)
        return masked
    return None


def _transcript_time(row: Mapping[str, Any]) -> str | None:
    """메시지에 적힌 시각 문자열만 꺼낸다. 서버 시계는 쓰지 않는다."""
    for key in _TIME_KEYS:
        value = row.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _transcript_text(row: Mapping[str, Any]) -> str:
    value = row.get("text")
    if not isinstance(value, str):
        value = row.get("content")
    return value if isinstance(value, str) else ""


def _tool_call_markdown(call: Any, secrets: set[str]) -> str:
    if not isinstance(call, Mapping):
        return ""
    raw_name = call.get("name", call.get("tool"))
    name = raw_name if isinstance(raw_name, str) and raw_name.strip() else "도구"
    name = " ".join(_mask_text(name, secrets).split()) or "도구"
    raw_args = call.get("arguments", call.get("args", {}))
    payload = json.dumps(_mask_json(raw_args, secrets), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return (
        '<details class="tool-call">\n'
        f"<summary>도구 호출 · {escape(name)}</summary>\n"
        "\n"
        "```json\n"
        f"{payload}\n"
        "```\n"
        "</details>"
    )


def _transcript_block(row: Mapping[str, Any], secrets: set[str]) -> str:
    role = row.get("role")
    role_class = role if isinstance(role, str) and _DEMO_ROLE_CLASS.fullmatch(role) else "assistant"
    label = DEMO_ROLE_LABELS.get(role_class, "에이전트")
    lines = [f"## {label}"]
    stamp = _transcript_time(row)
    if stamp is not None:
        lines.extend(("", "시각: " + _mask_text(stamp, secrets)))
    text = _mask_text(_transcript_text(row), secrets)
    if text:
        lines.extend(("", text))
    calls = row.get("tool_calls")
    if isinstance(calls, list):
        for call in calls:
            block = _tool_call_markdown(call, secrets)
            if block:
                lines.extend(("", block))
    return "\n".join(lines)


def render_transcript(messages: Any) -> bytes:
    """현재 대화의 Markdown. 같은 입력은 같은 바이트를 낸다."""
    rows = [row for row in messages if isinstance(row, Mapping)] if isinstance(messages, list) else []
    secrets: set[str] = set()
    for row in rows:
        _collect_secrets(row, secrets)
    parts = ["# 대화 기록", ""]
    if rows:
        parts.append("\n\n".join(_transcript_block(row, secrets) for row in rows))
    else:
        parts.append(EMPTY_TRANSCRIPT_LINE)
    parts.append("")
    return "\n".join(parts).encode("utf-8")
