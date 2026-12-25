import json
from pathlib import Path
import subprocess
import sys

import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "env_template.py"
REQUIRED = {"DEMO_MODE", "GATEWAY_CONNECTION_TOKEN", "GATEWAY_SQLITE_PATH"}
FILLER = "q725_test_value_only"


def run_cli(*args):
    result = subprocess.run(
        [sys.executable, str(SCRIPT), *args], capture_output=True, check=False,
    )
    assert result.stderr == b""
    assert FILLER.encode() not in result.stdout
    return result


def test_live_p566_template_is_sorted_and_reproducible():
    first = run_cli("--print")
    second = run_cli("--print")
    assert first.returncode == second.returncode == 0
    assert first.stdout == second.stdout

    entries = first.stdout.decode("utf-8").strip().split("\n\n")
    names = []
    for entry in entries:
        comment, assignment = entry.splitlines()
        name, value = assignment.split("=", 1)
        names.append(name)
        label = "필수" if name in REQUIRED else "선택"
        prefix = f"# {label} · "
        assert comment.startswith(prefix)
        assert comment[len(prefix):].strip()
        assert value == ""
    assert names == sorted(set(names))
    assert REQUIRED < set(names)
    assert "BUILDER_REQUEST_LOG" in names


@pytest.mark.parametrize(
    ("case", "expected"),
    [
        ("blank", {"empty_required": sorted(REQUIRED)}),
        ("required_only", {}),
        ("mixed", {
            "missing": ["GATEWAY_SQLITE_PATH"],
            "unknown": ["UNRECOGNIZED"],
            "duplicate": ["DEMO_MODE"],
        }),
        ("empty_required", {"empty_required": sorted(REQUIRED)}),
    ],
)
def test_live_p566_check_reports_names_without_values(tmp_path, case, expected):
    path = tmp_path / "builder.env"
    valid = f"# 설정\nDEMO_MODE=1\nGATEWAY_CONNECTION_TOKEN=prefix\u2028{FILLER}=extra\n"
    if case == "blank":
        path.write_bytes(run_cli("--print").stdout)
    else:
        inputs = {
            "required_only": valid + f"GATEWAY_SQLITE_PATH={FILLER}\n",
            "mixed": valid + f"DEMO_MODE={FILLER}\nUNRECOGNIZED={FILLER}\n",
            "empty_required": (
                'DEMO_MODE= "" # 빈 문자열\n'
                "GATEWAY_CONNECTION_TOKEN=  \n"
                "GATEWAY_SQLITE_PATH= # 빈 경로\n"
            ),
        }
        path.write_text(inputs[case], encoding="utf-8")

    report = dict.fromkeys(("missing", "unknown", "duplicate", "empty_required", "invalid_lines"), [])
    report.update(expected)
    plain = run_cli("--check", str(path))
    structured = run_cli("--check", str(path), "--json")
    assert plain.returncode == structured.returncode == int(bool(expected))
    assert plain.stdout.decode().splitlines() == [
        f"{category} {item}" for category, items in report.items() for item in items
    ]
    assert json.loads(structured.stdout) == report


def test_live_p566_help():
    result = run_cli("--help")
    assert result.returncode == 0
    assert result.stdout.startswith(b"Usage")
