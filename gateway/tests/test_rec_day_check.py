"""LIVE-P554 녹화 당일 점검의 출력과 종료 코드를 확인한다."""

import json
import os
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/rec_day_check.sh"
ITEMS = ("python", "ports-19000", "mesh-preflight", "endpoint-check", "worktree")


def run(args):
    return subprocess.run(
        [str(SCRIPT), *args],
        cwd=ROOT,
        capture_output=True,
        timeout=60,
        env={**os.environ, "PY": sys.executable},
    )


def git_repo(path):
    subprocess.run(["git", "init", "-q", str(path)], check=True, timeout=5)
    for key, value in (
        ("user.email", "rec-day@example.invalid"),
        ("user.name", "Rec Day"),
        ("commit.gpgsign", "false"),
    ):
        subprocess.run(["git", "-C", str(path), "config", key, value], check=True, timeout=5)
    (path / "ready.txt").write_text("ready\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(path), "add", "ready.txt"], check=True, timeout=5)
    subprocess.run(["git", "-C", str(path), "commit", "-qm", "ready"], check=True, timeout=5)
    return path


def bind_port():
    for port in range(19171, 19191):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)  # 부하 중 TIME-WAIT 포트도 쓴다.
        try:
            sock.bind(("127.0.0.1", port))
        except OSError:
            sock.close()
            continue
        sock.listen(1)
        return sock, port
    raise RuntimeError("점검에 쓸 빈 포트를 열지 못했다")


def test_live_p554_help():
    result = run(["--help"])
    assert result.returncode == 0, result.stderr
    assert b"Usage:" in result.stdout


def test_live_p554_json_items(tmp_path):
    repo = git_repo(tmp_path / "repo")
    result = run(["--json", "--root", str(repo), "--ports", "19161-19161"])
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert {item["name"] for item in data["items"]} == set(ITEMS)
    assert [item["name"] for item in data["items"]] == list(ITEMS)
    assert data["summary"] == {"passed": len(ITEMS), "failed": 0}
    assert all(item["verdict"] == "PASS" for item in data["items"])


def test_live_p554_occupied_port(tmp_path):
    repo = git_repo(tmp_path / "repo")
    sock, port = bind_port()
    try:
        result = run(["--json", "--root", str(repo), "--ports", f"{port}-{port}"])
    finally:
        sock.close()
    assert result.returncode == 1, result.stdout
    data = json.loads(result.stdout)
    assert {item["name"] for item in data["items"]} == set(ITEMS)
    ports = next(item for item in data["items"] if item["name"] == "ports-19000")
    assert ports["verdict"] == "FAIL"
    assert str(port) in ports["action"]
    others = [item for item in data["items"] if item["name"] != "ports-19000"]
    assert others
    assert all(item["verdict"] == "PASS" for item in others)
    assert data["summary"]["failed"] == 1


def test_live_p554_json_repeat(tmp_path):
    repo = git_repo(tmp_path / "repo")
    args = ["--json", "--root", str(repo), "--ports", "19163-19163"]
    first = run(args)
    second = run(args)
    assert first.returncode == 0, first.stderr
    assert first.stdout == second.stdout
    assert first.returncode == second.returncode
    json.loads(first.stdout)
