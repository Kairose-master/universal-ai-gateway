"""멱등 결과와 승인 및 계획 nonce를 같은 SQLite 파일에 저장한다."""

import json
import os
import stat
import sqlite3
from collections.abc import Iterator, Mapping
from contextlib import contextmanager, nullcontext
from pathlib import Path
from threading import RLock
from typing import Any

from .types import ReasonCode

ReplayScope = tuple[str, str | None, str, str]


class IdempotencyStore:
    def __init__(self, database: str | Path = ":memory:") -> None:
        self.lock = RLock()
        if str(database) != ":memory:":
            fd = os.open(database, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
            try:
                if not stat.S_ISREG(os.fstat(fd).st_mode):
                    raise ValueError("SQLite database must be a regular file")
                os.fchmod(fd, 0o600)
            finally:
                os.close(fd)
        self._db = sqlite3.connect(database, check_same_thread=False, isolation_level=None)
        try:
            with self.transaction():
                columns = self._db.execute("PRAGMA table_info(idempotency_results)").fetchall()
                primary_key = [column[1] for column in sorted(columns, key=lambda column: column[5])
                               if column[5]]
                legacy = primary_key == ["run_id", "client_key"]
                if legacy:
                    self._db.execute("ALTER TABLE idempotency_results RENAME TO legacy_idempotency_results")
                self._db.execute("""
                    CREATE TABLE IF NOT EXISTS idempotency_results (
                        run_id TEXT NOT NULL,
                        actor TEXT NOT NULL,
                        client_key TEXT NOT NULL,
                        lane TEXT,
                        action_hash TEXT NOT NULL,
                        result TEXT NOT NULL,
                        PRIMARY KEY (run_id, actor, client_key)
                    )
                """)
                if legacy:
                    self._db.execute("""
                        INSERT INTO idempotency_results (run_id, actor, client_key, lane, action_hash, result)
                        SELECT run_id, actor, client_key, lane, action_hash, result
                        FROM legacy_idempotency_results
                    """)
                    self._db.execute("DROP TABLE legacy_idempotency_results")
                self._db.execute("""
                    CREATE TABLE IF NOT EXISTS used_approval_nonces (
                        nonce TEXT PRIMARY KEY NOT NULL
                    )
                """)
                self._db.execute("""
                    CREATE TABLE IF NOT EXISTS used_plan_nonces (
                        nonce TEXT PRIMARY KEY NOT NULL
                    )
                """)
                self._db.execute("""
                    CREATE TABLE IF NOT EXISTS external_attempts (
                        run_id TEXT NOT NULL,
                        transition_id TEXT NOT NULL,
                        PRIMARY KEY (run_id, transition_id)
                    )
                """)
                self._db.execute("""
                    CREATE TABLE IF NOT EXISTS uncertain_attempts (
                        fingerprint TEXT PRIMARY KEY NOT NULL,
                        kind TEXT NOT NULL,
                        tool TEXT NOT NULL,
                        run_id TEXT NOT NULL
                    )
                """)
        except BaseException:
            self._db.close()
            raise

    @contextmanager
    def transaction(self) -> Iterator[None]:
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            yield

    def check(self, key: str, scope: ReplayScope) -> tuple[ReasonCode, dict[str, Any] | None]:
        actor, lane, run_id, action_hash = scope
        row = self._db.execute(
            "SELECT lane, action_hash, result FROM idempotency_results "
            "WHERE run_id = ? AND actor = ? AND client_key = ?", (run_id, actor, key),
        ).fetchone()
        if row is None:
            return ReasonCode.OK, None
        if row[:2] == (lane, action_hash):
            result = json.loads(row[2])
            if result.get("effect") == ReasonCode.OUTCOME_UNKNOWN.value:
                return ReasonCode.OUTCOME_UNKNOWN, result
            return ReasonCode.IDEMPOTENT_REPLAY, result
        return ReasonCode.IDEMPOTENCY_CONFLICT, None

    def record(self, key: str, scope: ReplayScope, result: Mapping[str, Any]) -> None:
        actor, lane, run_id, action_hash = scope
        self._db.execute(
            "INSERT INTO idempotency_results (run_id, actor, client_key, lane, action_hash, result) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (run_id, actor, key, lane, action_hash, json.dumps(dict(result))),
        )

    def external_attempt_exists(self, run_id: str, transition_id: str) -> bool:
        return self._db.execute(
            "SELECT 1 FROM external_attempts WHERE run_id = ? AND transition_id = ?",
            (run_id, transition_id),
        ).fetchone() is not None

    def reserve_external_attempt(self, run_id: str, transition_id: str) -> bool:
        """Reserve within the transaction that claims the approval nonce."""
        cursor = self._db.execute(
            "INSERT INTO external_attempts VALUES (?, ?) ON CONFLICT DO NOTHING", (run_id, transition_id),
        )
        return cursor.rowcount == 1

    def record_uncertain(self, fingerprint: str, *, kind: str, tool: str, run_id: str) -> None:
        with self.lock:
            self._db.execute(
                "INSERT INTO uncertain_attempts (fingerprint, kind, tool, run_id) "
                "VALUES (?, ?, ?, ?) ON CONFLICT (fingerprint) DO NOTHING",
                (fingerprint, kind, tool, run_id),
            )

    def lookup_uncertain(self, fingerprint: str) -> dict[str, str] | None:
        with self.lock:
            row = self._db.execute(
                "SELECT kind, tool, run_id FROM uncertain_attempts WHERE fingerprint = ?",
                (fingerprint,),
            ).fetchone()
        if row is None:
            return None
        kind, tool, run_id = row
        return {"kind": kind, "tool": tool, "run_id": run_id}

    def claim_nonce(self, nonce: str) -> bool:
        cursor = self._db.execute(
            "INSERT INTO used_approval_nonces VALUES (?) ON CONFLICT (nonce) DO NOTHING",
            (nonce,),
        )
        return cursor.rowcount == 1

    def claim_plan_nonce(self, nonce: str) -> bool:
        cursor = self._db.execute(
            "INSERT INTO used_plan_nonces VALUES (?) ON CONFLICT (nonce) DO NOTHING",
            (nonce,),
        )
        return cursor.rowcount == 1

    @property
    def _entries(self) -> dict[tuple[str, str, str], tuple[ReplayScope, dict[str, Any]]]:
        return {
            (run_id, actor, key): ((actor, lane, run_id, action_hash), json.loads(result))
            for run_id, key, actor, lane, action_hash, result in self._db.execute(
                "SELECT run_id, client_key, actor, lane, action_hash, result FROM idempotency_results"
            )
        }

    def ensure_run_journal(self) -> None:
        self._db.execute("""
            CREATE TABLE IF NOT EXISTS supervised_runs (
                run_id TEXT PRIMARY KEY NOT NULL,
                scenario_id TEXT NOT NULL,
                state TEXT NOT NULL
            )
        """)
        self._db.execute("""
            CREATE TABLE IF NOT EXISTS supervised_entries (
                run_id TEXT NOT NULL,
                kind TEXT NOT NULL,
                entry_id TEXT NOT NULL,
                transition_id TEXT NOT NULL,
                state TEXT NOT NULL,
                PRIMARY KEY (run_id, kind, entry_id)
            )
        """)

    def open_run(self, run_id: str, scenario_id: str) -> None:
        self._db.execute(
            "INSERT INTO supervised_runs VALUES (?, ?, 'open')", (run_id, scenario_id),
        )

    def close_run(self, run_id: str) -> None:
        with self.lock:
            transaction = nullcontext() if self._db.in_transaction else self.transaction()
            with transaction:
                self._db.execute(
                    "UPDATE supervised_runs SET state = 'closed' WHERE run_id = ? AND state = 'open'",
                    (run_id,),
                )
                self._db.execute(
                    "UPDATE supervised_entries SET state = 'closed' WHERE run_id = ? AND state = 'open'",
                    (run_id,),
                )

    def journal_entry(self, run_id: str, kind: str, entry_id: str, transition_id: str) -> None:
        self._db.execute(
            "INSERT INTO supervised_entries VALUES (?, ?, ?, ?, 'open') ON CONFLICT DO NOTHING",
            (run_id, kind, entry_id, transition_id),
        )

    def resolve_entry(self, run_id: str, kind: str, entry_id: str) -> None:
        self._db.execute(
            "UPDATE supervised_entries SET state = 'resolved' "
            "WHERE run_id = ? AND kind = ? AND entry_id = ? AND state = 'open'",
            (run_id, kind, entry_id),
        )

    def interrupt_open_runs(self) -> list[dict]:
        with self.lock, self.transaction():
            rows = self._db.execute("""
                UPDATE supervised_entries SET state = 'revoked_on_restart'
                WHERE state = 'open' AND run_id IN (SELECT run_id FROM supervised_runs WHERE state = 'open')
                RETURNING run_id, kind, entry_id, transition_id
            """).fetchall()
            self._db.execute("UPDATE supervised_runs SET state = 'interrupted' WHERE state = 'open'")
        keys = ("run_id", "kind", "entry_id", "transition_id")
        return [dict(zip(keys, row)) for row in sorted(rows)]

    def journal_entries(self, run_id: str) -> list[dict]:
        keys = ("run_id", "kind", "entry_id", "transition_id", "state")
        rows = self._db.execute(
            "SELECT run_id, kind, entry_id, transition_id, state FROM supervised_entries "
            "WHERE run_id = ? ORDER BY kind, entry_id",
            (run_id,),
        )
        return [dict(zip(keys, row)) for row in rows]

    def run_state(self, run_id: str) -> str | None:
        row = self._db.execute("SELECT state FROM supervised_runs WHERE run_id = ?", (run_id,)).fetchone()
        return row[0] if row is not None else None

    def close(self) -> None:
        self._db.close()
