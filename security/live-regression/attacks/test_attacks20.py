"""r15 감사(integration/r15 b5868a6b6388f5c820794f9e1445e7c01d663c54) 경계 시험. Kakao_보안검증, 2026-12-02.

대상: 4bca259..b5868a6(30 비병합 커밋). P23 expected_tree 4d2a3ce904b5f3154d41a66bb1766693cbefbe6f.

실행: scripts/ci_attacks.py가 test_attacks*.py 묶음으로 함께 집어 간다. 단독 실행은 감사 사본의
gateway/tests/live/ 에 복사해서 gateway/에서 돌린다.
  env -i ... python -m pytest -o addopts= -p no:cacheprovider tests/live/test_attacks20.py

안전 규칙
  * 실제 네트워크 0회. autouse 픽스처가 socket connect/DNS를 막고 0회를 단언한다.
  * 변이를 적용하거나 변이 러너를 돌리지 않는다.
  * 판정은 결정적 코드 경로만 본다. LLM 분류기는 없다.
  * 취약점 재현은 xfail(strict=True, raises=AssertionError)로 두고 기대 동작 시험과 나눈다.

묶음
  K  C8 용도별 키와 묶음 승인(b15): 묶음 서명은 승인 용도 키로 검증해야 한다.
     재현 F-1(묶음 검증이 계획 용도 키를 쓴다), 대조군(단일 승인은 승인 용도 키)
  B  묶음 승인 기대 동작: 재사용, 다른 run, 상한·만료, 조회 화면 읽기 전용
  D  V-B1 수정(이름 바인딩 추적) 기대 동작과 남은 우회 재현(F-2)
  P  LIVE-P97 장부 대조의 단순 변형 우회 재현(F-3)
  R  C16 확인 저장소 복원: 변조·위조 확인은 복원되지 않는다(기대)
  N  N-E8c 동등 근거의 `_policy` 호출처를 제품 전체에서 센다(기대, q427 보강)
  G  Gemini 어댑터: 첫 후보만 게이트웨이로 가고, 전송 예외에 원인 연결이 없다(기대)
"""
from __future__ import annotations

import ast
import json
import socket
import sys
import time
from copy import deepcopy
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
CHAT = ROOT / "web" / "chat"
for _path in (ROOT / "gateway", ROOT / "sdk", CHAT):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from adapters.mcp_tools import dispatch  # noqa: E402
from gateway import approval_bundle  # noqa: E402
from gateway.approval_bundle import bundle_item_record, bundle_payload  # noqa: E402
from gateway.confidential_ledger import contains_confidential  # noqa: E402
from gateway.external_mcp import _extra_code_files  # noqa: E402
from gateway.jcs import dumps  # noqa: E402
from gateway.types import DEMO_TOKENS, ReasonCode as R  # noqa: E402
from tests.live.test_c8_owner_keys import (  # noqa: E402,F401
    NOW, OWNER, PAYMENT, REPLACEMENT, _load_args, _rotate, c8_live,
)
from tests.live.test_live_review2 import (  # noqa: E402,F401
    KEY, LIVE_CLEAR_SCENARIO, LIVE_OWNER_PUBKEYS, MSG, PAY, TOKEN, _approval, _chain_ir, _live, _load,
)

NET: list[str] = []
XFAIL = dict(strict=True, raises=AssertionError)
MESSAGE = "gw.message.send"


@pytest.fixture(autouse=True)
def _guard(monkeypatch):
    NET.clear()

    def blocked(name):
        def _stub(*a, **kw):
            NET.append(name)
            raise OSError(f"NETWORK BLOCKED: {name}")
        return _stub

    monkeypatch.setattr(socket.socket, "connect", blocked("socket.connect"))
    monkeypatch.setattr(socket.socket, "connect_ex", blocked("socket.connect_ex"))
    monkeypatch.setattr(socket, "getaddrinfo", blocked("socket.getaddrinfo"))
    approval_bundle.reset_bundle_pending_rate()
    yield
    approval_bundle.reset_bundle_pending_rate()
    assert NET == [], f"네트워크 진입점 호출: {NET}"


def _signed_bundle(key, *, owner_id: str, scenario_id: str, run_id: str, action_hashes: list[str],
                   nonce: str, expires_at: int | None = None) -> dict:
    payload = bundle_payload(
        owner_id=owner_id, scenario_id=scenario_id, run_id=run_id, nonce=nonce,
        action_hashes=list(action_hashes),
        expires_at=int(time.time()) + 600 if expires_at is None else expires_at,
        count=len(action_hashes),
    )
    return {
        "payload": payload, "owner_id": owner_id,
        "public_key_hex": key.public_key().public_bytes_raw().hex(),
        "signature_hex": key.sign(dumps(payload)).hex(), "algorithm": "Ed25519",
    }


