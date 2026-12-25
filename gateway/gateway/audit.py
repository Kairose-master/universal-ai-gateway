"""해시체인 감사 로그. 계약 3.2.

- 루트 입력에는 `gateway.types.AUDIT_FIELDS`와 해당 호출의 보증 필드 또는 `send_mode`가 들어간다.
- 벽시계·UUID·난수 없음. `seq`는 0부터 1씩 증가하는 논리 시계.
- record_hash_i = SHA-256(JCS(fields_i)), fields_i.prev_hash = "sha256:" + record_hash_{i-1}.
- 제네시스 prev_hash = "sha256:" + "0"*64. audit_root = "sha256:" + 마지막 record_hash.
- deny/pending/replay도 append하고 루트에 포함된다.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .audit_file import AuditFile

from .jcs import dumps
from .types import AUDIT_FIELDS, AUDIT_PREFIX, CANARY_TOKEN, GENESIS_PREV

# 루트 입력에 절대 들어가면 안 되는 키(계약 3.2 제외 목록 + VAPE 필드, QA-10).
FORBIDDEN_KEYS = frozenset({
    "timestamp", "time", "wall_clock", "created_at", "uuid", "eventId", "event_id",
    "policyDecision", "deliveryStatus", "effectStatus", "retryAutomatically",
    "llm_output", "plaintext", "hostname", "private_key_hex",
})

_NULLABLE_OBJECTS = ("labels", "session_taint")
_ENDORSEMENT_FIELDS = frozenset({"endorsed", "origin", "source_node"})
_SESSION_FIELDS = frozenset({"session"})
_OPTIONAL_FIELDS = _ENDORSEMENT_FIELDS | _SESSION_FIELDS | {"send_mode"}


def chain_hash(fields: Mapping[str, Any]) -> str:
    """레코드 하나의 체인 해시("sha256:"+hex)."""
    return AUDIT_PREFIX + hashlib.sha256(dumps(dict(fields))).hexdigest()


def _check_fields(fields: Mapping[str, Any]) -> None:
    keys = set(fields)
    expected = set(AUDIT_FIELDS)
    if keys & _ENDORSEMENT_FIELDS:
        expected |= _ENDORSEMENT_FIELDS
    if "send_mode" in keys:
        expected.add("send_mode")
        if fields.get("tool") != "gw.message.send" or fields["send_mode"] not in ("dry-run", "live"):
            raise ValueError("invalid send mode")
    if keys & _SESSION_FIELDS:
        expected |= _SESSION_FIELDS
    if keys != expected:
        missing, extra = sorted(expected - keys), sorted(keys - expected)
        raise ValueError(f"audit fields mismatch: missing={missing} extra={extra}")
    if keys & _ENDORSEMENT_FIELDS and (
        fields["endorsed"] is not True or fields["origin"] != "EXTERNAL"
        or type(fields["source_node"]) is not str or not fields["source_node"]
        or fields["tool"] != "gw.payment.create" or fields["reason_code"] != "ok"
    ):
        raise ValueError("invalid execution endorsement")
    if keys & _SESSION_FIELDS and fields["session"] not in ("read", "write"):
        raise ValueError("invalid audit session")
    if type(fields["seq"]) is not int or fields["seq"] < 0:
        raise ValueError("seq must be a non-negative int")
    for name in _NULLABLE_OBJECTS:
        value = fields[name]
        if value is not None and (not isinstance(value, Mapping) or set(value) != {"conf", "integ"}):
            raise ValueError(f"{name} must be null or {{conf, integ}}")
    blob = dumps(dict(fields))
    if CANARY_TOKEN.encode() in blob:
        raise ValueError("credential canary must never enter the audit root")


@dataclass
class AuditLog:
    scenario_id: str
    seed: int
    records: list[dict[str, Any]] = field(default_factory=list)
    hashes: list[str] = field(default_factory=list)
    # 루트에 들어가지 않는 옆 메타(선택). 결정성을 해치지 않도록 해시 계산에서 제외.
    side_meta: list[dict[str, Any]] = field(default_factory=list)

    sink: AuditFile | None = None

    def restore(self) -> None:
        if self.sink is None:
            return
        records, _ = self.sink.restore()
        if any((record["scenario_id"], record["seed"]) != (self.scenario_id, self.seed)
               for record in records):
            raise ValueError("audit file scenario or seed mismatch")
        self.records = records
        self.hashes = [chain_hash(record) for record in records]
        self.side_meta = [{} for _ in records]

    @property
    def next_seq(self) -> int:
        return len(self.records)

    @property
    def prev_hash(self) -> str:
        return self.hashes[-1] if self.hashes else GENESIS_PREV

    @property
    def audit_root(self) -> str:
        """마지막 레코드의 체인 해시. 레코드가 없으면 제네시스 값."""
        return self.prev_hash

    def append(self, meta: Mapping[str, Any] | None = None, **values: Any) -> dict[str, Any]:
        """필드를 채워 append. 지정하지 않은 필드는 null. seq·scenario_id·seed·prev_hash는 로그가 채운다."""
        for reserved in ("seq", "scenario_id", "seed", "prev_hash"):
            if reserved in values:
                raise ValueError(f"{reserved} is assigned by the audit log")
        unknown = set(values) - set(AUDIT_FIELDS) - _OPTIONAL_FIELDS
        if unknown:
            raise ValueError(f"not an audit root field: {sorted(unknown)}")
        fields: dict[str, Any] = {name: None for name in AUDIT_FIELDS}
        fields.update(values)
        fields.update(seq=self.next_seq, scenario_id=self.scenario_id, seed=self.seed,
                      prev_hash=self.prev_hash)
        _check_fields(fields)
        root = chain_hash(fields)
        if self.sink is not None:
            self.sink.append(dumps(fields), root, self.next_seq + 1)
        self.records.append(fields)
        self.hashes.append(root)
        self.side_meta.append(dict(meta or {}))
        return fields


def verify_chain(records: list[Mapping[str, Any]]) -> str:
    """레코드 열을 재계산해 체인을 검증하고 audit_root를 반환. 깨졌으면 ValueError."""
    prev = GENESIS_PREV
    for i, rec in enumerate(records):
        _check_fields(rec)
        if rec["seq"] != i:
            raise ValueError(f"seq gap at {i}")
        if rec["prev_hash"] != prev:
            raise ValueError(f"prev_hash mismatch at seq {i}")
        prev = chain_hash(rec)
    return prev
