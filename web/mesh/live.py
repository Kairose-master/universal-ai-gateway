"""실행 중인 노드를 읽어 메모리 지도 상태 JSON을 만든다.

MESH_BUNDLE에서 뷰어 토큰과 노드 주소를 읽고, 1초마다 게이트웨이 ``/v1/state``와
공용 ``/v1/shared/read``를 호출한다. 단계는 감사 요약에 새로 나타난 기록 순서로 붙인다.
뷰어 토큰은 이 프로세스 안에만 둔다.
"""

from __future__ import annotations

import copy
import json
import os
import re
import stat
import sys
import threading
from pathlib import Path
from typing import Any, Callable

GENESIS = "sha256:" + ("0" * 64)
INTERVAL = 1.0
NODE_ORDER = ("private-A", "gateway", "shared", "private-B")
AUDIT_FIELDS = (
    "seq", "node", "run_id", "op", "actor", "decision", "reason_code", "key",
    "label", "content_hash", "peer_record_hash", "prev_hash",
)
_CONF = {"L1_TEAM", "L2_ACQUAINTANCE", "L3_PRIVATE"}
_INTEG = {"HIGH", "LOW"}
_OWNERS = ("owner-A", "owner-B")
_POLLER_OPS = {"state.read", "audit.read"}
_KEY_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
_HASH_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_REASON_RE = re.compile(r"^[a-z0-9_]{1,64}$")
_OP_RE = re.compile(r"^[a-z][a-z0-9._]{0,63}$")
_AUDIT_FILES = {
    "gateway": ("hub/gateway/audit.jsonl", "gateway/audit.jsonl"),
    "shared": ("hub/shared/audit.jsonl", "shared/audit.jsonl"),
    "private-A": ("machine-A/private-A/audit.jsonl", "private-A/audit.jsonl"),
    "private-B": ("machine-B/private-B/audit.jsonl", "private-B/audit.jsonl"),
}
_OP_KO = {
    "private.write": "개인 메모리 쓰기",
    "private.read": "개인 메모리 읽기",
    "declassify.request": "기밀 해제 요청",
    "declassify.commit": "기밀 해제 승인",
    "memory.write": "공용 쓰기",
    "taint.report": "오염도 보고",
    "declassify": "기밀 해제",
    "shared.commit": "공용 커밋",
    "shared.read": "공용 읽기",
}
_DEC_KO = {"allow": "허용", "deny": "거부", "pending": "대기"}
_KIND = {
    "private.write": "write",
    "private.read": "read",
    "declassify.request": "declassify",
    "declassify.commit": "declassify",
    "memory.write": "write",
    "taint.report": "read",
    "declassify": "declassify",
    "shared.commit": "commit",
    "shared.read": "read",
}

Transport = Callable[[str, str, str, dict[str, Any] | None], tuple[int, dict[str, Any]]]

_poller: "LivePoller | None" = None
_guard = threading.Lock()


def _mesh():
    repo = Path(__file__).resolve().parents[2]
    for entry in (repo / "gateway", repo):
        text = str(entry)
        if text not in sys.path:
            sys.path.insert(0, text)
    import mesh.common as common
    return common


def _read_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("bundle json")
    return data


def _viewer_token(secrets: dict[str, Any]) -> str | None:
    viewer = secrets.get("viewer")
    if isinstance(viewer, dict) and isinstance(viewer.get("token"), str) and viewer["token"]:
        return viewer["token"]
    return None


_SECRET_MAX_BYTES = 64 * 1024


def _secret_meta_ok(info: os.stat_result) -> bool:
    """일반 파일, 현재 사용자 소유, 그룹·기타 비트 0, 64KiB 이하."""
    mode = info.st_mode
    if stat.S_ISLNK(mode) or not stat.S_ISREG(mode):
        return False
    if info.st_uid != os.getuid():
        return False
    if mode & 0o077 != 0:
        return False
    return info.st_size <= _SECRET_MAX_BYTES


def _read_secret_bytes(path: Path) -> bytes:
    """O_NOFOLLOW로 연 뒤 fstat으로 같은 조건을 확인하고 64KiB까지 읽는다."""
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC
    try:
        fd = os.open(path, flags)
    except OSError:
        raise ValueError("viewer token file") from None
    try:
        if not _secret_meta_ok(os.fstat(fd)):
            raise ValueError("viewer token file")
        chunks: list[bytes] = []
        total = 0
        while total <= _SECRET_MAX_BYTES:
            block = os.read(fd, _SECRET_MAX_BYTES + 1 - total)
            if not block:
                break
            chunks.append(block)
            total += len(block)
        if total > _SECRET_MAX_BYTES:
            raise ValueError("viewer token file")
        return b"".join(chunks)
    finally:
        os.close(fd)


