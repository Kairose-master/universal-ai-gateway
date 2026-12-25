"""Generate a local registry and its pinned executable beside the output file."""

import json
import shlex
import sys
from pathlib import Path

from gateway.external_mcp import definition_hash

from .demo_calendar_server import TOOLS

HERE = Path(__file__).resolve().parent


def build_registry(out_path: str | Path, python: str = sys.executable) -> Path:
    """Write the registry and return its absolute path. The call log has suffix .calls."""
    out_path = Path(out_path).resolve()
    executable = out_path.with_suffix(out_path.suffix + ".peer")
    interpreter = shlex.quote(str(Path(python).absolute()))
    # env -S also supports interpreters whose absolute path contains spaces.
    _, source = (HERE / "demo_calendar_server.py").read_bytes().split(b"\n", 1)
    executable.write_bytes(f"#!/usr/bin/env -S {interpreter} -I\n".encode() + source)
    executable.chmod(0o700)

    registry = json.loads((HERE / "registry.template.json").read_text(encoding="utf-8"))
    server = registry["servers"][0]
    paths = {"{{server}}": executable, "{{call_log}}": out_path.with_suffix(".calls")}
    command = [str(paths[arg]) for arg in server["command"]]
    server["command"] = command
    for tool in server["tools"]:
        tool["definition_hash"] = definition_hash(TOOLS[tool["upstream_name"]], command)
    out_path.write_text(json.dumps(registry, indent=2) + "\n", encoding="utf-8")
    return out_path
