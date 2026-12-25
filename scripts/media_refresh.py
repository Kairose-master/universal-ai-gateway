#!/usr/bin/env python3
"""비교 이미지, 재현 녹화, 가짜 서버 실제 AI 녹화를 한 명령으로 갱신한다."""

from __future__ import annotations

import argparse
import importlib.util
import os
import re
import secrets
import selectors
import shlex
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAIRS = ROOT / "media" / "ui-compare" / "pairs.json"
COMPARE = ROOT / "scripts" / "ui_compare.py"
RECORD = ROOT / "scripts" / "plaza_record.py"
FAKE = ROOT / "scripts" / "fake_openai_server.py"
SHOTS = ROOT / "scripts" / "ui_shots.py"
DEFAULT_OUT = ROOT / "media" / "ui-compare" / "plaza-game-demo"
STAGES = ("compare", "replay", "fake-live")
KEY_ENV = "OMNIROUTE_API_KEY"
BASE_ENV = "GATEWAY_LLM_BASE_URL"
MODEL_ENV = "GATEWAY_LLM_MODEL"
MODEL_NAME = "plaza-rehearsal"
NOTICE = "실제 AI: 재현 보장 없음"
KEY_RE = re.compile(r"(?i)\bbearer[ \t]+[^\s|,;]+|\b(?:sk|or)[-_][A-Za-z0-9_-]{8,}")
SECRET_NAMES = (
    KEY_ENV,
    "OPENAI_API_KEY",
    "ANTHROPIC_API_KEY",
    "GEMINI_API_KEY",
    "GATEWAY_LLM_API_KEY",
    "AWS_SECRET_ACCESS_KEY",
    "AWS_ACCESS_KEY_ID",
    BASE_ENV,
)
TOOL_NAMES = ("ffmpeg", "Chromium", "Pillow")
TIMEOUTS = {"compare": 180, "replay": 1200, "fake-live": 480}


class RefreshError(Exception):
    def __init__(self, message: str, code: int) -> None:
        super().__init__(message)
        self.code = code


class RefreshParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        self.exit(2, "옵션이 올바르지 않다.\n")


def normalize_out(path: Path) -> Path:
    if not path.is_absolute():
        path = Path.cwd() / path
    return path.absolute()


def stage_names(only: str) -> tuple[str, ...]:
    if only == "all":
        return STAGES
    return (only,)


def commands(stage: str, out_dir: Path, theme: str) -> list[list[str]]:
    python = sys.executable
    if stage == "compare":
        return [[
            python, "-B", str(COMPARE),
            "--pairs", str(PAIRS),
            "--out", str(out_dir / "compare"),
        ]]
    if stage == "replay":
        return [[
            python, "-B", str(RECORD),
            "--mode", "replay", "--steps", "1-19", "--fps", "1",
            "--theme", theme, "--out", str(out_dir / "plaza-record-replay.mp4"),
        ]]
    if stage != "fake-live":
        raise RefreshError("옵션이 올바르지 않다.", 2)
    return [
        [
            python, "-B", "-u", str(FAKE),
            "--port", "0", "--fault", "none", "--seed", "42",
        ],
        [
            python, "-B", str(RECORD),
            "--mode", "live", "--steps", "1-3", "--fps", "1",
            "--theme", theme,
            "--out", str(out_dir / "plaza-record-fake-live.mp4"),
        ],
    ]


def planned(only: str, out_dir: Path, theme: str) -> list[tuple[str, list[str]]]:
    rows = []
    for stage in stage_names(only):
        for argv in commands(stage, out_dir, theme):
            rows.append((stage, argv))
    return rows


def render_commands(rows: list[tuple[str, list[str]]]) -> str:
    return "".join(shlex.join(argv) + "\n" for _, argv in rows)


def parent_secrets() -> list[str]:
    found = []
    for name in SECRET_NAMES:
        value = os.environ.get(name, "").strip()
        if value:
            found.append(value)
    return found


