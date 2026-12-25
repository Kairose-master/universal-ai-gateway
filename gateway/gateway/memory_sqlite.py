"""SQLite-backed storage for the MemoryStore policy and operations.

Each row splits a chunk into three parts:

- `payload`: the same public snapshot as `Chunk.public()` (no plaintext, no internal fields).
- `meta`: non-secret metadata needed to rebuild the chunk (provenance, owner, doc, declassifier).
- `body` / `detector_flag` / `signature_hex`: owner-side internal columns kept apart from the
  public payload. `body` holds the plaintext the in-memory store keeps in `Chunk._body`.

A file database is created with mode 0600, like the idempotency store.
"""

from __future__ import annotations

import json
import os
import sqlite3
import stat
import time
from collections.abc import Iterable, Iterator, Mapping
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from .crypto import KeyRegistry, active_key_registry, default_key_registry
from .labels import Label, join_labels
from .memory import Chunk, MemoryStore, _validate_shared_fields, content_hash_of
from .types import ConfLevel, IntegLevel, MemoryStatus, Provenance

_COLUMNS = "payload, meta, body, detector_flag, signature_hex, status"


def _row(chunk: Chunk) -> tuple[str, str, str | None, int, str | None]:
    payload = chunk.public()
    del payload["status"]  # the status column is authoritative
    meta = {
        "provenance": chunk.provenance.value,
        "owner_id": chunk.owner_id,
        "doc": chunk.doc,
        "declassified_by": chunk.declassified_by,
    }
    return (
        json.dumps(payload, ensure_ascii=False, sort_keys=True),
        json.dumps(meta, ensure_ascii=False, sort_keys=True),
        chunk._body,
        int(chunk._detector_flag),
        chunk._signature_hex,
    )


def _chunk(payload: str, meta: str, body: str | None, detector_flag: int,
           signature_hex: str | None, status: str) -> Chunk:
    public: dict[str, Any] = json.loads(payload)
    extra: dict[str, Any] = json.loads(meta)
    return Chunk(
        id=public["id"],
        conf=ConfLevel(public["conf"]),
        integ=IntegLevel(public["integ"]),
        provenance=Provenance(extra["provenance"]),
        content_hash=public["content_hash"],
        status=MemoryStatus(status),
        derived_from=list(public["derived_from"]),
        owner_id=extra["owner_id"],
        doc=extra["doc"],
        declassified_by=extra["declassified_by"],
        _body=body,
        _detector_flag=bool(detector_flag),
        _signature_hex=signature_hex,
    )


def _owner_signature_ok(chunk: Chunk, registry: KeyRegistry) -> bool:
    owner = chunk.owner_id
    signature = chunk._signature_hex
    content_hash = chunk.content_hash
    if not isinstance(owner, str) or not isinstance(signature, str) or not signature:
        return False
    if not isinstance(content_hash, str):
        return False
    try:
        message = content_hash.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return registry.verify_owner(owner, message, signature)


def _reread_accepts(chunk: Chunk, registry: KeyRegistry | None, *, private: bool) -> bool:
    """Accept a reloaded row only when its stored label still matches the signature rules.

    A failed row is omitted. Callers then see the closed label for an unknown reference.
    `put_private` stores OWNER/HIGH without an owner signature. Shared OWNER/HIGH needs one.
    """
    body = chunk._body
    # Merge rows store hash_json of the source hashes, so the body is not that digest.
    if body is not None and chunk.provenance is not Provenance.GATEWAY:
        try:
            matches = content_hash_of(body) == chunk.content_hash
        except (AttributeError, TypeError, UnicodeEncodeError, ValueError):
            return False
        if not matches:
            return False
    if chunk._signature_hex:
        if registry is None or not _owner_signature_ok(chunk, registry):
            return False
    if chunk.provenance is Provenance.EXTERNAL:
        return chunk.integ is IntegLevel.LOW
    if chunk.provenance is Provenance.GATEWAY:
        return not chunk._signature_hex
    if chunk.provenance is Provenance.OWNER and chunk.integ is IntegLevel.HIGH:
        if chunk._signature_hex:
            return True
        return private
    return False


def _file_path(database: str | Path) -> Path | None:
    """Return the on-disk path for a file database, or None for in-memory databases."""
    if isinstance(database, Path):
        return database
    if database == ":memory:" or database == "":
        return None
    if database.startswith("file:"):
        parts = urlsplit(database)
        if "mode=memory" in parts.query.split("&"):
            return None
        path = unquote(parts.path)
        return Path(path) if path and path != ":memory:" else None
    return Path(database)


