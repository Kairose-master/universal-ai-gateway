"""세 컴퓨터 단계 진행기. 표준 라이브러리와 mesh 클라이언트만 쓴다.

python -m mesh.conductor hub --out DIR --port 9190
python -m mesh.conductor node --role a|b --hub http://HOST:9190 --home DIR

묶음 암호는 HKDF-SHA256(TS_AUTHKEY, info="kmesh-bundle-v1")의 hex다.
프로세스 안에서만 만들고, 파일·로그·명령줄에 쓰지 않는다. openssl에는 -pass fd로 넘긴다.
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import http.server
import json
import os
import shutil
import signal
import stat
import subprocess
import sys
import tarfile
import threading
import time
import urllib.parse
from io import BytesIO
from pathlib import Path, PurePosixPath
from typing import Any

from .common import open_http, write_private_json

REPO = Path(__file__).resolve().parent.parent
ROLE_STEPS: dict[str, tuple[int, ...]] = {
    "a": (1, 2, 3, 4, 5, 17, 18),
    "b": (6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16),
}
BUNDLE_TOPS = {"a": ("machine-A", "owner-A"), "b": ("machine-B", "owner-B")}
AUDIT_FILE = {"a": ("private-A", "audit.jsonl"), "b": ("private-B", "audit.jsonl")}
AUDIT_NODES = ("gateway", "shared", "private-A", "private-B")
_INFO = b"kmesh-bundle-v1"
_SECRET_KEYS = frozenset({
    "token", "sign_key", "intent_key", "approval_key", "private_key", "password",
    "authkey", "ts_authkey", "mesh_bundle_pass",
})
_MAX_DONE = 64 * 1024
_MAX_BACK = 8 * 1024 * 1024


def _child_env() -> dict[str, str]:
    env = dict(os.environ)
    parts = [str(REPO / "gateway"), str(REPO)]
    if env.get("PYTHONPATH"):
        parts.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(parts)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUNBUFFERED"] = "1"
    return env


def _bundle_key() -> bytes:
    raw = os.environ.get("TS_AUTHKEY")
    if not raw:
        raise SystemExit("refused: TS_AUTHKEY is not set")
    return _hkdf_sha256(raw.encode("utf-8"), _INFO, 32)


def _hkdf_sha256(ikm: bytes, info: bytes, length: int) -> bytes:
    """RFC 5869. salt는 지정하지 않으므로 SHA-256 길이의 0이다."""
    prk = hmac.new(b"\x00" * 32, ikm, hashlib.sha256).digest()
    out = b""
    block = b""
    counter = 1
    while len(out) < length:
        block = hmac.new(prk, block + info + bytes([counter]), hashlib.sha256).digest()
        out += block
        counter += 1
    return out[:length]


def _auth(key: bytes, role: str) -> str:
    return hmac.new(key, role.encode("ascii"), hashlib.sha256).hexdigest()


def accept_step(role: str, step: object, index: int) -> int:
    """역할의 고정 목록과 그 순서가 아니면 허브가 준 번호를 실행하지 않는다."""
    steps = ROLE_STEPS[role]
    if isinstance(step, bool) or not isinstance(step, int) or step not in steps:
        raise SystemExit("refused: step outside role list")
    if index >= len(steps) or step != steps[index]:
        raise SystemExit("refused: step out of order")
    return step


def _turn_order() -> list[tuple[str, int]]:
    order: list[tuple[str, int]] = []
    for step in range(1, 19):
        role = next(name for name, steps in ROLE_STEPS.items() if step in steps)
        order.append((role, step))
    return order


def _stop(proc: subprocess.Popen | None) -> None:
    """이 진행기가 띄운 자식 PID에만 SIGTERM을 보낸다."""
    if proc is None or proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=5)


def _openssl(blob: bytes, key: bytes, *, decrypt: bool) -> bytes:
    password = key.hex()
    read_fd, write_fd = os.pipe()
    try:
        os.write(write_fd, password.encode("ascii") + b"\n")
    finally:
        os.close(write_fd)
    os.set_inheritable(read_fd, True)
    cmd = ["openssl", "enc"]
    if decrypt:
        cmd.append("-d")
    cmd += ["-aes-256-cbc", "-pbkdf2", "-salt", "-pass", f"fd:{read_fd}"]
    try:
        try:
            proc = subprocess.run(
                cmd, input=blob, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                pass_fds=(read_fd,), check=False,
            )
        except FileNotFoundError:
            raise SystemExit("refused: openssl failed") from None
    finally:
        os.close(read_fd)
    if proc.returncode != 0 or not proc.stdout:
        raise SystemExit("refused: openssl failed")
    return proc.stdout


def _tar_create(root: Path, names: list[str]) -> bytes:
    proc = subprocess.run(
        ["tar", "-C", str(root), "-cf", "-", *names],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if proc.returncode != 0 or not proc.stdout:
        raise SystemExit("refused: tar failed")
    return proc.stdout


def _parts(name: str) -> tuple[str, ...]:
    if "\x00" in name or name.startswith(("/", "\\")):
        raise SystemExit("refused: bad archive path")
    text = name.replace("\\", "/")
    if text.startswith("./"):
        text = text[2:]
    parts = tuple(part for part in PurePosixPath(text).parts if part != ".")
    if not parts or any(part == ".." for part in parts):
        raise SystemExit("refused: bad archive path")
    return parts


def _members(blob: bytes) -> list[tarfile.TarInfo]:
    try:
        with tarfile.open(fileobj=BytesIO(blob), mode="r:") as archive:
            return list(archive.getmembers())
    except (tarfile.TarError, OSError):
        raise SystemExit("refused: bad archive") from None


def _check_bundle_members(blob: bytes, role: str) -> None:
    tops = set(BUNDLE_TOPS[role])
    found = archive_members(blob, tops)
    if found != tops:
        raise SystemExit("refused: bundle archive is incomplete")


def archive_members(blob: bytes, tops: set[str]) -> set[str]:
    found: set[str] = set()
    for member in _members(blob):
        if not (member.isfile() or member.isdir()):
            raise SystemExit("refused: bad archive member")
        parts = _parts(member.name)
        if parts[0] not in tops or "ca.key" in parts:
            raise SystemExit("refused: bad archive path")
        found.add(parts[0])
    return found


def _check_back_members(blob: bytes, role: str) -> None:
    audit = AUDIT_FILE[role]
    saw_audit = False
    for member in _members(blob):
        if not (member.isfile() or member.isdir()):
            raise SystemExit("refused: bad archive member")
        parts = _parts(member.name)
        if "ca.key" in parts or parts[-1] == "secrets.json" or "tls" in parts:
            raise SystemExit("refused: archive holds a secret")
        if parts[0] == "scenario":
            continue
        if parts == audit:
            saw_audit = member.isfile()
            continue
        if parts == (audit[0],) and member.isdir():
            continue
        raise SystemExit("refused: archive member is not a step record")
    if not saw_audit:
        raise SystemExit("refused: archive has no audit file")


def _tar_extract(dest: Path, blob: bytes) -> None:
    proc = subprocess.run(
        ["tar", "-C", str(dest), "-xpf", "-"],
        input=blob, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if proc.returncode != 0:
        raise SystemExit("refused: tar failed")


def _wipe(paths: list[Path]) -> None:
    for path in paths:
        if path.is_symlink():
            path.unlink(missing_ok=True)
        elif path.is_dir():
            shutil.rmtree(path, ignore_errors=True)
        elif path.exists():
            path.unlink(missing_ok=True)


def _seal_ok(roots: list[Path]) -> None:
    for root in roots:
        if not root.is_dir():
            _wipe(roots)
            raise SystemExit("refused: bundle directory missing")
        for dirpath, dirnames, filenames in os.walk(root):
            here = Path(dirpath)
            info = here.lstat()
            if stat.S_ISLNK(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o700:
                _wipe(roots)
                raise SystemExit("refused: directory mode is not 0700")
            for name in dirnames + filenames:
                if name == "ca.key":
                    _wipe(roots)
                    raise SystemExit("refused: ca.key in bundle")
            for name in filenames:
                path = here / name
                st = path.lstat()
                if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
                    _wipe(roots)
                    raise SystemExit("refused: bundle file is not a regular file")
                if stat.S_IMODE(st.st_mode) != 0o600:
                    _wipe(roots)
                    raise SystemExit("refused: file mode is not 0600")


def _write_file(path: Path, blob: bytes) -> None:
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as fh:
        fh.write(blob)
    os.chmod(path, 0o600)


def _spawn_serve(role: str, bundle: Path, log_path: Path) -> subprocess.Popen:
    fd = os.open(log_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    fh = os.fdopen(fd, "wb")
    try:
        return subprocess.Popen(
            [sys.executable, "-m", "mesh.launch", "run", "--role", role, "--bundle", str(bundle)],
            stdout=fh, stderr=subprocess.STDOUT, env=_child_env(), cwd=str(REPO),
        )
    finally:
        fh.close()


def _wait_serving(proc: subprocess.Popen, log_path: Path, role: str, timeout: float = 45.0) -> None:
    needle = f"{role} serving pid=".encode()
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise SystemExit("refused: serve process exited")
        try:
            if needle in log_path.read_bytes():
                return
        except OSError:
            pass
        time.sleep(0.05)
    raise SystemExit("refused: serve process did not become ready")


def _note_err(blob: bytes) -> None:
    text = blob.decode("utf-8", "replace")
    secret = os.environ.get("TS_AUTHKEY") or ""
    if secret:
        text = text.replace(secret, "[redacted]")
    if "PRIVATE KEY" in text or "BEGIN " in text:
        sys.stderr.write("command failed\n")
        return
    for line in text.splitlines():
        if line.startswith(("refused:", "Traceback", "Error", "openssl", "RuntimeError")):
            sys.stderr.write(line[:240] + "\n")
            return
    sys.stderr.write("command failed\n")


def _launch(args: list[str], timeout: float = 120.0) -> subprocess.CompletedProcess[bytes]:
    try:
        return subprocess.run(
            [sys.executable, "-m", *args], cwd=str(REPO), env=_child_env(),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout, check=False,
        )
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(args, 1, b"", b"timeout")


def _secretish(obj: object, depth: int = 0) -> bool:
    if depth > 6:
        return True
    if isinstance(obj, dict):
        for key, value in obj.items():
            if not isinstance(key, str) or key.lower() in _SECRET_KEYS:
                return True
            if _secretish(value, depth + 1):
                return True
        return False
    if isinstance(obj, list):
        return any(_secretish(item, depth + 1) for item in obj)
    if isinstance(obj, str):
        return len(obj) > 200 or "PRIVATE KEY" in obj
    return not isinstance(obj, (int, float, bool, type(None)))


class HubState:
    def __init__(self, out: Path, key: bytes, bundles: dict[str, Path]):
        self.out = out
        self.key = key
        self.bundles = bundles
        self.available = {role: True for role in bundles}
        self.order = _turn_order()
        self.cursor = 0
        self.finalized = False
        self.backs = {"a": False, "b": False}
        self.result: dict[str, Any] | None = None
        self.httpd: http.server.HTTPServer | None = None

    def _snap(self, step: int) -> None:
        path = self.out / "hub" / "scenario" / f"snap-{step}.json"
        if path.is_file():
            return
        proc = _launch(["mesh.launch", "run", "--role", "hub", "--bundle", str(self.out / "hub"),
                        "--snap", str(step)])
        if proc.returncode != 0 or not path.is_file():
            _note_err(proc.stderr)
            raise RuntimeError("snap failed")

    def _finalize(self) -> None:
        path = self.out / "hub" / "scenario" / "final.json"
        if path.is_file():
            self.finalized = True
            return
        proc = _launch(["mesh.launch", "run", "--role", "hub", "--bundle", str(self.out / "hub"),
                        "--finalize"])
        if proc.returncode != 0 or not path.is_file():
            _note_err(proc.stderr)
            raise RuntimeError("finalize failed")
        self.finalized = True

    def apply_done(self, role: str, step: int) -> bool:
        """현재 차례면 스냅 후 진행한다. 같은 단계의 재전송은 스냅을 다시 하지 않는다."""
        if self.cursor == len(self.order):
            return self.finalized and self.order[-1] == (role, step)
        if self.cursor > 0 and self.order[self.cursor - 1] == (role, step):
            return True
        if self.order[self.cursor] != (role, step):
            return False
        self._snap(step)
        if step == 18:
            self._finalize()
        self.cursor += 1
        return True

    def turn(self, role: str) -> dict[str, Any]:
        if self.cursor == len(self.order) and self.finalized:
            return {"done": True}
        role_now, step = self.order[self.cursor]
        if role_now == role:
            return {"step": step}
        return {"wait": True}

    def finish(self) -> dict[str, Any]:
        if self.result is not None:
            return self.result
        roots: dict[str, str | None] = {node: None for node in AUDIT_NODES}
        collect = _launch(["mesh.launch", "collect", "--root", str(self.out)], timeout=120)
        verify = _launch(["mesh.verify_audit", str(self.out), "--expect", str(self.out / "mesh-run.json")],
                         timeout=60)
        verify_ok = False
        if verify.returncode == 0 and verify.stdout:
            try:
                doc = json.loads(verify.stdout.decode("utf-8"))
            except ValueError:
                doc = {}
            nodes = doc.get("nodes") if isinstance(doc, dict) else None
            if isinstance(nodes, dict):
                for node in AUDIT_NODES:
                    info = nodes.get(node)
                    if isinstance(info, dict) and isinstance(info.get("audit_root"), str):
                        roots[node] = info["audit_root"]
            verify_ok = isinstance(doc, dict) and doc.get("ok") is True
        ok = collect.returncode == 0 and verify_ok and all(roots.values())
        self.result = {"ok": ok, "audit_roots": roots}
        write_private_json(self.out / "conductor-result.json", self.result)
        if self.httpd is not None:
            threading.Thread(target=self.httpd.shutdown, daemon=True).start()
        return self.result


class _Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    server_version = "kmesh-conductor"
    sys_version = ""
    timeout = 60

    def log_message(self, fmt: str, *args: object) -> None:
        return

    def _state(self) -> HubState:
        return self.server.state  # type: ignore[attr-defined]

    def _send(self, status: int, body: bytes, content_type: str = "application/json") -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: int, obj: dict[str, Any]) -> None:
        self._send(status, json.dumps(obj, ensure_ascii=False).encode("utf-8"))

    def _role(self) -> str | None:
        parsed = urllib.parse.urlsplit(self.path)
        if parsed.path not in ("/bundle", "/turn", "/done", "/back"):
            self._json(403, {"ok": False})
            return None
        query = urllib.parse.parse_qs(parsed.query, keep_blank_values=False)
        roles = query.get("role") or []
        if len(roles) != 1 or roles[0] not in ROLE_STEPS:
            self._json(403, {"ok": False})
            return None
        role = roles[0]
        got = (self.headers.get("X-Kmesh-Auth") or "").strip().lower()
        expected = _auth(self._state().key, role)
        if len(got) != len(expected) or not hmac.compare_digest(got, expected):
            self._json(403, {"ok": False})
            return None
        return role

    def _read(self, limit: int) -> bytes | None:
        try:
            length = int(self.headers.get("Content-Length") or "0")
        except ValueError:
            self._json(400, {"ok": False})
            return None
        if length < 0 or length > limit:
            self._json(413, {"ok": False})
            return None
        return self.rfile.read(length) if length else b""

    def do_GET(self) -> None:  # noqa: N802
        try:
            self._get()
        except (BrokenPipeError, ConnectionResetError):
            return
        except Exception:
            try:
                self._json(500, {"ok": False})
            except Exception:
                return

    def do_POST(self) -> None:  # noqa: N802
        try:
            self._post()
        except (BrokenPipeError, ConnectionResetError):
            return
        except Exception:
            try:
                self._json(500, {"ok": False})
            except Exception:
                return

    def _get(self) -> None:
        role = self._role()
        if role is None:
            return
        path = urllib.parse.urlsplit(self.path).path
        state = self._state()
        if path == "/bundle":
            if not state.available.get(role):
                self._json(404, {"ok": False})
                return
            blob = state.bundles[role].read_bytes()
            self._send(200, blob, "application/octet-stream")
            state.available[role] = False
            state.bundles[role].unlink(missing_ok=True)
            return
        if path == "/turn":
            self._json(200, state.turn(role))
            return
        self._json(403, {"ok": False})

    def _post(self) -> None:
        role = self._role()
        if role is None:
            return
        parsed = urllib.parse.urlsplit(self.path)
        state = self._state()
        if parsed.path == "/done":
            query = urllib.parse.parse_qs(parsed.query)
            raw_step = query.get("step") or []
            if len(raw_step) != 1 or not raw_step[0].isdigit():
                self._json(400, {"ok": False})
                return
            step = int(raw_step[0])
            body = self._read(_MAX_DONE)
            if body is None:
                return
            try:
                doc = json.loads(body.decode("utf-8")) if body else None
            except ValueError:
                self._json(400, {"ok": False})
                return
            if not isinstance(doc, dict) or doc.get("ok") is not True or doc.get("step") != step or _secretish(doc):
                self._json(400, {"ok": False})
                return
            try:
                applied = state.apply_done(role, step)
            except Exception:
                self._json(500, {"ok": False})
                return
            self._json(200 if applied else 409, {"ok": applied})
            return
        if parsed.path == "/back":
            body = self._read(_MAX_BACK)
            if body is None:
                return
            if not body:
                self._json(400, {"ok": False})
                return
            try:
                plain = _openssl(body, state.key, decrypt=True)
                _check_back_members(plain, role)
                _tar_extract(state.out / BUNDLE_TOPS[role][0], plain)
            except SystemExit:
                self._json(400, {"ok": False})
                return
            state.backs[role] = True
            if all(state.backs.values()):
                result = state.finish()
                self._json(200 if result.get("ok") else 500, {"ok": bool(result.get("ok"))})
                return
            self._json(200, {"ok": True})
            return
        self._json(403, {"ok": False})


def _require_init(out: Path) -> None:
    needed = ("hub", "viewer", "machine-A", "owner-A", "machine-B", "owner-B")
    if not out.is_dir() or any(not (out / name).is_dir() for name in needed):
        raise SystemExit("refused: init output is incomplete")


def cmd_hub(out: Path, port: int) -> int:
    os.umask(0o077)
    out = Path(out)
    _require_init(out)
    key = _bundle_key()
    bundles = {
        "a": out / "machine-A.tar.enc",
        "b": out / "machine-B.tar.enc",
    }
    _write_file(bundles["a"], _openssl(_tar_create(out, ["machine-A", "owner-A"]), key, decrypt=False))
    _write_file(bundles["b"], _openssl(_tar_create(out, ["machine-B", "owner-B"]), key, decrypt=False))
    log_path = out / "conductor-serve.log"
    serve_proc = _spawn_serve("hub", out / "hub", log_path)
    httpd: ConductorServer | None = None
    state: HubState | None = None
    try:
        _wait_serving(serve_proc, log_path, "hub")
        state = HubState(out, key, bundles)
        httpd = ConductorServer(("0.0.0.0", port), _Handler, state)
        state.httpd = httpd

        def _on_term(_signum: int, _frame: object) -> None:
            if httpd is not None:
                threading.Thread(target=httpd.shutdown, daemon=True).start()

        signal.signal(signal.SIGTERM, _on_term)
        signal.signal(signal.SIGINT, _on_term)
        sys.stderr.write(f"conductor hub listening 0.0.0.0:{port}\n")
        sys.stderr.flush()
        httpd.serve_forever()
    finally:
        if httpd is not None:
            httpd.server_close()
        _stop(serve_proc)
        for path in bundles.values():
            path.unlink(missing_ok=True)
    if state is None or state.result is None or not state.result.get("ok"):
        return 1
    return 0


class ConductorServer(http.server.HTTPServer):
    allow_reuse_address = True

    def __init__(self, address: tuple[str, int], handler: type[_Handler], state: HubState):
        self.state = state
        super().__init__(address, handler)


def _hub_origin(hub: str) -> tuple[str, int]:
    parsed = urllib.parse.urlsplit(hub.strip())
    if parsed.scheme != "http" or not parsed.hostname or parsed.port is None:
        raise SystemExit("refused: hub url must be http://host:port")
    if parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.path not in ("", "/"):
        raise SystemExit("refused: hub url must be http://host:port")
    return parsed.hostname, parsed.port


def _hub_call(host: str, port: int, method: str, path: str, role: str, key: bytes,
              body: bytes | None = None, timeout: float = 30.0,
              content_type: str = "application/octet-stream") -> tuple[int, bytes]:
    conn = open_http("http", host, port, timeout, None)
    headers = {"X-Kmesh-Auth": _auth(key, role), "Connection": "close"}
    if body is not None:
        headers["Content-Type"] = content_type
        headers["Content-Length"] = str(len(body))
    try:
        conn.request(method, path, body=body, headers=headers)
        resp = conn.getresponse()
        return resp.status, resp.read()
    finally:
        conn.close()


def _run_local_step(role: str, bundle: Path, step: int) -> bytes:
    proc = _launch(["mesh.launch", "run", "--role", role, "--bundle", str(bundle), "--step", str(step)],
                   timeout=90)
    if proc.returncode != 0 or not proc.stdout.strip():
        _note_err(proc.stderr)
        raise SystemExit("refused: step failed")
    line = proc.stdout.strip().splitlines()[-1]
    try:
        doc = json.loads(line.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise SystemExit("refused: step failed") from None
    if not isinstance(doc, dict) or doc.get("ok") is not True or doc.get("step") != step or _secretish(doc):
        raise SystemExit("refused: step failed")
    return json.dumps(doc, ensure_ascii=False).encode("utf-8")


def _send_back(host: str, port: int, role: str, key: bytes, home: Path) -> None:
    machine = home / BUNDLE_TOPS[role][0]
    audit = "/".join(AUDIT_FILE[role])
    if not (machine / "scenario").is_dir() or not (machine / audit).is_file():
        raise SystemExit("refused: nothing to return")
    blob = _openssl(_tar_create(machine, ["scenario", audit]), key, decrypt=False)
    deadline = time.monotonic() + 90
    while True:
        try:
            status, _body = _hub_call(host, port, "POST", f"/back?role={role}", role, key, blob, timeout=180)
        except OSError:
            status = 0
        if status == 200:
            return
        if status in (400, 403, 409) or time.monotonic() > deadline:
            raise SystemExit("refused: hub rejected return archive")
        time.sleep(1)


def cmd_node(role: str, hub: str, home: Path) -> int:
    os.umask(0o077)
    host, port = _hub_origin(hub)
    key = _bundle_key()
    home = Path(home)
    home.mkdir(mode=0o700, exist_ok=True)
    tops = [home / name for name in BUNDLE_TOPS[role]]
    if any(path.exists() for path in tops):
        raise SystemExit("refused: home is not empty")
    deadline = time.monotonic() + 90
    blob = b""
    while True:
        try:
            status, blob = _hub_call(host, port, "GET", f"/bundle?role={role}", role, key, timeout=60)
        except OSError:
            status = 0
        if status == 200 and blob:
            break
        if status in (403, 404) or time.monotonic() > deadline:
            raise SystemExit("refused: bundle unavailable")
        time.sleep(0.2)
    plain = _openssl(blob, key, decrypt=True)
    del blob
    _check_bundle_members(plain, role)
    try:
        _tar_extract(home, plain)
        del plain
        _seal_ok(tops)
    except SystemExit:
        _wipe(tops)
        raise
    log_path = home / "serve.log"
    serve_proc = _spawn_serve(role, home / BUNDLE_TOPS[role][0], log_path)
    sent = False
    try:
        _wait_serving(serve_proc, log_path, role)
        index = 0
        pending: tuple[int, bytes] | None = None
        end = time.monotonic() + 300
        while time.monotonic() < end:
            if pending is not None:
                step, payload = pending
                try:
                    status, body = _hub_call(
                        host, port, "POST", f"/done?role={role}&step={step}", role, key, payload,
                        timeout=120, content_type="application/json")
                except OSError:
                    time.sleep(1)
                    continue
                if status == 200:
                    try:
                        doc = json.loads(body.decode("utf-8"))
                    except ValueError:
                        doc = {}
                    if isinstance(doc, dict) and doc.get("ok") is True:
                        pending = None
                        index += 1
                        time.sleep(1)
                        continue
                if status in (400, 403, 409):
                    raise SystemExit("refused: hub rejected step")
                time.sleep(1)
                continue
            try:
                status, body = _hub_call(host, port, "GET", f"/turn?role={role}", role, key, timeout=30)
            except OSError:
                time.sleep(1)
                continue
            if status == 403:
                raise SystemExit("refused: hub auth rejected")
            if status != 200:
                time.sleep(1)
                continue
            try:
                msg = json.loads(body.decode("utf-8"))
            except ValueError:
                raise SystemExit("refused: bad turn response") from None
            if not isinstance(msg, dict):
                raise SystemExit("refused: bad turn response")
            if msg.get("done") is True:
                if index != len(ROLE_STEPS[role]):
                    raise SystemExit("refused: done before role steps finished")
                _send_back(host, port, role, key, home)
                sent = True
                return 0
            if msg.get("wait") is True:
                time.sleep(1)
                continue
            step = accept_step(role, msg.get("step"), index)
            pending = (step, _run_local_step(role, home / BUNDLE_TOPS[role][0], step))
        raise SystemExit("refused: conductor timed out")
    finally:
        _stop(serve_proc)
        if sent:
            _wipe(tops)
            log_path.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mesh.conductor")
    sub = ap.add_subparsers(dest="cmd", required=True)
    hub = sub.add_parser("hub")
    hub.add_argument("--out", required=True)
    hub.add_argument("--port", type=int, default=9190)
    node = sub.add_parser("node")
    node.add_argument("--role", required=True, choices=tuple(ROLE_STEPS))
    node.add_argument("--hub", required=True)
    node.add_argument("--home", required=True)
    args = ap.parse_args(argv)
    if args.cmd == "hub":
        if not 1 <= args.port <= 65535:
            raise SystemExit("refused: bad port")
        return cmd_hub(Path(args.out), args.port)
    return cmd_node(args.role, args.hub, Path(args.home))


if __name__ == "__main__":
    raise SystemExit(main())
