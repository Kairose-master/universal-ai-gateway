"""묶음 승인 카드가 조회 전용이고 `bundle_view` 필드만 보이는지 (LIVE-P82·LIVE-P83)."""

from __future__ import annotations

import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import view  # noqa: E402

OWNER = "owner-q425"
HASH_A = "sha256:" + "a" * 64
HASH_B = "sha256:" + "b" * 64
HASH_C = "sha256:" + "c" * 64
SIGNATURE = "5" * 128
PUBLIC = "7" * 64
L3_TEXT = "l3-plain-text-q425-chat"
_FORBIDDEN_TAGS = {"form", "button", "input", "textarea", "select", "a", "script"}


class _Tags(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tags: list[str] = []
        self.attrs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags.append(tag)
        self.attrs.extend(name for name, _ in attrs)


def _signed() -> dict:
    return {
        "payload": {
            "domain": "bf-approval-bundle/0.1",
            "owner_id": OWNER,
            "scenario_id": "LIVE",
            "run_id": "run-q425-chat",
            "nonce": "nonce-q425-chat",
            "action_hashes": [HASH_A, HASH_B],
            "expires_at": 1_700_000_600,
            "count": 2,
        },
        "owner_id": OWNER,
        "public_key_hex": PUBLIC,
        "signature_hex": SIGNATURE,
        "algorithm": "Ed25519",
    }


def test_bundle_card_is_read_only_and_shows_view_fields() -> None:
    pending = [{"action_hash": HASH_A, "body": L3_TEXT}, {"action_hash": HASH_C, "body": L3_TEXT}]
    html = view.render_bundle_card(_signed(), pending, ValueError("internal q425 detail"))
    for key, value in (("owner_id", OWNER), ("scenario_id", "LIVE"), ("run_id", "run-q425-chat"),
                       ("count", "2"), ("expires_at", "1700000600"), ("reason_code", "unknown")):
        assert f"<dt>{key}</dt><dd><code>{value}</code></dd>" in html
    assert f'<li data-pending="true"><code>{HASH_A}</code> 대기 중</li>' in html
    assert f'<li data-pending="false"><code>{HASH_B}</code> 대기 없음</li>' in html
    assert f"<li><code>{HASH_C}</code></li>" in html
    assert html.startswith('<article class="approval-card bundle-card" data-readonly="true">')
    assert "조회 전용" in html
    for secret in (SIGNATURE, PUBLIC, L3_TEXT, "nonce-q425-chat", "internal q425 detail"):
        assert secret not in html
    parser = _Tags()
    parser.feed(html)
    assert set(parser.tags).isdisjoint(_FORBIDDEN_TAGS)
    assert not any(name.lower().startswith("on") or name.lower() in {"href", "action"} for name in parser.attrs)


def test_official_screens_have_no_bundle_card() -> None:
    for scenario in ("S1", "S2", "S3"):
        raw = view.screen_json(scenario).decode("utf-8")
        assert "bundle-card" not in raw and "묶음" not in raw