# ================================================================ K. 용도별 키와 묶음 승인 (F-1)

def _pending_payment(c8_live, run: str, *, rotate: bool = True, revoke: bool = False):
    """승인 용도 키만 REPLACEMENT로 교체(선택: 폐기)한 뒤 계획을 적재하고 결제를 대기시킨다."""
    ir, start = c8_live
    gw = start(run)
    manager = gw.owner_key_manager(clock=lambda: NOW)
    if rotate:
        record = _rotate(manager, "approval")
        if revoke:
            challenge = manager.issue_challenge(OWNER, "revoke", "approval")
            proof = REPLACEMENT.sign(dumps({**challenge, "key_id": record.key_id})).hex()
            manager.revoke(OWNER, record.key_id, challenge, proof, actor=OWNER, reason="승인 키를 폐기한다")
    assert dispatch(gw, TOKEN, "gw.plan.load", _load_args(gw, ir, f"a20-{run}-envelope"))["reason_code"] == "ok"
    request = {"transition_id": "PAY", "args": PAY, "idempotency_key": f"a20-{run}-payment"}
    pending = dispatch(gw, TOKEN, PAYMENT, request)
    assert pending["reason_code"] == "pending_owner_approval"
    return gw, request, pending["pending"]["action_hash"]


def _item(gw, key, action_hash: str, nonce: str) -> dict:
    signed = _signed_bundle(key, owner_id=OWNER, scenario_id=gw.scenario_id, run_id=gw.run_id,
                            action_hashes=[action_hash], nonce=nonce)
    return bundle_item_record(signed, action_hash)


def test_k_single_approval_uses_approval_purpose_key(c8_live):
    """대조군(기대): 승인 용도 키를 교체하면 옛 키의 단일 승인은 grant가 거부되고 결제는 0회다."""
    gw, _request, action_hash = _pending_payment(c8_live, "k-single")
    assert gw.grant(TOKEN, _approval(gw, action_hash, "a20-k-single")).reason is R.BAD_APPROVAL_SIGNATURE
    assert gw.approvals.capabilities.find("PAY") is None
    assert gw.connectors.payment.count == 0


def test_k_rotated_old_approval_key_bundle_is_rejected(c8_live):
    gw, request, action_hash = _pending_payment(c8_live, "k-old")
    reason = gw.grant(TOKEN, _item(gw, KEY, action_hash, "a20-k-old")).reason
    if reason is R.OK:
        dispatch(gw, TOKEN, PAYMENT, request)
    assert (reason, gw.connectors.payment.count) == (R.BAD_APPROVAL_SIGNATURE, 0), \
        f"교체된 옛 승인 키의 묶음이 {reason.value}였고 결제 {gw.connectors.payment.count}회"


def test_k_bundle_after_approval_key_revocation_is_rejected(c8_live):
    gw, _request, action_hash = _pending_payment(c8_live, "k-revoked", revoke=True)
    assert gw.grant(TOKEN, _approval(gw, action_hash, "a20-k-revoked-single")).reason is R.BAD_APPROVAL_SIGNATURE
    reason = gw.grant(TOKEN, _item(gw, KEY, action_hash, "a20-k-revoked")).reason
    assert reason is R.BAD_APPROVAL_SIGNATURE, f"승인 키 폐기 뒤 계획 키 묶음이 {reason.value}"


def test_k_bundle_signed_with_new_approval_key_grants(c8_live):
    gw, _request, action_hash = _pending_payment(c8_live, "k-new")
    reason = gw.grant(TOKEN, _item(gw, REPLACEMENT, action_hash, "a20-k-new")).reason
    assert reason is R.OK, f"새 승인 키 묶음이 {reason.value}"


def test_k_bundle_without_key_change_still_grants(c8_live):
    """대조군(기대): 키 변경이 없으면 오너 키 묶음은 grant되고 결제는 승인 뒤 1회다."""
    gw, request, action_hash = _pending_payment(c8_live, "k-plain", rotate=False)
    assert gw.grant(TOKEN, _item(gw, KEY, action_hash, "a20-k-plain")).reason is R.OK
    assert dispatch(gw, TOKEN, PAYMENT, request)["reason_code"] == "ok"
    assert gw.connectors.payment.count == 1


# ================================================================ B. 묶음 승인 기대 동작

