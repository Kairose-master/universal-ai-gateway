"""(속성 ID 없음) LIVE-P681 미디어 갱신 명령, 종료 코드, 키 형태, 감사 루트를 확인한다."""

from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "media_refresh.py"
README = ROOT / "media" / "ui-compare" / "plaza-game-demo" / "README.md"
_KEY_SHAPES = (
    re.compile(r"sk-[A-Za-z0-9]{8,}"),
    re.compile(r"or_[A-Za-z0-9]{8,}"),
    re.compile(r"(?i)\bbearer[ \t]+\S+"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"AIza[0-9A-Za-z_-]{20,}"),
)


def _run(args: list[str], env: dict[str, str] | None = None, timeout: float = 60):
    return subprocess.run(
        [sys.executable, "-B", str(SCRIPT), *args],
        cwd=ROOT,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout,
        check=False,
    )


def _hits(text: str) -> list[str]:
    return [match.group(0) for pattern in _KEY_SHAPES for match in pattern.finditer(text)]


def test_live_p681_dry_run_commands(tmp_path: Path) -> None:
    """(속성 ID 없음) LIVE-P681 dry-run 명령 목록은 같고 파일을 만들지 않는다."""
    out = tmp_path / "out"
    args = ["--only", "all", "--out-dir", str(out), "--dry-run", "--theme", "dark"]
    first = _run(args)
    second = _run(args)
    assert first.returncode == 0
    assert first.stderr == b""
    assert first.stdout == second.stdout
    lines = first.stdout.decode().splitlines()
    assert len(lines) == 4
    assert "ui_compare.py" in lines[0]
    assert "pairs.json" in lines[0]
    assert f"--out {out}/compare" in lines[0]
    assert "plaza_record.py" in lines[1]
    assert "--mode replay" in lines[1]
    assert "--steps 1-19" in lines[1]
    assert "--fps 1" in lines[1]
    assert "--theme dark" in lines[1]
    assert "plaza-record-replay.mp4" in lines[1]
    assert "fake_openai_server.py" in lines[2]
    assert "--port 0" in lines[2]
    assert "--fault none" in lines[2]
    assert "--seed 42" in lines[2]
    assert "plaza_record.py" in lines[3]
    assert "--mode live" in lines[3]
    assert "--steps 1-3" in lines[3]
    assert "--fps 1" in lines[3]
    assert "--theme dark" in lines[3]
    assert "plaza-record-fake-live.mp4" in lines[3]
    assert not out.exists()
    assert _hits(first.stdout.decode()) == []

    replay = _run(["--only", "replay", "--out-dir", str(out), "--dry-run", "--theme", "light"])
    assert replay.returncode == 0
    replay_text = replay.stdout.decode()
    assert replay_text.count("\n") == 1
    assert "--mode replay" in replay_text
    assert "--theme light" in replay_text
    assert "ui_compare.py" not in replay_text
    assert "fake_openai_server.py" not in replay_text

    fake = _run(["--only", "fake-live", "--out-dir", str(out), "--dry-run", "--theme", "dark"])
    fake_lines = fake.stdout.decode().splitlines()
    assert fake.returncode == 0
    assert len(fake_lines) == 2
    assert "fake_openai_server.py" in fake_lines[0]
    assert "--mode live" in fake_lines[1]
    assert not out.exists()


@pytest.mark.parametrize("args", [
    ["--only", "live"],
    ["--theme", "blue"],
    ["--out-dir"],
    ["--dry-run", "--only"],
    ["extra"],
    ["--fps", "1"],
])
def test_live_p681_option_error(args: list[str]) -> None:
    """(속성 ID 없음) LIVE-P681 잘못된 옵션은 종료 코드 2이다."""
    result = _run(args)
    assert result.returncode == 2
    assert result.stderr.decode() == "옵션이 올바르지 않다.\n"
    assert result.stdout == b""


def test_live_p681_missing_tools(tmp_path: Path) -> None:
    """(속성 ID 없음) LIVE-P681 PATH에 도구가 없으면 종료 코드 3과 한국어 안내를 낸다."""
    empty = tmp_path / "bin"
    empty.mkdir()
    out = tmp_path / "out"
    env = os.environ.copy()
    env["PATH"] = str(empty)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    result = _run(["--only", "all", "--out-dir", str(out), "--theme", "dark"], env)
    assert result.returncode == 3
    text = result.stderr.decode()
    assert "필요한 도구가 없다" in text
    assert "ffmpeg" in text
    assert "Pillow" in text
    assert result.stdout == b""
    assert not out.exists()
    assert _hits(text) == []


def test_live_p681_no_key_shapes(tmp_path: Path) -> None:
    """(속성 ID 없음) LIVE-P681 스크립트, 목록, dry-run 출력에 키 형태 문자열이 없다."""
    out = tmp_path / "out"
    result = _run(["--only", "all", "--out-dir", str(out), "--dry-run", "--theme", "dark"])
    blob = "\n".join((
        SCRIPT.read_text(encoding="utf-8"),
        README.read_text(encoding="utf-8"),
        result.stdout.decode(),
        result.stderr.decode(),
    ))
    assert result.returncode == 0
    assert _hits(blob) == []


def _plaza(directory: Path) -> dict:
    directory.mkdir()
    proc = subprocess.Popen(
        [
            sys.executable, "-m", "mesh.harness_plaza",
            "--dir", str(directory), "--seed", "42", "--auto", "--json",
        ],
        cwd=ROOT,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    try:
        out, err = proc.communicate(timeout=180)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGTERM)
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait(timeout=5)
        raise
    finally:
        if proc.poll() is None:
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait(timeout=5)
    assert proc.returncode == 0, err
    return json.loads(out)


def test_live_p681_same_seed_audit_root(tmp_path: Path) -> None:
    """(속성 ID 없음) LIVE-P681 시드 42 자동 실행 두 회의 노드 감사 루트가 같다."""
    roots = []
    for name in ("first", "second"):
        payload = _plaza(tmp_path / name)
        assert payload["ok"] is True
        assert payload["state"]["seed"] == 42
        nodes = payload["audit"]["nodes"]
        roots.append({node: nodes[node]["audit_root"] for node in sorted(nodes)})
    assert roots[0]
    assert roots[0] == roots[1]
