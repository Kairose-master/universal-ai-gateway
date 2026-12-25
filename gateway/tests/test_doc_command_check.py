"""LIVE-P689 문서 명령의 경로, 옵션, 환경 변수 이름을 확인한다."""

import json
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
CHECKER = ROOT / "scripts/doc_command_check.py"


def run_checker(*args):
    return subprocess.run(
        [sys.executable, str(CHECKER), *map(str, args)],
        cwd=ROOT, capture_output=True, text=True, timeout=120,
    )


@pytest.mark.parametrize(
    ("command", "failures"),
    [
        ("python scripts/example.py --known", []),
        ("python scripts/missing.py --known", [("경로", "scripts/missing.py")]),
        ("python scripts/example.py \\\n  --unknown", [("옵션", "scripts/example.py --unknown")]),
        ("BUILDER_UNKNOWN=ignored python scripts/example.py --known",
         [("환경 변수", "BUILDER_UNKNOWN")]),
    ],
    ids=["valid", "missing-path", "missing-option", "unknown-environment"],
)
def test_live_p689_examples(tmp_path, monkeypatch, command, failures):
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    (scripts / "example.py").write_text(
        "import argparse\n"
        "import os\n"
        "assert 'BUILDER_TEST_SETTING' not in os.environ\n"
        "parser = argparse.ArgumentParser()\n"
        "parser.add_argument('--known')\n"
        "parser.parse_args()\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("BUILDER_TEST_SETTING", "fixture-value")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    subprocess.run(["git", "add", "scripts/example.py"], cwd=tmp_path, check=True)
    (tmp_path / "example.md").write_text(
        f"`scripts/example.py`\n`BUILDER_TEST_SETTING`\n\n```sh\n{command}\n```\n",
        encoding="utf-8",
    )

    result = run_checker("--root", tmp_path, "--json", "example.md")
    assert result.returncode == bool(failures), result.stderr
    rows = json.loads(result.stdout)
    assert [(row["kind"], row["target"]) for row in rows if not row["ok"]] == failures
    assert any(row["ok"] and row["line"] == 1 for row in rows)
    assert any(row["ok"] and row["line"] == 2 for row in rows)
    assert "fixture-value" not in result.stdout


def test_live_p689_repository_documents():
    result = run_checker("--json")
    rows = json.loads(result.stdout)
    assert result.returncode == 0, [row for row in rows if not row["ok"]]
    assert {row["document"] for row in rows} >= {
        "README.md", "mesh/README.md", "deploy/BUILDER.md", "handoff/builder-open-guide.md",
    }


@pytest.mark.parametrize(
    "script",
    [
        pytest.param(
            "deploy/env_check.py",
            marks=pytest.mark.xfail(
                strict=True, raises=AssertionError,
                reason="deploy/env_check.py은 --strict를 처리하며 도움말에서 이 옵션을 빠뜨린다.",
            ),
        ),
        pytest.param(
            "deploy/startup_check.py",
            marks=pytest.mark.xfail(
                strict=True, raises=AssertionError,
                reason="deploy/startup_check.py은 --strict를 처리하며 도움말에서 이 옵션을 빠뜨린다.",
            ),
        ),
    ],
)
def test_live_p689_strict_option_help(script):
    result = subprocess.run(
        [sys.executable, script, "--help"], cwd=ROOT,
        env={"LC_ALL": "C.UTF-8"}, capture_output=True, text=True, check=True,
    )
    assert "--strict" in result.stdout
