"""(속성 ID 없음) LIVE-P652 재녹화 단계 고정의 목록, 옵션, 재현, 루프백을 확인한다."""

from __future__ import annotations

import os
import re
import select
import signal
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "rerecord_state.py"
PY = sys.executable


def _run(args: list[str], timeout: float) -> tuple[int, str, str]:
    proc = subprocess.Popen(
        [PY, str(SCRIPT), *args],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        proc.communicate()
        raise AssertionError("시간 초과")
    finally:
        if proc.poll() is None:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait(timeout=5)
        else:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
    return proc.returncode, out, err


def _labels(owners: int) -> list[str]:
    sys.path.insert(0, str(ROOT))
    from mesh.harness_plaza import HarnessPlazaRun

    with TemporaryDirectory(prefix="rerecord-expect-") as directory:
        run = HarnessPlazaRun(directory, seed=42, owners=owners)
        try:
            steps = run.state()["steps"]
        finally:
            run.close()
    return ["0 열기", *[f"{step['n']} {step['label']}" for step in steps]]


def test_live_p652_list_steps():
    """(속성 ID 없음) --list-steps는 번호와 이름을 두 번 같게 출력한다."""
    first = _run(["--list-steps"], 30)
    second = _run(["--list-steps"], 30)
    two = _run(["--list-steps", "--owners", "2"], 30)
    assert first[0] == 0 and second[0] == 0 and two[0] == 0
    assert first[2] == "" and second[2] == "" and two[2] == ""
    assert first[1] == second[1]
    assert first[1].splitlines() == _labels(3)
    assert len(first[1].splitlines()) == 20
    assert two[1].splitlines() == _labels(2)
    assert len(two[1].splitlines()) == 16
    numbers = {int(line.split()[0]) for line in two[1].splitlines()}
    assert numbers.isdisjoint({7, 8, 9, 12})


def test_live_p652_bad_option():
    """(속성 ID 없음) 잘못된 옵션은 종료 코드 2이고 표준 출력은 비어 있다."""
    cases = (
        ["--bogus"],
        ["--step", "20"],
        ["--step", "-1"],
        ["--step", "0", "--owners", "1"],
        ["--step", "0", "--owners", "4"],
        ["--step", "0", "--theme", "blue"],
        ["--step", "0", "--port", "-1"],
        ["--step", "0", "--port", "65536"],
        ["--step", "7", "--owners", "2"],
        ["--step", "0", "--for", "-1"],
        ["--check", "--for", "1", "--step", "0"],
        [],
        ["--list-steps", "--check"],
        ["--list-steps", "--json"],
        ["--list-steps", "--for", "1"],
    )
    for args in cases:
        code, out, err = _run(args, 30)
        assert code == 2, args
        assert out == "", args
        assert "옵션이 올바르지 않다." in err, args


def _parse_check(text: str) -> tuple[int, bool, int, str]:
    lines = text.splitlines()
    assert len(lines) == 4
    step = int(lines[0].removeprefix("단계 "))
    assert lines[1] in ("확인 대기 예", "확인 대기 아니오")
    waiting = lines[1] == "확인 대기 예"
    rows = int(lines[2].removeprefix("감사 "))
    root = lines[3].removeprefix("루트 ")
    assert re.fullmatch(r"[0-9a-f]{9}", root)
    return step, waiting, rows, root


def test_live_p652_check_same_twice():
    """(속성 ID 없음) 같은 시드의 --check 단계 3과 19는 두 번 실행해도 감사가 같다."""
    first3 = _run(["--check", "--step", "3"], 300)
    second3 = _run(["--check", "--step", "3"], 300)
    first19 = _run(["--check", "--step", "19"], 300)
    second19 = _run(["--check", "--step", "19"], 300)
    assert first3[0] == second3[0] == first19[0] == second19[0] == 0
    assert first3[2] == second3[2] == first19[2] == second19[2] == ""
    assert first3[1] == second3[1]
    assert first19[1] == second19[1]
    step3, waiting3, rows3, root3 = _parse_check(first3[1])
    step19, waiting19, rows19, root19 = _parse_check(first19[1])
    assert step3 == 3 and waiting3 and rows3 > 0 and set(root3) != {"0"}
    assert step19 == 19 and not waiting19 and rows19 > rows3 and set(root19) != {"0"}


def _listen_ips(pid: int) -> list[str]:
    import ipaddress
    import socket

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
        lines = Path(path).read_text(encoding="utf-8").splitlines()[1:]
        for line in lines:
            parts = line.split()
            if len(parts) < 10 or parts[3] != "0A" or parts[9] not in inodes:
                continue
            hexip = parts[1].split(":", 1)[0]
            if len(hexip) == 8:
                address = socket.inet_ntoa(bytes.fromhex(hexip)[::-1])
            else:
                words = [bytes.fromhex(hexip[index:index + 8])[::-1] for index in range(0, 32, 8)]
                address = socket.inet_ntop(socket.AF_INET6, b"".join(words))
            ipaddress.ip_address(address)
            found.append(address)
    return found


def _descendants(root_pid: int) -> list[int]:
    children: dict[int, list[int]] = {}
    for entry in Path("/proc").iterdir():
        if not entry.name.isdecimal():
            continue
        try:
            stat = (entry / "stat").read_text(encoding="utf-8")
        except OSError:
            continue
        end = stat.rfind(")")
        if end < 0:
            continue
        fields = stat[end + 2:].split()
        if len(fields) < 2:
            continue
        children.setdefault(int(fields[1]), []).append(int(entry.name))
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


def test_live_p652_loopback():
    """(속성 ID 없음) 유지 중인 서버의 수신 주소는 루프백뿐이다."""
    import ipaddress
    from http.client import HTTPConnection

    proc = subprocess.Popen(
        [PY, str(SCRIPT), "--step", "0", "--for", "60", "--theme", "dark"],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    try:
        assert proc.stdout is not None
        chunks = []
        deadline = time.monotonic() + 40
        fd = proc.stdout.fileno()
        text = ""
        while time.monotonic() < deadline and "서버를 60초 유지한다." not in text:
            if proc.poll() is not None:
                break
            ready, _, _ = select.select([fd], [], [], 0.2)
            if not ready:
                continue
            chunk = os.read(fd, 4096)
            if not chunk:
                break
            chunks.append(chunk)
            text = b"".join(chunks).decode()
        assert proc.poll() is None
        assert "서버를 60초 유지한다." in text
        assert "시드 42" in text
        assert 'kgTheme.set("dark")' in text
        url = re.search(r"접속 주소 (http://127\.0\.0\.1:(\d+)/plaza/)", text)
        server = re.search(r"서버 (\d+)", text)
        assert url is not None and server is not None
        port = int(url.group(2))
        server_pid = int(server.group(1))
        status = Path(f"/proc/{server_pid}/status").read_text(encoding="utf-8")
        ppid = next(int(line.split()[1]) for line in status.splitlines() if line.startswith("PPid:"))
        assert ppid == proc.pid
        connection = HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            connection.request("GET", "/plaza/")
            reply = connection.getresponse()
            assert reply.status == 200
            reply.read()
        finally:
            connection.close()
        pids = [server_pid, * _descendants(server_pid)]
        addresses = []
        for pid in pids:
            addresses.extend(_listen_ips(pid))
        assert addresses
        assert all(ipaddress.ip_address(item).is_loopback for item in addresses)
    finally:
        if proc.poll() is None:
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait(timeout=5)
        else:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
