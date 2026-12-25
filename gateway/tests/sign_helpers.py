"""Test signing helpers.

Runtime tests never read the operator secrets directory. Official signed
fixtures in the repository are verified with the public keys in
`fixtures/keys` only. Tests that must create a new signature use
ephemeral keys and a copied fixture tree prepared by pytest_configure.
"""

from __future__ import annotations

import json
import os
import stat
import sys
from copy import deepcopy
from pathlib import Path
from typing import TYPE_CHECKING

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

if TYPE_CHECKING:
    from gateway.live import LiveGateway

OFFICIAL_ROOT = Path(__file__).resolve().parents[1]
OFFICIAL_FIXTURES = OFFICIAL_ROOT / "fixtures"
OWNERS = ("owner-A", "owner-B", "owner-C", "orchestrator", "demo-approver")

# Filled by prepare_ephemeral_fixtures() during pytest_configure.
TEST_FIXTURES: Path = OFFICIAL_FIXTURES
_KEYS_DIR: Path | None = None

_SCRIPTS = OFFICIAL_ROOT / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

import resign_fixtures as _resign  # noqa: E402


def prepare_ephemeral_fixtures(dest: Path) -> Path:
    """Copy official fixtures, generate session keys, and re-sign the copy."""
    global TEST_FIXTURES, _KEYS_DIR
    import shutil

    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(OFFICIAL_FIXTURES, dest)
    keys_dir = dest / ".signing-keys"
    keys_dir.mkdir(mode=0o700)
    os.chmod(keys_dir, 0o700)
    for owner in OWNERS:
        private = Ed25519PrivateKey.generate()
        private_hex = private.private_bytes_raw().hex()
        public_hex = private.public_key().public_bytes_raw().hex()
        secret = {
            "notice": "TEST KEY — generated at runtime, not a production secret",
            "owner_id": owner,
            "algorithm": "Ed25519",
            "public_key_hex": public_hex,
            "private_key_hex": private_hex,
        }
        secret_path = keys_dir / f"{owner}.json"
        fd = os.open(secret_path, os.O_CREAT | os.O_WRONLY | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(secret, handle)
            handle.write("\n")
        os.chmod(secret_path, 0o600)
        public = {
            "notice": "PUBLIC DEMO KEY — private key is not in this repository",
            "owner_id": owner,
            "algorithm": "Ed25519",
            "public_key_hex": public_hex,
        }
        (dest / "keys" / f"{owner}.json").write_text(
            json.dumps(public, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    _resign.KEYS_DIR = keys_dir
    _resign.FIXTURES = dest
    _resign.ROOT = OFFICIAL_ROOT
    _resign.resign_ir_signatures()
    _resign.resign_declass_rule()
    _resign.resign_approvals()
    _resign.resign_s1_intents()
    _resign.resign_memory_signatures()

    _KEYS_DIR = keys_dir
    TEST_FIXTURES = dest
    return dest


def bind_resign() -> None:
    """Point the resign script at the ephemeral tree for this test process."""
    if TEST_FIXTURES == OFFICIAL_FIXTURES or _KEYS_DIR is None:
        raise RuntimeError("ephemeral test fixtures were not prepared")
    _resign.KEYS_DIR = _KEYS_DIR
    _resign.FIXTURES = TEST_FIXTURES
    _resign.ROOT = OFFICIAL_ROOT


def build_approval(**kwargs):
    bind_resign()
    return _resign.build_approval(**kwargs)


def build_declassification(**kwargs):
    bind_resign()
    return _resign.build_declassification(**kwargs)


def sign_intent(*args, **kwargs):
    bind_resign()
    return _resign.sign_intent(*args, **kwargs)


def frozen_state(gw):
    state = gw.state()
    return deepcopy((state["marking"], state["counters"], state["memory"]))


def not_installed(gw: LiveGateway) -> bool:
    return gw.ir is None and gw.machine is None
