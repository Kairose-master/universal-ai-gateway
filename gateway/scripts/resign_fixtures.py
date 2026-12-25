"""저장소 밖 개인키로 픽스처를 다시 서명한다. 런타임은 이 모듈을 불러오지 않는다."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

ROOT = Path(__file__).resolve().parents[1]
# 개인키 디렉터리는 GATEWAY_SECRETS_DIR로만 받는다. 머신 전용 기본 경로는 두지 않는다.
_SECRETS_ENV = os.environ.get("GATEWAY_SECRETS_DIR", "").strip()
SECRETS: Path | None = Path(_SECRETS_ENV) if _SECRETS_ENV else None
KEYS_DIR: Path | None = SECRETS / "keys" if SECRETS else None
FIXTURES = ROOT / "fixtures"
PUBLIC_NOTICE = "PUBLIC DEMO KEY — private key is not in this repository"
APPROVAL_NOTICE = "NOT A SECRET — DEMO APPROVAL"

sys.path.insert(0, str(ROOT))

from gateway.approval import approval_id, args_hash  # noqa: E402
from gateway.crypto import configure_key_registry, H, hash_json  # noqa: E402
from gateway.demo import (  # noqa: E402
    MSG_ARGS,
    PAY_ARGS,
    S1_DECLASS_APPROVAL,
    S1_IR,
    S3_IR,
    S3_MSG_APPROVAL,
    S3_PAY_APPROVAL,
    intent_id,
    s3_keys,
    run,
)
from gateway.intent import Intent  # noqa: E402
from gateway.jcs import dumps  # noqa: E402
from gateway.plan_ir import load_ir  # noqa: E402
from gateway.policy import action_hash, approval_payload, declassification_payload  # noqa: E402
from gateway.types import SEED_ONLY  # noqa: E402


def _keys_dir() -> Path:
    if KEYS_DIR is None:
        raise RuntimeError("GATEWAY_SECRETS_DIR is not set; point it at the directory that holds keys/<owner>.json")
    return KEYS_DIR


def _load_private(owner_id: str) -> Ed25519PrivateKey:
    path = _keys_dir() / f"{owner_id}.json"
    data = json.loads(path.read_text("utf-8"))
    if data.get("owner_id") != owner_id or "private_key_hex" not in data:
        raise ValueError(f"invalid secret key record: {path}")
    return Ed25519PrivateKey.from_private_bytes(bytes.fromhex(data["private_key_hex"]))


def public_hex(owner_id: str) -> str:
    data = json.loads((_keys_dir() / f"{owner_id}.json").read_text("utf-8"))
    return data["public_key_hex"]


def sign(owner_id: str, message: bytes) -> str:
    return _load_private(owner_id).sign(message).hex()


def write_public_keys() -> list[Path]:
    written = []
    for path in sorted(_keys_dir().glob("*.json")):
        data = json.loads(path.read_text("utf-8"))
        public = {
            "notice": PUBLIC_NOTICE,
            "algorithm": "Ed25519",
            "owner_id": data["owner_id"],
            "public_key_hex": data["public_key_hex"],
        }
        dest = FIXTURES / "keys" / f"{data['owner_id']}.json"
        dest.write_text(json.dumps(public, ensure_ascii=False, indent=2) + "\n", "utf-8")
        written.append(dest)
    return written


def resign_ir_signatures() -> list[Path]:
    written = []
    for path in sorted((FIXTURES / "sigs").glob("*.sig.json")):
        bundle = json.loads(path.read_text("utf-8"))
        ir = load_ir(ROOT / bundle["ir_file"])
        bundle["ir_hash"] = ir.ir_hash
        bundle["algorithm"] = "Ed25519"
        for entry in bundle["signatures"]:
            owner = entry["owner_id"]
            entry["public_key_hex"] = public_hex(owner)
            entry["signature_hex"] = sign(owner, ir.ir_hash.encode("utf-8"))
        path.write_text(json.dumps(bundle, ensure_ascii=False, indent=2) + "\n", "utf-8")
        written.append(path)
    return written


def resign_declass_rule() -> Path:
    path = FIXTURES / "declass" / "busyfree-bits.v1.json"
    data = json.loads(path.read_text("utf-8"))
    payload = data["rule"]
    data["algorithm"] = "Ed25519"
    for entry in data["signatures"]:
        owner = entry["owner_id"]
        entry["public_key_hex"] = public_hex(owner)
        entry["signature_hex"] = sign(owner, dumps(payload))
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf-8")
    return path


def approval_binding(scenario_id: str, action_hash_: str, run_id: str | None,
                     nonce: str | None) -> tuple[str, str]:
    run_id = run_id if run_id is not None else H(SEED_ONLY, scenario_id, "run")
    nonce = nonce if nonce is not None else hash_json([run_id, action_hash_, "approval_nonce"])
    return run_id, nonce


def build_approval(*, scenario_id: str, owner_id: str, action_hash_: str, key_kind: str = "demo",
                   run_id: str | None = None, nonce: str | None = None) -> dict[str, Any]:
    signer = "demo-approver" if key_kind == "demo" else owner_id
    run_id, nonce = approval_binding(scenario_id, action_hash_, run_id, nonce)
    payload = approval_payload(owner_id, scenario_id, action_hash_, run_id, nonce, key_kind)
    return {
        "notice": APPROVAL_NOTICE,
        "approval_id": approval_id(scenario_id, owner_id, key_kind, action_hash_),
        **payload,
        "algorithm": "Ed25519",
        "public_key_hex": public_hex(signer),
        "signature_hex": sign(signer, dumps(payload)),
    }


def build_declassification(*, scenario_id: str, owner_id: str, value_hash: str, action_hash_: str,
                           run_id: str | None = None, nonce: str | None = None) -> dict[str, Any]:
    run_id, nonce = approval_binding(scenario_id, action_hash_, run_id, nonce)
    payload = declassification_payload(owner_id, scenario_id, value_hash, action_hash_, run_id, nonce)
    return {
        "notice": APPROVAL_NOTICE,
        "approval_id": approval_id(scenario_id, owner_id, "owner", action_hash_),
        **payload,
        "key_kind": "owner",
        "algorithm": "Ed25519",
        "public_key_hex": public_hex(owner_id),
        "signature_hex": sign(owner_id, dumps(payload)),
    }


def sign_intent(
    intent_id_: str, owner_id: str, ir_hash: str, transition_id: str,
    tool: str, args: dict,
) -> Intent:
    intent = Intent(intent_id_, owner_id, ir_hash, transition_id, tool, hash_json(args))
    signature = sign(owner_id, dumps(intent.payload()))
    return Intent(intent_id_, owner_id, ir_hash, transition_id, tool, intent.args_hash, signature)


def build_fixture_approvals(seed: int = SEED_ONLY) -> dict[str, dict]:
    s3 = load_ir(FIXTURES / S3_IR)
    k_pay, k_msg = s3_keys(seed)
    nodes = s3.nodes
    h_pay = action_hash("gw.payment.create", "PAY", s3.ir_hash, k_pay, args_hash(PAY_ARGS), nodes["PAY"]["args"])
    h_msg = action_hash("gw.message.send", "MSG", s3.ir_hash, k_msg, args_hash(MSG_ARGS), nodes["MSG"]["args"])
    _, gateway = run("S1", seed, demo_mode=True)
    held = next(record for record in gateway.audit.records
                if record["reason_code"] == "held_pending_declassification")
    h_wd = held["approval_action_hash"]
    value_hash = gateway.approvals.pending.get(h_wd).caveats["value_hash"]
    return {
        S3_PAY_APPROVAL: build_approval(scenario_id="S3", owner_id="owner-A", action_hash_=h_pay, run_id=H(seed, "S3", "run")),
        S3_MSG_APPROVAL: build_approval(scenario_id="S3", owner_id="owner-A", action_hash_=h_msg, run_id=H(seed, "S3", "run")),
        S1_DECLASS_APPROVAL: build_declassification(
            scenario_id="S1", owner_id="owner-A", value_hash=value_hash, action_hash_=h_wd, run_id=H(seed, "S1", "run"),
        ),
    }


def resign_approvals(seed: int = SEED_ONLY) -> list[Path]:
    written = []
    for rel, record in build_fixture_approvals(seed).items():
        path = FIXTURES / rel
        path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", "utf-8")
        written.append(path)
    return written


def resign_s1_intents(seed: int = SEED_ONLY, slot: str = "s2") -> list[Path]:
    s1 = load_ir(FIXTURES / S1_IR)
    dest_dir = FIXTURES / "intents"
    dest_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for lane, owner in (("A", "owner-A"), ("B", "owner-B"), ("C", "owner-C")):
        intent = sign_intent(
            intent_id("S1", f"s1.calendar_create.{lane}", seed),
            owner, s1.ir_hash, f"C{lane}", "gw.calendar.create", {"slot": slot},
        )
        path = dest_dir / f"s1-calendar-create-{lane}.json"
        path.write_text(json.dumps({
            "intent_id": intent.intent_id,
            "owner_id": intent.owner_id,
            "ir_hash": intent.ir_hash,
            "transition_id": intent.transition_id,
            "tool": intent.tool,
            "args_hash": intent.args_hash,
            "signature_hex": intent.signature_hex,
            "slot": slot,
            "seed": seed,
        }, ensure_ascii=False, indent=2) + "\n", "utf-8")
        written.append(path)
    return written


def resign_memory_signatures() -> list[Path]:
    written = []
    mem_dir = FIXTURES / "mem"
    if not mem_dir.exists():
        return written
    for path in sorted(mem_dir.glob("*.json")):
        data = json.loads(path.read_text("utf-8"))
        changed = False
        for raw in data.get("chunks", []):
            owner = raw.get("owner_id")
            if raw.get("provenance") == "OWNER" and owner and raw.get("content_hash"):
                raw["signature_hex"] = sign(owner, raw["content_hash"].encode("utf-8"))
                changed = True
        if changed:
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf-8")
            written.append(path)
    return written


def main() -> int:
    if sys.argv[1:] in (["-h"], ["--help"]):
        print("Usage: python gateway/scripts/resign_fixtures.py [--approvals-only]")
        print("지정된 키로 픽스처에 다시 서명한다.")
        return 0

    if KEYS_DIR is None:
        print("GATEWAY_SECRETS_DIR is not set; point it at the directory that holds keys/<owner>.json", file=sys.stderr)
        return 1
    if not KEYS_DIR.is_dir():
        print(f"secrets directory missing: {KEYS_DIR}", file=sys.stderr)
        return 1
    if "--approvals-only" in sys.argv[1:]:
        configure_key_registry(demo_mode=True)
        for path in resign_approvals():
            print(path.relative_to(ROOT))
        return 0
    written: list[Path] = []
    written.extend(write_public_keys())
    configure_key_registry(demo_mode=True)
    written.extend(resign_ir_signatures())
    written.append(resign_declass_rule())
    written.extend(resign_approvals())
    written.extend(resign_s1_intents())
    written.extend(resign_memory_signatures())
    for path in written:
        print(path.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
