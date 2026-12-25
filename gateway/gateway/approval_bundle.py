"""오너가 서명하는 묶음 승인 `bf-approval-bundle/0.1`.

서명 대상은 페이로드의 JCS다. 검증은 필드 형식, `count`와 `action_hashes` 길이의 일치,
오너 키의 Ed25519 서명이 모두 맞을 때 통과한다. 서명이 맞아도 항목 수는 3을 넘지 못하고
`expires_at`은 검증 시각부터 900초 안에 있어야 한다. 오너별 대기 묶음 처리는 60초에 5회다.
항목 레코드는 목록 안의 행동 해시마다 하나씩 만들고, 그 해시로만 기존 승인 검사를 통과한다.
"""

from __future__ import annotations

import re
import threading
import time
from collections import deque
from collections.abc import Mapping

from . import crypto
from .jcs import dumps
from .types import ReasonCode

DOMAIN = "bf-approval-bundle/0.1"
MAX_BUNDLE_ITEMS = 3
MAX_BUNDLE_TTL_S = 900
BUNDLE_RATE_WINDOW_S = 60
BUNDLE_RATE_MAX = 5
PAYLOAD_KEYS = frozenset({
    "domain", "owner_id", "scenario_id", "run_id", "nonce", "action_hashes", "expires_at", "count",
})
_ACTION_HASH = re.compile(r"sha256:[0-9a-fA-F]{64}")
_TEXT_KEYS = ("owner_id", "scenario_id", "run_id", "nonce")


def bundle_payload(
    *, owner_id: str, scenario_id: str, run_id: str, nonce: str, action_hashes: list[str],
    expires_at: int, count: int,
) -> dict[str, object]:
    """서명할 페이로드. 키 집합은 `PAYLOAD_KEYS`와 같다."""
    return {
        "domain": DOMAIN,
        "owner_id": owner_id,
        "scenario_id": scenario_id,
        "run_id": run_id,
        "nonce": nonce,
        "action_hashes": list(action_hashes),
        "expires_at": expires_at,
        "count": count,
    }


def _nonempty_string(value: object) -> bool:
    return isinstance(value, str) and bool(value)


def _payload(signed: object) -> dict | None:
    if not isinstance(signed, Mapping):
        return None
    payload = signed.get("payload")
    if not isinstance(payload, dict) or payload.keys() != PAYLOAD_KEYS or payload.get("domain") != DOMAIN:
        return None
    return payload


def _hashes_ok(hashes: object) -> bool:
    return (isinstance(hashes, list) and len(hashes) >= 1
            and all(isinstance(item, str) and _ACTION_HASH.fullmatch(item) for item in hashes)
            and len(set(hashes)) == len(hashes))


def _signature_valid(signed: Mapping, payload: dict) -> bool:
    public = signed.get("public_key_hex")
    signature = signed.get("signature_hex")
    if (signed.get("algorithm") != "Ed25519" or signed.get("key_kind") == "demo"
            or signed.get("owner_id") != payload["owner_id"]
            or not isinstance(public, str) or not isinstance(signature, str)):
        return False
    try:
        # 단일 승인(policy.py:118-122)과 같이 승인 용도 키로 검증한다. 키가 없으면 KeyError로 거부한다.
        expected = crypto.approval_public_key_hex(payload["owner_id"])
        return (public == expected
                and not crypto.is_demo_public_key(public)
                and crypto.verify(public, dumps(payload), signature))
    except (KeyError, ValueError, TypeError):
        return False


def _verified_now(now: int | None) -> int:
    return int(time.time()) if now is None else int(now)


