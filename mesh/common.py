"""mesh 노드 공용 도구: JCS 해시, 감사 체인, Ed25519, 토큰 표, JSON HTTP 기반."""

from __future__ import annotations

import base64
import hashlib
import hmac
import http.client
import ipaddress
import json
import os
import re
import socket
import ssl
import struct
import sys
import threading
import urllib.parse
from collections.abc import Callable, Mapping
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from gateway.jcs import dumps
from gateway.labels import Label
from gateway.types import AUDIT_PREFIX, GENESIS_PREV, ConfLevel, IntegLevel

MAX_BODY = 64 * 1024
AUDIT_FIELDS = (
    "seq", "node", "run_id", "op", "actor", "decision", "reason_code", "key",
    "label", "content_hash", "peer_record_hash", "prev_hash",
)
DECISIONS = ("allow", "deny", "pending")
NODE_IDS = ("gateway", "shared", "private-A", "private-B")
OWNERS = ("owner-A", "owner-B")
KEY_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")

L1 = Label(ConfLevel.L1_TEAM, IntegLevel.HIGH)
L3 = Label(ConfLevel.L3_PRIVATE, IntegLevel.HIGH)

# 기밀 해제 규칙. mesh/rules/<이름>.py 를 import 시점에 모아 읽기 전용 RULES로 둔다.
# 문구표는 슬롯 → (가능·수락 문구, 불가·거절 문구). 슬롯 시간창은 (day, 이름, start, end).
from mesh.rules import RULES
from mesh.rules.meeting_reply import RULE_ID as REPLY_RULE_ID
from mesh.rules.slot_availability import RULE_ID

PHRASES = RULES[RULE_ID]["phrases"]
SLOTS = RULES[RULE_ID]["slots"]
REPLY_PHRASES = RULES[REPLY_RULE_ID]["phrases"]
REPLY_SLOTS = RULES[REPLY_RULE_ID]["slots"]


def get_rule(rule_id: object) -> Mapping[str, Any]:
    """규칙 표 항목. 모르는 규칙이면 ValueError("unknown_rule")."""
    if not isinstance(rule_id, str) or rule_id not in RULES:
        raise ValueError("unknown_rule")
    return RULES[rule_id]


def check_slot(rule_id: object, slot: object) -> Mapping[str, Any]:
    """규칙과 그 규칙의 슬롯인지 확인한다. 틀리면 ValueError(unknown_rule|unknown_slot)."""
    rule = get_rule(rule_id)
    if not isinstance(slot, str) or slot not in rule["phrases"]:
        raise ValueError("unknown_slot")
    return rule


def rule_key(rule_id: str, slot: str) -> str:
    """기밀 해제 결과가 들어갈 공용 키."""
    return f"{get_rule(rule_id)['key_prefix']}{slot}"

def sha256_hex(data: bytes) -> str:
    return AUDIT_PREFIX + hashlib.sha256(data).hexdigest()


def content_hash(obj: object) -> str:
    return sha256_hex(dumps(obj))


def text_hash(text: str) -> str:
    return sha256_hex(text.encode("utf-8"))


def label_dict(label: Label) -> dict[str, str]:
    return label.as_dict()


def parse_label(obj: object) -> Label:
    if not isinstance(obj, Mapping) or set(obj) != {"conf", "integ"}:
        raise ValueError("label must be {conf, integ}")
    return Label(ConfLevel(obj["conf"]), IntegLevel(obj["integ"]))


def proposal_hash(proposal: Mapping[str, Any]) -> str:
    fields = {k: proposal[k] for k in ("rule_id", "slot", "output_text", "owner", "node", "run_id", "seq")}
    return content_hash(fields)


def approval_payload(proposal: Mapping[str, Any]) -> dict[str, str]:
    return {
        "kind": "declassify", "owner": proposal["owner"], "proposal_hash": proposal["proposal_hash"],
        "rule_id": proposal["rule_id"], "output_hash": text_hash(proposal["output_text"]),
    }


def check_proposal(proposal: object) -> dict[str, Any]:
    """제안 모양·규칙·문구표·해시를 검사한다. 틀리면 ValueError(reason_code)."""
    names = {"rule_id", "slot", "output_text", "owner", "node", "run_id", "seq", "proposal_hash"}
    if not isinstance(proposal, Mapping) or set(proposal) != names:
        raise ValueError("bad_request")
    rule = check_slot(proposal["rule_id"], proposal["slot"])
    if proposal["output_text"] not in rule["phrases"][proposal["slot"]]:
        raise ValueError("bad_output")
    if type(proposal["seq"]) is not int or proposal_hash(proposal) != proposal["proposal_hash"]:
        raise ValueError("proposal_mismatch")
    return dict(proposal)


