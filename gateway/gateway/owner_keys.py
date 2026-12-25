"""오너의 용도별 Ed25519 공개키와 변경 이력을 관리한다."""

from __future__ import annotations

import hashlib
import re
import secrets
import sqlite3
from collections.abc import Callable, Mapping
from contextlib import closing
from dataclasses import astuple, dataclass, replace
from pathlib import Path
from typing import Literal

from . import crypto
from .jcs import dumps
from .types import ReasonCode

Purpose = Literal["plan", "approval"]
Status = Literal["active", "rotated", "revoked"]
PURPOSES = ("plan", "approval")
DOMAIN = "kakao-ai-gateway/owner-key/v1"


class OwnerKeyError(ValueError):
    """오너 키 변경 요청을 거부한다."""


@dataclass(frozen=True)
class KeyRecord:
    owner_id: str
    key_id: str
    public_key_hex: str
    purpose: Purpose
    status: Status
    version: int
    did: str | None = None
    algorithm: str = "Ed25519"


@dataclass(frozen=True)
class _Audit:
    owner_id: str
    key_id: str
    purpose: Purpose
    op: str
    actor: str
    reason: str
    version: int
    at: int


def _key_id(public: str) -> str:
    return "ed25519:" + hashlib.sha256(public.lower().encode("ascii")).hexdigest()[:32]


def plan_key_reason(registry: crypto.KeyRegistry,
                    signatures: tuple[tuple[str, str], ...] | None) -> ReasonCode:
    """적재에 쓴 서명 키가 오너의 현재 plan 키인지 본다. 기록이 없으면 키 변경 이력이 없을 때만 통과한다."""
    if signatures is None:
        return ReasonCode.OK if registry._owner_key_version == 0 else ReasonCode.BAD_SIGNATURE
    for owner, public in signatures:
        if registry.key_state_changed(owner):
            try:
                if registry.public_key_hex(owner) == public:
                    continue
            except KeyError:
                pass
            return ReasonCode.BAD_SIGNATURE
    return ReasonCode.OK


