"""Check local builder prerequisites without starting the builder.

Run with python -B deploy/startup_check.py. Set BUILDER_PORT to check a
port other than 8765. The data directory is the parent of GATEWAY_SQLITE_PATH
when set, or the system temporary directory used by deploy/run_local.sh.
"""

import importlib
import os
from pathlib import Path
import socket
import sys
import tempfile

MIN_PYTHON = (3, 11)
REQUIRED_MODULES = (
    "fastapi", "uvicorn", "cryptography", "httpx", "jsonschema",
    "pydantic", "mcp", "cedarpy",
)


def check_python():
    if sys.version_info < MIN_PYTHON:
        raise RuntimeError("Python 3.11 or newer is required")


def check_imports():
    failed = []
    for module in REQUIRED_MODULES:
        try:
            importlib.import_module(module)
        except Exception:
            failed.append(module)
    if failed:
        raise RuntimeError("could not import " + ", ".join(failed))


def check_data_directory():
    sqlite_path = os.environ.get("GATEWAY_SQLITE_PATH")
    directory = Path(sqlite_path).parent if sqlite_path else tempfile.gettempdir()
    with tempfile.NamedTemporaryFile(dir=directory, prefix=".builder-startup-") as probe:
        probe.write(b"startup check")
        probe.flush()


def check_port():
    digits = os.environ.get("BUILDER_PORT", "8765").lstrip("0")
    if not (digits.isascii() and digits.isdecimal() and len(digits) <= 5):
        raise ValueError("BUILDER_PORT must be an integer between 1 and 65535")
    port = int(digits)
    if port > 65535:
        raise ValueError("BUILDER_PORT must be an integer between 1 and 65535")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        try:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            probe.bind(("127.0.0.1", port))
        except OSError as exc:
            raise RuntimeError(f"127.0.0.1:{port}: {exc.strerror}") from exc


def main():
    if sys.argv[1:] in (["-h"], ["--help"]):
        print("Usage: python deploy/startup_check.py")
        print("로컬 빌더의 기동 요건을 검사한다.")
        return 0

    if "--strict" in sys.argv[1:]:
        if __package__:
            from .env_check import check_token_table
        else:
            from env_check import check_token_table

        if check_token_table(os.environ.get("GATEWAY_CONNECTION_TOKEN", "")):
            return 1

    status = 0
    for name, check in (
        ("python", check_python),
        ("imports", check_imports),
        ("data_directory", check_data_directory),
        ("port", check_port),
    ):
        try:
            check()
        except (OSError, RuntimeError, ValueError) as exc:
            print(f"FAIL {name}: {' '.join(str(exc).splitlines())}")
            status = 1
        else:
            print(f"OK {name}")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
