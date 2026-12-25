"""(속성 ID 없음) LIVE-P615 빌더 Agent 플로우 안내서 점검을 확인한다."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "builder_agent_guide_check.py"
DOC = ROOT / "handoff" / "builder-agent-flow-guide.md"
TOOLS = ("plaza_state", "plaza_attach", "plaza_advance", "plaza_confirm", "plaza_audit", "plaza_reset")


def _run(*args):
    return subprocess.run(
        [sys.executable, "-B", str(SCRIPT), *map(str, args)],
        cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30,
    )


def test_live_p615_guide_passes():
    first = _run()
    second = _run(DOC)
    assert first.returncode == 0, first.stdout + first.stderr
    assert first.stdout == second.stdout
    assert first.stdout.startswith("handoff/builder-agent-flow-guide.md: 통과")


def test_live_p615_missing_tool_name(tmp_path):
    text = DOC.read_text(encoding="utf-8")
    for tool in TOOLS:
        doc = tmp_path / f"{tool}.md"
        doc.write_text(text.replace(tool, "광장 도구"), encoding="utf-8")
        result = _run(doc)
        assert result.returncode == 1, tool
        assert f"도구 이름 {tool}이 문서에 없다" in result.stdout
        assert all(line.split(":")[1].isdecimal() for line in result.stdout.splitlines())


def test_live_p615_key_like_value(tmp_path):
    text = DOC.read_text(encoding="utf-8")
    assert text.count("<API 키>") == 1
    cases = {
        "long": text.replace("<API 키>", "Zk81mQpX4vRt7LwN2cYb9HsD"),
        "prefix": text.replace("<API 키>", "sk-live-a1b2c3d4e5"),
    }
    for name, body in cases.items():
        doc = tmp_path / f"{name}.md"
        doc.write_text(body, encoding="utf-8")
        result = _run(doc)
        assert result.returncode == 1, name
        assert "x-api-key 값이 자리 표시자가 아니다" in result.stdout
        line = next(number for number, row in enumerate(body.splitlines(), 1) if "x-api-key" in row)
        assert f"{doc}:{line}:" in result.stdout
        assert "Zk81mQpX4vRt7LwN2cYb9HsD" not in result.stdout
