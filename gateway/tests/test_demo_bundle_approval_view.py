"""LIVE-P82·LIVE-P83 묶음 승인 조회 전용 표시. 데모 승인 화면에 `bundle_view` 필드만 나온다."""

from __future__ import annotations

import hashlib
import re
from copy import deepcopy
from html.parser import HTMLParser

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient

from gateway.approval_bundle import (
    allow_pending_bundle, bundle_payload, reset_bundle_pending_rate, verify_bundle,
)
from gateway.crypto import KeyRegistry, use_key_registry
from gateway.demo_approval import render_approval, render_bundle_section
from gateway.jcs import dumps
from gateway.types import ReasonCode as R
from tests.live.test_generic_path_p0 import live_p

OWNER = "owner-q425"
SCENARIO = "LIVE"
RUN_ID = "run-q425-synthetic"
NOW = 1_700_000_000
KEY = Ed25519PrivateKey.from_private_bytes(hashlib.sha256(b"q425-synthetic:owner").digest())
PUB = KEY.public_key().public_bytes_raw().hex()
TOKEN = "q425-synthetic-connection-token"
L3_TEXT = "l3-plain-text-q425"
NONCE = "nonce-q425-hidden"
HASH_A = "sha256:" + "a" * 64
HASH_B = "sha256:" + "b" * 64
HASH_C = "sha256:" + "c" * 64
HASH_D = "sha256:" + "d" * 64
HASH_E = "sha256:" + "e" * 64
S3_AUDIT_ROOT_Q94 = "sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0"
_FORBIDDEN_TAGS = {"form", "button", "input", "textarea", "select", "a", "script"}


@pytest.fixture(autouse=True)
def _fresh_bundle_rate():
    reset_bundle_pending_rate()
    yield
    reset_bundle_pending_rate()


def _signed(action_hashes: list[str], *, expires_at: int = NOW + 600, nonce: str = NONCE) -> dict:
    payload = bundle_payload(
        owner_id=OWNER, scenario_id=SCENARIO, run_id=RUN_ID, nonce=nonce,
        action_hashes=list(action_hashes), expires_at=expires_at, count=len(action_hashes),
    )
    return {
        "payload": payload,
        "owner_id": OWNER,
        "public_key_hex": PUB,
        "signature_hex": KEY.sign(dumps(payload)).hex(),
        "algorithm": "Ed25519",
    }


def _registry() -> KeyRegistry:
    return KeyRegistry(demo_mode=False, use_env=False, extra_pubkeys={OWNER: PUB})


def _verdict(signed: dict) -> R:
    with use_key_registry(_registry()):
        return verify_bundle(signed, owner_id=OWNER, scenario_id=SCENARIO, run_id=RUN_ID, now=NOW)


def _decoy(action_hash: str, signed: dict) -> dict:
    return {
        "action_hash": action_hash,
        "body": L3_TEXT,
        "token": TOKEN,
        "public_key_hex": PUB,
        "signature_hex": signed["signature_hex"],
    }


def _section(html: str) -> str:
    return html.split('<section class="bundle"')[1].split("</section>")[0]


