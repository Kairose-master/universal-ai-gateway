"""LIVE-P518 웹 화면의 기본 포트와 문서 표기를 대조한다."""

import re
from collections import Counter
from pathlib import Path


_ROOT = Path(__file__).resolve().parents[2]
_CLI_DEFAULT = re.compile(r'add_argument\(\s*"--port"[^)]*\bdefault\s*=\s*(\d+)\s*[,)]')
_DEFAULT_PORT = {
    "chat": re.compile(
        r'listen_port\(\s*os\.environ\.get\("CHAT_PORT"\)\s*,\s*"CHAT_PORT"\s*,\s*(\d+)\s*\)'
    ),
    "mesh": _CLI_DEFAULT,
    "x402view": _CLI_DEFAULT,
}
_SERVER = {
    "chat": re.compile(r'\bchat/server\.py\b|\bchat\s+(?:server|포트)|채팅 (?:서버|기본 포트)|\bCHAT_PORT\b', re.I),
    "mesh": re.compile(r'\bmesh/server\.py\b|\bmesh\s+(?:server|포트)|지도 (?:서버|주소|명령)', re.I),
    "x402view": re.compile(r'\bx402view\b|x402 (?:서버|화면)', re.I),
}
_PORT = re.compile(
    r'(?:\b(?:127\.0\.0\.1|localhost|\[::1\]):'
    r'|--port(?:=|\s+)'
    r'|\bCHAT_PORT(?:=|\x60\s*\(기본\s+\x60127\.0\.0\.1\x60·)'
    r'|포트(?:는|가)?\s+(?:기본값(?:은|이)?\s+)?)'
    r'`?(\d{1,5})(?!\d)'
)


def _named_servers(text):
    return [name for name, pattern in _SERVER.items() if pattern.search(text)]


def _document_ports(path, readme_server=None):
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        servers = _named_servers(line)
        if len(servers) > 1:
            parts = re.split(r'(?<=[.!?])\s+', line)
        else:
            parts = [line]
        for part in parts:
            names = _named_servers(part) if len(parts) > 1 else servers
            if not names and readme_server:
                names = [readme_server]
            for match in _PORT.finditer(part):
                prefix = part[:match.start()]
                suffix = part[match.end():]
                # LLM API와 모의 판매 서버는 별도 리스너를 사용한다.
                if re.search(r"GATEWAY_LLM_BASE_URL=https?://$", prefix) or suffix.startswith("/premium-data"):
                    continue
                if readme_server == "mesh" and suffix.startswith("/mesh/"):
                    yield number, "chat", int(match[1])
                elif len(names) == 1:
                    yield number, names[0], int(match[1])


def test_live_p518_web_ports_docs():
    defaults = {}
    for name, pattern in _DEFAULT_PORT.items():
        path = _ROOT / "web" / name / "server.py"
        matches = pattern.findall(path.read_text(encoding="utf-8"))
        assert len(matches) == 1, f"{path.relative_to(_ROOT)}의 기본 포트 정의 {len(matches)}개"
        defaults[name] = int(matches[0])

    counts = Counter()
    errors = []
    docs = [(_ROOT / "web" / name / "README.md", name) for name in defaults]
    docs.extend((path, None) for path in sorted((_ROOT / "handoff/memory-split").rglob("*.md")))
    for path, readme_server in docs:
        for number, name, port in _document_ports(path, readme_server):
            counts[readme_server, name] += 1
            if port != defaults[name] and not 19000 <= port <= 19999:
                errors.append(
                    f"{path.relative_to(_ROOT)}:{number} {name} 포트 {port} "
                    f"(기본 {defaults[name]}, 대체 19000~19999)"
                )

    assert not errors, "\n".join(errors)
    for name in defaults:
        assert counts[name, name] >= 1, f"{name} README 포트 표기가 없다"
        assert counts[None, name] >= 3, f"handoff의 {name} 포트 표기가 3개 미만이다"
    assert counts.total() >= 20, f"포트 검사 수 {counts.total()}개"
