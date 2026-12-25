import re
from pathlib import Path


def test_builder_copies_endpoint_check():
    """Docker 없이 점검 도구의 빌드 컨텍스트와 복사 경로를 확인한다 (속성 ID 없음)."""
    root = Path(__file__).resolve().parents[2]
    dockerfile = (root / "Dockerfile").read_text().replace('\\\n', " ")
    ignore = (root / ".dockerignore").read_bytes()
    assert ignore == (root / "deploy/Dockerfile.dockerignore").read_bytes()
    for source in ("deploy/endpoint_check.py", "deploy/tool_probe.py"):
        assert any(
            fields[0] == "COPY" and fields[-1] == "deploy/" and source in fields[1:-1]
            for line in dockerfile.splitlines() if (fields := line.split())
        )
        assert f"!{source}".encode() in ignore.splitlines()


def test_live_p770_builder_base_digest():
    """LIVE-P770. 두 Dockerfile은 같은 CPython 3.13 이미지 digest를 고정한다."""
    root = Path(__file__).resolve().parents[2]
    dockerfile = (root / "Dockerfile").read_bytes()
    assert dockerfile == (root / "deploy/Dockerfile").read_bytes()
    assert re.fullmatch(rb"FROM python:3\.13-slim@sha256:[0-9a-f]{64}", dockerfile.splitlines()[0])
