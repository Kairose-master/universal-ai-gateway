"""(속성 ID 없음) LIVE-P642 광장 실제 AI 예행 연습의 가짜 서버와 스크립트 종료를 확인한다."""

from __future__ import annotations

import json
import os
import selectors
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import pytest

ROOT = Path(__file__).resolve().parents[2]
SERVER = ROOT / "scripts" / "fake_openai_server.py"
SCRIPT = ROOT / "scripts" / "plaza_live_rehearsal.sh"
PY = sys.executable
BODY = {
    "messages": [{"role": "system", "content": "plaza rehearsal"}],
    "tools": [{
        "type": "function",
        "function": {
            "name": "memory_write",
            "parameters": {
                "type": "object",
                "properties": {"key": {"type": "string", "enum": ["profile-0"]}},
                "required": ["key"],
                "additionalProperties": False,
            },
        },
    }],
}


def _safe(text: str, key: str) -> str:
    return text.replace(key, "<omitted>")


def _start(fault: str, key: str, *, delay: float = 1.0, seed: int = 42):
    env = os.environ.copy()
    env["OMNIROUTE_API_KEY"] = key
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.Popen(
        [PY, "-u", "-B", str(SERVER), "--port", "0", "--fault", fault,
         "--delay", str(delay), "--seed", str(seed)],
        cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    assert proc.stdout is not None
    selector = selectors.DefaultSelector()
    selector.register(proc.stdout, selectors.EVENT_READ)
    ready = selector.select(5)
    selector.close()
    if not ready:
        _stop(proc, key)
        raise AssertionError("ready timeout")
    line = proc.stdout.readline().strip()
    if not line.startswith("ready 127.0.0.1 "):
        _stop(proc, key)
        raise AssertionError(_safe(line, key))
    port = int(line.rsplit(" ", 1)[1])
    return proc, port


def _stop(proc, key: str) -> None:
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=3)
    stderr = ""
    if proc.stderr is not None:
        stderr = proc.stderr.read()
    if key and key in stderr:
        raise AssertionError("stderr contains the key")


