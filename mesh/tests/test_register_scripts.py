"""P200 등록 미리보기의 재현성과 자격 증명 값 미노출을 확인한다."""

import json
import os
import re
import subprocess
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def test_p200_registration_preview(tmp_path):
    bundle = tmp_path / "machine-B"
    bundle.mkdir()
    marker = "ab" * 32
    topology = {
        "run_id": marker,
        "nodes": {
            name: {"scheme": "https", "host": "test.invalid", "port": port}
            for name, port in (("gateway", 9100), ("shared", 9101), ("private-B", 9112))
        },
    }
    (bundle / "topology.json").write_text(json.dumps(topology), encoding="utf-8")
    (bundle / "secrets.json").write_text(json.dumps({"token": marker}), encoding="utf-8")
    env = {
        **os.environ,
        "HOME": str(tmp_path),
        "MESH_ASSISTANT_KEY_FILE": str(bundle / marker),
        "MESH_PYTHON": str(tmp_path / marker),
    }
    names = {
        "PYTHONPATH", "MESH_PYTHON", "MESH_RUN_ID", "MESH_PRIVATE_URL", "MESH_SHARED_URL",
        "MESH_GATEWAY_URL", "MESH_ASSISTANT_KEY_FILE", "MESH_TLS_CA",
    }
    for script, registration in (
        ("register_claude_code.sh", "claude mcp add --transport stdio mesh-memory"),
        ("register_codex.sh", "[mcp_servers.mesh_memory]"),
    ):
        command = [str(SCRIPTS / script), str(bundle), "assistant-B", "--dry-run"]
        first, second = [
            subprocess.run(command, env=env, capture_output=True, check=True)
            for _ in range(2)
        ]
        assert first.stdout == second.stdout
        assert first.stderr == second.stderr == b""
        preview = first.stdout.decode()
        assert registration in preview
        assert set(re.findall(r"\$\{([A-Z_]+)\}", preview)) == names
        assert not re.search(r"[0-9a-fA-F]{32,}", preview)
    assert not (tmp_path / ".codex").exists()
