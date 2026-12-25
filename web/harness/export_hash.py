"""내보낸 광장 실행 JSON의 SHA-256을 출력한다."""

import argparse
import hashlib
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", metavar="FILE", type=Path)
    args = parser.parse_args()

    payload = json.loads(args.file.read_text(encoding="utf-8"))
    data = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    print(hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()