class OwnerKeyManager:
    """챌린지 확인부터 공개키와 감사 이력 반영까지 같은 잠금에서 수행한다.

    서명 페이로드는 챌린지에 등록의 new_public_key_hex와 선택적 did,
    교체의 new_public_key_hex와 old_key_id, 또는 폐기의 key_id를 더한다.
    다중 용도 키는 폐기 챌린지에 대상 키의 용도 중 하나를 지정한다.
    """

    def __init__(self, registry: crypto.KeyRegistry, *, clock: Callable[[], int],
                 lock=None, sqlite_path: str | Path | None = None) -> None:
        self.registry = registry
        self.clock = clock
        self.lock = registry._owner_key_lock if lock is None else lock
        self.sqlite_path = Path(sqlite_path).resolve() if sqlite_path is not None else None
        self._challenges: dict[str, dict] = {}
        self._revoked: set[str] = set()
        self._audit: list[_Audit] = []
        with self.lock:
            if registry._owner_key_version and (
                    self.sqlite_path is None or registry._owner_key_path != self.sqlite_path):
                raise OwnerKeyError("registry already has managed key state")
            seeds = (KeyRecord(owner, _key_id(public), public, purpose, "active", 0)
                     for owner in registry.owners()
                     for public in (registry.public_key_hex(owner),)
                     for purpose in PURPOSES)
            self._records = {}
            for seed in seeds:
                identity = (seed.key_id, seed.purpose)
                if identity in self._records:
                    raise OwnerKeyError("static public key is shared by multiple owners")
                self._records[identity] = seed
            if self.sqlite_path is not None:
                self._restore()
                registry._owner_key_path = self.sqlite_path

    @property
    def version(self) -> int:
        return self._audit[-1].version if self._audit else 0

    def _restore(self) -> None:
        with closing(sqlite3.connect(self.sqlite_path)) as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS owner_keys (
                    owner_id TEXT, key_id TEXT, public_key_hex TEXT, purpose TEXT,
                    status TEXT, version INTEGER, did TEXT, algorithm TEXT,
                    PRIMARY KEY (key_id, purpose)
                );
                CREATE TABLE IF NOT EXISTS owner_key_revoked (key_id TEXT PRIMARY KEY);
                CREATE TABLE IF NOT EXISTS owner_key_audit (
                    owner_id TEXT, key_id TEXT, purpose TEXT, op TEXT, actor TEXT,
                    reason TEXT, version INTEGER, at INTEGER,
                    PRIMARY KEY (version, purpose)
                );
            """)
            db.execute("BEGIN IMMEDIATE")
            rows = db.execute("SELECT * FROM owner_keys").fetchall()
            self._audit = [_Audit(*row) for row in db.execute(
                "SELECT * FROM owner_key_audit ORDER BY version, purpose")]
            self._revoked = {row[0] for row in db.execute("SELECT key_id FROM owner_key_revoked")}
            if self.version < self.registry._owner_key_version:
                raise OwnerKeyError("stored registry version predates active state")
            if rows:
                self._records = {(row[1], row[3]): KeyRecord(*row) for row in rows}
                for record in self._records.values():
                    if record.status == "active":
                        self._validate_public(record.public_key_hex)
            else:
                db.executemany("INSERT INTO owner_keys VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                               (astuple(record) for record in self._records.values()))

        owners = self.registry.owners() | {record.owner_id for record in self._records.values()}
        changed = {entry.owner_id for entry in self._audit}
        for owner in owners:
            for purpose in PURPOSES:
                active = self._active(owner, purpose)
                public = active.public_key_hex if active else None
                if owner in changed or self.registry._keys[purpose].get(owner) != public:
                    self.registry._set_active(owner, purpose, public)
        self.registry._owner_key_version = self.version

    def audit_log(self) -> list[dict]:
        with self.lock:
            return [dict(vars(entry)) for entry in self._audit]

    def issue_challenge(self, owner_id: str, op: str, purpose: Purpose) -> dict:
        with self.lock:
            if purpose not in PURPOSES or op not in ("register", "rotate", "revoke"):
                raise OwnerKeyError("invalid operation or purpose")
            now = self.clock()
            self._challenges = {nonce: item for nonce, item in self._challenges.items()
                                if item["not_after"] > now}
            nonce = secrets.token_hex(32)
            challenge = {"domain": DOMAIN, "op": op, "owner_id": owner_id, "purpose": purpose,
                         "nonce": nonce, "not_after": now + 300}
            self._challenges[nonce] = challenge
            return dict(challenge)

    def _consume(self, challenge: Mapping, owner_id: str, op: str) -> dict:
        nonce = challenge.get("nonce") if isinstance(challenge, Mapping) else None
        issued = self._challenges.pop(nonce, None) if isinstance(nonce, str) else None
        if (issued is None or issued != challenge or issued["not_after"] <= self.clock()
                or issued["owner_id"] != owner_id or issued["op"] != op):
            raise OwnerKeyError("invalid or expired challenge")
        return issued

    def _active(self, owner_id: str, purpose: Purpose) -> KeyRecord | None:
        return next((record for record in self._records.values()
                     if record.owner_id == owner_id and record.purpose == purpose
                     and record.status == "active"), None)

    def _validate_public(self, public: str) -> None:
        if not isinstance(public, str) or re.fullmatch(r"[0-9a-fA-F]{64}", public) is None:
            raise OwnerKeyError("invalid Ed25519 public key")
        normalized = public.lower()
        if (_key_id(normalized) in self._revoked or crypto.is_retired_public_key(normalized)
                or (not self.registry.demo_mode and (normalized in self.registry._demo_keys
                    or crypto.is_demo_public_key(normalized) or crypto.is_demo_public_key(public)))):
            raise OwnerKeyError("public key is blocked")

    def _new_record(self, owner_id: str, purpose: Purpose, public: str, did: str | None) -> KeyRecord:
        self._validate_public(public)
        key_id = _key_id(public)
        if ((key_id, purpose) in self._records
                or any(record.key_id == key_id and record.owner_id != owner_id
                       for record in self._records.values())):
            raise OwnerKeyError("duplicate key or key assigned to another owner")
        return KeyRecord(owner_id, key_id, public.lower(), purpose, "active", self.version + 1, did)

    @staticmethod
    def _verify(public: str, payload: bytes, signature: str) -> None:
        if not crypto.verify(public, payload, signature):
            raise OwnerKeyError("invalid key proof")

    def register(self, owner_id: str, purpose: Purpose, public_key_hex: str, challenge: Mapping,
                 proof_signature_hex: str, *, did: str | None = None, actor: str, reason: str) -> KeyRecord:
        with self.lock:
            payload = self._consume(challenge, owner_id, "register")
            if payload["purpose"] != purpose or self._active(owner_id, purpose) is not None:
                raise OwnerKeyError("invalid purpose or active key already exists")
            if did is not None and (not isinstance(did, str) or re.fullmatch(
                    r"did:web:[A-Za-z0-9._%-]+(?::[A-Za-z0-9._%-]+)*", did) is None):
                raise OwnerKeyError("invalid did:web")
            record = self._new_record(owner_id, purpose, public_key_hex, did)
            payload["new_public_key_hex"] = public_key_hex
            if did is not None:
                payload["did"] = did
            self._verify(record.public_key_hex, dumps(payload), proof_signature_hex)
            self._commit([record], [record], "register", actor, reason)
            return record

    def rotate(self, owner_id: str, purpose: Purpose, new_public_key_hex: str, challenge: Mapping,
               old_signature_hex: str, new_signature_hex: str, *, actor: str, reason: str) -> KeyRecord:
        with self.lock:
            payload = self._consume(challenge, owner_id, "rotate")
            old = self._active(owner_id, purpose)
            if payload["purpose"] != purpose or old is None:
                raise OwnerKeyError("invalid purpose or missing active key")
            record = self._new_record(owner_id, purpose, new_public_key_hex, old.did)
            message = dumps({**payload, "new_public_key_hex": new_public_key_hex, "old_key_id": old.key_id})
            self._verify(old.public_key_hex, message, old_signature_hex)
            self._verify(record.public_key_hex, message, new_signature_hex)
            self._commit([replace(old, status="rotated", version=record.version), record],
                         [record], "rotate", actor, reason)
            return record

    def revoke(self, owner_id: str, key_id: str, challenge: Mapping, signature_hex: str, *,
               actor: str, reason: str) -> None:
        with self.lock:
            payload = self._consume(challenge, owner_id, "revoke")
            target = self._records.get((key_id, payload["purpose"]))
            targets = [record for record in self._records.values() if record.key_id == key_id]
            if (target is None or key_id in self._revoked
                    or any(record.owner_id != owner_id for record in targets)):
                raise OwnerKeyError("invalid revocation target")
            message = dumps({**payload, "key_id": key_id})
            if not any(crypto.verify(record.public_key_hex, message, signature_hex)
                       for purpose in PURPOSES if (record := self._active(owner_id, purpose)) is not None):
                raise OwnerKeyError("invalid revocation proof")
            records = [replace(record, status="revoked", version=self.version + 1) for record in targets]
            self._commit(records, records, "revoke", actor, reason, revoked=key_id)

    def _commit(self, records: list[KeyRecord], audited: list[KeyRecord], op: str,
                actor: str, reason: str, *, revoked: str | None = None) -> None:
        if self.registry._owner_key_version != self.version:
            raise OwnerKeyError("registry changed since manager was opened")
        now = self.clock()
        entries = [_Audit(record.owner_id, record.key_id, record.purpose, op, actor,
                          reason, record.version, now) for record in sorted(audited, key=lambda r: r.purpose)]
        if self.sqlite_path is not None:
            with closing(sqlite3.connect(self.sqlite_path)) as db, db:
                db.execute("BEGIN IMMEDIATE")
                version = db.execute("SELECT COALESCE(MAX(version), 0) FROM owner_key_audit").fetchone()[0]
                if version != self.version:
                    raise OwnerKeyError("stored registry changed since manager was opened")
                db.executemany("INSERT OR REPLACE INTO owner_keys VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                               (astuple(record) for record in records))
                if revoked is not None:
                    db.execute("INSERT INTO owner_key_revoked VALUES (?)", (revoked,))
                db.executemany("INSERT INTO owner_key_audit VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                               map(astuple, entries))

        for record in records:
            self._records[record.key_id, record.purpose] = record
        if revoked is not None:
            self._revoked.add(revoked)
        for record in audited:
            active = self._active(record.owner_id, record.purpose)
            self.registry._set_active(record.owner_id, record.purpose, active.public_key_hex if active else None)
        self._audit.extend(entries)
        self.registry._owner_key_version = self.version
