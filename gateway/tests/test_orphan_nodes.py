"""(속성 ID 없음) LIVE-P679 고아 mesh.node 보고와 종료 판정을 확인한다."""

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "orphan_nodes.py"
SLEEP = "import time; time.sleep(300)"


def run_tool(*args, timeout=30):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *map(str, args)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def command_line(pid):
    raw = Path(f"/proc/{pid}/cmdline").read_bytes()
    return " ".join(part.decode() for part in raw.split(b"\0") if part)


def ps_line(pid, age, cpu, args):
    return f"{pid} 1 {age} {cpu} {args}\n"


def spawn(procs, bundle, role):
    proc = subprocess.Popen(
        [sys.executable, "-c", SLEEP, "mesh.node", "--bundle", str(bundle), "--role", role],
        start_new_session=True,
    )
    procs.append(proc)
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            break
        try:
            text = command_line(proc.pid)
        except OSError:
            text = ""
        if "mesh.node" in text.split() and str(bundle) in text.split():
            return proc
        time.sleep(0.05)
    raise AssertionError(f"프로세스 기동 실패 {proc.pid} {proc.poll()}")


def spawn_plain(procs):
    proc = subprocess.Popen(
        [sys.executable, "-c", SLEEP],
        start_new_session=True,
    )
    procs.append(proc)
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        if proc.poll() is None and Path(f"/proc/{proc.pid}/cmdline").exists():
            return proc
        time.sleep(0.05)
    raise AssertionError("일반 프로세스 기동 실패")


def stop(proc):
    if proc.poll() is None:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait(timeout=2)
    else:
        proc.wait(timeout=2)


def mesh_under(root):
    needle = str(root)
    found = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            text = command_line(int(entry.name))
        except OSError:
            continue
        tokens = text.split()
        if "mesh.node" in tokens and "--bundle" in tokens and needle in text:
            found.append(int(entry.name))
    return found


