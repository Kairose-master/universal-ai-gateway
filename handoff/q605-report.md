보안 감사 대상

# q605 보고서: 2026-12-09 동결 점검표

## 변경 파일

- `handoff/freeze-checklist-1209.md`
- `handoff/q605-report.md`

## 감사자가 봐야 할 지점

- 점검표는 섹션 다섯 개다. (a) 게이트 명령, (b) 브랜치 상태, (c) 결정 일정, (d) 남은 작업, (e) 알려진 부하 실패.
- 각 줄의 근거 경로는 아래 `rg` 목록의 파일이고, 이 트리에 있다. `handoff/r22-batch9-report.md`는 이 트리에 없어 점검표에 없다.
- 12/7 보안 검증 요청서의 발송 여부는 점검표가 정하지 않는다. 경로는 `handoff/security-audit-r22-request.md`다. 파일 첫 줄은 `초안, 발송 전 사용자 확인 필요`다.
- P23 재계산 명령은 `git rev-parse HEAD:gateway`다. 기록 위치는 `.github/workflows/live-p23.yml`의 `expected_tree=`와 `handoff/security-audit-r22-request.md` 266~267행이다. 이 커밋들은 핀 값을 바꾸지 않았다.
- 속성 ID는 (속성 ID 없음)이다. 새 시험은 없다. `security/properties.md`는 바꾸지 않았다. 같은 시드 두 번 감사 루트 시험도 더하지 않았다. 기존 `scripts/ci_scenario_roots.py`가 그 대조를 한다.
- M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값은 바꾸지 않았다.
- `gateway/gateway` 제품 코드 변경이 없다. 변이 검사는 필요 없다. `handoff/hr/mutlock2.sh`는 실행하지 않는다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 출력은 `18bf70bc26e07624a5915b2942e4fc91f40e3593`이다. `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD`도 같은 값이었다. `wt-r21`의 브랜치는 `feat/r21-multihost`이고 `wt-int21`의 브랜치는 `integration/r21`이다. 작업 사본은 `/workspace/kakao-gateway/wt-q605`이고 브랜치는 `q605-freeze-checklist-1209`다. 동결일은 2026-12-09다. push하지 않았다.

## 명령 확인

점검표의 셸 명령을 `/tmp/q605-cmds.sh`에 모아 `bash -n`으로 확인했다. 종료 코드 0이다.

| 확인 | 방법 | 종료 코드 | 출력 요지 |
| --- | --- | --- | --- |
| `scripts/ci_gate.sh --help` | `--help` | 0 | `--skip-mutants`와 단계 `pytest mutants roots gitleaks p23 rerecord diffcheck` |
| `bash -n scripts/final4.sh` | `bash -n` | 0 | `final4.sh`는 `--help` 분기가 없다 |
| `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py --help` | `--help` | 0 | 런 13개 |
| `git diff -h` | 사용법 | 129 | usage를 출력하고 git이 129로 끝난다 |
| `git diff --check 716bcf8..HEAD` | 읽기 전용 실행 | 0 | 출력 없음 |
| `git rev-parse -h` | 사용법 | 129 | usage를 출력하고 git이 129로 끝난다 |
| `git rev-parse HEAD:gateway` | 실행 | 0 | `1c584876f04eb6d17491c8194f698ec95cef6981` |
| `git rev-parse integration/r21 feat/r21-multihost` | 실행 | 0 | 두 줄 모두 `18bf70bc26e07624a5915b2942e4fc91f40e3593` |
| 두 worktree `rev-parse HEAD` | 실행 | 0 | 같은 SHA |
| `scripts/ci_gate.sh --only p23` | 실행 | 0 | `p23 PASS`, `OVERALL: PASS` |
| `/home/box/gate-venv-t/bin/python -m pytest --help` | `--help` | 0 | 사용법 출력 |
| 단독 두 시험 수집 | `--collect-only` | 0 | 노드 2개 |
| 단독 두 시험 실행 | 점검표 명령 | 0 | `.. [100%]` |

`ci_gate.sh --skip-mutants` 전체와 `scripts/final4.sh` 전체, `scripts/ci_scenario_roots.py` 전체 실행은 하지 않았다. 위 표의 `--help`와 `bash -n`으로 명령이 기동 가능한지 확인했다.

## 시험

- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4`: 종료 코드 0. 수집은 117건이다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t GATE_OUT=/tmp/q605-pytest scripts/ci_gate.sh --only pytest`: `OVERALL: PASS`. 표는 `1507 passed, 0 failed, 1 skipped, 0 errors`이다. pytest 로그 마지막 줄은 `1507 passed, 1 skipped, 29 xfailed in 37.95s`이다.
- 변이 검사는 필요 없다.

## 근거 경로

`handoff/freeze-checklist-1209.md`에서 백틱 경로 37개를 뽑았다. 각 경로에 `rg -n ^ <경로>`를 실행했고 종료 코드는 모두 0이다.

```
.github/workflows/live-p23.yml
deploy/BUILDER.md
docs/builder-endpoint-runbook.md
docs/builder.md
gateway/docs/deploy.md
gateway/tests/test_c11_leak_bits.py
gateway/tests/test_readme_commands_exist.py
handoff/freeze-hotfix-procedure.md
handoff/m9-fallback-decision.md
handoff/memory-split/recording-order-r22-final.md
handoff/memory-split/rerecord-shotlist.md
handoff/memory-split/walkthrough-triage.md
handoff/pins-inventory.md
handoff/proposal-numbers-check.md
handoff/q500-report.md
handoff/q513-report.md
handoff/q552-report.md
handoff/q584-report.md
handoff/q586-report.md
handoff/q594-report.md
handoff/q596-report.md
handoff/q598-report.md
handoff/q601-report.md
handoff/q602-report.md
handoff/r22-batch1-report.md
handoff/r22-batch3-report.md
handoff/r22-batch4-report.md
handoff/r22-batch5-report.md
handoff/r22-batch6-report.md
handoff/r22-batch8-report.md
handoff/security-audit-r22-request.md
scripts/ci_gate.sh
scripts/ci_scenario_roots.py
scripts/final4.sh
scripts/proposal_marks.py
scripts/scenario_roots.json
security/properties.md
```

## 커밋

- 보고서 초안 `c9f421aa23cb0b97a8942d2a3027a64baad67acb`
- 점검표 `1d4fa2bcbff320c2e6883b513b1617edfbc6b142`
- 검증 결과 `137be9ead7d0e19ed1e6275c5ddd1f78497271dc`
- 검증 SHA를 적은 커밋 `9973237d909797140e7adf7f96f29f20ad6241aa`
- 그 다음 커밋 `ba1942a0984ae02a37f6f6d5470a79deb8fd7f5e`
