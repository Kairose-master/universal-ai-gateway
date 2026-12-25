"""Durable JSON Lines audit records and owner checkpoints."""

from __future__ import annotations

import logging
import os
import re
import stat
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from .audit import chain_hash, verify_chain
from .jcs import dumps, loads_line
from .signer_client import request_signature
from .types import GENESIS_PREV

DOMAIN = "kakao-ai-gateway/audit-checkpoint/v1"
ROOT_PATTERN = re.compile(r"sha256:[0-9a-f]{64}")
logger = logging.getLogger(__name__)


class AuditUnavailable(RuntimeError):
    """The configured audit sink could not durably append."""


def checkpoint_payload(root: str, count: int) -> dict:
    if (type(root) is not str or ROOT_PATTERN.fullmatch(root) is None
            or type(count) is not int or not 0 < count < 2**53):
        raise ValueError("invalid audit checkpoint payload")
    return {"domain": DOMAIN, "root": root, "count": count}


def verify_checkpoint(row: dict, payload: dict, public_key: Ed25519PublicKey) -> None:
    if (row.keys() != {"checkpoint", "signature_hex"}
            or dumps(row["checkpoint"]) != dumps(payload)
            or type(row["signature_hex"]) is not str):
        raise ValueError("invalid audit checkpoint")
    try:
        public_key.verify(bytes.fromhex(row["signature_hex"]), dumps(payload))
    except (InvalidSignature, ValueError) as exc:
        raise ValueError("invalid audit checkpoint signature") from exc


def read_audit(stream, every: int, key: Ed25519PublicKey) -> tuple[list[dict], str]:
    records = []
    checkpoint_due = False
    for line in stream:
        row = loads_line(line)
        if checkpoint_due:
            verify_checkpoint(row, checkpoint_payload(chain_hash(records[-1]), len(records)), key)
            checkpoint_due = False
        else:
            records.append(row)
            checkpoint_due = len(records) % every == 0
    if checkpoint_due:
        raise ValueError("missing audit checkpoint")
    return records, verify_chain(records)


class AuditFile:
    def __init__(self, path: Path, every: int, socket_path: str, public_hex: str):
        if every < 1 or not socket_path:
            raise ValueError("audit checkpoint interval and signer socket are required")
        self.path = path
        self.every = every
        self.socket_path = socket_path
        self.key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_hex))
        self.failed = False
        self.offset = 0
        self.identity = None

    @classmethod
    def from_env(cls) -> AuditFile | None:
        path = os.environ.get("GATEWAY_AUDIT_PATH")
        if not path:
            return None
        return cls(Path(path), int(os.environ.get("GATEWAY_AUDIT_CHECKPOINT_EVERY", "100")),
                   os.environ.get("GATEWAY_AUDIT_SIGNER_SOCKET", ""),
                   os.environ.get("GATEWAY_AUDIT_PUBLIC_KEY_HEX", ""))

    def _open(self, flags: int) -> int:
        fd = os.open(self.path, flags | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            os.close(fd)
            raise OSError("audit path must be a regular file")
        return fd

    def restore(self) -> tuple[list[dict], str]:
        import fcntl

        try:
            fd = self._open(os.O_RDONLY)
        except FileNotFoundError:
            return [], GENESIS_PREV
        with os.fdopen(fd, "rb") as stream:
            fcntl.flock(stream, fcntl.LOCK_SH)
            records, root = read_audit(stream, self.every, self.key)
            info = os.fstat(stream.fileno())
            self.identity = (info.st_dev, info.st_ino)
            self.offset = info.st_size
            return records, root

    def append(self, record: bytes, root: str, count: int) -> None:
        if self.failed:
            raise AuditUnavailable("audit_sink_failed")
        try:
            self._append(record, root, count)
        except (OSError, ValueError, TypeError, RecursionError) as exc:
            self.failed = True
            logger.warning("Audit sink stopped after a persistence failure")
            raise AuditUnavailable("audit_sink_failed") from exc

    def _append(self, record: bytes, root: str, count: int) -> None:
        import fcntl

        data = record + b"\n"
        if count % self.every == 0:
            payload = checkpoint_payload(root, count)
            row = request_signature(self.socket_path, {"op": "audit_checkpoint", "root": root, "count": count})
            verify_checkpoint(row, payload, self.key)
            data += dumps(row) + b"\n"

        fd = self._open(os.O_WRONLY | os.O_CREAT | os.O_APPEND)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            info = os.fstat(fd)
            identity = (info.st_dev, info.st_ino)
            if info.st_size != self.offset or (self.identity is not None and identity != self.identity):
                raise OSError("audit file changed since last append")
            try:
                if os.write(fd, data) != len(data):
                    raise OSError("short audit write")
                os.fsync(fd)
                if self.identity is None:
                    parent = os.open(self.path.parent, os.O_RDONLY | os.O_DIRECTORY)
                    try:
                        os.fsync(parent)
                    finally:
                        os.close(parent)
            except OSError:
                os.ftruncate(fd, self.offset)
                os.fsync(fd)
                raise
            self.offset += len(data)
            self.identity = identity
        finally:
            os.close(fd)