def same_database_file(idempotency_path: str | Path, memory_database: str | Path) -> bool:
    memory_path = _file_path(memory_database)
    if memory_path is None:
        return False
    idempotency_path = Path(idempotency_path)
    if memory_path.resolve() == idempotency_path.resolve():
        return True
    try:
        return memory_path.samefile(idempotency_path)
    except FileNotFoundError:
        return False


def _create_private_file(path: Path) -> None:
    fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("SQLite database must be a regular file")
        os.fchmod(fd, 0o600)
    finally:
        os.close(fd)


def _shared_chunk(key: str, row: tuple) -> Chunk:
    try:
        chunk = _chunk(*row)
        _validate_shared_fields(chunk.id, chunk.doc, chunk._body, chunk.content_hash)
        if chunk.id != key:
            raise ValueError("memory row key differs from payload id")
        # GATEWAY merges hash the source hashes instead of the joined body.
        if chunk.provenance is not Provenance.GATEWAY and chunk._body is not None:
            if content_hash_of(chunk._body) != chunk.content_hash:
                raise ValueError("memory body does not match content_hash")
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        raise ValueError("invalid SQLite shared memory row") from exc
    return chunk


_UNKNOWN_SOURCE = Label(ConfLevel.L3_PRIVATE, IntegLevel.LOW)


class _SharedChunks(Mapping[str, Chunk]):
    def __init__(self, db: sqlite3.Connection, store: "SQLiteMemoryStore") -> None:
        self._db = db
        self._store = store

    def __getitem__(self, key: str) -> Chunk:
        chunk = self._read_chunk(key)
        if chunk.provenance is Provenance.GATEWAY and chunk.derived_from:
            try:
                label = self._lineage_label(chunk, {}, set())
            except RecursionError:
                label = _UNKNOWN_SOURCE
            chunk.conf, chunk.integ = label.conf, label.integ
        return chunk

    def _lineage_label(self, chunk: Chunk, labels: dict[str, Label], visiting: set[str]) -> Label:
        if chunk.id in labels:
            return labels[chunk.id]
        if chunk.id in visiting:
            return _UNKNOWN_SOURCE
        if chunk.provenance is not Provenance.GATEWAY or not chunk.derived_from:
            return chunk.label

        visiting.add(chunk.id)
        sources = []
        for ref in chunk.derived_from:
            try:
                source = self._read_chunk(ref)
            except (KeyError, ValueError):
                sources.append(_UNKNOWN_SOURCE)
            else:
                sources.append(self._lineage_label(source, labels, visiting))
        visiting.remove(chunk.id)
        labels[chunk.id] = join_labels(sources)
        return labels[chunk.id]

    def _read_chunk(self, key: str) -> Chunk:
        if not isinstance(key, str):
            raise KeyError(key)
        row = self._db.execute(
            f"SELECT {_COLUMNS} FROM shared_chunks WHERE id = ?", (key,)
        ).fetchone()
        if row is None:
            raise KeyError(key)
        chunk = _shared_chunk(key, row)
        if not self._store._accept_reread(chunk, private=False):
            raise KeyError(key)
        if key in self._store._blocked_chunks and chunk.status is MemoryStatus.ACTIVE:
            chunk.status = MemoryStatus.QUARANTINED
        return chunk

    def __iter__(self) -> Iterator[str]:
        for (key,) in self._db.execute("SELECT id FROM shared_chunks ORDER BY rowid"):
            try:
                self[key]
            except KeyError:
                continue
            yield key

    def __len__(self) -> int:
        return sum(1 for _ in self)