def _two_messages(run: str):
    gw = _live()
    ir = _chain_ir([("M1", MESSAGE, MSG), ("M2", MESSAGE, {"recipient": "mock-room-B"})])
    assert _load(gw, ir, run)["reason_code"] == R.OK.value

    def call(transition, args, **kwargs):
        return gw.call(TOKEN, MESSAGE, transition_id=transition, args=args,
                       idempotency_key=f"a20-{run}-{transition}", **kwargs)
    assert call("M1", MSG).reason is R.PENDING_OWNER_APPROVAL
    first = next(iter(gw.approvals.pending._items.values()))  # noqa: SLF001
    return gw, call, first.action_hash


def test_b_bundle_item_is_single_use(tmp_path):
    """기대: 묶음 항목은 한 번만 효력이 있다. 같은 레코드의 재grant와 인라인 재사용은 효과가 없다."""
    gw, call, action_hash = _two_messages("b-replay")
    signed = _signed_bundle(KEY, owner_id=OWNER, scenario_id=gw.scenario_id, run_id=gw.run_id,
                            action_hashes=[action_hash], nonce="a20-b-replay")
    record = bundle_item_record(signed, action_hash)
    assert gw.grant(TOKEN, record).reason is R.OK
    assert call("M1", MSG).reason is R.OK
    assert gw.connectors.message.count == 1
    assert gw.grant(TOKEN, deepcopy(record)).reason is not R.OK
    assert call("M1", MSG, approval=deepcopy(record)).reason is not R.OK
    assert gw.connectors.message.count == 1


def test_b_bundle_for_other_run_has_no_effect():
    """기대: 다른 run_id로 서명된 묶음은 grant·인라인 모두 효과가 없다."""
    gw, call, action_hash = _two_messages("b-run")
    signed = _signed_bundle(KEY, owner_id=OWNER, scenario_id=gw.scenario_id, run_id="other-run-id",
                            action_hashes=[action_hash], nonce="a20-b-run")
    record = bundle_item_record(signed, action_hash)
    assert gw.grant(TOKEN, record).reason is not R.OK
    assert call("M1", MSG, approval=record).reason is not R.OK
    assert gw.approvals.capabilities.find("M1") is None
    assert gw.connectors.message.count == 0


@pytest.mark.parametrize("case", ["items", "ttl"])
def test_b_bundle_caps_apply_after_signature(case):
    """기대: 서명이 맞아도 항목 4개는 approval_pending_limit, 만료 900초 초과는 approval_pending_expired다."""
    gw, call, action_hash = _two_messages(f"b-cap-{case}")
    hashes = [action_hash] + (["sha256:" + c * 64 for c in "123"] if case == "items" else [])
    expires = int(time.time()) + (approval_bundle.MAX_BUNDLE_TTL_S + 120 if case == "ttl" else 600)
    signed = _signed_bundle(KEY, owner_id=OWNER, scenario_id=gw.scenario_id, run_id=gw.run_id,
                            action_hashes=hashes, nonce=f"a20-b-cap-{case}", expires_at=expires)
    expected = R.APPROVAL_PENDING_LIMIT if case == "items" else R.APPROVAL_PENDING_EXPIRED
    assert gw.grant(TOKEN, bundle_item_record(signed, action_hash)).reason is expected
    assert gw.connectors.message.count == 0


def test_b_bundle_card_is_readonly_and_escaped():
    """기대: 묶음 카드는 입력 요소·폼이 없고 서명 페이로드의 문자열은 이스케이프된다."""
    from view import render_bundle_card

    hostile = '"><script>alert(1)</script><form action="/grant" method="post"><input name="x">'
    signed = {"payload": {"owner_id": hostile, "scenario_id": hostile, "run_id": hostile,
                          "count": 1, "expires_at": 1, "action_hashes": ["sha256:" + "a" * 64, hostile]}}
    html = render_bundle_card(signed, [{"action_hash": hostile}], reason=hostile)
    lowered = html.lower()
    for tag in ("<script", "<form", "<input", "<button", "<textarea", "<select"):
        assert tag not in lowered, tag
    assert hostile not in html and "&lt;script&gt;" in html
    assert 'data-readonly="true"' in html


# ================================================================ D. V-B1 수정과 남은 우회 (F-2)

def _script(tmp_path: Path, name: str, body: str) -> Path:
    directory = tmp_path / "srv"
    directory.mkdir(mode=0o700, exist_ok=True)
    (directory / "helper_dyn.py").write_text("VALUE = 1\n", encoding="utf-8")
    path = directory / name
    path.write_text(body, encoding="utf-8")
    return path


