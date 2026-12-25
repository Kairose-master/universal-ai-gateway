"""LIVE-P545 시나리오 목록의 실행 가능 모듈 일치와 재현성을 확인한다."""

import json
import pkgutil
import subprocess
import sys
from pathlib import Path

import mesh.scenarios


def test_live_p545_scenarios_list():
    repo = Path(__file__).resolve().parents[2]

    def run(module, *args):
        return subprocess.run(
            [sys.executable, "-m", module, *args],
            cwd=repo,
            capture_output=True,
            timeout=30,
        )

    executable_names = {
        module.name
        for module in pkgutil.iter_modules(mesh.scenarios.__path__)
        if not module.ispkg
        and module.name != "__main__"
        and run(f"mesh.scenarios.{module.name}", "--help").returncode == 0
    }

    outputs = []
    for flags in ((), ("--json",)):
        first = run("mesh.scenarios", "--list", *flags)
        second = run("mesh.scenarios", "--list", *flags)
        assert first.returncode == second.returncode == 0
        assert first.stdout == second.stdout
        assert first.stderr == second.stderr == b""
        outputs.append(first.stdout)

    rows = [line.split("\t", 1) for line in outputs[0].decode("utf-8").splitlines()]
    assert executable_names
    assert [name for name, _ in rows] == sorted(executable_names)
    assert all(description.strip() for _, description in rows)
    assert json.loads(outputs[1]) == [
        {"name": name, "description": description} for name, description in rows
    ]
