"""LIVE-P546 모듈 버전과 doctor 표의 계약을 확인한다."""

from __future__ import annotations

import os
import platform
import subprocess
import sys
from pathlib import Path

from assistant_adapters import __version__
from assistant_adapters.__main__ import ITEM_NAMES, run

ROOT = Path(__file__).resolve().parents[2]
SENTINEL = "synthetic-live-p546-value"
ITEMS = {
    "python",
    "adapters.openai_names",
    "gateway.crypto",
    "gateway.enforce",
    "gateway.intent",
    "gateway.jcs",
    "gateway.projection",
    "gateway.types",
    "GATEWAY_DEMO_BASE_URL",
    "GATEWAY_HOST",
    "GATEWAY_PORT",
}


def _env(tmp_path: Path, **extra: str) -> dict[str, str]:
    env = {
        "PATH": os.environ["PATH"],
        "HOME": str(tmp_path),
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONHASHSEED": "0",
        "PYTHONPATH": os.pathsep.join((str(ROOT / "sdk"), str(ROOT / "gateway"))),
        "OPENAI_API_KEY": SENTINEL,
        "ANTHROPIC_API_KEY": SENTINEL,
        "GATEWAY_CONNECTION_TOKEN": SENTINEL,
    }
    env.update(extra)
    return env


def _run(tmp_path: Path, *args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "assistant_adapters", *args],
        cwd=tmp_path,
        env=env if env is not None else _env(tmp_path),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=30,
    )


def _rows(stdout: str) -> list[tuple[str, str, str]]:
    lines = stdout.splitlines()
    assert lines[0] == "| 항목 | 판정 | 내용 |"
    assert lines[1] == "| --- | --- | --- |"
    rows = []
    for line in lines[2:]:
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        assert len(cells) == 3, line
        assert all(cells), line
        rows.append((cells[0], cells[1], cells[2]))
    assert stdout.endswith("\n")
    assert [row[0] for row in rows] == list(ITEM_NAMES)
    return rows


def _assert_clean(result: subprocess.CompletedProcess[str]) -> None:
    assert SENTINEL not in result.stdout
    assert SENTINEL not in result.stderr
    assert result.stderr == ""


def test_live_p546_version_line(tmp_path):
    """LIVE-P546 버전은 패키지 버전 한 줄이고 두 실행의 바이트가 같다."""
    env = _env(tmp_path, GATEWAY_DEMO_BASE_URL=f"http://127.0.0.1:8000/?key={SENTINEL}")
    first = _run(tmp_path, "--version", env=env)
    second = _run(tmp_path, "--version", env=env)

    assert first.returncode == 0
    assert first.stdout == f"{__version__}\n"
    assert first.stdout == "0.1.0\n"
    _assert_clean(first)
    assert second.returncode == first.returncode
    assert second.stdout == first.stdout
    assert second.stderr == first.stderr


def test_live_p546_doctor_table(tmp_path):
    """LIVE-P546 정상 환경의 항목 집합, 키 값 미출력, 바이트 일치를 확인한다."""
    env = _env(
        tmp_path,
        GATEWAY_HOST="127.0.0.1",
        GATEWAY_PORT="8000",
        GATEWAY_DEMO_BASE_URL=f"http://127.0.0.1:8000/?key={SENTINEL}",
    )
    first = _run(tmp_path, "doctor", env=env)
    second = _run(tmp_path, "doctor", env=env)
    rows = _rows(first.stdout)

    assert first.returncode == 0
    assert {row[0] for row in rows} == ITEMS
    assert len(rows) == len(ITEMS)
    assert rows[0] == ("python", "PASS", platform.python_version())
    assert all(verdict == "PASS" and detail == "임포트 가능" for _, verdict, detail in rows[1:8])
    assert all(verdict == "PASS" and detail == "설정" for _, verdict, detail in rows[8:])
    _assert_clean(first)
    assert second.returncode == first.returncode
    assert second.stdout == first.stdout
    assert second.stderr == first.stderr


