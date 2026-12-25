"""(속성 ID 없음) LIVE-P680에 연결된 xfail 목록 계약을 확인한다."""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "xfail_inventory.py"


def _module():
    spec = importlib.util.spec_from_file_location("xfail_inventory", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run(*args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_live_p680_strict_and_reason():
    """(속성 ID 없음) 적용된 마커는 strict와 사유를 가지고, pytest.xfail은 사유를 가진다."""
    items, calls = _module().scan(ROOT)
    assert items
    marks = [call for call in calls if call.kind == "mark"]
    imperative = [call for call in calls if call.kind == "imperative"]
    assert all(item.strict is True and item.reason.strip() for item in items)
    assert marks
    assert all(call.strict is True and call.reason_nonempty for call in marks)
    assert imperative
    assert all(call.reason_nonempty for call in imperative)
    known = [call for call in imperative if call.function == "strict_xfail"]
    assert len(known) == 1
    assert known[0].path == "mesh/tests/test_harness_integration.py"
    assert known[0].strict is None


def test_live_p680_missing_mark(tmp_path):
    """(속성 ID 없음) strict 생략과 빈 사유는 목록에 그대로 남는다."""
    directory = tmp_path / "gateway" / "tests"
    directory.mkdir(parents=True)
    (directory / "test_gap.py").write_text(
        "import pytest\n"
        "\n"
        "@pytest.mark.xfail\n"
        "def test_bare():\n"
        "    assert False\n"
        "\n"
        "@pytest.mark.xfail(strict=True, reason=\"\")\n"
        "def test_empty():\n"
        "    assert False\n"
        "\n"
        "@pytest.mark.xfail(reason=\"사유\")\n"
        "def test_loose():\n"
        "    assert False\n",
        encoding="utf-8",
    )
    items, _calls = _module().scan(tmp_path)
    by_name = {item.node.rsplit("::", 1)[-1]: item for item in items}
    assert set(by_name) == {"test_bare", "test_empty", "test_loose"}
    assert by_name["test_bare"].strict is False
    assert by_name["test_bare"].reason == ""
    assert by_name["test_empty"].strict is True
    assert by_name["test_empty"].reason == ""
    assert by_name["test_loose"].strict is False
    assert by_name["test_loose"].reason == "사유"
    assert all(not (item.strict is True and item.reason.strip()) for item in items)


def test_live_p680_deterministic():
    """(속성 ID 없음) 같은 저장소의 마크다운과 JSON은 두 번 실행해도 같다."""
    module = _module()
    items, _calls = module.scan(ROOT)
    markdown = _run()
    markdown_again = _run()
    document = _run("--json")
    document_again = _run("--json")
    assert markdown.returncode == 0, markdown.stderr
    assert document.returncode == 0, document.stderr
    assert markdown.stdout == markdown_again.stdout
    assert document.stdout == document_again.stdout
    assert markdown.stdout == module.markdown(items)
    assert document.stdout == module.json_text(items)
    assert markdown.stdout.startswith(f"건수: {len(items)}\n")
    payload = json.loads(document.stdout)
    assert payload["count"] == len(items)
    assert [row["node"] for row in payload["items"]] == [item.node for item in items]


@pytest.mark.parametrize(
    "options",
    [
        ("--nope",),
        ("extra",),
        ("--json", "--nope"),
    ],
)
def test_live_p680_option_error(options):
    """(속성 ID 없음) 정의되지 않은 옵션은 종료 코드 2이고 표준 출력은 비어 있다."""
    result = _run(*options)
    assert result.returncode == 2
    assert result.stdout == ""
    assert "usage:" in result.stderr
