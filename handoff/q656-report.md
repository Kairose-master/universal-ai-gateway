보안 감사 대상

- 변경 파일은 `handoff/clean-clone-recheck-1204.md`, `handoff/q656-report.md`다. `README.md` 13–16행은 그대로 둔다.
- 감사자는 [재현 기록](clean-clone-recheck-1204.md)의 단계 표가 `/tmp/q656-logs/<단계>.log`의 초·종료 코드와 같은지 본다. README 13–16행은 06의 pytest-xdist 설치, 07의 gitleaks 8.28.0, 08의 `shallow=true`, 09의 flock, 게이트 단계 결과와 맞아야 한다. 공식 S1~S3 두 회차의 감사 루트는 재현 기록 5절과 같고 v3 핀과 같다.
- 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`와 `integration/r21`은 `999457278dabb89db96491c7f86f48b0e8b5410d`이다. 이 커밋은 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 자손이다. 동결일은 2026-12-09다. 복제본 `/tmp/q656-work`의 HEAD도 같다.
- 속성 ID는 (속성 ID 없음)이다. 시나리오 확인은 재현 기록 5절의 S1~S3 두 회차이고, 두 회차의 감사 루트는 같다. 이번 변경은 문서다. 변이 검사(`handoff/hr/mutlock2.sh`)는 제품 코드(`gateway/gateway`) 변경에 한하므로 이번 범위 밖이다.
- M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값은 이번 커밋의 변경 밖에 있다. 05와 11은 `REPRO PASS`이고 v3 핀과 같다.
- 복제본 게이트 `GATE_PYTHON=/tmp/q656-work/gateway/.venv/bin/python scripts/ci_gate.sh --skip-mutants`는 88.7초, 종료 코드 0, `OVERALL: PASS`다. pytest는 1575 passed, 23 skipped, mutants는 SKIP, roots는 3/3, gitleaks는 history=0 tree=0이고 비고는 `baseline=32; shallow`, p23·rerecord·diffcheck는 PASS다.
- 작업 사본에서 `test_report_commit_shas.py`, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`는 `/home/box/gate-venv-t/bin/python -m pytest ... -q -n 4`로 118건 통과다. `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`는 71초, 1597 passed, 1 skipped, `OVERALL: PASS`다.
- 커밋은 `09a7d4339b232cf737499d75273ebe856cc50987`(보고서 초안), `860b16e812396b2987f844ead845ac2d355ddefe`(재현 기록), `f915f31de5a7a3b20c26048216917550f38860fa`(보고서 본문), `b3305ee1f1c7e31e65a4d9e6fe828ebf3dd1e07d`(본문 SHA 기록)이다.
- 브랜치는 `q656-clean-clone-recheck-1204`다. 커밋은 로컬에만 있다.