def test_live_p679_report_kill_and_determinism(tmp_path):
    """(속성 ID 없음) 같은 ps 입력은 같은 보고를 내고, 묶음 경로가 없는 자기 PID만 종료한다."""
    source = SCRIPT.read_text(encoding="utf-8")
    assert "pkill" not in source
    assert "killall" not in source
    assert "SIGKILL" not in source

    missing = tmp_path / "missing"
    live = tmp_path / "live"
    young = tmp_path / "young"
    file_bundle = tmp_path / "file"
    live.mkdir()
    file_bundle.write_text("x", encoding="utf-8")
    synthetic = tmp_path / "synthetic.txt"
    synthetic.write_text(
        "  PID  PPID ELAPSED %CPU COMMAND\n"
        + ps_line(100, 400, "1.5", f"/usr/bin/python -m mesh.node --bundle {missing} --role private")
        + ps_line(200, 100, "0.5", f"/usr/bin/python -m mesh.node --bundle {live} --role gateway")
        + ps_line(300, 1, "0.2", f"/usr/bin/python -m mesh.node --bundle {young} --role shared")
        + ps_line(400, 150, "0.0", f"/usr/bin/python -m mesh.node --bundle={file_bundle} --role=gateway")
        + ps_line(500, 80, "9.9", f"/usr/bin/python -m mesh.assistant --bundle {missing} --role gateway")
        + ps_line(600, 90, "1.0", "/usr/bin/python -m mesh.node --role gateway"),
        encoding="utf-8",
    )
    expected = {
        "bundles": [
            {"bundle": str(file_bundle), "count": 1, "cpu_sum": "0.0", "exists": True},
            {"bundle": str(live), "count": 1, "cpu_sum": "0.5", "exists": True},
            {"bundle": str(missing), "count": 1, "cpu_sum": "1.5", "exists": False},
        ],
        "count": 3,
        "cpu_sum": "2.0",
        "kill_pids": [],
        "min_age": 50,
        "oldest": [
            {
                "age": 400, "bundle": str(missing), "cpu": "1.5", "exists": False,
                "pid": 100, "ppid": 1, "role": "private",
            },
            {
                "age": 150, "bundle": str(file_bundle), "cpu": "0.0", "exists": True,
                "pid": 400, "ppid": 1, "role": "gateway",
            },
        ],
        "top": 2,
    }
    options = ("--ps-file", synthetic, "--min-age", "50", "--top", "2", "--json")
    first = run_tool(*options)
    second = run_tool(*options)
    assert first.returncode == 0, first.stderr
    assert first.stdout == json.dumps(expected, ensure_ascii=False, sort_keys=True) + "\n"
    assert second.stdout == first.stdout
    text = run_tool("--ps-file", synthetic, "--min-age", "50", "--top", "2")
    assert text.returncode == 0, text.stderr
    assert text.stdout == (
        f"총 개수: 3\nCPU 합: 2.0\n번들별 개수:\n{file_bundle} 1\n{live} 1\n{missing} 1\n"
        f"오래된 순:\n400 100 1 1.5 {missing} private 없음\n"
        f"150 400 1 0.0 {file_bundle} gateway 있음\n"
    )
    assert run_tool("--ps-file", synthetic, "--min-age", "50", "--top", "2").stdout == text.stdout

    procs = []
    try:
        keeper_dir = tmp_path / "keeper"
        keeper_dir.mkdir()
        file_dir = tmp_path / "as-file"
        file_dir.write_text("x", encoding="utf-8")
        victim_dir = tmp_path / "victim"
        young_dir = tmp_path / "young-live"
        forged_dir = tmp_path / "forged"
        outsider_dir = tmp_path / "outsider"
        keeper = spawn(procs, keeper_dir, "gateway")
        filekeep = spawn(procs, file_dir, "shared")
        victim = spawn(procs, victim_dir, "private")
        young_proc = spawn(procs, young_dir, "private")
        outsider = spawn(procs, outsider_dir, "gateway")
        innocent = spawn_plain(procs)
        listing = None
        for _ in range(20):
            listed = run_tool("--json", "--top", "100000")
            assert listed.returncode == 0, listed.stderr
            listing = json.loads(listed.stdout)
            if any(item["pid"] == keeper.pid for item in listing["oldest"]):
                break
            time.sleep(0.1)
        else:
            raise AssertionError("실시간 목록에 시험 프로세스가 없다")
        seen = next(item for item in listing["oldest"] if item["pid"] == keeper.pid)
        assert seen["bundle"] == str(keeper_dir)
        assert seen["exists"] is True
        assert seen["role"] == "gateway"
        assert listing["kill_pids"] == []

        snapshot = tmp_path / "live.txt"
        snapshot.write_text(
            "  PID  PPID ELAPSED %CPU COMMAND\n"
            + ps_line(innocent.pid, 500, "0.1",
                      f"{sys.executable} -m mesh.node --bundle {forged_dir} --role private")
            + ps_line(victim.pid, 400, "0.2", command_line(victim.pid))
            + ps_line(keeper.pid, 200, "0.4", command_line(keeper.pid))
            + ps_line(filekeep.pid, 150, "0.8", command_line(filekeep.pid))
            + ps_line(young_proc.pid, 10, "0.1", command_line(young_proc.pid)),
            encoding="utf-8",
        )
        preview = run_tool("--ps-file", snapshot, "--min-age", "50", "--json")
        again = run_tool("--ps-file", snapshot, "--min-age", "50", "--json")
        assert preview.returncode == 0, preview.stderr
        assert again.stdout == preview.stdout
        body = json.loads(preview.stdout)
        assert body["count"] == 4
        assert body["cpu_sum"] == "1.5"
        assert body["kill_pids"] == []
        assert [row["bundle"] for row in body["bundles"]] == [
            str(file_dir), str(forged_dir), str(keeper_dir), str(victim_dir),
        ]
        assert [row["exists"] for row in body["bundles"]] == [True, False, True, False]

        killed = run_tool("--ps-file", snapshot, "--min-age", "50", "--json", "--kill")
        assert killed.returncode == 0, killed.stderr
        assert killed.stderr == f"SIGTERM {victim.pid}\n"
        killed_body = json.loads(killed.stdout)
        assert killed_body["kill_pids"] == [victim.pid]
        victim.wait(timeout=3)
        assert victim.poll() is not None
        for proc in (keeper, filekeep, young_proc, outsider, innocent):
            assert proc.poll() is None
    finally:
        for proc in procs:
            stop(proc)


