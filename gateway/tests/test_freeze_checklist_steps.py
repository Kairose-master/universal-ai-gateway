"""LIVE-P473 동결 점검표의 final4 단계 이름을 확인한다."""

import re
from pathlib import Path


_REPO_ROOT = Path(__file__).resolve().parents[2]


def test_live_p473_freeze_checklist_covers_final4_steps():
    script = (_REPO_ROOT / "scripts/final4.sh").read_text(encoding="utf-8")
    checklist = (_REPO_ROOT / "docs/freeze-checklist.md").read_text(encoding="utf-8")

    modes = re.search(
        r'^for mode in ([^;\n]+); do\n.*?^  log "pytest \$mode:',
        script,
        re.M | re.S,
    )
    assert modes, "final4에서 pytest 실행 모드와 로그 형식을 찾을 수 없다."
    steps = {f"pytest {mode}" for mode in modes[1].split()}
    steps.update(re.findall(r"^run_pytest ([\w-]+) ", script, re.M))
    steps.update(
        re.findall(
            r'^[ \t]*log "([\w -]+?)(?=: .*exit=| git exit=| exit=| expected_tree=)',
            script,
            re.M,
        )
    )

    documented = set(re.findall(r"^\| \*\*([^*]+)\*\* \|", checklist, re.M))
    missing = sorted(steps - documented)
    assert not missing, f"동결 점검표에 빠진 final4 단계가 있다. {', '.join(missing)}"
