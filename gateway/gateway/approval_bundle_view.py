"""묶음 승인 화면 조각. UI가 이 구조를 붙인다.

서명 묶음과 대기 항목을 받아 항목별 pending 여부와, 서명 목록에 없는 대기 해시를 만든다.
L3 원문, 키, 토큰, 서명 바이트는 결과에 넣지 않는다.
"""

from __future__ import annotations

from collections.abc import Mapping


def _text(value: object) -> str | None:
    return value if isinstance(value, str) else None


def _pending_hash(item: object) -> str | None:
    if isinstance(item, Mapping):
        return _text(item.get("action_hash"))
    return _text(getattr(item, "action_hash", None))


def bundle_view(signed: object, pending: object) -> dict[str, object]:
    """항목별 `pending`과 서명 목록 밖 대기 해시 `outside_pending`을 만든다."""
    payload = signed.get("payload") if isinstance(signed, Mapping) else None
    if not isinstance(payload, Mapping):
        payload = {}
    raw_hashes = payload.get("action_hashes")
    listed = [item for item in raw_hashes if isinstance(item, str)] if isinstance(raw_hashes, list) else []
    listed_set = set(listed)
    pending_hashes: list[str] = []
    seen: set[str] = set()
    if isinstance(pending, (list, tuple)):
        for item in pending:
            action_hash = _pending_hash(item)
            if action_hash is None or action_hash in seen:
                continue
            seen.add(action_hash)
            pending_hashes.append(action_hash)
    count = payload.get("count")
    expires_at = payload.get("expires_at")
    return {
        "owner_id": _text(payload.get("owner_id")),
        "scenario_id": _text(payload.get("scenario_id")),
        "run_id": _text(payload.get("run_id")),
        "count": count if type(count) is int else len(listed),
        "expires_at": expires_at if type(expires_at) is int else None,
        "items": [{"action_hash": action_hash, "pending": action_hash in seen} for action_hash in listed],
        "outside_pending": [action_hash for action_hash in pending_hashes if action_hash not in listed_set],
    }
