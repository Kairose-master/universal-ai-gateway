"""LIVE-P516의 시나리오 전체 단계 수를 대조한다."""

import ast
import json
import re
from pathlib import Path

from scripts.scenario_b3_copurchase import run_b3


ROOT = Path(__file__).resolve().parents[2]
SCENARIO = re.compile(r"(?<![\w-])(?:M|B)[0-9]+(?![A-Za-z0-9_-])")
STEP_TOTAL = re.compile(
    r"(?<![\w:~·–-])([0-9]+)[ \t]*단계"
    r"(?!에서|부터|의|씩|는|\s+(?:당시|판정|summary))"
)
SENTENCE_END = re.compile(r"[.!?]\s+")


def _defined_steps(path):
    module = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for statement in module.body:
        if isinstance(statement, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "STEPS"
            for target in statement.targets
        ):
            assert isinstance(statement.value, (ast.List, ast.Tuple)), path
            return len(statement.value.elts)
    raise AssertionError(f"{path.relative_to(ROOT)}에서 STEPS 정의를 찾지 못했다.")


def _claims(line):
    # 검색 명령의 패턴과 녹화 대본의 개별 단계 판정 표기를 건너뛴다.
    if line.startswith("`rg ") or re.search(r"\bM1 [0-9]+단계\. (?:HTTP|서명 CLI)", line):
        return
    names = set(SCENARIO.findall(line))
    fragments = [line] if len(names) == 1 else SENTENCE_END.split(line)
    for fragment in fragments:
        scenarios = set(SCENARIO.findall(fragment))
        if len(scenarios) == 1:
            scenario = scenarios.pop()
            for match in STEP_TOTAL.finditer(fragment):
                yield scenario, int(match[1])


def test_live_p516_step_counts_match_docs():
    fixture = json.loads((ROOT / "mesh/fixtures/m1-state.sample.json").read_text(encoding="utf-8"))
    m1_count = _defined_steps(ROOT / "mesh/run_demo.py")
    assert len(fixture["steps"]) == m1_count, "M1 픽스처와 실행 정의의 단계 수가 다르다."
    b3 = run_b3(seed=42)
    assert b3["pass"], "B3 모의 공동 구매 실행이 완료되어야 한다."
    expected = {
        "M1": m1_count,
        "M9": _defined_steps(ROOT / "mesh/scenarios/m9_plaza.py"),
        "B3": len(b3["steps"]),
    }

    paths = sorted({
        *ROOT.glob("**/README.md"),
        *(ROOT / "handoff/memory-split").rglob("*.md"),
        *(ROOT / "proposal").rglob("*.md"),
    })
    lines_checked = {"M1": 0, "M9": 0, "B3": 0}
    problems = []
    for path in paths:
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            checked = set()
            for scenario, actual in _claims(line):
                if scenario not in expected:
                    continue
                checked.add(scenario)
                if actual != expected[scenario]:
                    problems.append(
                        f"{path.relative_to(ROOT)}:{number} {scenario} "
                        f"문서 {actual}단계, 실행 {expected[scenario]}단계"
                    )
            for scenario in checked:
                lines_checked[scenario] += 1

    assert not problems, "\n".join(problems)
    assert lines_checked["M1"] >= 10 and lines_checked["M9"] >= 1, lines_checked
