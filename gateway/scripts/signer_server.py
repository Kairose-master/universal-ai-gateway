"""LIVE-P19 owner signing service for Linux."""

from __future__ import annotations

import argparse
import errno
import os
import signal
import socket
import stat
import struct
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import BoundedSemaphore

from scripts.owner_approve import _parse_json, load_key, sign_plan, sign_t2
from gateway.audit_file import checkpoint_payload
from gateway.jcs import dumps
from gateway.signer_client import TIMEOUT, read_frame
from gateway.signer_client import request_signature as request_signature

PEERCRED = struct.Struct("iII")  # Linux struct ucred: pid, uid, gid
MAX_CONNECTIONS = 4


def require_peer_uid(conn: socket.socket, allowed_uid: int) -> None:
    credentials = conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, PEERCRED.size)
    _, uid, _ = PEERCRED.unpack(credentials)
    if uid != allowed_uid:
        raise PermissionError("signer peer UID denied")


def _receive(conn: socket.socket) -> dict:
    value = _parse_json(read_frame(conn).decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError("invalid signer message")
    return value


def _sign(request: dict, key: Path, *, audit_only: bool = False) -> dict:
    if audit_only:
        if request.keys() != {"op", "root", "count"} or request["op"] != "audit_checkpoint":
            raise ValueError("invalid audit signer operation")
        payload = checkpoint_payload(request["root"], request["count"])
        _, signer = load_key(key)
        return {"checkpoint": payload, "signature_hex": signer.sign(dumps(payload)).hex()}
    if request.keys() == {"op", "prepare", "ir", "ttl"} and request["op"] == "plan":
        return sign_plan(request["prepare"], request["ir"], key, ttl=request["ttl"])
    if request.keys() == {"op", "pending", "ir", "call"} and request["op"] == "t2":
        return sign_t2(request["pending"], request["ir"], key, call=request["call"])
    raise ValueError("invalid signer operation")


def _serve_connection(conn: socket.socket, key: Path, allowed_uid: int,
                      *, audit_only: bool = False) -> None:
    require_peer_uid(conn, allowed_uid)
    try:
        reply = {"result": _sign(_receive(conn), key, audit_only=audit_only)}
        encoded = dumps(reply)
    except (OSError, ValueError, TypeError, KeyError, IndexError, RecursionError):
        encoded = b'{"error":"signer rejected request"}'
    conn.settimeout(TIMEOUT)
    conn.sendall(encoded + b"\n")


def _unlink_owned_socket(path: Path, identity: os.stat_result) -> bool:
    try:
        current = path.lstat()
    except FileNotFoundError:
        return False
    if not stat.S_ISSOCK(current.st_mode) or not os.path.samestat(current, identity):
        return False
    path.unlink()
    return True


def _listen(listener: socket.socket, path: Path) -> os.stat_result:
    import fcntl

    # Serialize bind and listen among signers in the signer-owned directory.
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(directory, fcntl.LOCK_EX)
        try:
            listener.bind(str(path))
        except OSError as exc:
            if exc.errno != errno.EADDRINUSE:
                raise
            existing = path.lstat()
            if not stat.S_ISSOCK(existing.st_mode) or existing.st_uid != os.geteuid():
                raise
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as probe:
                probe.setblocking(False)
                try:
                    probe.connect(str(path))
                except ConnectionRefusedError:
                    if not _unlink_owned_socket(path, existing):
                        raise exc
                else:
                    raise exc
            listener.bind(str(path))
        identity = path.lstat()
        try:
            path.chmod(0o660)
            listener.listen()
        except BaseException:
            _unlink_owned_socket(path, identity)
            raise
        return identity
    finally:
        os.close(directory)


def serve(path: Path, key: Path, allowed_uid: int, *, audit_only: bool = False) -> None:
    if not hasattr(socket, "SO_PEERCRED"):
        raise RuntimeError("signer requires Linux SO_PEERCRED")
    load_key(key)
    slots = BoundedSemaphore(MAX_CONNECTIONS)

    def handle(conn: socket.socket) -> None:
        try:
            with conn:
                _serve_connection(conn, key, allowed_uid, audit_only=audit_only)
        except (OSError, struct.error):
            pass
        finally:
            slots.release()

    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as listener:
        identity = _listen(listener, path)
        try:
            with ThreadPoolExecutor(max_workers=MAX_CONNECTIONS) as workers:
                while True:
                    slots.acquire()
                    conn, _ = listener.accept()
                    workers.submit(handle, conn)
        finally:
            _unlink_owned_socket(path, identity)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--socket", required=True, type=Path)
    parser.add_argument("--key", required=True, type=Path)
    parser.add_argument("--allow-uid", required=True, type=int)
    parser.add_argument("--audit-only", action="store_true")
    args = parser.parse_args()
    if not 0 <= args.allow_uid < 2**32 - 1:
        parser.error("--allow-uid must be a valid numeric UID")

    def stop(_signum, _frame):
        raise SystemExit(0)

    signal.signal(signal.SIGTERM, stop)
    os.umask(0o077)
    serve(args.socket, args.key, args.allow_uid, audit_only=args.audit_only)


if __name__ == "__main__":
    main()
