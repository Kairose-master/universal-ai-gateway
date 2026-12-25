"""(속성 ID 없음) LIVE-P575에 연결된 재현 스크립트의 종료 코드를 확인한다."""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "harness_plaza_repro.sh"


def _env(extra: dict[str, str]) -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHON"] = sys.executable
    env.pop("HARNESS_PLAZA_CMD", None)
    env.update(extra)
    return env


def _run(tmp_path: Path, extra: dict[str, str], *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(SCRIPT), *args],
        cwd=tmp_path,
        env=_env(extra),
        capture_output=True,
        text=True,
    )


def _mock(path: Path, body: str) -> None:
    path.write_text(body, encoding="utf-8")
    path.chmod(0o755)


def test_live_p575_repro_help(tmp_path: Path) -> None:
    result = _run(tmp_path, {}, "--help")
    assert result.returncode == 0
    assert result.stdout.startswith("Usage:")
    assert "harness-plaza repro OK" not in result.stdout
    assert list(tmp_path.iterdir()) == []


def test_live_p575_repro_match(tmp_path: Path) -> None:
    mock = tmp_path / "same.sh"
    log = tmp_path / "dirs.txt"
    _mock(
        mock,
        "#!/bin/sh\n"
        "dir=\n"
        "prev=\n"
        "while [ $# -gt 0 ]; do\n"
        "    if [ \"$prev\" = \"--dir\" ]; then\n"
        "        dir=$1\n"
        "    fi\n"
        "    prev=$1\n"
        "    shift\n"
        "done\n"
        "printf '%s\\n' \"$dir\" >> \"$HARNESS_PLAZA_LOG\"\n"
        "printf '%s\\n' '{\"ok\":true}'\n",
    )
    result = _run(tmp_path, {"HARNESS_PLAZA_CMD": str(mock), "HARNESS_PLAZA_LOG": str(log)})
    assert result.returncode == 0
    assert result.stdout == "harness-plaza repro OK\n"
    assert result.stderr == ""
    lines = log.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert lines[0] != lines[1]
    assert lines[0].startswith("/") and lines[1].startswith("/")


def test_live_p575_repro_differ(tmp_path: Path) -> None:
    mock = tmp_path / "differ.sh"
    _mock(
        mock,
        "#!/bin/sh\n"
        "dir=\n"
        "prev=\n"
        "while [ $# -gt 0 ]; do\n"
        "    if [ \"$prev\" = \"--dir\" ]; then\n"
        "        dir=$1\n"
        "    fi\n"
        "    prev=$1\n"
        "    shift\n"
        "done\n"
        "printf '%s\\n' \"$dir\"\n",
    )
    result = _run(tmp_path, {"HARNESS_PLAZA_CMD": str(mock)})
    assert result.returncode == 1
    assert "harness-plaza repro OK" not in result.stdout


def test_live_p575_repro_missing(tmp_path: Path) -> None:
    result = _run(tmp_path, {"HARNESS_PLAZA_CMD": str(tmp_path / "missing.sh")})
    assert result.returncode == 2
    assert result.stdout == ""
    assert result.stderr == "주입한 모의 실행 파일이 없다.\n"