def scrub(text: str, extra: list[str] | None = None) -> str:
    secrets_found = parent_secrets()
    if extra:
        secrets_found.extend(extra)
    for secret in sorted({item for item in secrets_found if item}, key=len, reverse=True):
        text = text.replace(secret, "[마스킹]")
    return KEY_RE.sub("[마스킹]", text)


def assert_clean(text: str, extra: list[str]) -> None:
    if any(secret and secret in text for secret in extra):
        raise RefreshError("출력에서 환경값을 제외하지 못했다.", 1)


def chromium_ready() -> bool:
    name = "media_refresh_ui_shots"
    module = sys.modules.get(name)
    if module is None:
        spec = importlib.util.spec_from_file_location(name, SHOTS)
        if spec is None or spec.loader is None:
            return False
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return module.find_chromium() is not None


def missing_tools() -> list[str]:
    missing = []
    if shutil_which("ffmpeg") is None:
        missing.append("ffmpeg")
    if not chromium_ready():
        missing.append("Chromium")
    try:
        import PIL  # noqa: F401
    except ImportError:
        missing.append("Pillow")
    return missing


def shutil_which(name: str) -> str | None:
    import shutil
    return shutil.which(name)


def tool_message(missing: list[str]) -> str:
    names = ", ".join(TOOL_NAMES)
    absent = ", ".join(missing)
    return f"필요한 도구가 없다. {names}를 확인한다. 없는 항목: {absent}."


def child_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    env = os.environ.copy()
    for name in SECRET_NAMES:
        env.pop(name, None)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUNBUFFERED"] = "1"
    env["PYTHONHASHSEED"] = "0"
    if extra:
        env.update(extra)
    return env


def stop_group(proc: subprocess.Popen | None) -> str:
    if proc is None:
        return ""
    if proc.poll() is None:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except (ProcessLookupError, PermissionError, OSError):
            proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError, OSError):
                proc.kill()
            proc.wait(timeout=5)
    err = ""
    pipe = proc.stderr
    if pipe is not None and not pipe.closed:
        try:
            err = pipe.read() or ""
        except (OSError, ValueError):
            err = ""
    _close_pipes(proc)
    return err


def _close_pipes(proc: subprocess.Popen | None) -> None:
    if proc is None:
        return
    for pipe in (proc.stdout, proc.stderr):
        if pipe is None:
            continue
        try:
            pipe.close()
        except (OSError, ValueError):
            pass


def run_group(argv: list[str], env: dict[str, str]) -> subprocess.Popen:
    return subprocess.Popen(
        argv,
        cwd=ROOT,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )


def finish(proc: subprocess.Popen, timeout: int) -> tuple[int, str, str]:
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        stop_group(proc)
        raise RefreshError("실행 제한 시간이 지났다.", 1) from None
    return proc.returncode or 0, out or "", err or ""


def read_port(proc: subprocess.Popen, timeout: float = 20) -> int:
    if proc.stdout is None:
        raise RefreshError("가짜 서버 준비 응답을 읽지 못했다.", 1)
    selector = selectors.DefaultSelector()
    selector.register(proc.stdout, selectors.EVENT_READ)
    prefix = "ready 127.0.0.1 "
    try:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                break
            remaining = max(0.0, deadline - time.monotonic())
            if not selector.select(remaining):
                break
            line = proc.stdout.readline()
            if not line:
                break
            line = line.strip()
            if line.startswith(prefix) and line[len(prefix):].isdigit():
                return int(line[len(prefix):])
            raise RefreshError("가짜 서버 준비 응답을 읽지 못했다.", 1)
    finally:
        selector.close()
    raise RefreshError("가짜 서버 준비 시간이 지났다.", 1)


def result_rows(stage: str, out_dir: Path) -> list[tuple[str, int]]:
    if stage == "compare":
        directory = out_dir / "compare"
        files = sorted(path for path in directory.rglob("*") if path.is_file())
    elif stage == "replay":
        files = [out_dir / "plaza-record-replay.mp4"]
    else:
        files = [out_dir / "plaza-record-fake-live.mp4"]
    rows = []
    for path in files:
        if not path.is_file() or path.stat().st_size <= 0:
            raise RefreshError("결과 파일이 없다.", 1)
        rows.append((path.as_posix(), path.stat().st_size))
    if not rows:
        raise RefreshError("결과 파일이 없다.", 1)
    return rows