def test_live_p679_option_error(tmp_path):
    """(속성 ID 없음) 잘못된 옵션은 종료 코드 2를 반환한다."""
    cases = [
        ("--top", "0"),
        ("--top", "-1"),
        ("--top", "x"),
        ("--min-age", "-1"),
        ("--min-age", "1.5"),
        ("--min-age", "x"),
        ("--unknown",),
        ("--top",),
        ("--min-age",),
        ("--ps-file",),
        ("--kill", "--nope"),
        ("--ps-file", str(tmp_path / "missing-ps.txt")),
    ]
    for options in cases:
        result = run_tool(*options)
        assert result.returncode == 2, options
        assert result.stdout == ""
        assert "usage" in result.stderr.lower()


def test_live_p679_help(tmp_path):
    """(속성 ID 없음) --help는 종료 코드 0으로 사용법을 출력한다."""
    before = set(tmp_path.iterdir())
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--help"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 0
    assert "usage" in result.stdout.lower()
    assert set(tmp_path.iterdir()) == before


def _plaza_env():
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(
        item for item in (str(ROOT), str(ROOT / "gateway"), env.get("PYTHONPATH", "")) if item
    )
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONHASHSEED"] = "0"
    return env


def _run_plaza(directory):
    proc = subprocess.Popen(
        [sys.executable, "-m", "mesh.harness_plaza", "--dir", str(directory),
         "--seed", "42", "--auto", "--json"],
        cwd=ROOT,
        env=_plaza_env(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
    )
    try:
        stdout, stderr = proc.communicate(timeout=240)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGTERM)
        stdout, stderr = proc.communicate(timeout=10)
        raise AssertionError(stderr.decode("utf-8", "replace")[-2000:])
    finally:
        if proc.poll() is None:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait(timeout=5)
    return proc.returncode, stdout, stderr


def _audit_summary(directory):
    result = subprocess.run(
        [sys.executable, "-m", "mesh.harness_audit", str(directory), "--json"],
        cwd=ROOT,
        env=_plaza_env(),
        capture_output=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr.decode("utf-8", "replace")
    return json.loads(result.stdout)


def test_same_seed_audit_root(tmp_path):
    """(속성 ID 없음) 시드 42로 광장 자동 실행을 두 번 하면 감사 루트가 같다."""
    outputs = []
    summaries = []
    try:
        for name in ("first", "second"):
            code, stdout, stderr = _run_plaza(tmp_path / name)
            assert code == 0, stderr.decode("utf-8", "replace")
            body = json.loads(stdout)
            assert body["ok"] is True
            assert body["audit"]["ok"] is True
            assert body["audit"]["errors"] == []
            assert body["audit"]["links"] == 17
            roots = {
                node: info["audit_root"]
                for node, info in sorted(body["audit"]["nodes"].items())
            }
            assert len(roots) == 5
            outputs.append((stdout, roots))
            summary = _audit_summary(tmp_path / name)
            assert summary["summary"]["ok"] is True
            assert summary["summary"]["links"] == 17
            assert summary["summary"]["rows"] == 55
            summaries.append(summary["summary"]["nodes"])
        assert outputs[0][0] == outputs[1][0]
        assert outputs[0][1] == outputs[1][1]
        assert summaries[0] == summaries[1]
    finally:
        for pid in mesh_under(tmp_path):
            try:
                os.kill(pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
