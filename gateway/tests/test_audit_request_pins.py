"""LIVE-P491 감사 요청서의 핀을 재현 명령과 워크플로에 대조한다."""

import re
import subprocess
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_REQUEST = "handoff/security-audit-r22-request.md"
_WORKFLOW = ".github/workflows/live-p23.yml"


def _audit_roots():
    output = subprocess.check_output(
        [sys.executable, str(_ROOT / "scripts/ci_audit_roots.py")],
        cwd=_ROOT / "gateway",
        text=True,
        timeout=60,
    )
    return dict(re.findall(r"^(S[1-3]) OK root=sha256:([0-9a-f]{64}) ", output, re.M))


def test_live_p491_audit_request_pins():
    request = (_ROOT / _REQUEST).read_text(encoding="utf-8")
    workflow = (_ROOT / _WORKFLOW).read_text(encoding="utf-8")
    trees = re.findall(r"^\s*expected_tree=([0-9a-f]{40})[ \t]*$", workflow, re.M)
    assert len(trees) == 1, f"{_WORKFLOW}에 expected_tree 핀이 한 개 있어야 한다."
    for field in ("expected", "actual"):
        documented = re.findall(rf"^{field}=([0-9a-f]{{40}})$", request, re.M)
        assert documented == trees, f"{_REQUEST}에 P23 {field}={trees[0]} 값을 적어야 한다."

    roots = _audit_roots()
    assert roots.keys() == {"S1", "S2", "S3"}, "감사 명령이 S1~S3 루트를 출력해야 한다."
    assert _audit_roots() == roots, "같은 시드로 실행한 S1~S3 감사 루트가 일치해야 한다."
    for scenario, root in roots.items():
        prefix = root[:16]
        documented = re.findall(
            rf"^{scenario} OK root=sha256:([0-9a-f]{{16}})(?:[0-9a-f]{{48}})?(?=\s|$)",
            request,
            re.M,
        )
        assert documented == [prefix], f"{_REQUEST}에 {scenario} 감사 루트 접두사 {prefix}를 적어야 한다."
