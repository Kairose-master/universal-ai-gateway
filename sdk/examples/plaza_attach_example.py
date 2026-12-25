"""광장에 어시스턴트 어댑터를 꽂는 로컬 예제. 가짜 전송으로 연결 기록과 모임 제안을 만든다."""

from __future__ import annotations

import json
import sys
from typing import NoReturn


def _help() -> None:
    print("Usage: python plaza_attach_example.py")
    print(__doc__)
    print("--adapter NAME은 연결 가능한 어댑터다. 생략하면 정렬된 첫 이름이다.")
    print("서버와 API 키 없이 어댑터, 연결 해시 앞 8자, 제안 키 목록, 대기 판정을 출력한다.")


def _fail(cause: str, action: str) -> NoReturn:
    print(cause, file=sys.stderr)
    print(action, file=sys.stderr)
    raise SystemExit(2)


if __name__ == "__main__" and sys.argv[1:] in (["--help"], ["-h"]):
    _help()
    raise SystemExit(0)

from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
if __name__ == "__main__":
    sys.path[:0] = [str(_ROOT / "sdk"), str(_ROOT / "gateway")]

from assistant_adapters.base import BaseAdapter  # noqa: E402
from assistant_adapters.plaza_attach import ATTACHABLE, attach_record, propose_for  # noqa: E402

_OWNER = "owner-A"
_SLOT = "sat-1500"


def _adapter_name(argv: list[str]) -> str:
    if not argv:
        return ATTACHABLE[0]
    if len(argv) == 2 and argv[0] == "--adapter":
        return argv[1]
    _fail("인자를 읽지 못했다.", "조치로 --help로 사용법을 확인한다.")


def _capture(adapter: str) -> tuple[dict, dict, list]:
    """propose_for가 호출한 run의 반환값을 그대로 받아 둔다."""
    original = BaseAdapter.run
    captured: list = []

    def run(self, request):
        result = original(self, request)
        captured.append(result)
        return result

    BaseAdapter.run = run
    try:
        record = attach_record(_OWNER, adapter)
        proposal = propose_for(_OWNER, adapter, _SLOT)
    finally:
        BaseAdapter.run = original
    return record, proposal, captured


def _verdict(captured: list) -> str:
    if len(captured) != 1:
        print("대기 판정을 읽지 못했다.", file=sys.stderr)
        print("조치로 같은 명령을 로컬에서 다시 실행한다.", file=sys.stderr)
        raise SystemExit(1)
    found: list[str] = []

    def walk(value: object) -> None:
        if isinstance(value, str):
            if '"decision":"pending"' in value:
                found.append(value)
            return
        if isinstance(value, dict):
            decision = value.get("decision")
            reason = value.get("reason_code")
            if isinstance(decision, str) and isinstance(reason, str):
                found.append(json.dumps(
                    {"decision": decision, "reason_code": reason},
                    ensure_ascii=False,
                    sort_keys=True,
                    separators=(",", ":"),
                ))
            for item in value.values():
                walk(item)
            return
        if isinstance(value, list):
            for item in value:
                walk(item)

    walk(captured[0])
    if len(found) != 1:
        print("대기 판정을 읽지 못했다.", file=sys.stderr)
        print("조치로 같은 명령을 로컬에서 다시 실행한다.", file=sys.stderr)
        raise SystemExit(1)
    return found[0]


def _emit(adapter: str, record: dict, proposal: dict, verdict: str) -> None:
    digest = record.get("attach_hash")
    if not isinstance(digest, str) or len(digest) < 8:
        print("연결 해시를 읽지 못했다.", file=sys.stderr)
        print("조치로 광장 연결 결과를 다시 확인한다.", file=sys.stderr)
        raise SystemExit(1)
    print(f"adapter {adapter}")
    print(f"attach_hash8 {digest[:8]}")
    print("proposal_keys " + ",".join(proposal))
    print(f"verdict {verdict}")


def main(argv: list[str]) -> None:
    adapter = _adapter_name(argv)
    try:
        record, proposal, captured = _capture(adapter)
    except ValueError as exc:
        message = str(exc)
        if "\n" in message or not message:
            _fail("광장에 연결할 수 없는 어댑터다.", "조치로 --adapter에 연결 가능한 이름을 지정한다.")
        _fail(message, "조치로 --adapter에 연결 가능한 이름을 지정한다.")
    _emit(adapter, record, proposal, _verdict(captured))


if __name__ == "__main__":
    main(sys.argv[1:])