def _read_secrets(path: Path) -> dict[str, Any] | None:
    """lstat로 확인한 비밀 파일을 읽는다. 파일이 없으면 None이다. 메타데이터가 어긋나면 ValueError('viewer token file')이고, JSON 객체가 아니면 ValueError('bundle json')이다."""
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return None
    except OSError:
        raise ValueError("viewer token file") from None
    if not _secret_meta_ok(info):
        raise ValueError("viewer token file")
    try:
        data = json.loads(_read_secret_bytes(path).decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValueError("bundle json") from None
    if not isinstance(data, dict):
        raise ValueError("bundle json")
    return data


def resolve_bundle(path: Path) -> tuple[dict[str, Any], str, str | None]:
    """묶음에서 토폴로지, 뷰어 토큰, https CA 경로를 고른다."""
    path = Path(path)
    topo_path = path / "topology.json"
    if not topo_path.is_file() and (path / "viewer" / "topology.json").is_file():
        topo_path = path / "viewer" / "topology.json"
    topo = _read_json(topo_path)
    token = None
    for candidate in (path, path / "viewer", path.parent / "viewer"):
        secrets = _read_secrets(candidate / "secrets.json")
        if secrets is None:
            continue
        found = _viewer_token(secrets)
        secrets.clear()
        if found:
            token = found
            break
    if not token:
        raise ValueError("viewer token missing")
    nodes = topo.get("nodes")
    if not isinstance(nodes, dict) or "gateway" not in nodes or "shared" not in nodes:
        raise ValueError("bundle nodes")
    return topo, token, _cafile(path, topo)


def _cafile(bundle: Path, topo: dict[str, Any]) -> str | None:
    nodes = topo.get("nodes") or {}
    https = any(isinstance(info, dict) and info.get("scheme") == "https" for info in nodes.values())
    if not https:
        return None
    candidates = (
        bundle / "tls" / "ca.pem",
        bundle / "viewer" / "tls" / "ca.pem",
        bundle / "hub" / "tls" / "ca.pem",
        bundle.parent / "viewer" / "tls" / "ca.pem",
        bundle.parent / "hub" / "tls" / "ca.pem",
    )
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate.resolve())
    raise ValueError("tls ca missing")


def _label(raw: object) -> dict[str, str] | None:
    if not isinstance(raw, dict) or set(raw) != {"conf", "integ"}:
        return None
    conf, integ = raw.get("conf"), raw.get("integ")
    if conf not in _CONF or integ not in _INTEG:
        return None
    return {"conf": conf, "integ": integ}


def _actor(raw: object) -> str | None:
    if raw is None:
        return None
    if isinstance(raw, str) and _ID_RE.match(raw):
        return raw
    return None


def _taint(raw: object) -> dict[str, dict[str, str]]:
    if not isinstance(raw, dict):
        return {}
    out = {}
    for owner in _OWNERS:
        label = _label(raw.get(owner))
        if label:
            out[owner] = label
    return out


def _entry(raw: object) -> dict[str, Any] | None:
    if not isinstance(raw, dict):
        return None
    key, text = raw.get("key"), raw.get("text")
    if not isinstance(key, str) or not _KEY_RE.match(key) or not isinstance(text, str):
        return None
    item: dict[str, Any] = {"key": key, "text": text, "declassified_by": _actor(raw.get("declassified_by"))}
    label = _label(raw.get("label"))
    if label:
        item["label"] = label
    author = raw.get("author")
    if isinstance(author, str) and _ID_RE.match(author):
        item["author"] = author
    version = raw.get("version")
    if isinstance(version, int) and not isinstance(version, bool) and version >= 0:
        item["version"] = version
    prev = raw.get("prev_hash")
    if isinstance(prev, str) and _HASH_RE.match(prev):
        item["prev_hash"] = prev
    if raw.get("kind") in ("write", "declassify"):
        item["kind"] = raw["kind"]
    return item


