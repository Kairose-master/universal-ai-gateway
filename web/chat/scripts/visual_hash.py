"""Print SHA-256 hashes of the chat UI's static assets as JSON."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

STATIC_ROOT = Path(__file__).resolve().parents[1] / "static"
ASSET_SUFFIXES = {".css", ".js", ".html", ".woff", ".woff2", ".ttf", ".otf", ".eot"}


def main() -> None:
    hashes = {
        path.relative_to(STATIC_ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in STATIC_ROOT.rglob("*")
        if path.suffix.lower() in ASSET_SUFFIXES and not path.is_symlink() and path.is_file()
    }
    print(json.dumps(hashes, sort_keys=True))


if __name__ == "__main__":
    main()
