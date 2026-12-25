"""LIVE-P497 기획서에 표기된 기준 커밋을 확인한다."""

import re
import subprocess
from pathlib import Path

from ._history import skip_missing_commits

ROOT = Path(__file__).resolve().parents[2]
PROPOSAL_FILES = (
    Path("proposal/02_impl_status.md"),
    Path("proposal/03_scenario_matrix.md"),
)
BASE_COMMIT = re.compile(r"\bintegration/r21[ \t]+([0-9a-fA-F]{4,64})\b")


def test_live_p497_proposal_base_commits():
    references = [
        (path, line_number, match.group(1))
        for path in PROPOSAL_FILES
        for line_number, line in enumerate(
            (ROOT / path).read_text(encoding="utf-8").splitlines(), start=1
        )
        for match in BASE_COMMIT.finditer(line)
    ]
    assert references, "기획서에 integration/r21 기준 커밋 표기가 없다."

    shallow = subprocess.check_output(
        ["git", "rev-parse", "--is-shallow-repository"], cwd=ROOT, text=True
    ).strip() == "true"

    failures = []
    missing = []
    for path, line_number, sha in references:
        location = f"{path}:{line_number}"
        commit = subprocess.run(
            ["git", "rev-parse", "--verify", f"{sha}^{{commit}}"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        if commit.returncode:
            missing.append(sha)
            hint = " (git fetch --unshallow 필요)" if shallow else ""
            failures.append(f"{location} 기준 커밋 {sha} 확인 실패{hint}\n{commit.stderr.strip()}")
            continue

        ancestor = subprocess.run(
            ["git", "merge-base", "--is-ancestor", commit.stdout.strip(), "HEAD"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        if ancestor.returncode == 1:
            failures.append(f"{location} 기준 커밋 {sha}의 HEAD 조상 관계를 확인할 수 없다.")
        elif ancestor.returncode:
            failures.append(f"{location} 기준 커밋 {sha}의 조상 검사 실패\n{ancestor.stderr.strip()}")

    if len(failures) == len(missing):
        skip_missing_commits(missing)
    assert not failures, "\n".join(failures)