def _project(raw: object, node_id: str) -> dict[str, Any] | None:
    if not isinstance(raw, dict) or any(name not in raw for name in AUDIT_FIELDS):
        return None
    seq = raw["seq"]
    if isinstance(seq, bool) or not isinstance(seq, int) or seq < 0 or raw["node"] != node_id:
        return None
    op, decision, reason = raw["op"], raw["decision"], raw["reason_code"]
    if not isinstance(op, str) or not _OP_RE.match(op):
        return None
    if decision not in _DEC_KO or not isinstance(reason, str) or not _REASON_RE.match(reason):
        return None
    actor = raw["actor"]
    if actor is not None and _actor(actor) is None:
        return None
    prev = raw["prev_hash"]
    if not isinstance(prev, str) or len(prev) > 80:
        return None
    run_id = raw["run_id"]
    if not isinstance(run_id, str) or not _ID_RE.match(run_id):
        return None
    label = raw["label"]
    if label is not None:
        label = _label(label)
        if label is None:
            return None
    hashed: dict[str, Any] = {}
    for name in ("key", "content_hash", "peer_record_hash"):
        value = raw[name]
        if value is not None and (not isinstance(value, str) or len(value) > 80):
            return None
        hashed[name] = value if isinstance(value, str) else None
    return {
        "seq": seq, "node": node_id, "run_id": run_id, "op": op, "actor": actor,
        "decision": decision, "reason_code": reason, "label": label, "prev_hash": prev, **hashed,
    }


def _poller_record(fields: dict[str, Any]) -> bool:
    return fields.get("actor") == "viewer" or fields.get("op") in _POLLER_OPS


def _machine(actor: str | None, origin: str, topo: dict[str, Any]) -> str:
    info = (topo.get("actors") or {}).get(actor or "")
    if isinstance(info, dict) and info.get("machine") in ("A", "B", "hub"):
        return info["machine"]
    for value in (actor, origin):
        if isinstance(value, str) and value.endswith("-A"):
            return "A"
        if isinstance(value, str) and value.endswith("-B"):
            return "B"
    return "hub"


def _route(node_id: str, fields: dict[str, Any]) -> tuple[str, str, str]:
    actor = fields.get("actor") or "anonymous"
    origin = actor if _actor(actor) else "anonymous"
    private = {"node-private-A": "private-A", "node-private-B": "private-B"}.get(actor or "")
    op = fields["op"]
    kind = _KIND.get(op, "read")
    if op in ("private.write", "private.read", "declassify.request"):
        return origin, node_id, kind
    if op in ("declassify.commit", "declassify"):
        return private or node_id, "shared", "declassify"
    if op == "memory.write":
        return origin, "gateway", "write"
    if op == "taint.report":
        return private or origin, "gateway", "read"
    if op in ("shared.commit", "shared.read"):
        source = "gateway" if op == "shared.commit" else origin
        return source, "shared", "commit" if op == "shared.commit" else "read"
    return origin, node_id, kind


def _step(fields: dict[str, Any], taint: dict[str, dict[str, str]], topo: dict[str, Any], number: int) -> dict[str, Any]:
    origin, dest, kind = _route(fields["node"], fields)
    actor = fields.get("actor") or "anonymous"
    step = {
        "step": number,
        "machine": _machine(fields.get("actor"), origin, topo),
        "actor": actor if _actor(actor) else "anonymous",
        "from": origin,
        "to": dest,
        "op": fields["op"],
        "kind": kind,
        "decision": fields["decision"],
        "reason_code": fields["reason_code"],
        "summary_ko": f"{_OP_KO.get(fields['op'], '요청')} {_DEC_KO[fields['decision']]}",
        "taint_after": copy.deepcopy(taint),
    }
    if fields.get("label"):
        step["label"] = copy.deepcopy(fields["label"])
    try:
        digest = _mesh().chain_hash(fields)
    except (TypeError, ValueError):
        digest = ""
    if isinstance(digest, str) and _HASH_RE.match(digest):
        step["node_record_hash"] = digest
    if fields["op"] in ("declassify", "declassify.commit") and fields["decision"] == "allow":
        owner = {"private-A": "owner-A", "private-B": "owner-B", "node-private-A": "owner-A",
                 "node-private-B": "owner-B"}.get(origin) or {"node-private-A": "owner-A",
                                                              "node-private-B": "owner-B"}.get(fields.get("actor") or "")
        if owner:
            step["declassified_by"] = owner
    return step


def _order_entries(entries: list[dict[str, Any]], commit_keys: list[str]) -> list[dict[str, Any]]:
    rank = {key: index for index, key in enumerate(commit_keys)}
    indexed = list(enumerate(entries))
    indexed.sort(key=lambda item: (rank.get(item[1]["key"], len(rank)), item[0]))
    return [item for _, item in indexed]


