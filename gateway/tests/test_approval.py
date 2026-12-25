"""계약 3.6 및 5절의 승인 픽스처를 검증한다."""

import json
from pathlib import Path

from tests.sign_helpers import _resign

from tests.sign_helpers import TEST_FIXTURES as FIXTURES, OFFICIAL_FIXTURES  # noqa: E402


def load(rel):
    return json.loads((FIXTURES / rel).read_text("utf-8"))


def test_approval_fixtures_match_contract():
    """SEC-CONTRACT-P05: 승인 픽스처의 action_hash·key_kind가 계약 3.6·5절과 같다."""
    for rel, record in _resign.build_fixture_approvals().items():
        assert load(rel) == record, f"regenerate: python scripts/resign_fixtures.py ({rel})"
        assert record["notice"] == "NOT A SECRET — DEMO APPROVAL"
    assert load("approvals/s3-pay.json")["key_kind"] == "demo"
    assert load("approvals/s3-pay.json")["action_hash"] != load("approvals/s3-msg.json")["action_hash"]
    assert load("approvals/s1-declass-A.json")["key_kind"] == "owner"