def render_table(stage: str, rows: list[tuple[str, int]]) -> str:
    lines = [f"## {stage}", "", "| 경로 | 바이트 |", "| --- | ---: |"]
    for path, size in rows:
        safe = path.replace("|", "/")
        lines.append(f"| {safe} | {size} |")
    return "\n".join(lines) + "\n"


def accept_output(stage: str, code: int, out: str, err: str, hidden: list[str]) -> str:
    shown = scrub(out, hidden)
    failed = scrub(err, hidden)
    assert_clean(shown, hidden)
    assert_clean(failed, hidden)
    if code == 0:
        text = shown.strip()
        if stage == "fake-live" and NOTICE not in text:
            raise RefreshError("실제 AI 안내가 출력에 없다.", 1)
        return text
    message = failed.strip() or {
        "compare": "비교 이미지를 만들지 못했다.",
        "replay": "재현 녹화를 만들지 못했다.",
        "fake-live": "가짜 서버 녹화를 만들지 못했다.",
    }[stage]
    raise RefreshError(message, code if code in (2, 3) else 1)


def run_simple(stage: str, argv: list[str], hidden: list[str]) -> str:
    proc = run_group(argv, child_env())
    try:
        code, out, err = finish(proc, TIMEOUTS[stage])
    finally:
        stop_group(proc)
    return accept_output(stage, code, out, err, hidden)


def run_fake_live(out_dir: Path, theme: str, hidden: list[str]) -> str:
    # 키는 자식 환경에만 넣고 표준 출력과 파일에 남기지 않는다.
    key = "q834-" + secrets.token_hex(16)
    local = [key, *hidden]
    env = child_env({KEY_ENV: key})
    server_cmd, record_cmd = commands("fake-live", out_dir, theme)
    server = run_group(server_cmd, env)
    try:
        try:
            port = read_port(server)
        except RefreshError as exc:
            detail = scrub(stop_group(server), local).strip()
            server = None
            if detail:
                raise RefreshError(detail, exc.code) from None
            raise
        base = f"http://127.0.0.1:{port}/v1"
        local.append(base)
        record_env = child_env({
            KEY_ENV: key,
            BASE_ENV: base,
            MODEL_ENV: MODEL_NAME,
            "GATEWAY_LLM_RETRY_SCALE": "0",
        })
        record = run_group(record_cmd, record_env)
        try:
            code, out, err = finish(record, TIMEOUTS["fake-live"])
        finally:
            stop_group(record)
        return accept_output("fake-live", code, out, err, local)
    finally:
        stop_group(server)


def execute(only: str, out_dir: Path, theme: str) -> int:
    hidden = parent_secrets()
    blocks = []
    for stage in stage_names(only):
        if stage == "fake-live":
            text = run_fake_live(out_dir, theme, hidden)
        else:
            text = run_simple(stage, commands(stage, out_dir, theme)[0], hidden)
        table = render_table(stage, result_rows(stage, out_dir))
        block = table if not text else text + "\n" + table
        blocks.append(scrub(block, hidden))
    sys.stdout.write("\n".join(blocks))
    if blocks and not blocks[-1].endswith("\n"):
        sys.stdout.write("\n")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = RefreshParser(description="비교 이미지와 광장 녹화를 한 명령으로 갱신한다.")
    parser.add_argument("--only", choices=(*STAGES, "all"), default="all")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--theme", choices=("dark", "light"), default="dark")
    args = parser.parse_args(argv)
    out_dir = normalize_out(args.out_dir)
    rows = planned(args.only, out_dir, args.theme)
    if args.dry_run:
        sys.stdout.write(scrub(render_commands(rows)))
        return 0
    missing = missing_tools()
    if missing:
        print(tool_message(missing), file=sys.stderr)
        return 3
    try:
        return execute(args.only, out_dir, args.theme)
    except RefreshError as exc:
        print(scrub(str(exc)), file=sys.stderr)
        return exc.code


if __name__ == "__main__":
    sys.exit(main())
