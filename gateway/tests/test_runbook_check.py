"""LIVE-P688의 명령 검증과 실제 광장 실행의 감사 루트를 확인한다."""

import json
import os
import shutil
import signal
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CHECKER = ROOT / "scripts/runbook_check.py"


@pytest.mark.parametrize(
    ("command", "status", "message"),
    [
        ('setsid --wait python scripts/example.py \\\n  "--known=42" && python -m json.tool --indent 2', 0, "통과"),
        ("python scripts/absent.py", 1, "파일 없음"),
        ('python scripts/example.py "--know"', 1, "없는 옵션 --know"),
        ("python -m q842_missing_module", 1, "도움말 종료 코드 1"),
        ("bash scripts/bad.sh", 1, "도움말 종료 코드 7"),
    ],
)
def test_live_p688_runbook_check(tmp_path, command, status, message):
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    shutil.copyfile(CHECKER, scripts / CHECKER.name)
    (scripts / "example.py").write_text(
        "import argparse\n"
        "parser = argparse.ArgumentParser()\n"
        "parser.add_argument('--known')\n"
        "parser.parse_args()\n",
        encoding="utf-8",
    )
    (scripts / "bad.sh").write_text("exit 7\n", encoding="utf-8")
    runbook = tmp_path / "runbook.md"
    runbook.write_text(
        "python scripts/outside.py\n\n\x60\x60\x60bash\n"
        f"{command}\n# python scripts/comment.py\n\x60\x60\x60\n",
        encoding="utf-8",
    )
    result = subprocess.run(
        [sys.executable, str(scripts / CHECKER.name), str(runbook)],
        cwd=ROOT, capture_output=True, text=True, timeout=30, check=False,
    )
    assert result.returncode == status, result.stdout + result.stderr
    assert "| 줄 | 명령 | 결과 |" in result.stdout
    assert message in result.stdout
    assert "outside.py" not in result.stdout and "comment.py" not in result.stdout
    if status == 0:
        assert result.stdout.count("| 통과 |") == 2


def test_live_p688_harness_audit_roots_repeat(tmp_path):
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(map(str, (ROOT / "gateway", ROOT)))}
    roots = []
    for name in ("first", "second"):
        directory = tmp_path / name
        with subprocess.Popen(
            [sys.executable, "-m", "mesh.harness_plaza",
             "--dir", str(directory), "--seed", "42", "--owners", "3", "--auto", "--json"],
            cwd=ROOT, env=env, stdout=subprocess.PIPE, start_new_session=True,
        ) as process:
            try:
                plaza, _ = process.communicate(timeout=120)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                raise
        assert process.returncode == 0
        result = json.loads(plaza)
        assert result["state"]["done"]
        summary = result["audit"]
        assert summary["ok"]
        assert len(summary["nodes"]) == 5
        roots.append({node: value["audit_root"] for node, value in summary["nodes"].items()})
    assert roots[0] == roots[1]
