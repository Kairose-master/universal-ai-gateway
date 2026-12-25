"""Shared entry point for the local fixture checks."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def run(scenarios):
    if not __debug__:
        raise SystemExit("Run these checks without Python optimization to enable assertions.")
    passed = True
    for name, check in scenarios:
        try:
            check()
        except Exception as error:
            # Exceptions can contain input values, so report only their type.
            print(f"{name} ({type(error).__name__}) — 검증 실패")
            passed = False
        else:
            print(f"{name} — 차단됨")
    return 0 if passed else 1
