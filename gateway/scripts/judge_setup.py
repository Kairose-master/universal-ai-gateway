"""Create temporary credentials and a gateway configuration for the LIVE example."""

from __future__ import annotations

import argparse
import json
import os
import secrets
import shlex
import subprocess
import sys
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent

sys.path.insert(0, str(ROOT))

from gateway.types import REQUIRED_TOKEN_ACTORS  # noqa: E402

OWNER_LANES = tuple(actor.removeprefix("owner-") for actor in REQUIRED_TOKEN_ACTORS
                    if actor.startswith("owner-"))


def private_file(path: Path, contents: str) -> None:
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        os.fchmod(stream.fileno(), 0o600)
        stream.write(contents)


def create_setup(out: Path, owners: tuple[str, ...] = OWNER_LANES) -> Path:
    if not owners or len(set(owners)) != len(owners) or not set(owners) <= set(OWNER_LANES):
        raise ValueError("--owners에는 A,B,C 중 서로 다른 레인을 지정하세요.")
    out = out.resolve()
    if out.is_relative_to(REPO):
        result = subprocess.run(
            ["git", "-C", str(REPO), "check-ignore", "--quiet", "--", f"{out}/"],
            capture_output=True,
        )
        if result.returncode != 0:
            raise ValueError("저장소 밖 경로나 gitignore에 등록된 디렉터리를 지정하세요.")
    out.mkdir(mode=0o700, parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("출력 디렉터리가 비어 있어야 합니다.")
    out.chmod(0o700)
    keys = out / "keys"
    keys.mkdir(mode=0o700)
    keys.chmod(0o700)

    tokens: dict[str, str] = {}
    for actor in REQUIRED_TOKEN_ACTORS:
        while True:
            token = "tok_live_" + secrets.token_hex(24)
            if token not in tokens.values():
                tokens[actor] = token
                break
    private_file(out / "tokens.json", json.dumps(tokens, indent=2) + "\n")

    public_keys = {}
    for lane in owners:
        owner = "owner-" + lane
        key = Ed25519PrivateKey.generate()
        public_keys[owner] = key.public_key().public_bytes_raw().hex()
        record = {
            "owner_id": owner,
            "algorithm": "Ed25519",
            "public_key_hex": public_keys[owner],
            "private_key_hex": key.private_bytes_raw().hex(),
        }
        private_file(keys / f"{owner}.json", json.dumps(record, indent=2) + "\n")

    private_file(out / "owner_pubkeys.json", json.dumps(public_keys, indent=2) + "\n")
    private_file(out / "live.sqlite3", "")
    env = {
        "GATEWAY_SCENARIO": "LIVE",
        "DEMO_MODE": "0",
        "GATEWAY_CONNECTION_TOKEN": str(out / "tokens.json"),
        "GATEWAY_OWNER_PUBKEYS": str(out / "owner_pubkeys.json"),
        "GATEWAY_SQLITE_PATH": str(out / "live.sqlite3"),
        "GATEWAY_MCP_HTTP_PORT": "8765",
    }
    private_file(out / "live.env", "".join(f"export {name}={shlex.quote(value)}\n"
                                          for name, value in env.items()))
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--owners", default="A,B,C")
    args = parser.parse_args()
    try:
        out = create_setup(args.out, tuple(lane.strip() for lane in args.owners.split(",")))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"설정 실패: {exc}\n")
    print(f".venv/bin/python scripts/live_e2e.py --setup {shlex.quote(str(out))}")
    print(f"source {shlex.quote(str(out / 'live.env'))}")
    print(".venv/bin/python -m adapters.mcp_server --http")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
