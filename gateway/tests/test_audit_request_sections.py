"""LIVE-P515 감사 요청서의 필수 구성과 저장소 경로를 확인한다."""

import re
import shlex
from pathlib import Path


_ROOT = Path(__file__).resolve().parents[2]
_REQUEST = _ROOT / "handoff/security-audit-r22-request.md"
_INLINE_CODE = re.compile(r"(?<!`)`([^`\n]+)`(?!`)")
# 실행 중에 생성되는 파일을 따로 적는다.
_GENERATED_PATHS = {
    "deal-quota.json",
    "mesh-run-m6.json",
    "mesh-run-m9.json",
    "store.json",
    "viewer/secrets.json",
}
_SHORT_PATHS = {"memory_map.js": Path("web/mesh/static/memory_map.js")}
_FILE_NAME = re.compile(r"[\w.-]+\.(?:py|md|json|ya?ml|sh|toml|txt|js|html)")


def test_live_p515_audit_request_sections():
    request = _REQUEST.read_text(encoding="utf-8")
    checks = {
        "제목 날짜": r"^# 12/7 보안 감사 요청\b",
        "기준 커밋": r"^기준 커밋은 feat/r21-multihost `[0-9a-f]{7,40}`",
        "P23 expected 줄": r"^expected=\S+[ \t]*$",
        "P23 actual 줄": r"^actual=\S+[ \t]*$",
        "동결일": r"동결은 2026-12-09이다\.",
        "범위 목록": (
            r"^## .+\n\n\| 영역 \| 파일 \|[^\n]*\n"
            r"\| --- [^\n]*\n\| [^|\n]+ \| `[^`\n]+` \|"
        ),
        "발송 전 상태": (
            r"^(?:초안, 발송 전 사용자 확인 필요|"
            r"(?:초안, )?발송(?:하지 않음|하지 않았다|하지 않는다| 안 함| 미완료)|미발송)[.!]?$"
        ),
    }
    missing = [label for label, pattern in checks.items() if not re.search(pattern, request, re.M)]
    assert not missing, f"{_REQUEST.name} 필수 구성 누락 {missing}"


def test_live_p515_audit_request_paths():
    request = _REQUEST.read_text(encoding="utf-8")
    paths = set()
    for span in _INLINE_CODE.findall(request):
        if span.startswith("cd gateway && "):
            prefix = Path("gateway")
        else:
            prefix = Path()
        tokens = shlex.split(span) if " " in span and "/" in span else [span]
        for token in tokens:
            path = token.removeprefix("!").split("::", 1)[0]
            # URL, API 경로, 셸 환경 변수, 파일 패턴을 제외한다.
            if "://" in token or "=" in path or path.startswith(("/", "-")):
                continue
            if path in _GENERATED_PATHS or path in {"application/json", "integration/r21"} or "*" in path:
                continue
            if (
                "/" in path
                or _FILE_NAME.fullmatch(path)
                or path in {"mesh", "web", "deploy", "scripts", "gateway"}
            ):
                paths.add(_SHORT_PATHS.get(path, prefix / path))
    assert paths, f"{_REQUEST.name}에 저장소 경로가 없다."
    missing = sorted(
        str(path)
        for path in paths
        if not (_ROOT / path).resolve().is_relative_to(_ROOT) or not (_ROOT / path).exists()
    )
    assert not missing, f"{_REQUEST.name} 저장소 경로 누락 {missing}"
