"""로컬 실행용 합성 토큰 표를 만든다."""

import argparse
import json
import os
import secrets
from pathlib import Path

ACTORS = ("owner-A", "owner-B", "owner-C", "orchestrator")


def write_token_table(path: Path) -> None:
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as table:
        os.fchmod(table.fileno(), 0o600)
        json.dump({actor: secrets.token_urlsafe(32) for actor in ACTORS}, table)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("table", type=Path, help="토큰 표를 저장할 경로")
    write_token_table(parser.parse_args().table)