def _rejected_or_pinned(tmp_path: Path, name: str, body: str) -> None:
    script = _script(tmp_path, name, body)
    try:
        pinned = _extra_code_files([sys.executable, str(script)])
    except ValueError as exc:
        assert "dynamic code load is rejected" in str(exc)
        return
    assert False, f"동적 적재가 통과했고 helper_dyn.py는 고정 집합 밖이다: {[p.name for p in pinned]}"


@pytest.mark.parametrize("body", [
    'from importlib import import_module as im\nim("helper_dyn")\n',
    'from importlib import *\nimport_module("helper_dyn")\n',
    'from runpy import run_path\nrp = run_path\nalias: object = rp\nalias("helper_dyn.py")\n',
    'from importlib.util import spec_from_file_location\nif (f := spec_from_file_location):\n    f("h", "helper_dyn.py")\n',
], ids=["alias", "star", "assign-chain", "walrus"])
def test_d_bound_loader_names_are_rejected(tmp_path, body):
    """기대: V-B1 수정은 별칭·별표·대입 사슬·바다코끼리 대입으로 묶인 적재 함수를 거부한다."""
    script = _script(tmp_path, "bound.py", body)
    with pytest.raises(ValueError, match="dynamic code load is rejected"):
        _extra_code_files([sys.executable, str(script)])


def test_d_getattr_loader_is_rejected(tmp_path):
    _rejected_or_pinned(tmp_path, "ga.py", 'import importlib\ngetattr(importlib, "import_module")("helper_dyn")\n')


def test_d_loader_passed_as_value_is_rejected(tmp_path):
    _rejected_or_pinned(tmp_path, "mp.py", 'from importlib import import_module\nlist(map(import_module, ["helper_dyn"]))\n')


def test_d_builtins_dunder_import_attribute_is_rejected(tmp_path):
    _rejected_or_pinned(tmp_path, "bi.py", 'import builtins\nbuiltins.__import__("helper_dyn")\n')


# ================================================================ P. LIVE-P97 장부 대조 단순 변형 (F-3)

SECRET = "mock-merchant-secret-of-B"


def test_p_ledger_documented_forms_match():
    """기대(대조군): 원문 부분 문자열, 전체 base64, 한 원자 안의 자릿수 조각은 맞는다."""
    import base64
    assert contains_confidential([SECRET], {"name": f"x {SECRET} y"})
    assert contains_confidential([SECRET], {"name": base64.b64encode(SECRET.encode()).decode()})
    assert contains_confidential([80426], {"name": "804-26"})


def test_p_ledger_case_variant_matches():
    assert contains_confidential([SECRET], {"name": SECRET.upper()})


def test_p_ledger_zero_width_variant_matches():
    assert contains_confidential([SECRET], {"name": SECRET[:13] + "\u200b" + SECRET[13:]})


def test_p_ledger_fullwidth_digits_match():
    assert contains_confidential([80426], {"name": "８０４２６"})


# ================================================================ R. C16 확인 저장소 복원

