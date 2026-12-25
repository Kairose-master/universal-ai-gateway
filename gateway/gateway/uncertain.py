"""외부 효과의 결과를 확인할 수 없었던 최초 시도를 저장한다.

외부 MCP 도구 호출부는 external_fingerprint(tool, args_hash)로 지문을 만들어
이 모듈의 record와 lookup을 사용한다.
"""

from .crypto import hash_json
from .persist import IdempotencyStore


def send_fingerprint(action_hash: str) -> str:
    return hash_json(["send", action_hash])


def external_fingerprint(tool: str, args_hash: str) -> str:
    return hash_json(["external", tool, args_hash])


def record(store: IdempotencyStore, fingerprint: str, *, kind: str, tool: str, run_id: str) -> None:
    store.record_uncertain(fingerprint, kind=kind, tool=tool, run_id=run_id)


def lookup(store: IdempotencyStore, fingerprint: str) -> dict[str, str] | None:
    return store.lookup_uncertain(fingerprint)