def test_live_p546_missing_server_env(tmp_path):
    """LIVE-P546 서버 주소 환경 변수가 없으면 종료 코드 1이고 값은 출력하지 않는다."""
    env = _env(tmp_path)
    first = _run(tmp_path, "doctor", env=env)
    second = _run(tmp_path, "doctor", env=env)
    rows = {item: (verdict, detail) for item, verdict, detail in _rows(first.stdout)}

    assert first.returncode == 1
    assert set(rows) == ITEMS
    for name in ("GATEWAY_DEMO_BASE_URL", "GATEWAY_HOST", "GATEWAY_PORT"):
        assert rows[name] == ("FAIL", "미설정")
    assert all(rows[name] == ("PASS", "임포트 가능") for name in ITEMS if name.startswith(("gateway.", "adapters.")))
    _assert_clean(first)
    assert second.returncode == first.returncode
    assert second.stdout == first.stdout
    assert second.stderr == first.stderr

    spaced = _env(
        tmp_path,
        GATEWAY_HOST="   ",
        GATEWAY_PORT="8000",
        GATEWAY_DEMO_BASE_URL="http://127.0.0.1:8000",
    )
    spaced_result = _run(tmp_path, "doctor", env=spaced)
    spaced_rows = {item: (verdict, detail) for item, verdict, detail in _rows(spaced_result.stdout)}
    assert spaced_result.returncode == 1
    assert spaced_rows["GATEWAY_HOST"] == ("FAIL", "미설정")
    assert SENTINEL not in spaced_result.stdout
    assert SENTINEL not in spaced_result.stderr


def test_live_p546_failed_import(tmp_path):
    """LIVE-P546 의존 모듈을 불러오지 못하면 종료 코드 1이고 예외 문구를 남기지 않는다."""
    package = tmp_path / "adapters"
    package.mkdir()
    (package / "__init__.py").write_text(
        "import pkgutil\n__path__ = pkgutil.extend_path(__path__, __name__)\n",
        encoding="utf-8",
    )
    (package / "openai_names.py").write_text(
        f"raise ImportError({SENTINEL!r})\n",
        encoding="utf-8",
    )
    env = _env(
        tmp_path,
        GATEWAY_HOST="127.0.0.1",
        GATEWAY_PORT="8000",
        GATEWAY_DEMO_BASE_URL="http://127.0.0.1:8000",
    )
    env["PYTHONPATH"] = os.pathsep.join((str(tmp_path), str(ROOT / "sdk"), str(ROOT / "gateway")))
    first = _run(tmp_path, "doctor", env=env)
    second = _run(tmp_path, "doctor", env=env)
    rows = {item: (verdict, detail) for item, verdict, detail in _rows(first.stdout)}

    assert first.returncode == 1
    assert rows["adapters.openai_names"] == ("FAIL", "임포트 불가")
    assert rows["gateway.crypto"] == ("PASS", "임포트 가능")
    _assert_clean(first)
    assert second.stdout == first.stdout
    assert second.stderr == first.stderr
    assert second.returncode == first.returncode


def test_live_p546_old_python_exits_1(monkeypatch, capsys):
    """LIVE-P546 파이썬 3.11 미만은 종료 코드 1이다."""
    import assistant_adapters.__main__ as entry

    monkeypatch.setattr(entry.sys, "version_info", (3, 10, 9, "final", 0))
    code = run(
        ["doctor"],
        environ={
            "GATEWAY_HOST": "127.0.0.1",
            "GATEWAY_PORT": "8000",
            "GATEWAY_DEMO_BASE_URL": f"http://127.0.0.1:8000/?key={SENTINEL}",
            "OPENAI_API_KEY": SENTINEL,
        },
    )
    captured = capsys.readouterr()
    rows = {item: (verdict, detail) for item, verdict, detail in _rows(captured.out)}

    assert code == 1
    assert rows["python"] == ("FAIL", "3.10.9")
    assert SENTINEL not in captured.out
    assert SENTINEL not in captured.err
    assert captured.err == ""
