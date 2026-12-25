"""B27 및 LIVE-P86 웹훅 계약."""

import hashlib
import hmac
import json
import traceback

import pytest

from assistant_adapters import AssistantSession, ProposedIntent, ScriptedGateway
from assistant_adapters.webhook_adapter import (
    WebhookAdapter,
    WebhookPayloadError,
    WebhookVerificationError,
)
from gateway.enforce import Outcome
from gateway.types import ConfLevel, ReasonCode

SIGNATURE = "X-Webhook-Signature"
BODY_HASH = "X-Webhook-Body-SHA256"
PLAN_HASH = "sha256:" + "ab" * 32
ARGS = {"doc": "doc-1", "ids": ["section-1"]}
CALL = {"id": "call-1", "name": "gw.memory.read", "arguments": {"transition_id": "READ", "args": ARGS}}
BODY = json.dumps({"tool_calls": [CALL]}).encode()


@pytest.fixture
def signing_material():
    return b"synthetic pytest webhook material", "Bearer synthetic pytest header value"


def _headers(body, signing_material):
    key, authorization = signing_material
    return {
        SIGNATURE: hmac.new(key, body, hashlib.sha256).hexdigest(),
        BODY_HASH: hashlib.sha256(body).hexdigest(),
        "Authorization": authorization,
    }


def _adapter(signing_material, reason=ReasonCode.OK):
    outcome = Outcome(
        reason, "0x0001", {"body": "private fixture"},
        {"labels": {"conf": "L3_PRIVATE", "integ": "HIGH"}},
    )
    port = ScriptedGateway("owner-A", PLAN_HASH, outcome)
    session = AssistantSession(port, clearance=ConfLevel.L1_TEAM)
    return WebhookAdapter(session, secret=signing_material[0]), port


def _assert_no_credentials(error, caplog, signing_material):
    key, authorization = signing_material
    captured = "".join(traceback.format_exception(error)) + caplog.text
    assert key.decode() not in captured
    assert authorization not in captured


@pytest.mark.parametrize(
    ("reason", "expected"),
    [
        pytest.param(
            ReasonCode.OK,
            {"decision": "allow", "reason_code": "ok",
             "result": {"withheld": True, "reason_code": "no_read_up"}},
            id="P85-c-allow",
        ),
        pytest.param(
            ReasonCode.ARGS_NOT_IN_PLAN,
            {"decision": "deny", "reason_code": "args_not_in_plan"},
            id="P85-b-deny",
        ),
        pytest.param(
            ReasonCode.PENDING_OWNER_APPROVAL,
            {"decision": "pending", "reason_code": "pending_owner_approval"},
            id="P85-b-pending",
        ),
    ],
)
def test_live_p86_b27_p85_signed_submission_and_render(signing_material, reason, expected, caplog):
    """LIVE-P86 B27 P85-a/b/c/d. 원본 서명을 확인하고 기존 Intent 및 결과 투영 계약을 따른다."""
    adapter, port = _adapter(signing_material, reason)
    headers = {name.swapcase(): value for name, value in _headers(BODY, signing_material).items()}
    with caplog.at_level("DEBUG"):
        response, = adapter.handle(BODY, headers)

    assert response == {
        "tool_call_id": "call-1",
        "content": json.dumps(expected, sort_keys=True, separators=(",", ":")),
    }
    proposal, = port.submissions
    assert isinstance(proposal, ProposedIntent)
    assert (proposal.tool, proposal.arguments, proposal.transition_id) == ("gw.memory.read", ARGS, "READ")
    assert proposal.intent.owner_id == "owner-A"
    assert proposal.intent.ir_hash == PLAN_HASH
    assert proposal.intent.signature_hex == ""
    assert proposal.digest == "sha256:1b878517235f903e2ebf29f46d42fa503b159ce11063aa55585910f9aeed1d95"
    assert port.executions == (1 if reason is ReasonCode.OK else 0)
    assert signing_material[0].decode() not in caplog.text
    assert signing_material[1] not in caplog.text


@pytest.mark.parametrize("header", [SIGNATURE, BODY_HASH])
@pytest.mark.parametrize("entry", ["handle", "tool_calls"])
@pytest.mark.parametrize("change", ["wrong", "missing", "duplicate", "tampered-body"])
def test_live_p86_b27_rejects_failed_verification(signing_material, caplog, header, entry, change):
    """LIVE-P86 B27. 서명 또는 본문 해시의 검증 실패는 제출 0건과 자격 증명 노출 0건이다."""
    adapter, port = _adapter(signing_material)
    body = BODY
    headers = _headers(body, signing_material)
    if change == "wrong":
        headers[header] = signing_material[0].decode() + signing_material[1]
    elif change == "missing":
        del headers[header]
    elif change == "duplicate":
        headers[header.lower()] = headers[header]
    else:
        body = BODY + b" "
        other_header = BODY_HASH if header == SIGNATURE else SIGNATURE
        headers[other_header] = _headers(body, signing_material)[other_header]

    with caplog.at_level("DEBUG"), pytest.raises(
        WebhookVerificationError, match="^webhook verification failed$",
    ) as rejected:
        getattr(adapter, entry)(body, headers)

    assert port.submissions == []
    assert port.executions == 0
    _assert_no_credentials(rejected.value, caplog, signing_material)


def test_live_p86_b27_unsigned_mapping_is_rejected(signing_material):
    """LIVE-P86 B27. BaseAdapter 방식의 서명 없는 객체는 제출 전에 거부한다."""
    adapter, port = _adapter(signing_material)
    with pytest.raises(WebhookVerificationError, match="^webhook verification failed$"):
        adapter.handle(json.loads(BODY))
    assert port.submissions == []
    assert port.executions == 0


def test_live_p86_b27_invalid_signed_json_has_safe_exception(signing_material, caplog):
    """LIVE-P86 B27. 인증된 JSON의 파싱 오류에서 본문과 자격 증명 노출은 0건이다."""
    adapter, port = _adapter(signing_material)
    key, authorization = signing_material
    body = key + b" " + authorization.encode()

    with caplog.at_level("DEBUG"), pytest.raises(
        WebhookPayloadError, match="^invalid webhook payload$",
    ) as rejected:
        adapter.handle(body, _headers(body, signing_material))

    assert rejected.value.__context__ is None
    assert port.submissions == []
    assert port.executions == 0
    _assert_no_credentials(rejected.value, caplog, signing_material)


def test_live_p86_b27_p85_schema_violation_has_no_submission(signing_material):
    """LIVE-P86 B27 P85-b. 인증된 본문의 잘못된 도구 인자는 기존 스키마 거부로 렌더한다."""
    adapter, port = _adapter(signing_material)
    body = json.dumps({"tool_calls": [{**CALL, "arguments": []}]}).encode()

    response, = adapter.handle(body, _headers(body, signing_material))

    assert response["tool_call_id"] == "call-1"
    assert json.loads(response["content"]) == {"decision": "deny", "reason_code": "schema_violation"}
    assert port.submissions == []
    assert port.executions == 0