# ---- Ed25519 ----

def new_keypair() -> tuple[str, str]:
    key = Ed25519PrivateKey.generate()
    priv = key.private_bytes_raw().hex()
    pub = key.public_key().public_bytes_raw().hex()
    return priv, pub


def sign(priv_hex: str, obj: object) -> str:
    key = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(priv_hex))
    return base64.urlsafe_b64encode(key.sign(dumps(obj))).decode("ascii")


def verify(pub_hex: str, obj: object, sig: object) -> bool:
    if not isinstance(sig, str) or not isinstance(pub_hex, str):
        return False
    try:
        raw = base64.urlsafe_b64decode(sig.encode("ascii"))
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(pub_hex)).verify(raw, dumps(obj))
        return True
    except (InvalidSignature, ValueError, TypeError, UnicodeError):
        return False


# ---- 토큰 ----

def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class TokenTable:
    """토큰 SHA-256 다이제스트표. 토큰 값은 갖지 않는다."""

    def __init__(self, digests: Mapping[str, str]):
        self._digests = dict(digests)

    @classmethod
    def from_topology(cls, topo: Mapping[str, Any]) -> TokenTable:
        return cls({actor: info["token_sha256"] for actor, info in topo["actors"].items()})

    def resolve(self, header: str | None) -> tuple[str | None, str]:
        """(행위자, reason). 헤더 없음 → (None, no_token), 모르는 토큰 → (None, bad_token)."""
        if not header:
            return None, "no_token"
        scheme, _, value = header.partition(" ")
        if scheme != "Bearer" or not value.strip():
            return None, "bad_token"
        digest = token_digest(value.strip())
        found = None
        for actor, expected in self._digests.items():
            if hmac.compare_digest(digest, expected):
                found = actor
        return (found, "ok") if found else (None, "bad_token")


# ---- 감사 체인 ----

def chain_hash(fields: Mapping[str, Any]) -> str:
    """gateway/audit.py chain_hash와 같은 공식: "sha256:"+SHA-256(JCS(fields))."""
    return sha256_hex(dumps(dict(fields)))


def check_record(fields: Mapping[str, Any]) -> None:
    if tuple(sorted(fields)) != tuple(sorted(AUDIT_FIELDS)):
        raise ValueError("audit fields mismatch")
    if fields["decision"] not in DECISIONS:
        raise ValueError("bad decision")
    if fields["label"] is not None:
        parse_label(fields["label"])


class AuditChain:
    """노드 하나의 해시 체인. JSONL 한 줄 = JCS({"fields", "record_hash"})."""

    def __init__(self, node: str, run_id: str, path: Path | None = None):
        self.node, self.run_id, self.path = node, run_id, path
        self._records: list[dict[str, Any]] = []
        self._hashes: list[str] = []
        self._lock = threading.Lock()
        if path is not None and path.exists():
            records = load_records(path)
            verify_chain(records, node=node)
            if any(r["run_id"] != run_id for r in records):
                raise ValueError("audit run_id mismatch")
            self._records = records
            self._hashes = [chain_hash(r) for r in records]

    @property
    def root(self) -> str:
        return self._hashes[-1] if self._hashes else GENESIS_PREV

    def records(self) -> list[dict[str, Any]]:
        return [dict(r) for r in self._records]

    def append(self, *, op: str, actor: str | None, decision: str, reason_code: str,
               key: str | None = None, label: Label | None = None, content_hash: str | None = None,
               peer_record_hash: str | None = None) -> str:
        with self._lock:
            fields = {
                "seq": len(self._records), "node": self.node, "run_id": self.run_id, "op": op,
                "actor": actor, "decision": decision, "reason_code": reason_code, "key": key,
                "label": label.as_dict() if label is not None else None,
                "content_hash": content_hash, "peer_record_hash": peer_record_hash,
                "prev_hash": self.root,
            }
            check_record(fields)
            digest = chain_hash(fields)
            if self.path is not None:
                line = dumps({"fields": fields, "record_hash": digest}) + b"\n"
                fd = os.open(self.path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
                try:
                    os.write(fd, line)
                    os.fsync(fd)
                finally:
                    os.close(fd)
            self._records.append(fields)
            self._hashes.append(digest)
            return digest


def load_records(path: Path) -> list[dict[str, Any]]:
    records = []
    for raw in path.read_bytes().splitlines():
        if not raw.strip():
            continue
        obj = json.loads(raw.decode("utf-8"))
        fields = obj["fields"]
        if chain_hash(fields) != obj["record_hash"]:
            raise ValueError(f"record_hash mismatch at seq {fields.get('seq')}")
        records.append(fields)
    return records


def verify_chain(records: list[Mapping[str, Any]], node: str | None = None) -> str:
    prev = GENESIS_PREV
    for i, rec in enumerate(records):
        check_record(rec)
        if rec["seq"] != i:
            raise ValueError(f"seq gap at {i}")
        if node is not None and rec["node"] != node:
            raise ValueError(f"node mismatch at seq {i}")
        if rec["prev_hash"] != prev:
            raise ValueError(f"prev_hash mismatch at seq {i}")
        prev = chain_hash(rec)
    return prev


# ---- 파일 ----

def write_private_json(path: Path, obj: object) -> None:
    """0600으로 원자적 쓰기."""
    tmp = path.with_name(path.name + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as fh:
        fh.write(json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=1).encode("utf-8"))
        fh.flush()
        os.fsync(fh.fileno())
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)


