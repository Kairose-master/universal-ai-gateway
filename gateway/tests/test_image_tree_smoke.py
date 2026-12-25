"""LIVE-P599 이미지 트리 점검의 CLI와 HTTP 재현성을 확인한다."""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts/image_tree_smoke.py"
KEYS = {"ok", "file_count", "steps", "audit_roots", "missing_modules"}
OMITTED = {
    "mesh.harness_audit", "mesh.harness_plaza",
    "sdk.assistant_adapters.plaza_attach", "web.harness.api",
}


def _cli(*args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True, text=True, timeout=180,
    )


def test_live_p599_help_and_argument_error():
    """(속성 ID 없음) 도움말과 잘못된 인자를 확인한다."""
    help_result = _cli("--help")
    assert help_result.returncode == 0
    assert help_result.stdout.startswith("Usage:")
    invalid = _cli("--unknown")
    assert invalid.returncode == 2
    assert "--unknown" in invalid.stderr


def test_live_p599_json_keys(capsys):
    """(속성 ID 없음) 결과 주입으로 JSON 출력 키를 확인한다."""
    spec = importlib.util.spec_from_file_location("image_tree_smoke", SCRIPT)
    smoke = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(smoke)
    result = {
        "ok": True, "file_count": 1, "steps": [],
        "audit_roots": {}, "missing_modules": [],
    }
    assert smoke.main(["--json"], run=lambda: result) == 0
    assert json.loads(capsys.readouterr().out).keys() == KEYS


class PlazaImageOmission(AssertionError):
    """현재 COPY와 ignore 규칙에서 광장 파일이 빠져 있다."""


@pytest.mark.xfail(
    strict=True, raises=PlazaImageOmission,
    reason="광장 COPY와 재포함 규칙이 빠져 /plaza 요청이 모두 404를 반환한다.",
)
def test_live_p599_image_smoke():
    """동일한 복사 규칙과 시드에서 단계 결과와 감사 루트를 비교한다."""
    first, second = _cli("--json"), _cli("--json")
    assert first.stdout == second.stdout
    assert first.returncode == second.returncode
    result = json.loads(first.stdout)
    assert result.keys() == KEYS
    assert result["file_count"] > 0
    health, *plaza = result["steps"]
    assert health == {"step": "healthz", "status": 200, "result": "PASS"}
    assert [step["step"] for step in plaza] == [
        "plaza", "plaza-css", "plaza-js", "state", "attach-owner-A",
        "attach-owner-B", "attach-owner-C", "advance", "confirm", "audit",
    ]
    if set(result["missing_modules"]) == OMITTED:
        assert first.returncode == 1
        assert result["ok"] is False
        assert "web.harness.api" in result["missing_modules"]
        assert all(step["status"] == 404 and step["result"] == "FAIL" for step in plaza)
        assert result["audit_roots"] == {}

        raise PlazaImageOmission("COPY 누락으로 감사 루트를 조회할 수 없다.")

    assert first.returncode == 0
    assert result["ok"] is True
    assert result["audit_roots"] == json.loads(second.stdout)["audit_roots"]
    assert result["audit_roots"]
