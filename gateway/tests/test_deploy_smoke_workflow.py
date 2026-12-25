"""LIVE-P490 빌더 컨테이너 안에서 두 표면을 모두 점검하는지 확인한다."""

import re
from pathlib import Path

import pytest


def test_live_p490_checks_demo_endpoints_inside_builder_container():
    yaml = pytest.importorskip("yaml")
    workflow_path = Path(__file__).resolve().parents[2] / ".github/workflows/deploy-smoke.yml"
    workflow = yaml.safe_load(workflow_path.read_text(encoding="utf-8"))
    steps = workflow["jobs"]["smoke"]["steps"]

    for name, surface in (
        ("Check the default MCP surface", "mcp"),
        ("Check demo endpoints inside the builder container", "demo"),
    ):
        [step] = [step for step in steps if step.get("name") == name]
        script = step["run"].replace("\\\n", "")
        assert re.search(
            r'^docker exec "\$container_id" python deploy/endpoint_check\.py\s+'
            rf'--base http://127\.0\.0\.1:8765 --surface {surface}$',
            script,
            re.MULTILINE,
        )
