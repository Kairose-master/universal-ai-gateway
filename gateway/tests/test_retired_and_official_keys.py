"""SEC-RET-P03 and official fixture verification (no operator secrets)."""

from __future__ import annotations

import json
from pathlib import Path

from gateway.crypto import load_demo_public_keys, verify
from gateway.plan_ir import load_ir
from gateway.retired import RETIRED_PUBLIC_KEY_HASHES, RETIRED_TOKEN_HASHES
from tests.sign_helpers import OFFICIAL_FIXTURES


def test_ret_p03_retired_hash_sets_are_pinned():
    """SEC-RET-P03: the published retired hash lists are fixed; emptying them must fail this test."""
    assert len(RETIRED_TOKEN_HASHES) >= 5
    assert len(RETIRED_PUBLIC_KEY_HASHES) == 5
    # Historical hashes from the first C-1 retirement (values are hashes, not secrets).
    assert "17f362af9242718616f8f71c4697ad256a2917cce3441722fbbfc7d88892d2b4" in RETIRED_TOKEN_HASHES
    assert {
        "f20f3725854912ac9ab736dc992aa0f76fc9ac64723ec35174e0cf7e37f880b1",
        "26203124a7ec8ed6e3c4435ecb8a512f9cb134d4d925a864710eb1c7dbdf25a8",
        "2c62bd35bb998540b19dbf581792a309b8541e9dec2fb6949a9e13156688d6c7",
        "9c714ba92229a765e98475d2e1ea437feb290b59beb801863db9993d6c9a88e4",
    } <= RETIRED_TOKEN_HASHES
    assert "a969a7e595b35d0241c643af5af212944d019f39bbdce40347882e7ac0dad1fc" in RETIRED_PUBLIC_KEY_HASHES


def test_official_signed_fixtures_verify_with_repo_public_keys_only():
    """SEC-C1-P05: committed IR signatures verify with fixtures/keys only; no secrets dir is required."""
    official_keys = load_demo_public_keys(OFFICIAL_FIXTURES / "keys")
    assert set(official_keys) >= {"owner-A", "owner-B", "owner-C", "orchestrator", "demo-approver"}
    for sig_path in sorted((OFFICIAL_FIXTURES / "sigs").glob("*.sig.json")):
        bundle = json.loads(sig_path.read_text(encoding="utf-8"))
        ir = load_ir(OFFICIAL_FIXTURES.parent / bundle["ir_file"])
        assert bundle["ir_hash"] == ir.ir_hash
        for entry in bundle["signatures"]:
            owner = entry["owner_id"]
            assert entry["public_key_hex"] == official_keys[owner]
            assert verify(official_keys[owner], ir.ir_hash.encode("utf-8"), entry["signature_hex"])
