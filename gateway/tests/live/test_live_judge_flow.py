from __future__ import annotations

import json
import re
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from gateway.types import REQUIRED_TOKEN_ACTORS, _parse_connection_token_env

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from judge_setup import create_setup  # noqa: E402


def test_live_p37_judge_setup_secret_hygiene(tmp_path):
    """LIVE-P37: Judge credentials use private modes, distinct tokens, and matching keys."""
    from owner_approve import load_key

    out = create_setup(tmp_path / "judge setup")
    keys = out / "keys"
    for directory in (out, keys):
        assert stat.S_IMODE(directory.stat().st_mode) == 0o700
    for path in (*keys.iterdir(), *(file for file in out.iterdir() if file.is_file())):
        assert stat.S_IMODE(path.stat().st_mode) == 0o600

    tokens = _parse_connection_token_env(str(out / "tokens.json"))
    assert set(tokens) == set(REQUIRED_TOKEN_ACTORS)
    assert len(set(tokens.values())) == len(REQUIRED_TOKEN_ACTORS)
    assert all(re.fullmatch(r"tok_live_[0-9a-f]{48}", token) for token in tokens.values())

    public_keys = json.loads((out / "owner_pubkeys.json").read_text("utf-8"))
    assert set(public_keys) == {"owner-A", "owner-B", "owner-C"}
    for owner, public in public_keys.items():
        loaded_owner, key = load_key(keys / f"{owner}.json")
        assert loaded_owner == owner
        assert key.public_key().public_bytes_raw().hex() == public

    key_path = keys / "owner-A.json"
    key_path.chmod(0o644)
    with pytest.raises((PermissionError, ValueError)):
        load_key(key_path)

    with pytest.raises(ValueError, match="비어"):
        create_setup(out)
    non_ignored = ROOT / "judge-setup-live-p37"
    with pytest.raises(ValueError, match="gitignore"):
        create_setup(non_ignored)
    assert not non_ignored.exists()


def test_live_p38_judge_flow_in_process(tmp_path):
    """LIVE-P38: The CLI completes the LIVE example and checks both denials over MCP."""
    out = create_setup(tmp_path / "judge setup")
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts/live_e2e.py"), "--setup", str(out)],
        cwd=ROOT, capture_output=True, text=True, timeout=75,
    )
    assert proc.returncode == 0, (proc.stdout, proc.stderr)
    *steps, flow_audit, audit = proc.stdout.splitlines()
    assert steps == [
        "단계 1: gw.plan.prepare → -/ok",
        "단계 2: owner_approve.py plan (owner-A) → -/ok",
        "단계 3: owner_approve.py plan (owner-B) → -/ok",
        "단계 4: owner_approve.py merge → -/ok",
        "단계 5: gw.plan.load → allow/ok",
        "단계 6: gw.browser.act → allow/ok",
        "단계 7: gw.payment.create → pending/pending_owner_approval",
        "단계 8: owner_approve.py t2 (02_PAY) → -/ok",
        "단계 9: gw.payment.create → allow/ok",
        "단계 10: gw.message.send → pending/pending_owner_approval",
        "단계 11: owner_approve.py t2 (03_MSG) → -/ok",
        "단계 12: gw.message.send → deny/args_not_in_plan",
        "단계 13: gw.message.send → allow/ok",
        "단계 14: gw.plan.load (재사용) → deny/plan_envelope_invalid",
    ]
    assert re.fullmatch(r"flow_audit_root: sha256:[0-9a-f]{64}", flow_audit)
    assert re.fullmatch(r"audit_root: sha256:[0-9a-f]{64}", audit)


def test_live_p38_e2e_audit_roots_reproduce(tmp_path):
    """LIVE-P38 (I10-1): Fresh demo runs reproduce both audit roots."""
    expected_replay = {
        "default": "6db22b5d8473a5916f016e0f57c478561386a2b6f4d44cd7e280bd87eb7f6374",
        "endorse": "559f7888b267aee3969862b05dc53f0a1621d5d88a49d606a09f4b67bb6e0006",
    }
    roots = {}
    for example, replay in expected_replay.items():
        for run in range(2):
            out = create_setup(tmp_path / f"{example}-{run}")
            proc = subprocess.run(
                [sys.executable, str(ROOT / "scripts/live_e2e.py"), "--setup", str(out),
                 "--example", example],
                cwd=ROOT, capture_output=True, text=True, timeout=75,
            )
            assert proc.returncode == 0, (proc.stdout, proc.stderr)
            flow, audit = proc.stdout.splitlines()[-2:]
            assert re.fullmatch(r"flow_audit_root: sha256:[0-9a-f]{64}", flow)
            assert audit == f"audit_root: sha256:{replay}"
            assert flow.split()[-1] != audit.split()[-1]
            assert roots.setdefault(example, flow) == flow
    assert roots["default"] != roots["endorse"]