class SQLiteMemoryStore(MemoryStore):
    """Store chunks in a local path or SQLite memory URI until closed.

    Reads return detached chunks. A reread checks owner signatures again and omits
    a chunk that fails, so the caller does not read it. Change stored state through
    the store methods. The internal event log belongs to the current store instance.
    """

    def __init__(self, database: str | Path = ":memory:", *, detector_enabled: bool = True,
                 key_registry: KeyRegistry | None = None, check_same_thread: bool = True) -> None:
        super().__init__(detector_enabled=detector_enabled, key_registry=key_registry)
        path = _file_path(database)
        if path is not None:
            _create_private_file(path)
        self._db = sqlite3.connect(database, uri=True, isolation_level=None,
                                   check_same_thread=check_same_thread)
        try:
            self._db.executescript("""
                CREATE TABLE IF NOT EXISTS shared_chunks (
                    id TEXT NOT NULL UNIQUE,
                    payload TEXT NOT NULL,
                    meta TEXT NOT NULL,
                    body TEXT,
                    detector_flag INTEGER NOT NULL,
                    signature_hex TEXT,
                    status TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS private_chunks (
                    owner_id TEXT NOT NULL,
                    id TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    meta TEXT NOT NULL,
                    body TEXT,
                    detector_flag INTEGER NOT NULL,
                    signature_hex TEXT,
                    status TEXT NOT NULL,
                    PRIMARY KEY (owner_id, id)
                );
            """)
            for key, *row in self._db.execute(f"SELECT id, {_COLUMNS} FROM shared_chunks"):
                _shared_chunk(key, tuple(row))
        except (sqlite3.Error, ValueError):
            self._db.close()
            raise
        self._blocked_chunks: set[str] = set()
        self.shared = _SharedChunks(self._db, self)

    def _block_chunks(self, chunk_ids: Iterable[str]) -> None:
        self._blocked_chunks.update(chunk_ids)

    def close(self) -> None:
        self._db.close()

    def _reread_registry(self) -> KeyRegistry:
        active = active_key_registry()
        if active is not None:
            return active
        if self.key_registry is not None:
            return self.key_registry
        return default_key_registry()

    def _accept_reread(self, chunk: Chunk, *, private: bool) -> bool:
        registry = self._reread_registry() if chunk._signature_hex else None
        return _reread_accepts(chunk, registry, private=private)

    def _insert_shared(self, chunk: Chunk) -> None:
        cursor = self._db.execute(
            f"INSERT INTO shared_chunks (id, {_COLUMNS}) VALUES (?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT (id) DO NOTHING",
            (chunk.id, *_row(chunk), chunk.status.value),
        )
        if cursor.rowcount == 0:
            raise ValueError(f"duplicate chunk id {chunk.id}")

    def store_external(self, chunk_id: str, body: str, label: Label, actor: str, *, deadline: float) -> Chunk:
        previous_timeout = self._db.execute("PRAGMA busy_timeout").fetchone()[0]
        def limit_lock_wait() -> None:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("external MCP storage deadline expired")
            timeout_ms = min(previous_timeout, int(remaining * 1000))
            self._db.execute(f"PRAGMA busy_timeout = {timeout_ms}")

        try:
            limit_lock_wait()
            with self._db:
                self._db.execute("BEGIN IMMEDIATE")
                chunk = super().store_external(chunk_id, body, label, actor, deadline=deadline)
                limit_lock_wait()
                return chunk
        finally:
            self._db.execute(f"PRAGMA busy_timeout = {previous_timeout}")

    @property
    def private(self) -> dict[str, dict[str, Chunk]]:
        owners: dict[str, dict[str, Chunk]] = {}
        for owner_id, key, *row in self._db.execute(
            f"SELECT owner_id, id, {_COLUMNS} FROM private_chunks ORDER BY rowid"
        ):
            try:
                chunk = _chunk(*row)
            except (KeyError, TypeError, ValueError):
                continue
            if not self._accept_reread(chunk, private=True):
                continue
            owners.setdefault(owner_id, {})[key] = chunk
        return owners

    def _save_private(self, owner_id: str, chunk: Chunk) -> None:
        self._db.execute(
            f"INSERT INTO private_chunks (owner_id, id, {_COLUMNS}) VALUES (?, ?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT (owner_id, id) DO UPDATE SET payload = excluded.payload, meta = excluded.meta, "
            "body = excluded.body, detector_flag = excluded.detector_flag, "
            "signature_hex = excluded.signature_hex, status = excluded.status",
            (owner_id, chunk.id, *_row(chunk), chunk.status.value),
        )

    def _set_status(self, chunk: Chunk, status: MemoryStatus) -> bool:
        alternate = chunk.status
        if chunk.id in self._blocked_chunks and chunk.status is MemoryStatus.QUARANTINED:
            # The read overlay can mask an ACTIVE row after a failed write.
            alternate = MemoryStatus.ACTIVE
        cursor = self._db.execute(
            "UPDATE shared_chunks SET status = ? WHERE id = ? AND status IN (?, ?)",
            (status.value, chunk.id, chunk.status.value, alternate.value),
        )
        return cursor.rowcount == 1

    def _revoke(self, chunk_id: str) -> list[str]:
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            return super()._revoke(chunk_id)