def _chain_stats(records: list[dict[str, Any]]) -> tuple[bool, int, str, int]:
    """(체인 정상, 병원 언급, 마지막 시연 기록 루트, 시연 기록 수)."""
    common = _mesh()
    prev = GENESIS
    hospital = 0
    ok = True
    last_real = ""
    real = 0
    for fields in records:
        hospital += json.dumps(fields, ensure_ascii=False, sort_keys=True).count("병원")
        try:
            digest = common.chain_hash(fields)
        except (TypeError, ValueError):
            ok = False
            continue
        if not isinstance(digest, str) or fields.get("prev_hash") != prev:
            ok = False
        prev = digest if isinstance(digest, str) else prev
        if not _poller_record(fields):
            last_real = digest if isinstance(digest, str) and _HASH_RE.match(digest) else last_real
            real += 1
    return ok, hospital, last_real or GENESIS, real


class _Accum:
    def __init__(self) -> None:
        self.run_id = ""
        self.seen: dict[str, int] = {}
        self.steps: list[dict[str, Any]] = []
        self.commit_keys: list[str] = []
        self.public: dict[str, Any] | None = None

    def reset(self, run_id: str) -> None:
        self.run_id = run_id
        self.seen.clear()
        self.steps.clear()
        self.commit_keys.clear()


def apply_observation(accum: _Accum, topo: dict[str, Any], observation: dict[str, Any]) -> dict[str, Any]:
    """감사 요약 한 차례를 상태 JSON에 반영한다. 시계는 쓰지 않는다."""
    gateway = observation.get("gateway_state") if isinstance(observation.get("gateway_state"), dict) else {}
    shared = observation.get("shared") if isinstance(observation.get("shared"), dict) else {}
    audits = observation.get("audits") if isinstance(observation.get("audits"), dict) else {}
    run_id = gateway.get("run_id") if isinstance(gateway.get("run_id"), str) and _ID_RE.match(gateway["run_id"]) else ""
    if not run_id:
        topo_run = topo.get("run_id")
        run_id = topo_run if isinstance(topo_run, str) and _ID_RE.match(topo_run) else "run"
    if accum.run_id and run_id != accum.run_id:
        accum.reset(run_id)
    accum.run_id = run_id
    taint = _taint(gateway.get("taint"))
    chains_ok = True
    hospital_audit = 0
    stats: dict[str, dict[str, Any]] = {}
    for node_id in NODE_ORDER:
        raw_records = audits.get(node_id)
        if not isinstance(raw_records, list):
            continue
        projected = []
        for raw in raw_records:
            fields = _project(raw, node_id)
            if fields is not None:
                projected.append(fields)
        projected.sort(key=lambda item: item["seq"])
        ok, hospital, root, count = _chain_stats(projected)
        chains_ok = chains_ok and ok and len(projected) == len(raw_records)
        hospital_audit += hospital
        stats[node_id] = {"root": root, "count": count}
        seen = accum.seen.get(node_id, -1)
        for fields in projected:
            if fields["seq"] <= seen:
                continue
            seen = fields["seq"]
            if _poller_record(fields):
                continue
            accum.steps.append(_step(fields, taint, topo, len(accum.steps) + 1))
            key = fields.get("key")
            if fields["decision"] == "allow" and fields["op"] in ("shared.commit", "declassify", "declassify.commit") \
                    and isinstance(key, str) and _KEY_RE.match(key) and key not in accum.commit_keys:
                accum.commit_keys.append(key)
        accum.seen[node_id] = seen
    entries = []
    raw_entries = shared.get("entries")
    if isinstance(raw_entries, list):
        for raw in raw_entries:
            item = _entry(raw)
            if item:
                entries.append(item)
    entries = _order_entries(entries, accum.commit_keys)
    hospital_shared = sum(item["text"].count("병원") for item in entries)
    proposal = any(item["key"] == "meeting-proposal" for item in entries)
    reply = any(item["key"] == "reply-tue-1500" for item in entries)
    checks: dict[str, Any] = {
        "hospital_in_shared": hospital_shared,
        "hospital_in_audit": hospital_audit,
        "chains_ok": chains_ok,
        "meeting_confirmed": proposal and reply,
    }
    private_b = stats.get("private-B")
    if private_b is not None:
        checks["private_b_records_nonzero"] = private_b["count"] > 0
    seed = topo.get("seed")
    document = {
        "run_id": run_id,
        "seed": seed if isinstance(seed, int) and not isinstance(seed, bool) else 0,
        "nodes": _nodes(topo, stats),
        "taint": taint,
        "steps": copy.deepcopy(accum.steps),
        "shared_entries": entries,
        "checks": checks,
    }
    return document


