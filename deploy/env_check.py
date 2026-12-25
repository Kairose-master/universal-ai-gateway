"""Check builder environment settings without starting the app."""

import os
import stat
import sys
from collections.abc import Mapping
from pathlib import Path


_INTEGER_LIMITS = {
    "BUILDER_PORT": 65535,
    "BUILDER_MAX_BODY_BYTES": sys.maxsize - 1,
    "BUILDER_REQUEST_TIMEOUT_SECONDS": 300,
}


def _valid_integer(raw: str, maximum: int) -> bool:
    if not raw.isascii() or not raw.isdecimal():
        return False
    digits = raw.lstrip("0")
    limit = str(maximum)
    return bool(digits) and (len(digits), digits) <= (len(limit), limit)


def validate_env(environ: Mapping[str, str]) -> list[str]:
    """Return each invalid or missing setting's name once."""
    errors = []
    if environ.get("DEMO_MODE") != "1":
        errors.append("DEMO_MODE")
    if not environ.get("GATEWAY_CONNECTION_TOKEN", "").strip():
        errors.append("GATEWAY_CONNECTION_TOKEN")
    if environ.get("BUILDER_SURFACE", "mcp") not in {"mcp", "demo"}:
        errors.append("BUILDER_SURFACE")

    scenario = environ.get("GATEWAY_SCENARIO", "S1").strip().upper()
    if scenario not in {"S1", "S2", "S3"}:
        errors.append("GATEWAY_SCENARIO")

    for name in ("BUILDER_TOOL_NAME_ALIAS", "GATEWAY_MCP_HTTP_HOST", "GATEWAY_SQLITE_PATH", "PYTHON"):
        if name in environ and not environ[name].strip():
            errors.append(name)

    # An empty BUILDER_MCP_SERVER_NAME keeps the default server name.
    for name, maximum in _INTEGER_LIMITS.items():
        if name in environ and not _valid_integer(environ[name], maximum):
            errors.append(name)
    return errors


def check_token_table(raw: str) -> int:
    """Check the file backing a token table using metadata only."""
    raw = raw.strip()
    if raw.startswith("{"):
        return 0

    try:
        mode = Path(raw).stat().st_mode
    except (OSError, ValueError):
        mode = 0

    if not stat.S_ISREG(mode):
        print("토큰 표 파일을 찾을 수 없다.", file=sys.stderr)
        print("GATEWAY_CONNECTION_TOKEN에 접근 가능한 토큰 표 파일 경로를 지정한다.", file=sys.stderr)
        return 1
    if mode & 0o066:
        print("토큰 표 파일에 소유자 외 읽기·쓰기 권한이 설정되어 있다.", file=sys.stderr)
        print("토큰 표 파일에 chmod 600을 적용한다.", file=sys.stderr)
        return 1
    return 0


def main() -> int:
    if sys.argv[1:] in (["-h"], ["--help"]):
        print("Usage: python deploy/env_check.py")
        print("빌더 환경 설정을 검사한다.")
        return 0

    if "--strict" in sys.argv[1:]:
        if check_token_table(os.environ.get("GATEWAY_CONNECTION_TOKEN", "")):
            return 1

    errors = validate_env(os.environ)
    for name in errors:
        print(name, file=sys.stderr)
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
