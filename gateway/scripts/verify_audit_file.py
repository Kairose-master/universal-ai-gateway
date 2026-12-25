"""Verify a local JSON Lines audit file and print its root."""

import argparse
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from gateway.audit_file import read_audit


def main(argv: list[str] | None = None, *, require_expected_root: bool = False) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--public-key-hex", required=True)
    parser.add_argument("--checkpoint-every", type=int, default=100)
    parser.add_argument("--expected-root", required=require_expected_root)
    args = parser.parse_args(argv)
    if args.checkpoint_every < 1:
        parser.error("checkpoint interval must be positive")
    try:
        key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(args.public_key_hex))
        with args.path.open("rb") as stream:
            _, root = read_audit(stream, args.checkpoint_every, key)
        if args.expected_root is not None and root != args.expected_root:
            raise ValueError("audit root differs from expected root")
    except (OSError, ValueError, TypeError, RecursionError):
        parser.exit(1, "audit verification failed\n")
    print(root)


if __name__ == "__main__":
    main()