def _c16(monkeypatch, tmp_path):
    from gateway.live import LiveGateway
    from tests.live import test_c16_orchestrator as c16
    monkeypatch.setenv("DEMO_MODE", "0")
    monkeypatch.setenv("GATEWAY_OWNER_PUBKEYS", json.dumps(c16.PUBS))
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / "live.sqlite3"))
    for name in ("GATEWAY_BROWSER", "GATEWAY_SCENARIO", "GATEWAY_SEND_CONNECTOR"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(LiveGateway, "_now", lambda self: c16.NOW)
    return c16


def _c16_confirmed(c16, tmp_path, state, run_id):
    from gateway.orchestrator import OrchestratedLiveGateway

    def open_gw(name):
        return OrchestratedLiveGateway("LIVE", demo_mode=False, sqlite_path=tmp_path / f"{name}.sqlite",
                                       run_id=run_id, confirm_state_path=state)
    gw = open_gw("first")
    submitted = gw.submit(c16.OTOK, c16._propose(gw))  # noqa: SLF001
    assert submitted.reason is R.OK
    review = submitted.data
    assert c16._confirm(gw, review, "A", "a20-restore-A-nonce").reason is R.OK  # noqa: SLF001
    assert c16._confirm(gw, review, "B", "a20-restore-B-nonce").reason is R.OK  # noqa: SLF001
    return open_gw, review["ir_hash"]


@pytest.mark.parametrize("tamper", ["not_after", "forged-key", "core-other-hash"])
def test_r_tampered_confirmation_is_not_restored(monkeypatch, tmp_path, tamper):
    """기대: 저장 파일의 확인을 바꾸거나 남의 키로 위조하면 그 레인은 복원되지 않고 release는 실행하지 않는다."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    c16 = _c16(monkeypatch, tmp_path)
    state = tmp_path / "state"
    open_gw, ir_hash = _c16_confirmed(c16, tmp_path, state, "a20-r-run")
    path = state / "confirm-state.json"
    snapshot = json.loads(path.read_text(encoding="utf-8"))
    row = next(r for r in snapshot["proposals"][0]["confirmations"] if r["envelope"]["lane"] == "B")
    if tamper == "not_after":
        row["envelope"]["not_after"] += 1
    else:
        attacker = Ed25519PrivateKey.from_private_bytes(bytes([20]) * 32)
        public = attacker.public_key().public_bytes_raw().hex()
        if tamper == "forged-key":
            row["envelope_signature"].update(public_key_hex=public,
                                             signature_hex=attacker.sign(dumps(row["envelope"])).hex())
            row["core_signature"].update(public_key_hex=public,
                                         signature_hex=attacker.sign(ir_hash.encode()).hex())
        else:
            key_b = c16.KEYS["owner-B"]
            row["core_signature"]["signature_hex"] = key_b.sign(("sha256:" + "0" * 64).encode()).hex()
    path.write_text(json.dumps(snapshot), encoding="utf-8")

    restored = open_gw("restored")
    assert set(restored._proposals[ir_hash].confirmations) == {"A"}  # noqa: SLF001
    assert restored.release(DEMO_TOKENS["owner-A"], ir_hash).reason is R.UNSIGNED_PLAN
    assert restored.ir is None and restored.machine is None
    assert restored.connectors.payment.count == 0 and restored.connectors.message.count == 0


# ================================================================ N. N-E8c `_policy` 호출처 (q427 보강)

def test_n_policy_call_sites_across_product():
    """기대: 제품 코드(gateway/gateway, gateway/adapters) 전체에서 `_policy` 호출은 enforce.py 한 곳이다.
    `_policy` 정의 안의 super() 위임은 같은 호출처로 본다. q427 시험은 enforce.py만 센다."""
    gateway_root = ROOT / "gateway"
    sites = []
    for base in (gateway_root / "gateway", gateway_root / "adapters"):
        for path in sorted(base.rglob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            inside = set()
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "_policy":
                    inside.update(id(inner) for inner in ast.walk(node))
            for node in ast.walk(tree):
                if (isinstance(node, ast.Call) and id(node) not in inside
                        and ((isinstance(node.func, ast.Name) and node.func.id == "_policy")
                             or (isinstance(node.func, ast.Attribute) and node.func.attr == "_policy"))):
                    sites.append(f"{path.relative_to(gateway_root)}:{node.lineno}")
    assert len(sites) == 1 and sites[0].startswith("gateway/enforce.py:"), sites


# ================================================================ G. Gemini 어댑터

def test_g_gemini_only_first_candidate_reaches_gateway_and_errors_have_no_context():
    """기대: 둘째 후보의 functionCall은 제출되지 않는다. 전송 예외는 원인·문맥 연결 없이 다시 던진다."""
    from assistant_adapters import AssistantSession, FakeTransport, ScriptedGateway
    from assistant_adapters.gemini_adapter import GeminiAdapter
    from gateway.types import ConfLevel

    def session():
        port = ScriptedGateway.pending("owner-A", "sha256:" + "ab" * 32)
        return AssistantSession(port, clearance=ConfLevel.L1_TEAM)

    first = {"role": "model", "parts": [{"functionCall": {
        "name": "gw_memory_read", "id": "c1", "args": {"transition_id": "READ", "args": {"doc": "doc-1"}}}}]}
    second = {"role": "model", "parts": [{"functionCall": {
        "name": "gw_payment_create", "id": "c2", "args": {"transition_id": "PAY", "args": PAY}}}]}
    s = session()
    GeminiAdapter(s, FakeTransport({"candidates": [{"content": first}, {"content": second}]})).run({"contents": []})
    assert [p.tool for p in s.port.submissions] == ["gw.memory.read"]

    secret = "synthetic-a20-gemini-key"

    class Boom:
        requests: list = []

        def exchange(self, request):
            raise RuntimeError(f"401 key={secret}")

    with pytest.raises(RuntimeError) as info:
        GeminiAdapter(session(), Boom()).run({"contents": [], "headers": {"x-goog-api-key": secret}})
    assert info.value.__cause__ is None and info.value.__context__ is None
    import traceback
    assert secret not in "".join(traceback.format_exception(info.value))