def _nodes(topo: dict[str, Any], stats: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    info = topo.get("nodes") if isinstance(topo.get("nodes"), dict) else {}
    nodes = []
    for node_id in NODE_ORDER:
        meta = info.get(node_id) if isinstance(info.get(node_id), dict) else {}
        if node_id not in info and node_id not in stats:
            continue
        kind = meta.get("kind") if meta.get("kind") in ("private", "gateway", "shared") else {
            "private-A": "private", "private-B": "private", "gateway": "gateway", "shared": "shared",
        }[node_id]
        machine = meta.get("machine") if meta.get("machine") in ("A", "B", "hub") else {
            "private-A": "A", "private-B": "B",
        }.get(node_id, "hub")
        owner = meta.get("owner") if meta.get("owner") in _OWNERS else None
        stat = stats.get(node_id)
        nodes.append({
            "id": node_id,
            "kind": kind,
            "machine": machine,
            "owner": owner,
            "label": {"private": "L3_PRIVATE", "shared": "L1_TEAM"}.get(kind),
            "audit_root": stat["root"] if stat else None,
            "records": stat["count"] if stat else None,
            "audit_known": stat is not None,
        })
    return nodes


def _dumps(document: dict[str, Any]) -> bytes:
    return json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


class LivePoller:
    """1초 간격으로 노드를 읽고 최신 상태 JSON을 보관한다."""

    def __init__(self, bundle: Path, *, interval: float = INTERVAL,
                 clock: Callable[[], float] | None = None,
                 sleep: Callable[[float], None] | None = None,
                 transport: Transport | None = None):
        import time
        self.bundle = Path(bundle).resolve()
        self.interval = interval
        self._clock = clock or time.monotonic
        self._stop = threading.Event()
        self._sleep = sleep or self._stop.wait
        self._topo, self._token, self._ca = resolve_bundle(self.bundle)
        self._transport = transport or self._http
        self._lock = threading.Lock()
        self._poll_lock = threading.Lock()
        self._states: dict[str, dict[str, Any]] = {}
        self._audits: dict[str, list[Any]] = {}
        self._failures: dict[str, int] = {}
        self._last_steps: dict[str, int] = {}
        self._accum = _Accum()
        self._latest_ok = False
        self._thread: threading.Thread | None = None
        self._etags: dict[tuple[str, str, str], str] = {}
        self._payloads: dict[tuple[str, str, str], dict[str, Any]] = {}

    def _http(self, node: str, method: str, path: str, body: dict[str, Any] | None) -> tuple[int, dict[str, Any]]:
        common = _mesh()
        scheme, host, port = common.node_url(self._topo, node)
        ctx = None
        if scheme == "https":
            ca = self._ca or os.environ.get("MESH_TLS_CA")
            if not ca:
                raise OSError("mesh TLS requires the run CA; system trust store is disabled")
            ctx = common.tls_client_context(ca)
        conn = common.open_http(scheme, host, port, 2.0, ctx)
        headers = {"Content-Type": "application/json"}
        if self._token is not None:
            headers["Authorization"] = f"Bearer {self._token}"
        key = (node, method, path)
        etag = self._etags.get(key)
        if etag:
            headers["If-None-Match"] = etag
        data = None if body is None else common.dumps(body)
        try:
            conn.request(method, path, body=data, headers=headers)
            resp = conn.getresponse()
            payload = resp.read()
            status = resp.status
            response_etag = resp.headers.get("ETag")
            if status == 304:
                cached = self._payloads.get(key)
                if cached is None:
                    raise OSError("node read failed")
                return 200, copy.deepcopy(cached)
            try:
                parsed = json.loads(payload.decode("utf-8")) if payload else {}
            except ValueError:
                parsed = {}
            if not isinstance(parsed, dict):
                parsed = {}
            if status == 200 and response_etag:
                self._etags[key] = response_etag
                self._payloads[key] = copy.deepcopy(parsed)
            elif status == 200:
                self._etags.pop(key, None)
                self._payloads.pop(key, None)
            return status, parsed
        finally:
            conn.close()

    def _audit_file(self, node_id: str) -> Path | None:
        roots = (self.bundle, self.bundle.parent)
        for root in roots:
            base = root.resolve()
            for rel in _AUDIT_FILES[node_id]:
                candidate = (root / rel).resolve()
                if candidate.is_file() and candidate.is_relative_to(base):
                    return candidate
        return None

    def _file_records(self, node_id: str) -> list[dict[str, Any]] | None:
        path = self._audit_file(node_id)
        if path is None:
            return None
        try:
            return _mesh().load_records(path)
        except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError):
            return None

    def _call_node(self, node: str, method: str, path: str, body: dict[str, Any] | None) -> dict[str, Any]:
        try:
            status, payload = self._transport(node, method, path, body)
        except OSError:
            raise
        except Exception as exc:
            raise OSError(type(exc).__name__) from None
        if status != 200 or not isinstance(payload, dict):
            raise OSError("node read failed")
        return payload

    def _gather(self) -> tuple[set[str], set[str]]:
        failed: set[str] = set()
        succeeded: set[str] = set()
        for node_id in NODE_ORDER:
            records = self._file_records(node_id)
            if records is None and node_id in ("gateway", "shared"):
                try:
                    payload = self._call_node(node_id, "GET", "/v1/audit", None)
                except OSError:
                    payload = {}
                raw = payload.get("records")
                if isinstance(raw, list):
                    records = raw
                else:
                    failed.add(node_id)
            if records is not None:
                self._audits[node_id] = records
                succeeded.add(node_id)
            elif node_id in self._audits:
                failed.add(node_id)

        for node_id, method, path, body in (
            ("gateway", "GET", "/v1/state", None),
            ("shared", "POST", "/v1/shared/read", {}),
        ):
            try:
                self._states[node_id] = self._call_node(node_id, method, path, body)
            except OSError:
                failed.add(node_id)
            else:
                succeeded.add(node_id)
        return failed, succeeded - failed

    def poll_once(self) -> dict[str, Any]:
        with self._poll_lock:
            failed, succeeded = self._gather()
            for node_id in failed:
                self._failures[node_id] = self._failures.get(node_id, 0) + 1
            for node_id in succeeded:
                self._failures.pop(node_id, None)
            with self._lock:
                if len(self._states) < 2:
                    return {"error": "live unavailable"}
                observation = {
                    "gateway_state": self._states["gateway"],
                    "shared": self._states["shared"],
                    "audits": self._audits,
                }
                document = apply_observation(self._accum, self._topo, observation)
                for node_id in succeeded:
                    self._last_steps[node_id] = len(document["steps"])
                document["stale_nodes"] = [
                    {"node": node_id, "failures": self._failures[node_id],
                     "last_step": self._last_steps.get(node_id)}
                    for node_id in NODE_ORDER if node_id in self._failures
                ]
                self._accum.public = document
                self._latest_ok = True
                return copy.deepcopy(document)

    def _mark_down(self) -> None:
        with self._lock:
            self._latest_ok = False

    def _remain(self, started: float) -> float:
        elapsed = self._clock() - started
        if elapsed < 0:
            elapsed = 0.0
        return max(0.0, self.interval - elapsed)

    def _loop(self) -> None:
        while not self._stop.is_set():
            started = self._clock()
            try:
                self.poll_once()
            except Exception as exc:
                print(f"live poll failed: {type(exc).__name__}", flush=True)
                self._mark_down()
            if self._stop.is_set():
                break
            self._sleep(self._remain(started))

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, name="mesh-live", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=2)

    def alive(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def http_pair(self) -> tuple[int, bytes]:
        with self._lock:
            if not self._latest_ok or self._accum.public is None:
                return 503, _dumps({"error": "live unavailable"})
            return 200, _dumps(self._accum.public)


def ensure_started(path: Path) -> LivePoller:
    global _poller
    resolved = Path(path).resolve()
    with _guard:
        if _poller is not None and _poller.bundle == resolved and _poller.alive():
            return _poller
        if _poller is not None:
            _poller.stop()
        _poller = LivePoller(resolved)
        _poller.start()
        return _poller


def shutdown() -> None:
    global _poller
    with _guard:
        if _poller is not None:
            _poller.stop()
            _poller = None


def http_response() -> tuple[int, bytes]:
    raw = os.environ.get("MESH_BUNDLE", "").strip()
    if not raw or not Path(raw).is_dir():
        return 404, _dumps({"error": "not found"})
    try:
        poller = ensure_started(Path(raw))
    except (OSError, ValueError, KeyError, json.JSONDecodeError):
        return 404, _dumps({"error": "not found"})
    return poller.http_pair()
