"""(속성 ID 없음) LIVE-P673에 연결된 pytest 실행 시간 보고를 확인한다."""

from pathlib import Path
import subprocess
import sys

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "slow_tests_report.py"


def run_report(*args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *map(str, args)],
        capture_output=True,
        text=True,
        timeout=10,
    )


def test_live_p673_table_and_determinism(tmp_path):
    first = tmp_path / "first.log"
    first.write_text(
        "============================= captured stdout =============================\n"
        "99.00s call     web/harness/tests/test_ui.py::test_captured_output\n"
        "============================= slowest 40 durations =============================\n"
        "8.20s call     web/harness/tests/test_ui.py::test_ui\n"
        "3.00s teardown gateway/tests/test_demo.py::test_z\n"
        "0.05s setup    gateway/tests/test_demo.py::test_z\n"
        "42 passed in 12.00s\n",
        encoding="utf-8",
    )
    second = tmp_path / "second.log"
    second.write_text(
        "\x1b[32m3.00s call     gateway/tests/test_demo.py::test_a[a|b]\x1b[0m\n"
        "1.00s setup    mesh/tests/test_demo.py::test_mesh\n",
        encoding="utf-8",
    )
    options = ("--top", "1", "--min-seconds", "3")
    result = run_report(first, second, *options)
    assert result.returncode == 0, result.stderr
    assert result.stdout == (
        "## gateway\n\n"
        "| 시험 노드 | 단계 | 초 |\n"
        "| --- | --- | ---: |\n"
        "| gateway/tests/test_demo.py::test_a[a\\|b] | call | 3.00 |\n\n"
        "## web\n\n"
        "| 시험 노드 | 단계 | 초 |\n"
        "| --- | --- | ---: |\n"
        "| web/harness/tests/test_ui.py::test_ui | call | 8.20 |\n"
    )
    assert run_report(first, second, *options).stdout == result.stdout
    assert run_report(second, first, *options).stdout == result.stdout


@pytest.mark.parametrize(
    "options",
    [
        ("--top", "0"),
        ("--top", "1.5"),
        ("--min-seconds", "-1"),
        ("--min-seconds", "NaN"),
        ("--min-seconds", "Infinity"),
        ("--min-seconds", "bad"),
        ("--unknown",),
        ("--top",),
    ],
)
def test_live_p673_option_error(tmp_path, options):
    source = tmp_path / "durations.log"
    source.write_text("1.00s call test_demo.py::test_demo\n", encoding="utf-8")
    result = run_report(source, *options)
    assert result.returncode == 2
    assert result.stdout == ""
    assert "usage:" in result.stderr