def verify_bundle(signed: object, *, owner_id: str, scenario_id: str, run_id: str,
                  now: int | None = None) -> ReasonCode:
    """서명 묶음 자체를 검사한다. 서명이 맞아도 건수·유효 시각 상한을 넘으면 거부한다."""
    payload = _payload(signed)
    if (payload is None or not all(_nonempty_string(payload[key]) for key in _TEXT_KEYS)
            or not _hashes_ok(payload["action_hashes"])
            or type(payload["expires_at"]) is not int
            or type(payload["count"]) is not int
            or payload["count"] != len(payload["action_hashes"])):
        return ReasonCode.BAD_APPROVAL_SIGNATURE
    if not isinstance(signed, Mapping) or not _signature_valid(signed, payload):
        return ReasonCode.BAD_APPROVAL_SIGNATURE
    if payload["owner_id"] != owner_id or signed.get("owner_id") != owner_id:
        return ReasonCode.APPROVAL_NOT_OWNER
    if payload["scenario_id"] != scenario_id or payload["run_id"] != run_id:
        return ReasonCode.APPROVAL_ACTION_HASH_MISMATCH
    # LIVE-P83. 상한은 서명 검증 뒤에 적용한다. 오작성된 묶음도 여기서 거부한다.
    if len(payload["action_hashes"]) > MAX_BUNDLE_ITEMS:
        return ReasonCode.APPROVAL_PENDING_LIMIT
    current = _verified_now(now)
    expires_at = payload["expires_at"]
    if expires_at < current or expires_at > current + MAX_BUNDLE_TTL_S:
        return ReasonCode.APPROVAL_PENDING_EXPIRED
    return ReasonCode.OK


_rate_lock = threading.Lock()
_bundle_hits: dict[str, deque[tuple[float, str]]] = {}


def reset_bundle_pending_rate() -> None:
    """프로세스 안의 오너별 대기 묶음 속도 기록을 비운다."""
    with _rate_lock:
        _bundle_hits.clear()


def allow_pending_bundle(owner_id: str, nonce: str, now: float | None = None) -> bool:
    """오너별 대기 묶음 처리. 60초에 5개 nonce까지 허용하고, 같은 nonce의 재검증은 한 회다."""
    current = time.time() if now is None else now
    with _rate_lock:
        hits = _bundle_hits.setdefault(owner_id, deque())
        while hits and current - hits[0][0] >= BUNDLE_RATE_WINDOW_S:
            hits.popleft()
        if any(seen == nonce for _, seen in hits):
            return True
        if len(hits) >= BUNDLE_RATE_MAX:
            return False
        hits.append((current, nonce))
        return True


def _derived_nonce(payload: Mapping, action_hash: str) -> str:
    return crypto.hash_json([payload["nonce"], action_hash])


def bundle_item_record(signed: Mapping, action_hash: str) -> dict:
    """목록 안의 행동 해시 하나에 대한 인라인 승인 레코드."""
    payload = signed["payload"] if isinstance(signed, Mapping) else None
    hashes = payload.get("action_hashes") if isinstance(payload, dict) else None
    if not isinstance(hashes, list) or action_hash not in hashes:
        raise ValueError("action hash is outside the signed bundle")
    from .approval import approval_id

    scenario, owner, run_id = payload["scenario_id"], payload["owner_id"], payload["run_id"]
    return {
        "approval_id": approval_id(scenario, owner, "bundle", action_hash),
        "owner_id": owner,
        "scenario_id": scenario,
        "action_hash": action_hash,
        "run_id": run_id,
        "nonce": _derived_nonce(payload, action_hash),
        "key_kind": "bundle",
        "bundle": signed,
    }


def bundle_item_reason(record: Mapping, *, owner_id: str, scenario_id: str, action_hash: str,
                       now: int | None = None) -> ReasonCode:
    """항목 레코드가 이번 행동 해시를 서명 목록으로 승인하는지 판정한다."""
    if record.get("owner_id") != owner_id:
        return ReasonCode.APPROVAL_NOT_OWNER
    if record.get("scenario_id") != scenario_id or record.get("action_hash") != action_hash:
        return ReasonCode.APPROVAL_ACTION_HASH_MISMATCH
    run_id = record.get("run_id")
    if not _nonempty_string(run_id):
        return ReasonCode.BAD_APPROVAL_SIGNATURE
    reason = verify_bundle(
        record.get("bundle"), owner_id=owner_id, scenario_id=scenario_id, run_id=run_id, now=now,
    )
    if reason is not ReasonCode.OK:
        return reason
    payload = record["bundle"]["payload"]
    if action_hash not in payload["action_hashes"]:
        return ReasonCode.APPROVAL_ACTION_HASH_MISMATCH
    if record.get("nonce") != _derived_nonce(payload, action_hash):
        return ReasonCode.BAD_APPROVAL_SIGNATURE
    if not allow_pending_bundle(owner_id, payload["nonce"], now):
        return ReasonCode.APPROVAL_RATE_LIMIT
    return ReasonCode.OK