def _post(port: int, key: str, body: dict, timeout: float, *, bearer: str | None = None):
    token = key if bearer is None else bearer
    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    request = Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=data, method="POST",
        headers={
            "Authorization": "Bearer " + token,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            return response.status, response.read()
    except HTTPError as error:
        raw = error.read()
        error.close()
        return error.code, raw
    except TimeoutError:
        return 0, b""
    except URLError as error:
        if isinstance(error.reason, TimeoutError):
            return 0, b""
        raise


def _assert_clean(raw: bytes, key: str, wrong: str = "") -> None:
    assert key.encode("utf-8") not in raw
    if wrong:
        assert wrong.encode("utf-8") not in raw


def test_live_p642_fault_responses():
    """LIVE-P642 가짜 서버의 오류 모드 응답과 키 미포함을 확인한다."""
    key = "rehearsal-" + os.urandom(18).hex()
    wrong = "other-" + os.urandom(12).hex()
    leaked = dict(BODY)
    leaked["messages"] = [{"role": "system", "content": key}]

    proc, port = _start("none", key, seed=42)
    try:
        status, raw = _post(port, key, leaked, 2)
        _assert_clean(raw, key)
        assert status == 200
        parsed = json.loads(raw)
        call = parsed["choices"][0]["message"]["tool_calls"][0]["function"]
        assert call["name"] == "memory_write"
        assert json.loads(call["arguments"]) == {"key": "profile-0"}
        denied, denied_body = _post(port, key, BODY, 2, bearer=wrong)
        assert denied == 401
        assert denied_body == b'{"error":"unauthorized"}'
        _assert_clean(denied_body, key, wrong)
    finally:
        _stop(proc, key)

    proc, port = _start("wrong-tool", key)
    try:
        status, raw = _post(port, key, leaked, 2)
        _assert_clean(raw, key)
        assert status == 200
        call = json.loads(raw)["choices"][0]["message"]["tool_calls"][0]["function"]
        assert call["name"] == "not_stage_tool"
        assert json.loads(call["arguments"]) == {}
    finally:
        _stop(proc, key)

    proc, port = _start("http-500", key)
    try:
        first, first_body = _post(port, key, leaked, 2)
        second, second_body = _post(port, key, leaked, 2)
        assert first == second == 500
        assert first_body == second_body == b'{"error":"server_error"}'
        _assert_clean(first_body, key)
    finally:
        _stop(proc, key)

    proc, port = _start("truncated", key)
    try:
        status, raw = _post(port, key, leaked, 2)
        _assert_clean(raw, key)
        assert status == 200
        assert raw == b'{"choices":[{"message":{"tool_calls":['
        with pytest.raises(json.JSONDecodeError):
            json.loads(raw)
    finally:
        _stop(proc, key)

    proc, port = _start("delay", key, delay=0.8)
    try:
        status, raw = _post(port, key, leaked, 0.2)
        assert status == 0
        _assert_clean(raw, key)
        status, raw = _post(port, key, BODY, 3)
        _assert_clean(raw, key)
        assert status == 200
        assert json.loads(raw)["choices"][0]["message"]["tool_calls"][0]["function"]["name"] == "memory_write"
    finally:
        _stop(proc, key)


def test_live_p642_same_seed_same_response():
    """LIVE-P642 같은 시드의 가짜 서버 응답 바이트가 두 실행에서 같다."""
    key = "rehearsal-" + os.urandom(18).hex()
    bodies = []
    for _ in range(2):
        proc, port = _start("none", key, seed=42)
        try:
            status, raw = _post(port, key, BODY, 2)
            assert status == 200
            _assert_clean(raw, key)
            bodies.append(raw)
        finally:
            _stop(proc, key)
    assert bodies[0] == bodies[1]
    assert b"rehearsal-42" in bodies[0]


def _run_script(args: list[str], env: dict, timeout: float = 90):
    return subprocess.run(
        ["bash", str(SCRIPT), *args], cwd=ROOT, env=env,
        stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout,
    )


def test_live_p642_script_list_and_bad_option():
    """LIVE-P642 --list 종료 코드 0과 잘못된 옵션 종료 코드 2를 확인한다."""
    env = os.environ.copy()
    env["PYTHON"] = PY
    listed = _run_script(["--list"], env, timeout=15)
    assert listed.returncode == 0, _safe(listed.stderr, "")
    assert listed.stdout.splitlines() == [
        "faults:", "none", "wrong-tool", "delay", "http-500", "truncated",
    ]
    assert listed.stderr == ""
    for args in (["--no-such"], ["--fault"], ["--fault", "other"], ["--list", "--real"]):
        result = _run_script(args, env, timeout=15)
        assert result.returncode == 2, args
        assert "Usage:" in result.stderr


def test_live_p642_output_omits_key():
    """LIVE-P642 스크립트 출력과 --real 건너뜀에 키 문자열이 없다."""
    key = "rehearsal-" + os.urandom(18).hex()
    env = os.environ.copy()
    env["PYTHON"] = PY
    env["OMNIROUTE_API_KEY"] = key
    env["GATEWAY_LLM_BASE_URL"] = "http://127.0.0.1:9/v1"
    env["GATEWAY_LLM_MODEL"] = "rehearsal-model"
    result = _run_script(["--fault", "truncated"], env, timeout=90)
    combined = result.stdout + result.stderr
    assert key not in combined
    assert result.returncode == 0, _safe(combined, key)
    assert "실제 AI: 재현 보장 없음" in result.stdout
    assert "| 응답 키 문자열 | 0 |" in result.stdout
    assert "| 감사 키 문자열 | 0 |" in result.stdout
    assert "## 재현 모드 핀" in result.stdout

    skipped_env = env.copy()
    for name in ("OMNIROUTE_API_KEY", "GATEWAY_LLM_BASE_URL", "GATEWAY_LLM_MODEL"):
        skipped_env.pop(name, None)
    skipped = _run_script(["--real"], skipped_env, timeout=15)
    assert skipped.returncode == 0
    assert skipped.stdout == "실제 AI 예행 연습 건너뜀\n"
    assert key not in skipped.stdout + skipped.stderr

    real = _run_script(["--real"], env, timeout=90)
    real_text = real.stdout + real.stderr
    assert key not in real_text
    assert "127.0.0.1:9" not in real_text
    assert real.returncode == 0, _safe(real_text, key)
    assert "실제 AI: 재현 보장 없음" in real.stdout