class _Tags(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tags: list[str] = []
        self.attrs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags.append(tag)
        self.attrs.extend(name for name, _ in attrs)


@live_p("LIVE-P83")
def test_live_p83_demo_approval_without_bundle_is_unchanged():
    """LIVE-P83·UI-P04: 묶음 픽스처가 없으면 S3 미리보기에 묶음 구역과 묶음 CSS가 없고, pending·사유 인자는 무시된다."""
    base = render_approval()
    assert 'class="bundle' not in base and "묶음" not in base and ".bundle" not in base
    assert render_approval(None) == base
    assert render_approval(None, [{"action_hash": HASH_A}], R.APPROVAL_RATE_LIMIT) == base
    assert "S3 승인 대기" in base and "조회 전용" in base


@live_p("LIVE-P83")
def test_live_p83_demo_approval_route_has_no_bundle_section(monkeypatch):
    """LIVE-P83: `/demo/approval` 경로 응답은 직접 렌더와 같고 묶음 구역이 없다."""
    from gateway.api import create_app

    monkeypatch.setenv("DEMO_MODE", "1")
    with TestClient(create_app(warmup=False)) as client:
        response = client.get("/demo/approval")
        root = client.post("/demo/run", json={"scenario": "S3", "seed": 42}).json()["audit_root"]
    assert response.status_code == 200
    assert response.text == render_approval()
    assert root == S3_AUDIT_ROOT_Q94


@live_p("LIVE-P82", "LIVE-P83")
def test_live_p82_p83_bundle_section_shows_view_fields():
    """LIVE-P82·LIVE-P83·UI-P03: 묶음 구역은 owner_id, scenario_id, run_id, count, expires_at, 해시별 pending, 목록 밖 대기를 보인다."""
    signed = _signed([HASH_A, HASH_B])
    assert _verdict(signed) is R.OK
    pending = [{"action_hash": HASH_A}, _decoy(HASH_C, signed), _decoy(HASH_C, signed)]
    html = render_approval(signed, pending, R.OK)
    section = _section(html)
    for key, value in (("owner_id", OWNER), ("scenario_id", SCENARIO), ("run_id", RUN_ID),
                       ("count", "2"), ("expires_at", str(NOW + 600)), ("reason_code", "ok")):
        assert f"<dt>{key}</dt><dd><code>{value}</code></dd>" in section
    assert f'<li data-pending="true"><code>{HASH_A}</code> 대기 중</li>' in section
    assert f'<li data-pending="false"><code>{HASH_B}</code> 대기 없음</li>' in section
    outside = section.split('<ul class="bundle-outside">')[1]
    assert outside.count(f"<code>{HASH_C}</code>") == 1
    assert section.index(HASH_A) < section.index(HASH_B)
    assert "S3 승인 대기" in html and html.index('id="MSG"') < html.index('id="BUNDLE"')
    assert render_bundle_section(signed, pending, R.OK) in html


@live_p("LIVE-P82", "LIVE-P83")
def test_live_p82_p83_bundle_section_omits_secrets_and_is_read_only():
    """LIVE-P82·LIVE-P83: L3 원문, 토큰, 공개키, 서명, nonce는 화면에 없고, 구역에 입력 요소·스크립트가 없다."""
    signed = _signed([HASH_A])
    html = render_approval(signed, [_decoy(HASH_A, signed), _decoy(HASH_B, signed)], R.OK)
    for secret in (L3_TEXT, TOKEN, PUB, signed["signature_hex"], NONCE, "public_key_hex", "signature_hex"):
        assert secret not in html
    parser = _Tags()
    parser.feed(_section(html))
    assert set(parser.tags).isdisjoint(_FORBIDDEN_TAGS)
    assert not any(name.lower().startswith("on") or name.lower() in {"href", "action"} for name in parser.attrs)
    assert 'data-readonly="true"' in html


@live_p("LIVE-P83")
def test_live_p83_bundle_section_escapes_like_existing_ui():
    """LIVE-P83·UI-P02: 검증기가 거부할 표시값도 기존 데모 승인 카드와 같은 `html.escape`로 `<code>` 안에 넣는다."""
    signed = _signed([HASH_A])
    signed["payload"]["run_id"] = '<img src=x onerror="1">'
    signed["payload"]["action_hashes"] = ["<script>x</script>", HASH_A]
    html = render_bundle_section(signed, [{"action_hash": '"><b>out</b>'}], R.BAD_APPROVAL_SIGNATURE)
    assert "<script>" not in html and "<img" not in html and "<b>" not in html
    assert "<code>&lt;script&gt;x&lt;/script&gt;</code>" in html
    assert "<code>&lt;img src=x onerror=&quot;1&quot;&gt;</code>" in html
    assert "<code>&quot;&gt;&lt;b&gt;out&lt;/b&gt;</code>" in html
    assert "<dt>reason_code</dt><dd><code>bad_approval_signature</code></dd>" in html


@live_p("LIVE-P83")
def test_live_p83_rejections_show_reason_code_only():
    """LIVE-P83·UI-P04: 상한 초과·만료·속도 제한 거부는 사유 코드만 보이고, 예외·임의 문자열은 `unknown`으로 바뀐다."""
    wide = _signed([HASH_A, HASH_B, HASH_C, HASH_D])
    expired = _signed([HASH_A], expires_at=NOW + 901, nonce="nonce-long")
    assert _verdict(wide) is R.APPROVAL_PENDING_LIMIT
    assert _verdict(expired) is R.APPROVAL_PENDING_EXPIRED
    for index in range(5):
        assert allow_pending_bundle(OWNER, f"rate-{index}", NOW)
    assert allow_pending_bundle(OWNER, "rate-6", NOW) is False
    limited = _signed([HASH_E], nonce="rate-6")
    for signed, reason in ((wide, R.APPROVAL_PENDING_LIMIT), (expired, R.APPROVAL_PENDING_EXPIRED),
                           (limited, R.APPROVAL_RATE_LIMIT)):
        section = _section(render_approval(signed, [], reason))
        assert f"<dt>reason_code</dt><dd><code>{reason.value}</code></dd>" in section
        assert section.count("reason_code") == 1
    assert "<dt>count</dt><dd><code>4</code></dd>" in _section(render_approval(wide, [], R.APPROVAL_PENDING_LIMIT))

    detail = "Traceback internal q425 detail /tmp/secret.py"
    for reason in (ValueError(detail), RuntimeError(detail), detail, "approval_rate_limit", R.PENDING_OWNER_APPROVAL):
        section = _section(render_approval(wide, [], reason))
        assert "<dt>reason_code</dt><dd><code>unknown</code></dd>" in section
        assert detail not in section and "Traceback" not in section
    assert "reason_code" not in _section(render_approval(wide, []))


@live_p("LIVE-P82", "LIVE-P83")
def test_live_p82_p83_rendering_does_not_change_verdict_or_input():
    """LIVE-P82·LIVE-P83: 렌더는 서명 묶음과 대기 입력을 바꾸지 않고, 렌더 전후 검증 판정이 같다."""
    signed = _signed([HASH_A, HASH_B])
    pending = [{"action_hash": HASH_A}, _decoy(HASH_C, signed)]
    before_signed, before_pending = deepcopy(signed), deepcopy(pending)
    verdict = _verdict(signed)
    first = render_approval(signed, pending, verdict)
    assert render_approval(signed, pending, verdict) == first
    assert signed == before_signed and pending == before_pending
    assert _verdict(signed) is verdict is R.OK
    assert re.search(r"<dt>count</dt><dd><code>2</code></dd>", first)
