#!/usr/bin/env python3
"""재녹화용으로 하네스 광장을 단계 직전에 고정한다.

시드는 42다. 서버는 127.0.0.1에만 연다. 종료할 때 자기가 띄운 프로세스만 신호한다.
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import os
import re
import select
import signal
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path
from tempfile import mkdtemp
from shutil import rmtree
from urllib.parse import urlparse
from http.client import HTTPConnection

ROOT = Path(__file__).resolve().parents[1]
HOST = "127.0.0.1"
SEED = 42
ADAPTERS = {"owner-A": "openai", "owner-B": "anthropic", "owner-C": "mcp"}
START_TIMEOUT = 30
REQUEST_TIMEOUT = 180
_CATALOG = {}
_CLEANING = False


class FreezeError(Exception):
    def __init__(self, message: str, code: int = 1):
        super().__init__(message)
        self.code = code


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "옵션이 올바르지 않다.\n")


def _stop_signal(_signum, _frame):
    if _CLEANING:
        return
    raise KeyboardInterrupt


def prepare_import() -> None:
    entries = (str(ROOT / "gateway"), str(ROOT))
    for entry in reversed(entries):
        if entry not in sys.path:
            sys.path.insert(0, entry)


def catalog(owners: int) -> tuple[list[int], dict[int, str], set[int]]:
    cached = _CATALOG.get(owners)
    if cached is not None:
        return cached
    prepare_import()
    from mesh.harness_plaza import HarnessPlazaRun

    directory = Path(mkdtemp(prefix="rerecord-catalog-"))
    try:
        run = HarnessPlazaRun(directory, seed=SEED, owners=owners)
        try:
            state = run.state()
            numbers = [step["n"] for step in state["steps"]]
            labels = {step["n"]: step["label"] for step in state["steps"]}
            # advance는 이 번호에서 확인 대기로 멈춘다. 그 앞의 자동 단계는 한 번에 실행된다.
            confirmers = set(run._confirmers)
        finally:
            run.close()
    finally:
        rmtree(directory, ignore_errors=True)
    _CATALOG[owners] = (numbers, labels, confirmers)
    return numbers, labels, confirmers


def screen_step(numbers: list[int], confirmers: set[int], requested: int) -> int:
    """요청 단계를 실행하기 전에 멈출 수 있는 화면 단계 번호를 고른다."""
    if requested == 0:
        return 0
    index = 0
    while index < len(numbers):
        number = numbers[index]
        if number == requested:
            return number
        if number in confirmers:
            index += 1
            continue
        batch_start = index
        batch = []
        while index < len(numbers) and numbers[index] not in confirmers:
            batch.append(numbers[index])
            index += 1
        if requested in batch:
            return numbers[batch_start]
    raise FreezeError("단계 진행이 막혔다.")


def list_steps(owners: int) -> str:
    numbers, labels, _confirmers = catalog(owners)
    lines = ["0 열기"]
    lines.extend(f"{number} {labels[number]}" for number in numbers)
    return "\n".join(lines) + "\n"


def child_env(tmpdir: Path) -> dict[str, str]:
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": os.environ.get("HOME", "/tmp"),
        "LANG": os.environ.get("LANG", "C.UTF-8"),
        "LC_ALL": os.environ.get("LC_ALL", "C.UTF-8"),
        "TMPDIR": str(tmpdir),
        "PYTHONPATH": os.pathsep.join((str(ROOT / "gateway"), str(ROOT))),
        "PYTHONUNBUFFERED": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    for name in ("USER", "LOGNAME"):
        if os.environ.get(name):
            env[name] = os.environ[name]
    return env


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _ppid(pid: int) -> int | None:
    try:
        stat = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8")
    except OSError:
        return None
    end = stat.rfind(")")
    if end < 0:
        return None
    fields = stat[end + 2:].split()
    if len(fields) < 2:
        return None
    return int(fields[1])


def descendants(root_pid: int) -> list[int]:
    children: dict[int, list[int]] = {}
    proc = Path("/proc")
    for entry in proc.iterdir():
        if not entry.name.isdecimal():
            continue
        parent = _ppid(int(entry.name))
        if parent is None:
            continue
        children.setdefault(parent, []).append(int(entry.name))
    found = []
    stack = [root_pid]
    seen = {root_pid}
    while stack:
        current = stack.pop()
        for child in children.get(current, []):
            if child in seen:
                continue
            seen.add(child)
            found.append(child)
            stack.append(child)
    return found


def stop_process(proc: subprocess.Popen | None) -> None:
    if proc is None or proc.poll() is not None:
        if proc is not None:
            proc.wait(timeout=2)
        return
    targets = descendants(proc.pid)
    targets.append(proc.pid)
    for sig, pause in ((signal.SIGINT, 5), (signal.SIGKILL, 3)):
        alive = [pid for pid in targets if _alive(pid)]
        if not alive:
            break
        for pid in alive:
            try:
                os.kill(pid, sig)
            except ProcessLookupError:
                pass
        deadline = time.monotonic() + pause
        while time.monotonic() < deadline and any(_alive(pid) for pid in targets):
            try:
                os.waitpid(proc.pid, os.WNOHANG)
            except ChildProcessError:
                pass
            time.sleep(0.05)
    try:
        proc.wait(timeout=2)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=2)


def _drain(fd: int, initial: bytes = b"") -> None:
    del initial
    try:
        while os.read(fd, 4096):
            pass
    except OSError:
        return


def read_url(proc: subprocess.Popen) -> str:
    fd = proc.stdout.fileno()
    deadline = time.monotonic() + START_TIMEOUT
    buffer = b""
    while time.monotonic() < deadline:
        if proc.poll() is not None and b"\n" not in buffer:
            raise FreezeError("하네스 서버를 띄우지 못했다.")
        remaining = max(0, deadline - time.monotonic())
        ready, _, _ = select.select([fd], [], [], min(0.2, remaining))
        if not ready:
            continue
        chunk = os.read(fd, 4096)
        if not chunk:
            raise FreezeError("하네스 서버를 띄우지 못했다.")
        buffer += chunk
        if b"\n" in buffer:
            line, rest = buffer.split(b"\n", 1)
            threading.Thread(target=_drain, args=(fd, rest), daemon=True).start()
            text = line.decode("ascii", errors="strict").strip()
            if not re.fullmatch(r"http://127\.0\.0\.1:[0-9]+/plaza/", text):
                raise FreezeError("하네스 서버를 띄우지 못했다.")
            return text
    raise FreezeError("하네스 서버를 띄우지 못했다.")


def _decode_ip(hexip: str) -> str:
    if len(hexip) == 8:
        return socket.inet_ntoa(bytes.fromhex(hexip)[::-1])
    words = [bytes.fromhex(hexip[index:index + 8])[::-1] for index in range(0, 32, 8)]
    return socket.inet_ntop(socket.AF_INET6, b"".join(words))


def listening_ips(pid: int) -> list[str]:
    inodes = set()
    fd_dir = Path(f"/proc/{pid}/fd")
    if not fd_dir.is_dir():
        return []
    for entry in fd_dir.iterdir():
        try:
            target = os.readlink(entry)
        except OSError:
            continue
        if target.startswith("socket:[") and target.endswith("]"):
            inodes.add(target[8:-1])
    found = []
    for path in ("/proc/net/tcp", "/proc/net/tcp6"):
        try:
            lines = Path(path).read_text(encoding="utf-8").splitlines()[1:]
        except OSError:
            continue
        for line in lines:
            parts = line.split()
            if len(parts) < 10 or parts[3] != "0A" or parts[9] not in inodes:
                continue
            found.append(_decode_ip(parts[1].split(":", 1)[0]))
    return found


def require_loopback(pids: list[int]) -> None:
    addresses = []
    for pid in pids:
        addresses.extend(listening_ips(pid))
    if not addresses:
        raise FreezeError("하네스 서버를 띄우지 못했다.")
    for address in addresses:
        try:
            loopback = ipaddress.ip_address(address).is_loopback
        except ValueError:
            loopback = False
        if not loopback:
            raise FreezeError("서버가 루프백 밖에 열려 있다.")


def request(port: int, method: str, path: str, payload: dict | None = None) -> dict:
    body = b""
    headers = {"Connection": "close"}
    if payload is not None:
        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        headers["Content-Type"] = "application/json"
    connection = HTTPConnection(HOST, port, timeout=REQUEST_TIMEOUT)
    try:
        connection.request(method, path, body=body, headers=headers)
        reply = connection.getresponse()
        data = reply.read()
        status = reply.status
    finally:
        connection.close()
    if status != 200:
        raise FreezeError("단계 진행이 막혔다.")
    try:
        parsed = json.loads(data.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise FreezeError("단계 진행이 막혔다.") from exc
    if not isinstance(parsed, dict):
        raise FreezeError("단계 진행이 막혔다.")
    if parsed.get("ok") is False:
        reason = parsed.get("reason")
        if isinstance(reason, str) and re.fullmatch(r"[a-z0-9_]{1,64}", reason):
            raise FreezeError(f"단계 진행이 막혔다. {reason}")
        raise FreezeError("단계 진행이 막혔다.")
    return parsed


def current_step(state: dict) -> dict | None:
    number = state.get("next")
    for step in state.get("steps", []):
        if step.get("n") == number:
            return step
    return None


def drive(port: int, owners: int, requested: int) -> dict:
    numbers, labels, confirmers = catalog(owners)
    target = screen_step(numbers, confirmers, requested)
    state = request(port, "POST", "/plaza/api/reset", {"owners": owners})
    if state.get("seed") != SEED or len(state.get("owners", [])) != owners:
        raise FreezeError("단계 진행이 막혔다.")
    if target == 0:
        return _summary(port, state, requested, target, labels)
    for owner in state["owners"]:
        record = request(port, "POST", "/plaza/api/attach", {"owner": owner, "adapter": ADAPTERS[owner]})
        digest = record.get("attach_hash")
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise FreezeError("단계 진행이 막혔다.")
    for _ in range(40):
        state = request(port, "GET", "/plaza/api/state")
        if state.get("done") is True:
            break
        step = current_step(state)
        if step is None:
            raise FreezeError("단계 진행이 막혔다.")
        if step["n"] == target:
            return _summary(port, state, requested, target, labels)
        if step["status"] == "waiting_confirm":
            owner = step.get("confirm_by")
            if owner not in ADAPTERS:
                raise FreezeError("단계 진행이 막혔다.")
            request(port, "POST", "/plaza/api/confirm", {"owner": owner})
            continue
        if step["status"] == "ready":
            request(port, "POST", "/plaza/api/advance")
            continue
        raise FreezeError("단계 진행이 막혔다.")
    state = request(port, "GET", "/plaza/api/state")
    if current_step(state) and current_step(state)["n"] == target:
        return _summary(port, state, requested, target, labels)
    raise FreezeError("단계 진행이 막혔다.")


def root9(summary: dict) -> str:
    nodes = summary.get("nodes") if isinstance(summary, dict) else None
    if not isinstance(nodes, dict):
        return "000000000"
    for name in sorted(nodes):
        value = nodes[name]
        if not isinstance(value, str):
            continue
        bare = value[7:] if value.startswith("sha256:") else value
        if not re.fullmatch(r"[0-9a-f]{9,64}", bare):
            continue
        head = bare[:9]
        if set(head) == {"0"}:
            continue
        return head
    return "000000000"


def _summary(port: int, state: dict, requested: int, target: int, labels: dict[int, str]) -> dict:
    if state.get("seed") != SEED:
        raise FreezeError("시드가 42가 아니다.")
    audit = request(port, "GET", "/plaza/api/audit")
    rows = audit.get("summary", {}).get("rows")
    if type(rows) is not int:
        raise FreezeError("단계 진행이 막혔다.")
    waiting = False
    confirm_by = None
    for step in state["steps"]:
        if step.get("status") == "waiting_confirm":
            waiting = True
            confirm_by = step.get("confirm_by")
            break
    if target == 0:
        label = "열기"
    else:
        label = labels[target]
    return {
        "audit_rows": rows,
        "confirm_by": confirm_by if waiting else None,
        "label": label,
        "owners": len(state["owners"]),
        "requested_step": requested,
        "root9": root9(audit.get("summary", {})),
        "run_id": state.get("run_id"),
        "screen_step": target,
        "seed": SEED,
        "waiting_confirm": waiting,
    }


def check_text(summary: dict) -> str:
    waiting = "예" if summary["waiting_confirm"] else "아니오"
    return (
        f"단계 {summary['screen_step']}\n"
        f"확인 대기 {waiting}\n"
        f"감사 {summary['audit_rows']}\n"
        f"루트 {summary['root9']}\n"
    )


def check_payload(summary: dict) -> dict:
    return {
        "audit_rows": summary["audit_rows"],
        "confirm_by": summary["confirm_by"],
        "label": summary["label"],
        "owners": summary["owners"],
        "requested_step": summary["requested_step"],
        "root9": summary["root9"],
        "screen_step": summary["screen_step"],
        "seed": summary["seed"],
        "theme": summary["theme"],
        "waiting_confirm": summary["waiting_confirm"],
    }


def human_text(summary: dict, url: str, pid: int, hold: int | None) -> str:
    waiting = "예" if summary["waiting_confirm"] else "아니오"
    lines = [
        f"접속 주소 {url}",
        f"서버 {pid}",
        f"테마 {summary['theme']}",
        f"주인 {summary['owners']}",
        f"시드 {summary['seed']}",
        f"요청 단계 {summary['requested_step']}",
        f"화면 단계 {summary['screen_step']} {summary['label']}",
        f"확인 대기 {waiting}",
    ]
    if summary["confirm_by"]:
        lines.append(f"확인 주인 {summary['confirm_by']}")
    lines.append(f"감사 줄 {summary['audit_rows']}")
    lines.append(f"루트 앞 9자리 {summary['root9']}")
    if summary["requested_step"] != summary["screen_step"]:
        lines.append(
            f"요청 단계 {summary['requested_step']}의 화면은 단계 {summary['screen_step']}이다. "
            "그 사이 단계는 한 번의 실행으로 이어진다."
        )
    lines.append("페이지를 연 뒤 콘솔에서 kgTheme.set(%s)를 실행한다." % json.dumps(summary["theme"]))
    if hold is None:
        lines.append("서버를 유지한다. 종료는 Ctrl+C.")
    else:
        lines.append(f"서버를 {hold}초 유지한다.")
    return "\n".join(lines) + "\n"


def emit(summary: dict, url: str, pid: int, args) -> None:
    summary = {**summary, "theme": args.theme}
    if args.check:
        if args.json:
            text = json.dumps(check_payload(summary), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            sys.stdout.write(text + "\n")
        else:
            sys.stdout.write(check_text(summary))
    elif args.json:
        payload = check_payload(summary)
        payload["url"] = url
        text = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        sys.stdout.write(text + "\n")
    else:
        sys.stdout.write(human_text(summary, url, pid, args.hold))
    sys.stdout.flush()


def hold(seconds: int | None) -> int:
    try:
        if seconds is None:
            while True:
                time.sleep(3600)
        else:
            time.sleep(seconds)
    except KeyboardInterrupt:
        return 130
    return 0


def serve(args) -> int:
    global _CLEANING
    tmpdir = Path(mkdtemp(prefix="rerecord-state-"))
    tmpdir.chmod(0o700)
    proc = None
    code = 0
    try:
        proc = subprocess.Popen(
            [sys.executable, "-m", "web.harness.server", "--port", str(args.port)],
            cwd=ROOT,
            env=child_env(tmpdir),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        threading.Thread(target=_drain, args=(proc.stderr.fileno(),), daemon=True).start()
        url = read_url(proc)
        require_loopback([proc.pid])
        parsed = urlparse(url)
        summary = drive(parsed.port, args.owners, args.step)
        require_loopback([proc.pid, *descendants(proc.pid)])
        if args.check:
            stop_process(proc)
            proc = None
            emit(summary, url, 0, args)
            return 0
        emit(summary, url, proc.pid, args)
        code = hold(args.hold)
        return code
    finally:
        _CLEANING = True
        stop_process(proc)
        rmtree(tmpdir, ignore_errors=True)


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = Parser(prog="rerecord_state.py", description="재녹화용 하네스 광장 단계를 고정한다.")
    parser.add_argument("--step", type=int)
    parser.add_argument("--owners", type=int, default=3, choices=(2, 3))
    parser.add_argument("--theme", default="dark", choices=("dark", "light"))
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--for", dest="hold", type=int, metavar="초")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--list-steps", action="store_true")
    args = parser.parse_args(argv)
    if args.port < 0 or args.port > 65535:
        parser.exit(2, "옵션이 올바르지 않다.\n")
    if args.hold is not None and args.hold < 0:
        parser.exit(2, "옵션이 올바르지 않다.\n")
    if args.list_steps:
        if args.check or args.hold is not None or args.json:
            parser.exit(2, "옵션이 올바르지 않다.\n")
        if args.step is not None and not 0 <= args.step <= 19:
            parser.exit(2, "옵션이 올바르지 않다.\n")
        return args
    if args.step is None or not 0 <= args.step <= 19 or (args.check and args.hold is not None):
        parser.exit(2, "옵션이 올바르지 않다.\n")
    numbers, _labels, _confirmers = catalog(args.owners)
    if args.step != 0 and args.step not in numbers:
        parser.exit(2, "옵션이 올바르지 않다.\n")
    return args


def main(argv: list[str] | None = None) -> int:
    signal.signal(signal.SIGINT, _stop_signal)
    signal.signal(signal.SIGTERM, _stop_signal)
    try:
        args = parse_args(argv)
        if args.list_steps:
            if args.step is not None:
                numbers, _labels, _confirmers = catalog(args.owners)
                if args.step != 0 and args.step not in numbers:
                    Parser().exit(2, "옵션이 올바르지 않다.\n")
            sys.stdout.write(list_steps(args.owners))
            return 0
        return serve(args)
    except FreezeError as exc:
        print(exc, file=sys.stderr)
        return exc.code
    except ModuleNotFoundError:
        print("하네스 실행 모듈을 불러오지 못했다.", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    except Exception as exc:
        if os.environ.get("RERECORD_DEBUG") == "1":
            print(exc, file=sys.stderr)
        else:
            print("단계 진행이 막혔다.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
