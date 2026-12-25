"""공개 토폴로지로 mesh MCP 등록 항목을 만든다."""

import argparse
import fcntl
import json
import os
import shlex
import subprocess
import tempfile
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CLAUDE_NAME = "mesh-memory"
CODEX_NAME = "mesh_memory"
ADAPTER_ARGS = ["-m", "mesh.mcp_adapter"]


def registration_env(bundle, machine):
    topology = json.loads((bundle / "topology.json").read_text(encoding="utf-8"))
    env = {"PYTHONPATH": f"{REPO / 'gateway'}:{REPO}", "MESH_RUN_ID": topology["run_id"]}
    tls = False
    for name, node_id in (
        ("PRIVATE", f"private-{machine}"), ("SHARED", "shared"), ("GATEWAY", "gateway")
    ):
        node = topology["nodes"][node_id]
        host = node["host"]
        if ":" in host and not host.startswith("["):
            host = f"[{host}]"
        env[f"MESH_{name}_URL"] = f"{node['scheme']}://{host}:{node['port']}"
        tls |= node["scheme"] == "https"
    env["MESH_ASSISTANT_KEY_FILE"] = os.environ.get(
        "MESH_ASSISTANT_KEY_FILE", str(bundle / "assistant.json")
    )
    if tls:
        env["MESH_TLS_CA"] = str(bundle / "tls" / "ca.pem")
    return env


def claude_command(python, env):
    command = ["claude", "mcp", "add", "--transport", "stdio", CLAUDE_NAME]
    for name, value in env.items():
        command.extend(["-e", f"{name}={value}"])
    return [*command, "--", python, *ADAPTER_ARGS]


def toml_string(value):
    return json.dumps(value, ensure_ascii=False).replace("\x7f", r"\u007f")


def codex_entry(python, env):
    server = f"mcp_servers.{CODEX_NAME}"
    lines = [
        f"[{server}]",
        f"command = {toml_string(python)}",
        f"args = {json.dumps(ADAPTER_ARGS)}",
        "",
        f"[{server}.env]",
    ]
    lines.extend(f"{name} = {toml_string(value)}" for name, value in env.items())
    return "\n".join(lines) + "\n"


def register_codex(entry):
    directory = Path.home() / ".codex"
    directory.mkdir(mode=0o700, exist_ok=True)
    config = (directory / "config.toml").resolve()
    with (directory / ".mesh-memory.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        exists = config.exists()
        original = config.read_bytes() if exists else b""
        source = original.decode("utf-8")
        if CODEX_NAME in tomllib.loads(source).get("mcp_servers", {}):
            raise SystemExit("Codex에 mesh_memory 항목이 이미 있다.")

        updated = source + ("\n\n" if source else "") + entry
        tomllib.loads(updated)
        if exists:
            with tempfile.NamedTemporaryFile(
                mode="wb", dir=config.parent, prefix="config.toml.", suffix=".bak", delete=False
            ) as backup:
                backup.write(original)

        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=config.parent, delete=False
        ) as staged:
            pending = Path(staged.name)
            try:
                staged.write(updated)
                staged.close()
                pending.replace(config)
            finally:
                pending.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("client", choices=("claude", "codex"))
    parser.add_argument("bundle", type=Path)
    parser.add_argument("assistant", choices=("assistant-A", "assistant-B"))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    try:
        env = registration_env(args.bundle.resolve(), args.assistant[-1])
        if args.dry_run:
            fields = {name: f"${{{name}}}" for name in env}
            print(
                shlex.join(claude_command("${MESH_PYTHON}", fields))
                if args.client == "claude"
                else codex_entry("${MESH_PYTHON}", fields),
                end="\n" if args.client == "claude" else "",
            )
            return

        python = os.environ.get("MESH_PYTHON", str(REPO / "gateway/.venv/bin/python"))
        if args.client == "claude":
            result = subprocess.run(
                claude_command(python, env), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            if result.returncode:
                raise SystemExit("Claude Code 등록에 실패했다. 기존 mesh-memory 항목과 CLI 상태를 확인한다.")
        else:
            register_codex(codex_entry(python, env))
    except (OSError, ValueError, KeyError, TypeError):
        raise SystemExit("등록에 실패했다. 묶음, 비서 이름, CLI와 설정 파일을 확인한다.") from None


if __name__ == "__main__":
    main()
