"""LIVE-P509 스크립트의 문법과 셸 시작 줄을 검사한다."""

import py_compile
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
MINIMUM_COUNTS = {
    "scripts/*.sh": 2,
    "gateway/scripts/*.sh": 3,
    "scripts/*.py": 8,
    "gateway/scripts/*.py": 23,
}
EXEMPT: set[str] = set()
STRICT_SET = re.compile(
    rb"^[ \t]*set[ \t]+(?:-[a-zA-Z]+[ \t]+)*"
    rb"(?:-[a-zA-Z]*[eu][a-zA-Z]*|-o[ \t]+(?:errexit|nounset))"
    rb"(?=[ \t;]|$)"
)


def test_live_p509_scripts_syntax(tmp_path):
    errors = []
    for pattern, minimum in MINIMUM_COUNTS.items():
        scripts = sorted(path for path in ROOT.glob(pattern) if path.is_file())
        if len(scripts) < minimum:
            errors.append(f"{pattern} 검사 대상 {len(scripts)}개 (최소 {minimum}개)")
        for path in scripts:
            name = path.relative_to(ROOT).as_posix()
            if path.suffix == ".py":
                try:
                    py_compile.compile(
                        str(path),
                        cfile=str(tmp_path / name.replace("/", "_")) + "c",
                        dfile=name,
                        doraise=True,
                    )
                except py_compile.PyCompileError as exc:
                    errors.append(str(exc))
                continue

            result = subprocess.run(
                ["bash", "-n", name], cwd=ROOT, capture_output=True, text=True
            )
            if result.returncode:
                errors.append(f"{name} bash -n 종료 코드 {result.returncode}\n{result.stderr}")
            lines = path.read_bytes().splitlines()
            if not lines or not re.match(rb"^#![ \t]*\S", lines[0]):
                errors.append(f"{name} 첫 줄에 shebang이 필요하다")
            if name not in EXEMPT and not any(STRICT_SET.match(line) for line in lines):
                errors.append(f"{name}에 set -e 또는 set -u 계열 줄이 필요하다")

    if errors:
        pytest.fail("\n".join(errors), pytrace=False)
