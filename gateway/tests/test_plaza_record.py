"""(속성 ID 없음) LIVE-P665 광장 녹화의 종료 코드, mp4, 프레임 수를 확인한다."""

from __future__ import annotations

import os
import runpy
import selectors
import shutil
import signal
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "plaza_record.py"
SERVER = ROOT / "scripts" / "fake_openai_server.py"
SHOTS = ROOT / "scripts" / "ui_shots.py"
PY = sys.executable
UNAVAILABLE = "실제 AI 환경 설정을 사용할 수 없다."
NOTICE = "실제 AI: 재현 보장 없음"
RECORD = runpy.run_path(str(SCRIPT))


def _chromium() -> str | None:
    spec_name = "plaza_record_test_ui_shots"
    cached = sys.modules.get(spec_name)
    if cached is None:
        import importlib.util

        spec = importlib.util.spec_from_file_location(spec_name, SHOTS)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec_name] = module
        spec.loader.exec_module(module)
        cached = module
    return cached.find_chromium()


def _tools() -> bool:
    return bool(_chromium() and shutil.which("ffmpeg") and shutil.which("ffprobe"))


requires_tools = pytest.mark.skipif(not _tools(), reason="Chromium 또는 ffmpeg가 없다.")


def _public(text: str, key: str, base: str) -> str:
    if key:
        text = text.replace(key, "[마스킹]")
    if base:
        text = text.replace(base, "[주소]")
    return text[-500:]


def _assert_clean(blob: bytes, key: str, base: str) -> None:
    leaked = bool(key) and key.encode("utf-8") in blob
    leaked = leaked or b"Bearer " in blob
    leaked = leaked or RECORD["KEY_RE"].search(blob.decode("latin-1")) is not None
    leaked = leaked or bool(base) and base.encode("utf-8") in blob
    if leaked:
        raise AssertionError("출력에 키 또는 주소가 있다.")


def _run(args: list[str], env: dict, timeout: float) -> subprocess.CompletedProcess:
    return subprocess.run(
        [PY, "-B", str(SCRIPT), *args],
        cwd=ROOT,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout,
        check=False,
    )


