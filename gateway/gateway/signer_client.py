"""Client transport for the P19 Unix signing socket."""

import socket
import time

from .jcs import dumps, loads_line

MAX_FRAME = 2 * 1024 * 1024
TIMEOUT = 5


def read_frame(conn: socket.socket) -> bytes:
    deadline = time.monotonic() + TIMEOUT
    frame = bytearray()
    while len(frame) < MAX_FRAME:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("signer frame deadline exceeded")
        conn.settimeout(remaining)
        chunk = conn.recv(min(65536, MAX_FRAME - len(frame)))
        if time.monotonic() >= deadline:
            raise TimeoutError("signer frame deadline exceeded")
        if not chunk:
            break
        line, newline, _ = chunk.partition(b"\n")
        frame.extend(line)
        if newline:
            frame.extend(newline)
            break
    if not frame.endswith(b"\n"):
        raise ValueError("invalid signer frame")
    return bytes(frame)


def request_signature(path: str, request: dict) -> dict:
    frame = dumps(request) + b"\n"
    if len(frame) > MAX_FRAME:
        raise ValueError("signer request too large")
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
        conn.settimeout(TIMEOUT)
        conn.connect(path)
        conn.sendall(frame)
        reply = loads_line(read_frame(conn))
    if reply.keys() != {"result"} or not isinstance(reply["result"], dict):
        raise ValueError("signer rejected request")
    return reply["result"]
