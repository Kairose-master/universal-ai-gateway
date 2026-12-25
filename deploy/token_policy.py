"""빌더 연결 토큰의 강도를 검사한다."""

import argparse
import json
import string
from collections import Counter
from collections.abc import Mapping
from math import log2
from pathlib import Path

_CLASSES = (
    (set(string.ascii_lowercase), 26),
    (set(string.ascii_uppercase), 26),
    (set(string.digits), 10),
    (set("-_"), 2),
    (set(string.punctuation) - set("-_"), 32),
)


def _strength(token: str) -> tuple[float, float, bool]:
    counts = Counter(token)
    length = len(token)
    alphabet = sum(size for chars, size in _CLASSES if chars.intersection(counts))
    class_bits = length * log2(alphabet) if alphabet else 0.0
    shannon_bits = sum(count * log2(length / count) for count in counts.values())
    return class_bits, shannon_bits, length >= 32 and min(class_bits, shannon_bits) >= 128


def check_tokens(table: Mapping[str, str]) -> None:
    for actor, token in table.items():
        if not _strength(token)[2]:
            raise SystemExit(f"GATEWAY_CONNECTION_TOKEN token for {actor} is too weak")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--table", required=True, type=Path)
    args = parser.parse_args()
    try:
        table = json.loads(args.table.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        raise SystemExit("토큰 표를 읽을 수 없다.") from None
    if not isinstance(table, dict) or not all(isinstance(token, str) for token in table.values()):
        raise SystemExit("토큰 표 형식이 올바르지 않다.")

    ok = True
    for actor, token in table.items():
        class_bits, shannon_bits, passed = _strength(token)
        print(json.dumps({"actor": actor, "length": len(token), "class_bits": class_bits,
                          "shannon_bits": shannon_bits, "ok": passed}))
        ok &= passed
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