def _start_fake(key: str) -> tuple[subprocess.Popen, int]:
    env = os.environ.copy()
    env["OMNIROUTE_API_KEY"] = key
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.Popen(
        [PY, "-u", "-B", str(SERVER), "--port", "0", "--fault", "none", "--seed", "42"],
        cwd=ROOT,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    assert proc.stdout is not None
    selector = selectors.DefaultSelector()
    selector.register(proc.stdout, selectors.EVENT_READ)
    ready = selector.select(5)
    selector.close()
    if not ready:
        _stop(proc)
        raise AssertionError("가짜 서버 준비 시간 초과")
    line = proc.stdout.readline().strip()
    if not line.startswith("ready 127.0.0.1 "):
        _stop(proc)
        raise AssertionError("가짜 서버 준비 응답이 없다.")
    return proc, int(line.rsplit(" ", 1)[1])


def _stop(proc: subprocess.Popen) -> str:
    if proc.poll() is None:
        os.killpg(proc.pid, signal.SIGTERM)
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait(timeout=3)
    err = ""
    if proc.stderr is not None:
        err = proc.stderr.read()
    return err


def _duration(path: Path) -> float:
    result = subprocess.run(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=nw=1:nk=1", str(path),
        ],
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if result.returncode != 0:
        raise AssertionError("ffprobe 길이를 읽지 못했다.")
    return float(result.stdout.strip())


def _frames(path: Path) -> int:
    result = subprocess.run(
        [
            "ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
            "-show_entries", "stream=nb_read_frames", "-of", "default=nw=1:nk=1",
            str(path),
        ],
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if result.returncode != 0:
        raise AssertionError("ffprobe 프레임 수를 읽지 못했다.")
    return int(result.stdout.strip())


def test_live_p692_capture_bounds() -> None:
    """(속성 ID 없음) LIVE-P692 녹화 선택자와 클리핑 경계를 확인한다."""
    assert RECORD["GAME"] == "#plaza-game"
    assert RECORD["MAP"] == "#plaza-game .pg-map"
    assert RECORD["AVATAR"] == "#plaza-game .pg-map .pg-avatar"
    assert RECORD["BUBBLE"] == "#plaza-game .pg-map .pg-bubble"
    assert RECORD["PROGRESS"] == "#plaza-game .pg-progress"

    contains = RECORD["contains"]
    viewport = [0, 0, RECORD["WIDTH"], RECORD["HEIGHT"]]
    assert viewport == [0, 0, 1440, 960]
    layout = RECORD["LAYOUT_CSS"]
    assert "#steps { grid-column: 2; grid-row: 1; }" in layout
    assert "#plaza-game { grid-column: 1; grid-row: 1; }" in layout
    assert contains(viewport, [176, 124, 708, 850])
    assert not contains(viewport, [176, 124, 708, 961])

    clip = [202, 203, 682, 745]
    assert contains(clip, [204, 205, 680, 743], margin=2)
    for clipped in (
        [203, 205, 680, 743],
        [204, 204, 680, 743],
        [204, 205, 681, 743],
        [204, 205, 680, 744],
        [204, 205, 204, 743],
        [204, 205, 680, 205],
    ):
        assert not contains(clip, clipped, margin=2)


def test_live_p665_missing_key(tmp_path: Path) -> None:
    """(속성 ID 없음) LIVE-P665 키 없는 live는 종료 코드 3이다."""
    env = os.environ.copy()
    env.pop("OMNIROUTE_API_KEY", None)
    out = tmp_path / "missing.mp4"
    result = _run(
        ["--mode", "live", "--steps", "1-3", "--fps", "2", "--theme", "dark", "--out", str(out)],
        env,
        30,
    )
    assert result.returncode == 3
    assert result.stdout == b""
    assert UNAVAILABLE in result.stderr.decode("utf-8")
    assert not out.exists()


@requires_tools
def test_live_p665_live_mp4(tmp_path: Path) -> None:
    """(속성 ID 없음) LIVE-P665 가짜 서버 live 3단계 녹화의 mp4 길이와 키 미포함을 확인한다."""
    key = "sk-q818" + os.urandom(16).hex()
    proc, port = _start_fake(key)
    base = f"http://127.0.0.1:{port}/v1"
    out = tmp_path / "live.mp4"
    env = os.environ.copy()
    env["OMNIROUTE_API_KEY"] = key
    env["GATEWAY_LLM_BASE_URL"] = base
    env["GATEWAY_LLM_MODEL"] = "plaza-record"
    env["GATEWAY_LLM_RETRY_SCALE"] = "0"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        result = _run(
            ["--mode", "live", "--steps", "1-3", "--fps", "2", "--theme", "dark", "--out", str(out)],
            env,
            240,
        )
    finally:
        server_err = _stop(proc)
    stdout = result.stdout.decode("utf-8", errors="replace")
    stderr = result.stderr.decode("utf-8", errors="replace")
    blob = result.stdout + result.stderr + server_err.encode("utf-8", errors="replace")
    if out.is_file():
        blob += out.read_bytes()
    _assert_clean(blob, key, base)
    assert result.returncode == 0, _public(stderr, key, base)
    assert NOTICE in stdout
    assert "모델 plaza-record" in stdout
    assert out.is_file()
    assert _duration(out) > 0
    assert _frames(out) == 3


@requires_tools
def test_live_p665_replay_frames(tmp_path: Path) -> None:
    """(속성 ID 없음) LIVE-P665 재현 모드 두 번의 프레임 수가 같다."""
    key = "sk-replay" + os.urandom(16).hex()
    env = os.environ.copy()
    env["OMNIROUTE_API_KEY"] = key
    env.pop("GATEWAY_LLM_BASE_URL", None)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    counts = []
    texts = []
    blobs = []
    for index in (1, 2):
        out = tmp_path / f"replay-{index}.mp4"
        result = _run(
            ["--mode", "replay", "--steps", "1-2", "--fps", "2", "--theme", "dark", "--out", str(out)],
            env,
            180,
        )
        stdout = result.stdout.decode("utf-8", errors="replace")
        stderr = result.stderr.decode("utf-8", errors="replace")
        blob = result.stdout + result.stderr
        if out.is_file():
            blob += out.read_bytes()
        blobs.append(blob)
        texts.append(stdout + stderr)
        _assert_clean(blob, key, "")
        assert result.returncode == 0, _public(stderr, key, "")
        assert "재현" in stdout
        assert NOTICE not in stdout
        assert out.is_file()
        counts.append(_frames(out))
    assert counts[0] == counts[1]
    assert counts[0] == 2
