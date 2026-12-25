"""LIVE-P498 빌더 문서의 기본 포트와 점검 명령을 확인한다."""

import ast
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PORT_ROWS = {
    "docs/builder.md": r"^\| `BUILDER_PORT` \| 기본 `([0-9]+)`",
    "docs/builder-endpoint-runbook.md": (
        r"^\| `--base URL` \| `http://127\.0\.0\.1:([0-9]+)` \|"
    ),
    "deploy/BUILDER.md": r"^\| `BUILDER_PORT` \| `([0-9]+)` \|",
}
ENDPOINT_BASE_PORT = re.compile(
    r"\bendpoint_check\.py\s+--base\s+http://127\.0\.0\.1:([0-9]+)"
)


def test_live_p498_builder_docs_ports():
    app = ast.parse((ROOT / "deploy/builder_app.py").read_text(encoding="utf-8"))
    defaults = [
        node.args[1]
        for node in ast.walk(app)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "_int_env"
        and len(node.args) >= 2
        and isinstance(node.args[0], ast.Constant)
        and node.args[0].value == "BUILDER_PORT"
    ]
    assert len(defaults) == 1, "deploy/builder_app.py에서 BUILDER_PORT 기본값을 하나 찾아야 한다."
    default = ast.literal_eval(defaults[0])
    assert type(default) is int

    docs = {
        path: (ROOT / path).read_text(encoding="utf-8")
        for path in DEFAULT_PORT_ROWS
    }
    for path, pattern in DEFAULT_PORT_ROWS.items():
        ports = re.findall(pattern, docs[path], re.MULTILINE)
        assert ports == [str(default)], f"{path} 기본 포트는 {default}여야 한다. 찾은 값은 {ports}다."

    dockerfile = (ROOT / "deploy/Dockerfile").read_text(encoding="utf-8")
    healthcheck = re.findall(r"^HEALTHCHECK\b[^\n]*", dockerfile.replace("\\\n", ""), re.MULTILINE)
    assert len(healthcheck) == 1, "deploy/Dockerfile에서 HEALTHCHECK를 하나 찾아야 한다."
    health_ports = re.findall(r"http://127\.0\.0\.1:([0-9]+)/healthz\b", healthcheck[0])
    assert health_ports == [str(default)], (
        f"deploy/Dockerfile의 HEALTHCHECK 포트는 {default}여야 한다. 찾은 값은 {health_ports}다."
    )

    published_ports = re.findall(r"호스트 포트 `([0-9]+)`에", docs["docs/builder.md"])
    assert published_ports == ["8766"], "docs/builder.md의 데모 호스트 게시 포트는 8766이어야 한다."
    allowed = {str(default), published_ports[0]}
    for path, content in docs.items():
        ports = ENDPOINT_BASE_PORT.findall(content)
        assert ports, f"{path}에 루프백 endpoint_check.py --base 예시가 있어야 한다."
        unexpected = sorted(set(ports) - allowed)
        assert not unexpected, f"{path}의 점검 예시에 허용 범위 밖 포트 {unexpected}가 있다."
