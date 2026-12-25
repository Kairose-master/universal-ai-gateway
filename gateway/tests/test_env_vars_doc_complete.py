"""SEC-C1-P07 및 계약 속성의 환경변수 문서 범위를 소스에서 검사한다."""

import ast
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DOC_SECTIONS = {
    "docs/builder.md": "환경변수",
    "gateway/docs/deployment.md": "2. 환경 변수 요약",
}

PROPERTY_IDS = {
    "C11_METRICS": "P76",
    "DEMO_MODE": "SEC-LC-P01",
    "GATEWAY_APPROVAL_MAX_PENDING": "LIVE-P64",
    "GATEWAY_APPROVAL_TTL_SECONDS": "LIVE-P65",
    "GATEWAY_APPROVAL_RATE": "LIVE-P66",
    "GATEWAY_AUDIT_PATH": "LIVE-P67",
    "GATEWAY_AUDIT_CHECKPOINT_EVERY": "LIVE-P69",
    "GATEWAY_AUDIT_PUBLIC_KEY_HEX": "LIVE-P69",
    "GATEWAY_AUDIT_SIGNER_SOCKET": "LIVE-P69",
    "GATEWAY_CHROME": "LIVE-P10",
    "GATEWAY_CONNECTION_TOKEN": "SEC-C1-P04",
    "GATEWAY_DEMO_BASE_URL": "S1-P19",
    "GATEWAY_EXTERNAL_TOOLS": "LIVE-P58",
    "GATEWAY_MAIL_LIVE_SEND": "LIVE-P16",
    "GATEWAY_MAIL_RECIPIENTS": "LIVE-P07",
    "GATEWAY_MEMORY_SQLITE_PATH": "LIVE-P21",
    "GATEWAY_OWNER_PUBKEYS": "SEC-N5-P01",
    "GATEWAY_SCENARIO": "LIVE-P26",
    "GATEWAY_SECRETS_DIR": "SEC-C1-P01",
    "GATEWAY_SEND_CONNECTOR": "LIVE-P16",
    "GATEWAY_SQLITE_PATH": "SEC-SQLITE-P01",
    "GATEWAY_WATCH_TOKEN": "S1-P19",
    "GATEWAY_WEB_WORKERS": "SEC-AM1-P08",
}

# 저장소의 셸 스크립트에서 쓰는 Python heredoc 구분자다.
PYTHON_HEREDOC = re.compile(r"(?m)^[^\n]*<<'PY'[^\n]*\n([\s\S]*?)^PY$")


def _env_key(node):
    if isinstance(node, ast.Call):
        function = ast.unparse(node.func)
        if function in {"os.getenv", "os.environ.get", "os.environ.pop", "os.environ.setdefault"}:
            if node.args:
                return node.args[0]
            return next((arg.value for arg in node.keywords if arg.arg == "key"), node)
    if isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Load):
        if ast.unparse(node.value) == "os.environ":
            return node.slice
    if isinstance(node, ast.Compare):
        operands = zip([node.left, *node.comparators], node.ops, node.comparators)
        for left, operator, right in operands:
            if isinstance(operator, (ast.In, ast.NotIn)) and ast.unparse(right) == "os.environ":
                return left
    return None


def _source_reads(source, offset):
    tree = ast.parse(source)
    constants = {
        stmt.targets[0].id: stmt.value.value
        for stmt in tree.body
        if isinstance(stmt, ast.Assign)
        and len(stmt.targets) == 1
        and isinstance(stmt.targets[0], ast.Name)
        and isinstance(stmt.value, ast.Constant)
        and isinstance(stmt.value.value, str)
    }
    for node in ast.walk(tree):
        key = _env_key(node)
        if key is None:
            continue
        name = key.value if isinstance(key, ast.Constant) else None
        if isinstance(key, ast.Name):
            name = constants.get(key.id)
        yield node.lineno + offset, node.col_offset + 1, name


def _read_sites():
    for directory in ("gateway", "scripts"):
        for path in sorted((ROOT / "gateway" / directory).rglob("*")):
            if path.suffix not in {".py", ".sh"} or not path.is_file():
                continue
            source = path.read_text(encoding="utf-8")
            if path.suffix == ".py":
                snippets = [(source, 0)]
            else:
                snippets = [
                    (match[1], source.count("\n", 0, match.start(1)))
                    for match in PYTHON_HEREDOC.finditer(source)
                ]
            for snippet, offset in snippets:
                for line, column, name in _source_reads(snippet, offset):
                    yield path.relative_to(ROOT / "gateway").as_posix(), line, column, name


@pytest.fixture(scope="module")
def documented_names():
    names = set()
    for filename, heading in DOC_SECTIONS.items():
        markdown = (ROOT / filename).read_text(encoding="utf-8")
        heading_pattern = rf"(?m)^## {re.escape(heading)}\s*$"
        sections = re.split(heading_pattern, markdown, maxsplit=1)
        if len(sections) != 2:
            raise ValueError(f"{filename}의 환경변수 절을 찾지 못했다")
        section = re.split(r"(?m)^#{1,2} ", sections[1], maxsplit=1)[0]
        rows = re.findall(r"(?m)^\|\s*`([A-Z][A-Z0-9_]*)`\s*\|", section)
        if not rows:
            raise ValueError(f"{filename}의 환경변수 표에서 이름을 찾지 못했다")
        names.update(rows)
    return names


def _cases():
    sites = sorted(_read_sites(), key=lambda site: site[:3])
    assert sites, "검사할 환경변수 읽기 위치가 있다"
    for path, line, column, name in sites:
        location = f"gateway/{path}:{line}:{column}"
        property_id = PROPERTY_IDS.get(name, "SEC-C1-P07")
        yield pytest.param(name, location, id=f"{property_id}-{location}-{name or 'unresolved'}")


@pytest.mark.parametrize(("name", "location"), list(_cases()))
def test_sec_c1_p07_env_read_is_documented(name, location, documented_names):
    """SEC-C1-P07 방식으로 값 접근 없이 읽기 위치별 계약 속성의 설정 이름을 확인한다."""
    assert isinstance(name, str), f"{location}의 환경변수 이름을 정적으로 확인할 수 있다"
    assert name in documented_names, f"{location}에서 읽는 {name}의 환경변수 표 행이 있다"