def read_json(path: Path) -> Any:
    return json.loads(Path(path).read_text("utf-8"))


def load_bundle(bundle: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    bundle = Path(bundle)
    topo = read_json(bundle / "topology.json")
    secrets_path = bundle / "secrets.json"
    secrets = read_json(secrets_path) if secrets_path.exists() else {}
    return topo, secrets


# ---- HTTP 클라이언트 ----

def node_url(topo: Mapping[str, Any], node: str) -> tuple[str, str, int]:
    info = topo["nodes"][node]
    return info.get("scheme", "http"), info["host"], int(info["port"])


def tls_client_context(cafile: str) -> ssl.SSLContext:
    """이 실행의 CA만 신뢰한다. 시스템 신뢰 저장소는 읽지 않는다."""
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.check_hostname = True
    ctx.verify_mode = ssl.CERT_REQUIRED
    ctx.load_verify_locations(cafile=cafile)
    return ctx


def _proxy_bypass(host: str) -> bool:
    raw = os.environ.get("NO_PROXY") or os.environ.get("no_proxy") or ""
    host_l = host.lower().rstrip(".")
    for item in raw.split(","):
        item = item.strip().lower().rstrip(".")
        if not item:
            continue
        if item == "*" or host_l == item or host_l.endswith("." + item):
            return True
    return False


def socks5_proxy_for(host: str) -> tuple[str, int] | None:
    """ALL_PROXY가 socks5:// 또는 socks5h://일 때만. 목적지 이름은 여기서 풀지 않는다."""
    if _proxy_bypass(host):
        return None
    raw = os.environ.get("ALL_PROXY") or os.environ.get("all_proxy") or ""
    if not raw:
        return None
    parsed = urllib.parse.urlparse(raw)
    if parsed.scheme not in ("socks5", "socks5h") or not parsed.hostname:
        return None
    return parsed.hostname, parsed.port or 1080


def _recv_exact(sock: socket.socket, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise OSError("socks5 connection closed")
        buf += chunk
    return bytes(buf)


def _socks5_connect(proxy: tuple[str, int], host: str, port: int, timeout: float | None) -> socket.socket:
    """RFC 1928 CONNECT, 인증 없음. DNS 이름은 ATYP 0x03으로 프록시에 넘긴다."""
    sock = socket.create_connection(proxy, timeout)
    try:
        sock.sendall(b"\x05\x01\x00")
        if _recv_exact(sock, 2) != b"\x05\x00":
            raise OSError("socks5 auth refused")
        try:
            ip = ipaddress.ip_address(host)
        except ValueError:
            raw = host.encode("idna")
            if not raw or len(raw) > 255:
                raise OSError("socks5 bad host")
            addr = b"\x03" + bytes([len(raw)]) + raw
        else:
            addr = (b"\x01" if ip.version == 4 else b"\x04") + ip.packed
        sock.sendall(b"\x05\x01\x00" + addr + struct.pack("!H", port))
        reply = _recv_exact(sock, 4)
        if reply[0] != 5 or reply[1] != 0:
            raise OSError("socks5 connect failed")
        atyp = reply[3]
        if atyp == 1:
            _recv_exact(sock, 6)
        elif atyp == 4:
            _recv_exact(sock, 18)
        elif atyp == 3:
            n = _recv_exact(sock, 1)[0]
            _recv_exact(sock, n + 2)
        else:
            raise OSError("socks5 connect failed")
        return sock
    except Exception:
        sock.close()
        raise


class _SocksHTTPConnection(http.client.HTTPConnection):
    def __init__(self, host: str, port: int, timeout: float, proxy: tuple[str, int]):
        super().__init__(host, port, timeout=timeout)
        self._proxy = proxy

    def connect(self) -> None:
        self.sock = _socks5_connect(self._proxy, self.host, self.port, self.timeout)
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)


class _SocksHTTPSConnection(http.client.HTTPSConnection):
    def __init__(self, host: str, port: int, timeout: float, context: ssl.SSLContext,
                 proxy: tuple[str, int]):
        super().__init__(host, port, timeout=timeout, context=context)
        self._proxy = proxy

    def connect(self) -> None:
        raw = _socks5_connect(self._proxy, self.host, self.port, self.timeout)
        try:
            raw.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            self.sock = self._context.wrap_socket(raw, server_hostname=self.host)
        except Exception:
            raw.close()
            raise


def open_http(scheme: str, host: str, port: int, timeout: float,
              context: ssl.SSLContext | None = None) -> http.client.HTTPConnection:
    """직접 연결. ALL_PROXY가 SOCKS5면 CONNECT 뒤에 같은 호스트 이름으로 TLS를 감싼다."""
    proxy = socks5_proxy_for(host)
    if scheme == "https":
        if context is None:
            raise OSError("mesh TLS requires the run CA; system trust store is disabled")
        if proxy is not None:
            return _SocksHTTPSConnection(host, port, timeout, context, proxy)
        return http.client.HTTPSConnection(host, port, timeout=timeout, context=context)
    if scheme != "http":
        raise OSError("mesh client refused unknown scheme")
    if proxy is not None:
        return _SocksHTTPConnection(host, port, timeout, proxy)
    return http.client.HTTPConnection(host, port, timeout=timeout)


def call(topo: Mapping[str, Any], node: str, method: str, path: str, body: object = None,
         token: str | None = None, *, raw: bytes | None = None, timeout: float = 10.0,
         cafile: str | None = None) -> tuple[int, dict[str, Any]]:
    """JSON 요청 하나. 연결 실패는 OSError로 올린다."""
    scheme, host, port = node_url(topo, node)
    ctx = None
    if scheme == "https":
        ca = cafile or os.environ.get("MESH_TLS_CA")
        if not ca:
            raise OSError("mesh TLS requires the run CA; system trust store is disabled")
        ctx = tls_client_context(ca)
    conn = open_http(scheme, host, port, timeout, ctx)
    headers = {"Content-Type": "application/json"}
    if token is not None:
        headers["Authorization"] = f"Bearer {token}"
    data = raw if raw is not None else (None if body is None else dumps(body))
    try:
        conn.request(method, path, body=data, headers=headers)
        resp = conn.getresponse()
        payload = resp.read()
        try:
            parsed = json.loads(payload.decode("utf-8")) if payload else {}
        except ValueError:
            parsed = {}
        return resp.status, parsed if isinstance(parsed, dict) else {}
    finally:
        conn.close()


# ---- HTTP 서버 ----

class Denied(Exception):
    def __init__(self, status: int, reason: str):
        super().__init__(reason)
        self.status, self.reason = status, reason


def is_loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def check_bind(host: str, tls_cert: str | None, tls_key: str | None) -> None:
    if not is_loopback(host) and not (tls_cert and tls_key):
        raise SystemExit("refused: non-loopback bind requires --tls-cert and --tls-key")


Route = Callable[["Request"], tuple[int, dict[str, Any]]]


class Request:
    def __init__(self, actor: str | None, auth_reason: str, body: dict[str, Any], op: str):
        self.actor, self.auth_reason, self.body, self.op = actor, auth_reason, body, op


class MeshNode:
    """노드 공통: 라우팅, 토큰 판정, 본문 검사, 직렬 처리, 사전 거부 감사. 본문은 잠금 밖에서 읽는다."""

    node_id = "node"

    def __init__(self, topo: Mapping[str, Any], data_dir: Path):
        self.topo = dict(topo)
        self.run_id = topo["run_id"]
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        os.chmod(self.data_dir, 0o700)
        self.tokens = TokenTable.from_topology(topo)
        self.audit = AuditChain(self.node_id, self.run_id, self.data_dir / "audit.jsonl")
        self.lock = threading.Lock()
        self.cafile: str | None = None
        # (method, path) -> (op, handler)
        self.routes: dict[tuple[str, str], tuple[str, Route]] = {}

    def owner_of(self, actor: str | None) -> str | None:
        info = self.topo["actors"].get(actor or "")
        return info.get("owner") if info else None

    def authorize(self, req: Request) -> None:
        """기본: 토큰이 있어야 한다. 노드별 라우트가 행위자를 더 좁힌다."""
        if req.actor is None:
            raise Denied(401, req.auth_reason)

    def deny(self, req: Request, status: int, reason: str, **audit: Any) -> tuple[int, dict[str, Any]]:
        h = self.audit.append(op=req.op, actor=req.actor, decision="deny", reason_code=reason, **audit)
        return status, {"decision": "deny", "reason_code": reason, "record_hash": h}

    def dispatch(self, method: str, path: str, auth_header: str | None,
                 read_body: Callable[[], bytes | None], length: int) -> tuple[int, dict[str, Any]]:
        if method == "GET" and path == "/healthz":
            return 200, {"ok": True, "node": self.node_id}
        # 본문은 잠금 밖에서 읽는다. 느린 연결이 직렬 처리 잠금을 쥐고 다른 요청을 막지 못하게 한다.
        too_large = length > MAX_BODY
        raw: bytes | None = b""
        read_fail = False
        if not too_large:
            try:
                raw = read_body()
            except (TimeoutError, OSError, ConnectionError):
                raw = None
                read_fail = True
        with self.lock:
            actor, auth_reason = self.tokens.resolve(auth_header)
            route = self.routes.get((method, path))
            op = route[0] if route else "unknown"
            req = Request(actor, auth_reason, {}, op)
            try:
                self.authorize(req)
                if route is None:
                    raise Denied(404, "not_found")
                if too_large:
                    raise Denied(413, "too_large")
                if read_fail:
                    raise Denied(400, "bad_request")
                if method == "POST":
                    try:
                        body = json.loads((raw or b"").decode("utf-8"))
                    except (ValueError, UnicodeDecodeError, RecursionError):
                        raise Denied(400, "bad_json") from None
                    if not isinstance(body, dict):
                        raise Denied(400, "bad_json")
                    req.body = body
                return route[1](req)
            except Denied as exc:
                return self.deny(req, exc.status, exc.reason)
            except Exception:  # noqa: BLE001 - 내부 정보는 응답에 싣지 않는다
                return self.deny(req, 500, "internal_error")

    def make_server(self, host: str, port: int, tls_cert: str | None = None,
                    tls_key: str | None = None) -> ThreadingHTTPServer:
        check_bind(host, tls_cert, tls_key)
        node = self

        class Handler(BaseHTTPRequestHandler):
            server_version = "mesh"
            sys_version = ""
            protocol_version = "HTTP/1.1"
            timeout = 2.0  # 소켓 읽기 대기 상한: 본문을 덜 보내는 연결이 직렬 처리 잠금을 오래 쥐지 못하게 한다

            def _handle(self, method: str) -> None:
                try:
                    length = int(self.headers.get("Content-Length") or 0)
                except ValueError:
                    length = MAX_BODY + 1
                length = max(length, 0)

                def read_body() -> bytes | None:
                    return self.rfile.read(length) if length else b""

                status, payload = node.dispatch(method, self.path.split("?", 1)[0],
                                                self.headers.get("Authorization"), read_body, length)
                data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(data)
                self.close_connection = True

            def do_GET(self) -> None:  # noqa: N802
                self._handle("GET")

            def do_POST(self) -> None:  # noqa: N802
                self._handle("POST")

            def log_message(self, fmt: str, *args: Any) -> None:
                # 경로·상태만 남긴다(본문·헤더 없음).
                sys.stderr.write(f"{node.node_id} {self.command} {self.path.split('?', 1)[0]} {args[1] if len(args) > 1 else ''}\n")

        server = ThreadingHTTPServer((host, port), Handler)
        server.daemon_threads = True
        if tls_cert and tls_key:
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.minimum_version = ssl.TLSVersion.TLSv1_2
            ctx.load_cert_chain(tls_cert, tls_key)
            server.socket = ctx.wrap_socket(server.socket, server_side=True)
        return server


def require_str(body: Mapping[str, Any], name: str, max_len: int = 2000) -> str:
    value = body.get(name)
    if not isinstance(value, str) or not value or len(value) > max_len:
        raise Denied(400, "bad_request")
    return value


def require_key(body: Mapping[str, Any], name: str = "key") -> str:
    value = body.get(name)
    if not isinstance(value, str) or not KEY_RE.match(value):
        raise Denied(400, "bad_request")
    return value
