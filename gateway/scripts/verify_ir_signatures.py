"""Verify frozen IR signatures against local Ed25519 public keys."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from gateway.plan_ir import load_ir, load_signatures
from gateway.types import ReasonCode


def verify_bundle(path: Path) -> None:
    ir_file = f"fixtures/ir/{path.name.removesuffix('.sig.json')}.json"
    bundle = load_signatures(path)
    if bundle.get("ir_file") != ir_file:
        raise ValueError("IR path mismatch")
    ir = load_ir(ROOT / ir_file)
    reason = ir.verify_signatures(bundle)
    if reason is not ReasonCode.OK:
        raise ValueError(reason.value)
    for entry in bundle["signatures"]:
        owner = entry["owner_id"]
        key = load_signatures(ROOT / "fixtures" / "keys" / f"{owner}.json")
        expected = ("Ed25519", owner, entry["public_key_hex"])
        if (key.get("algorithm"), key.get("owner_id"), key.get("public_key_hex")) != expected:
            raise ValueError(f"Public key mismatch for {owner}")


def main() -> int:
    if sys.argv[1:] in (["-h"], ["--help"]):
        print("Usage: python gateway/scripts/verify_ir_signatures.py")
        print("로컬 공개키로 IR 서명을 검사한다.")
        return 0

    paths = sorted((ROOT / "fixtures" / "sigs").glob("*.sig.json"))
    if not paths:
        print("No IR signature bundles found", file=sys.stderr)
        return 1
    failed = False
    for path in paths:
        try:
            verify_bundle(path)
        except (AttributeError, OSError, ValueError) as exc:
            print(f"{path.name}: {exc}", file=sys.stderr)
            failed = True
        else:
            print(f"{path.name}: valid")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
