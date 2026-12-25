"""(속성 ID 없음) LIVE-P614에 연결된 Git 소스 빌드 준비를 확인한다."""

import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/builder_git_build_check.py"
SENTINEL = "q767-sentinel-value"
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
CLOCK = re.compile(r"\d{2}:\d{2}:\d{2}")
ABSOLUTE = re.compile(
    r"(?:^|[\s\"'=])/(?:home|tmp|workspace|usr|opt|var|app|private)(?:/|[\s\"']|$)"
)
TOKEN_MARKERS = ("q767-owner-a", "q767-owner-b", "q767-owner-c", "q767-orchestrator")


def _module():
    spec = importlib.util.spec_from_file_location("builder_git_build_check", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run(*args, cwd=None, timeout=180):
    env = os.environ.copy()
    env["Q767_SENTINEL"] = SENTINEL
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=cwd or ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def _assert_clean(text):
    assert SENTINEL not in text
    for marker in TOKEN_MARKERS:
        assert marker not in text
    assert DATE.search(text) is None
    assert CLOCK.search(text) is None
    assert ABSOLUTE.search(text) is None


def test_live_p614_help_and_usage():
    """(속성 ID 없음) 도움말은 Usage와 종료 코드 0이고, 잘못된 인자는 종료 코드 2다."""
    help_result = _run("--help")
    assert help_result.returncode == 0
    assert help_result.stdout.lower().startswith("usage:")
    _assert_clean(help_result.stdout + help_result.stderr)

    unknown = _run("--no-such-option")
    assert unknown.returncode == 2
    _assert_clean(unknown.stdout + unknown.stderr)

    context = _run("--context", "sideways")
    assert context.returncode == 2
    _assert_clean(context.stdout + context.stderr)


def test_live_p614_check_count():
    """(속성 ID 없음) 점검 항목은 10개이고 JSON이 그 순서를 유지한다."""
    names = _module().CHECK_NAMES
    assert len(names) == 10
    result = _run("--json")
    assert result.returncode == 0
    payload = json.loads(result.stdout)
    assert [item["name"] for item in payload["checks"]] == list(names)
    assert payload["context"] == "root"
    assert payload["ok"] is True
    _assert_clean(result.stdout + result.stderr)


def test_live_p614_repeat_json():
    """(속성 ID 없음) 같은 JSON 입력을 두 번 실행하면 표준 출력이 같다."""
    first = _run("--context", "root", "--json")
    second = _run("--context", "root", "--json")
    assert first.returncode == second.returncode == 0
    assert first.stdout == second.stdout
    assert json.loads(first.stdout)["ok"] is True
    _assert_clean(first.stdout + second.stdout)


def test_live_p614_missing_copy_source(tmp_path):
    """(속성 ID 없음) 임시 저장소에서 COPY 원본이 없으면 실패한다."""
    repo = tmp_path / "repo"
    deploy = repo / "deploy"
    deploy.mkdir(parents=True)
    (deploy / "Dockerfile").write_text(
        "FROM python:3.12-slim\n"
        "COPY missing.py /opt/app/\n"
        "USER 10001:10001\n"
        "ENV BUILDER_PORT=8765\n"
        "EXPOSE 8765\n",
        encoding="utf-8",
    )
    (deploy / "Dockerfile.dockerignore").write_text("**\n!missing.py\n", encoding="utf-8")
    (deploy / "requirements.lock").write_text("example==1.0.0\n", encoding="utf-8")
    git = subprocess.run(["git", "init"], cwd=repo, capture_output=True, text=True)
    assert git.returncode == 0, git.stderr
    added = subprocess.run(["git", "add", "."], cwd=repo, capture_output=True, text=True)
    assert added.returncode == 0, added.stderr

    result = _run("--json", cwd=repo, timeout=60)
    assert result.returncode == 1
    payload = json.loads(result.stdout)
    copy = next(item for item in payload["checks"] if item["name"] == "copy-sources")
    assert copy["ok"] is False
    assert "missing.py" in copy["missing"]
    assert len(payload["checks"]) == 10
    _assert_clean(result.stdout + result.stderr)


def test_live_p614_output_omits_forbidden():
    """(속성 ID 없음) 텍스트 출력에 시각, 절대 경로, 환경 변수 값이 없다."""
    result = _run("--context", "root")
    assert result.returncode == 0
    assert result.stdout.startswith("context=root\n")
    assert result.stdout.count("=pass\n") == 10
    _assert_clean(result.stdout + result.stderr)
