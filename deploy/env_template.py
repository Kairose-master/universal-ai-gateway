"""빌더 환경 변수 템플릿을 출력하고 설정 파일을 검사한다."""

import argparse
import json
from pathlib import Path
import re
import sys


# 저장소에서 직접 기동하는 기본 MCP 표면을 기준으로 필수 여부를 정한다.
VARIABLES = {
    "BUILDER_DEMO_TOOLS": (False, "값이 1이면 mcp 표면에 시연 도구 6개를 더한다."),
    "BUILDER_LINK_ROUTES": (False, "값이 1이면 확인 화면과 감사 조회의 읽기 전용 경로를 연다."),
    "BUILDER_MAX_BODY_BYTES": (False, "요청 본문 크기 상한을 바이트로 지정한다."),
    "BUILDER_MCP_SERVER_NAME": (False, "MCP 초기화 응답의 서버 이름을 지정한다."),
    "BUILDER_MCP_STATELESS": (False, "광장 MCP에서 연결 식별자 없는 요청 처리를 활성화한다."),
    "BUILDER_PLAZA_TOKENS": (False, "광장 주인별 Bearer 토큰 표의 JSON 또는 파일 경로를 지정한다."),
    "BUILDER_PORT": (False, "빌더 리슨 포트를 지정한다."),
    "BUILDER_PUBLIC_BASE_URL": (False, "확인 링크와 감사 링크의 https 기준 주소."),
    "BUILDER_REQUEST_LOG": (False, "요청 요약 로그를 활성화한다."),
    "BUILDER_REQUEST_TIMEOUT_SECONDS": (False, "POST 처리 시간 상한을 초 단위로 지정한다."),
    "BUILDER_SURFACE": (False, "MCP 또는 데모 표면을 선택한다."),
    "BUILDER_TOOL_NAME_ALIAS": (False, "MCP 도구 이름 별칭을 활성화한다."),
    "DEMO_MODE": (True, "고정 데모 모드의 기동 조건을 설정한다."),
    "FORWARDED_ALLOW_IPS": (False, "전달 헤더를 신뢰할 주소를 지정한다."),
    "GATEWAY_ALLOWED_HOSTS": (False, "허용할 Host 헤더의 호스트 이름을 지정한다."),
    "GATEWAY_AUDIT_CHECKPOINT_EVERY": (False, "파일 감사 체크포인트 간격을 지정한다."),
    "GATEWAY_AUDIT_PATH": (False, "파일 감사 경로를 지정한다."),
    "GATEWAY_AUDIT_PUBLIC_KEY_HEX": (False, "파일 감사 사용 시 서명 검증 공개키를 지정한다."),
    "GATEWAY_AUDIT_SIGNER_SOCKET": (False, "파일 감사 사용 시 서명기 소켓을 지정한다."),
    "GATEWAY_BROWSER": (False, "MCP 브라우저 어댑터를 선택한다."),
    "GATEWAY_CONNECTION_TOKEN": (True, "연결 토큰 표의 JSON 또는 파일 경로를 지정한다."),
    "GATEWAY_EXTERNAL_TOOLS": (False, "데모 화면의 외부 도구 등록부 경로를 지정한다."),
    "GATEWAY_MCP_HTTP_HOST": (False, "빌더 바인드 주소를 지정한다."),
    "GATEWAY_OWNER_PUBKEYS": (False, "MCP 소유자 공개키를 추가한다."),
    "GATEWAY_SCENARIO": (False, "MCP에서 열 공식 시나리오를 선택한다."),
    "GATEWAY_SQLITE_PATH": (True, "기본 MCP 표면의 SQLite 파일 경로를 지정한다."),
    "PYTHON": (False, "로컬 실행기의 파이썬 인터프리터를 지정한다."),
    "WEB_CONCURRENCY": (False, "Uvicorn 워커 수를 지정한다."),
}

_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_EMPTY_VALUE = re.compile(r"""(?:'\s*'|"\s*")\s*(?:#.*)?""")


def render_template() -> str:
    lines = []
    for name, (required, description) in sorted(VARIABLES.items()):
        label = "필수" if required else "선택"
        lines.extend((f"# {label} · {description}", f"{name}=", ""))
    return "\n".join(lines)


def validate_template(source: str) -> dict[str, list[str] | list[int]]:
    seen = set()
    unknown = set()
    duplicates = set()
    empty = set()
    invalid_lines = []
    required = {name for name, (is_required, _) in VARIABLES.items() if is_required}
    for number, line in enumerate(source.split("\n"), start=1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name, separator, value = line.partition("=")
        name = name.strip()
        if not separator or not _NAME.fullmatch(name):
            invalid_lines.append(number)
            continue
        if name in seen:
            duplicates.add(name)
        seen.add(name)
        if name not in VARIABLES:
            unknown.add(name)
        value = value.strip()
        if name in required and (not value or value.startswith("#") or _EMPTY_VALUE.fullmatch(value)):
            empty.add(name)

    return {
        "missing": sorted(required - seen),
        "unknown": sorted(unknown),
        "duplicate": sorted(duplicates),
        "empty_required": sorted(empty),
        "invalid_lines": invalid_lines,
    }


class _HelpFormatter(argparse.HelpFormatter):
    def add_usage(self, usage, actions, groups, prefix=None):
        super().add_usage(usage, actions, groups, prefix="Usage: ")


def main() -> int:
    parser = argparse.ArgumentParser(
        usage="python deploy/env_template.py (--print | --check FILE [--json])",
        description=__doc__,
        formatter_class=_HelpFormatter,
    )
    commands = parser.add_mutually_exclusive_group(required=True)
    commands.add_argument("--print", action="store_true", dest="print_template",
                          help="빈 환경 변수 템플릿을 출력한다.")
    commands.add_argument("--check", type=Path, metavar="FILE", help="설정 파일을 검사한다.")
    parser.add_argument("--json", action="store_true", help="검사 결과를 JSON으로 출력한다.")
    args = parser.parse_args()
    if args.json and args.check is None:
        parser.error("--json은 --check와 함께 사용한다.")

    if args.print_template:
        # 터미널 로캘에 관계없이 주석은 UTF-8로 출력한다.
        sys.stdout.buffer.write(render_template().encode("utf-8"))
        return 0

    try:
        issues = validate_template(args.check.read_bytes().decode("utf-8-sig"))
    except (OSError, ValueError):
        if args.json:
            print(json.dumps({"error": "read_failed"}))
        else:
            print("read_failed")
        return 1

    if args.json:
        print(json.dumps(issues))
    else:
        for category, items in issues.items():
            for item in items:
                print(f"{category} {item}")
    return int(any(issues.values()))


if __name__ == "__main__":
    raise SystemExit(main())
