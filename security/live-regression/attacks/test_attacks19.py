"""r14 감사(integration/r14 8b4b24f0f58f7078fb17d4652ca6445a951dab2f) 경계 시험. Kakao_보안검증, 2026-12-02.

대상: 52ebd3c..8b4b24f(84 비병합 커밋). P23 expected_tree fbbbf5eb8c7fe6bf212bf1bce236cbb44faa0601.

실행: scripts/ci_attacks.py가 test_attacks*.py 묶음으로 함께 집어 간다. 단독 실행은 감사 사본의
gateway/tests/live/ 에 복사해서 gateway/에서 돌린다.
  env -i ... python -m pytest -o addopts= -p no:cacheprovider tests/live/test_attacks19.py

안전 규칙
  * 실제 네트워크 0회. autouse 픽스처가 socket connect/DNS를 막고 0회를 단언한다.
  * M 묶음은 러너 소스의 복사·작업 디렉터리 계약과, 저장소 루트 사본의 gateway/에서
    V-M1로 수집이 깨지던 시험만 하위 프로세스로 확인한다. 변이를 적용하거나 변이 러너를 돌리지 않는다.
  * 판정은 결정적 코드 경로만 본다. LLM 분류기는 없다.
  * 취약점 재현은 xfail(strict=True, raises=AssertionError)로 두고 기대 동작 시험과 나눈다.

묶음
  M  변이 러너 full 단계: 저장소 루트를 복사하고 gateway/에서 시험을 돈다. 수집 오류(exit 2·4·5)는
     KILLED로 세지 않으며, 변이 없는 null 대조가 실패하면 런을 중단한다. 변이는 적용하지 않는다.
  B  B50 해시 고정 범위: 동적 적재 거부 주장(재현 V-B1 `from importlib import import_module`,
     `from runpy import run_path`)과 속성 호출 거부(기대)
  L  L-4 수정(내부 도구 2단 감사)의 되감기 실패: 효과 뒤 감사 실패는 AUDIT_SINK_FAILED여야 한다(재현 L-6)
  W  웹훅 어댑터 서명 검증(기대)
  A  q380 args_hash 표시: 보류 행만, 레코드 값 그대로, 이스케이프(기대)
  C  B44 채팅 L3 가림: 판정·승인·메모리 주입값이 화면 JSON에 없다(기대)
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
GATEWAY_DIR = Path(__file__).resolve().parents[2]
CHAT = ROOT / "web" / "chat"
for _path in (ROOT / "gateway", ROOT / "sdk", CHAT):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from gateway.external_mcp import _extra_code_files  # noqa: E402
from gateway.types import ReasonCode  # noqa: E402

NET: list[str] = []
XFAIL = dict(strict=True, raises=AssertionError)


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
    yield
    assert NET == [], f"네트워크 진입점 호출: {NET}"


# ================================================================ M. 변이 러너 full 단계 배치

def _runner_source() -> Path:
    here = Path(__file__).resolve()
    for parent in (here, *here.parents):
        for candidate in (
            parent / "mutants" / "run_mutants.py",
            parent / "security" / "live-regression" / "mutants" / "run_mutants.py",
        ):
            if candidate.is_file():
                return candidate
    raise AssertionError("run_mutants.py를 찾지 못했다")


def _repo_root() -> Path | None:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "gateway" / "tests").is_dir() and (parent / "security" / "properties.md").is_file():
            return parent
    return None


def test_m_full_stage_layout_copies_repo_and_runs_from_gateway(tmp_path):
    """V-M1 수정 후 기대: 러너는 저장소 루트를 복사하고 gateway/에서 full 시험을 돈다.
    수집 오류는 KILLED가 아니며, 변이 없는 null 대조가 실패하면 런을 중단한다.
    저장소 루트를 읽을 수 있으면, 예전에 수집이 깨지던 문서 대조 시험이 그 배치에서 통과하는지도 본다."""
    source = _runner_source().read_text(encoding="utf-8")
    assert "def _copy_repo(" in source and "shutil.copytree(repo, dst" in source
    assert "def _gateway_in(" in source
    assert "def _null_control(" in source and 'status": "NULL_FAILED"' in source
    assert "COLLECT_RC = {2, 4, 5}" in source
    assert "if rc in COLLECT_RC:" in source and "return []" in source
    repo = _repo_root()
    assert repo is not None, "저장소 루트(gateway/tests, security/properties.md)를 찾지 못했다"
    dst = tmp_path / "shard-1" / "NULL"
    shutil.copytree(repo, dst, ignore=shutil.ignore_patterns(".venv", "__pycache__", ".pytest_cache", "*.pyc"),
                    symlinks=True)
    gateway = dst / "gateway"
    env = {k: v for k, v in os.environ.items() if not k.startswith("GATEWAY_") and k != "DEMO_MODE"}
    env.update(DEMO_MODE="1", PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-o", "addopts=", "-q", "--tb=short",
         "tests/test_docs_property_ids_defined.py", "tests/test_env_vars_doc_complete.py"],
        cwd=gateway, env=env, capture_output=True, text=True, timeout=120,
    )
    tail = (proc.stdout.strip().splitlines() or [""])[-1]
    assert proc.returncode == 0, f"rc={proc.returncode}: {tail}\n{proc.stdout[-2000:]}"


# ================================================================ B. B50 해시 고정 범위의 동적 적재 거부

def _script(tmp_path: Path, name: str, body: str) -> Path:
    directory = tmp_path / "srv"
    directory.mkdir(mode=0o700, exist_ok=True)
    (directory / "helper_dyn.py").write_text("VALUE = 1\n", encoding="utf-8")
    path = directory / name
    path.write_text(body, encoding="utf-8")
    return path


def test_b_attribute_import_module_is_rejected(tmp_path):
    """기대: `importlib.import_module(...)`(속성 호출)은 적재에서 거부된다."""
    script = _script(tmp_path, "attr.py", 'import importlib\nimportlib.import_module("helper_dyn")\n')
    with pytest.raises(ValueError, match="dynamic code load is rejected"):
        _extra_code_files([sys.executable, str(script)])


def test_b_from_import_module_is_rejected(tmp_path):
    script = _script(tmp_path, "from_im.py", 'from importlib import import_module\nimport_module("helper_dyn")\n')
    try:
        pinned = _extra_code_files([sys.executable, str(script)])
    except ValueError as exc:
        assert "dynamic code load is rejected" in str(exc)
        return
    assert False, f"동적 적재가 통과했고 helper_dyn.py가 고정 집합에 없다: {[p.name for p in pinned]}"


def test_b_from_runpy_run_path_is_rejected(tmp_path):
    script = _script(tmp_path, "from_rp.py", 'from runpy import run_path\nrun_path("helper_dyn.py")\n')
    try:
        pinned = _extra_code_files([sys.executable, str(script)])
    except ValueError as exc:
        assert "dynamic code load is rejected" in str(exc)
        return
    assert False, f"동적 적재가 통과했다: {[p.name for p in pinned]}"


def test_b_static_local_import_is_pinned(tmp_path):
    """기대: 정적 지역 import는 고정 집합에 든다(대조군)."""
    script = _script(tmp_path, "static.py", "import helper_dyn\n")
    pinned = _extra_code_files([sys.executable, str(script)])
    assert [p.name for p in pinned] == ["helper_dyn.py"]


# ================================================================ L. 내부 도구 2단 감사 되감기 실패

@pytest.mark.skipif(not hasattr(socket, "SO_PEERCRED"), reason="Linux P19 audit sink")
def test_l_rewind_failure_after_internal_effect_is_audit_sink_failed(monkeypatch, tmp_path):
    """효과 뒤 감사 실패는 발송 경로처럼 AUDIT_SINK_FAILED 판정이어야 한다(contract: 효과 뒤 감사 실패).
    현재: 효과와 marking은 남고, 싱크에는 effect_attempt만 있고, 멱등 기록은 롤백되며 OSError가 호출자에게 간다."""
    from tests.live.test_internal_tool_two_phase_audit import TOOL, TRANSITION, _codes, _ready

    gateway, token, path = _ready(monkeypatch, tmp_path)
    original = gateway._commit_effect

    def concurrent_append(call, prepared, cap):
        out = original(call, prepared, cap)
        if call.tool == TOOL:
            with open(path, "ab") as handle:
                handle.write(b'{"concurrent":1}\n')
        return out

    monkeypatch.setattr(gateway, "_commit_effect", concurrent_append)
    try:
        out = gateway.call(token, TOOL, transition_id=TRANSITION)
    except OSError as exc:
        out = exc
    assert not isinstance(out, BaseException), (
        f"원시 예외 {type(out).__name__}: {out}; marking={gateway.marking}; sink={_codes(path)}")
    assert out.reason is ReasonCode.AUDIT_SINK_FAILED


# ================================================================ W. 웹훅 어댑터 서명 검증

def _webhook():
    from assistant_adapters import AssistantSession, ScriptedGateway
    from assistant_adapters.webhook_adapter import WebhookAdapter, WebhookVerificationError
    from gateway.types import ConfLevel

    port = ScriptedGateway.pending("owner-A", "sha256:" + "ab" * 32)
    adapter = WebhookAdapter(AssistantSession(port, clearance=ConfLevel.L1_TEAM), secret=b"r14-audit-synthetic-key")
    return adapter, port, WebhookVerificationError


def _signed(body: bytes, key: bytes = b"r14-audit-synthetic-key") -> dict[str, str]:
    return {"X-Webhook-Signature": hmac.digest(key, body, "sha256").hex(),
            "X-Webhook-Body-SHA256": hashlib.sha256(body).hexdigest()}


BODY = json.dumps({"tool_calls": [{"id": "c1", "name": "gw.payment.quote",
                                   "arguments": {"transition_id": "QUOTE", "args": {}}}]}).encode()


@pytest.mark.parametrize("mutate", ["tampered_body", "wrong_key", "dup_header", "missing_digest", "upper_hex"])
def test_w_webhook_rejects_unverified_body(mutate):
    adapter, port, error = _webhook()
    body, headers = BODY, _signed(BODY)
    if mutate == "tampered_body":
        body = BODY.replace(b"QUOTE", b"PAY__")
    elif mutate == "wrong_key":
        headers = _signed(BODY, b"other-key")
    elif mutate == "dup_header":
        headers = {**headers, "x-webhook-signature": headers["X-Webhook-Signature"]}
    elif mutate == "missing_digest":
        headers = {"X-Webhook-Signature": headers["X-Webhook-Signature"]}
    elif mutate == "upper_hex":
        headers = {k: v.upper() for k, v in headers.items()}
    with pytest.raises(error):
        adapter.handle(body, headers)
    assert port.submissions == []


def test_w_webhook_identity_claims_do_not_change_owner():
    adapter, port, _ = _webhook()
    body = json.dumps({"tool_calls": [{"id": "c1", "name": "gw.payment.quote",
                                       "arguments": {"transition_id": "QUOTE", "args": {}, "owner": "owner-B",
                                                     "actor": "owner-B", "lane": "B"}}]}).encode()
    adapter.handle(body, _signed(body))
    assert [p.intent.owner_id for p in port.submissions] == ["owner-A"]


# ================================================================ A. q380 args_hash 표시

def test_a_pending_args_digest_is_escaped_and_pending_only():
    from gateway.ui_session import _calls

    payload = '<img src=x onerror=alert(1)>'
    records = [
        {"seq": 1, "tool": "gw.payment.create", "transition_id": "PAY", "verdict": "pending",
         "reason": "pending_owner_approval", "marking_before": "0x1", "marking_after": "0x1", "args_hash": payload},
        {"seq": 2, "tool": "gw.payment.quote", "transition_id": "QUOTE", "verdict": "allow",
         "reason": "ok", "marking_before": "0x1", "marking_after": "0x2", "args_hash": "sha256:visible-only-on-pending"},
    ]
    html = _calls(records)
    assert payload not in html and "&lt;img" in html
    assert "visible-only-on-pending" not in html


# ================================================================ C. B44 채팅 L3 가림

SECRET = "r14-audit-synthetic-l3-body"


@pytest.fixture
def chat_view(monkeypatch):
    from gateway import types

    tokens = {owner: f"r14-fixture-{owner}" for owner in types.REQUIRED_TOKEN_ACTORS}
    monkeypatch.setenv("GATEWAY_CONNECTION_TOKEN", json.dumps(tokens))
    monkeypatch.setattr(types, "_connection_tokens", None)
    monkeypatch.setattr(types, "_token_to_owner", None)
    import view

    monkeypatch.setattr(view, "_CACHE", {})
    return view


@pytest.mark.parametrize("where", ["verdict_result", "approval", "shared_memory_l3", "shared_memory_l1_body"])
def test_c_chat_screen_withholds_l3_injections(chat_view, monkeypatch, where):
    original = chat_view.session_view
    label = {"conf": "L3_PRIVATE", "integ": "HIGH", "body": SECRET}

    def injected(*args, **kwargs):
        session = original(*args, **kwargs)
        run = session["run"]
        if where == "verdict_result":
            run["verdicts"][0]["actual"]["result"] = label
        elif where == "approval":
            run["trace"]["approvals"].append({"transition_id": "X", **label})
        elif where == "shared_memory_l3":
            run["state"]["memory"]["shared"].append({"id": SECRET, "conf": "L3_PRIVATE", "status": "active"})
        else:
            run["state"]["memory"]["shared"].append({"id": "r14-l1", "conf": "L1_TEAM", "status": "active",
                                                     "body": SECRET})
        return session

    monkeypatch.setattr(chat_view, "session_view", injected)
    for scenario in ("S1", "S3"):
        chat_view._CACHE.clear()
        assert SECRET not in chat_view.screen_json(scenario).decode("utf-8")
