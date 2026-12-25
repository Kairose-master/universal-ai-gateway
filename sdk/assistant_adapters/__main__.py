"""모듈 진입점. 패키지 버전과 설치 환경 점검을 출력한다."""

from __future__ import annotations

import importlib
import os
import sys
from collections.abc import Callable, Mapping, Sequence

from assistant_adapters import __version__

MIN_PYTHON = (3, 11)
DEPENDENCIES = (
    "adapters.openai_names",
    "gateway.crypto",
    "gateway.enforce",
    "gateway.intent",
    "gateway.jcs",
    "gateway.projection",
    "gateway.types",
)
SERVER_ENVS = (
    "GATEWAY_DEMO_BASE_URL",
    "GATEWAY_HOST",
    "GATEWAY_PORT",
)
ITEM_NAMES = ("python", *DEPENDENCIES, *SERVER_ENVS)
USAGE = (
    "사용법: python -m assistant_adapters --version\n"
    "       python -m assistant_adapters doctor\n"
)
Loader = Callable[[str], object]


def _python_row() -> tuple[str, str, str]:
    info = sys.version_info
    version = f"{info[0]}.{info[1]}.{info[2]}"
    verdict = "PASS" if info[:2] >= MIN_PYTHON else "FAIL"
    return ("python", verdict, version)


def _import_row(name: str, load: Loader) -> tuple[str, str, str]:
    try:
        load(name)
    except Exception:
        # 예외 문구에 경로나 키가 있을 수 있어 고정 문구만 남긴다.
        return (name, "FAIL", "임포트 불가")
    return (name, "PASS", "임포트 가능")


def _env_row(name: str, environ: Mapping[str, str]) -> tuple[str, str, str]:
    value = environ.get(name, "")
    present = isinstance(value, str) and bool(value.strip())
    if present:
        return (name, "PASS", "설정")
    return (name, "FAIL", "미설정")


def doctor_rows(
    environ: Mapping[str, str] | None = None,
    load: Loader | None = None,
) -> list[tuple[str, str, str]]:
    source = os.environ if environ is None else environ
    importer = importlib.import_module if load is None else load
    rows = [_python_row()]
    rows.extend(_import_row(name, importer) for name in DEPENDENCIES)
    rows.extend(_env_row(name, source) for name in SERVER_ENVS)
    return rows


def format_table(rows: Sequence[tuple[str, str, str]]) -> str:
    lines = ["| 항목 | 판정 | 내용 |", "| --- | --- | --- |"]
    for item, verdict, detail in rows:
        lines.append(f"| {item} | {verdict} | {detail} |")
    return "\n".join(lines) + "\n"


def run(
    argv: Sequence[str],
    *,
    environ: Mapping[str, str] | None = None,
    load: Loader | None = None,
) -> int:
    args = list(argv)
    if args == ["--version"]:
        print(__version__)
        return 0
    if args == ["doctor"]:
        rows = doctor_rows(environ, load)
        sys.stdout.write(format_table(rows))
        return 1 if any(verdict == "FAIL" for _, verdict, _ in rows) else 0
    sys.stderr.write(USAGE)
    return 2


if __name__ == "__main__":
    raise SystemExit(run(sys.argv[1:]))
