보안 감사 대상

# q613 보고서: 동결 점검표 두 파일 대조

## 변경 파일

- `handoff/freeze-checklist-1209.md`: docs 점검표나 현재 저장소와 다른 항목을 고쳤다.
- `handoff/freeze-checklist-diff.md`: 대조 표(24행). 모든 행에 '현재 저장소 기준 맞는 쪽'이 있다.
- `handoff/q613-report.md`: 이 보고서.

`docs/freeze-checklist.md`, 제품 코드, 시험, `security/properties.md`는 바꾸지 않았다.

## 감사자가 봐야 할 지점

1. 기준 커밋. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` = `787101640f838e22980512fb78e5495552ef1650`(`feat/r21-multihost`). 작업 시작 때 `integration/r21`은 `6282a0362a9b2b23e5841b12387804359aed6a58`이었고 이 커밋에는 대상 파일 `handoff/freeze-checklist-1209.md`가 없다(q605는 `7871016`에서 `feat/r21-multihost`에만 합쳐졌다). 그래서 공통 규칙의 `integration/r21` 대신 `wt-r21` HEAD `7871016`에서 브랜치 `q613-freeze-checklist-diff`를 만들었다. `7871016`은 `integration/r21`과 `6282a03`의 후손이다.
2. P23 값. 1209(`1c58487…`)와 docs(`7c31661…`) 모두 현재 `expected_tree`와 다르다. 현재 값은 `c1f5ad9aed9646b445789479eb4197bc522cc925`이고 1209만 고쳤다. docs 6번 행의 값은 q531 시점 기록으로 남는다.
3. docs 9번의 시나리오 실행 항목 수 12는 현재 13이다. docs는 고치지 않았다.
4. 변이 검사 래퍼. docs 점검표와 공통 규칙이 적은 `handoff/hr/mutlock2.sh`는 작업 사본 안에 없고 `/workspace/kakao-gateway/handoff/hr/mutlock2.sh`에 있다. 1209 (f)에 실제 경로를 적었다.
5. 1209의 final4 명령에 `LOGDIR="$(mktemp -d)"`를 넣었다. `final4.sh`에는 `--help`가 없어 `bash -n`과 `rg`로만 확인했고 전체 실행은 하지 않았다.
6. 1209의 `git diff --check`를 `HEAD`와 `716bcf8...HEAD` 두 줄로 바꿨다. `ci_gate.sh` diffcheck 단계와 같은 범위다.
7. 1209의 c11 단독 재실행을 셸 반복 3회로 고쳤다. 인터프리터에 `pytest-repeat`가 없다.

## 확인 결과

- `bash -n scripts/ci_gate.sh`, `bash -n scripts/final4.sh`, 1209에 새로 적은 명령의 `bash -n`: 통과.
- `scripts/ci_gate.sh --help`, `--list`: 옵션과 7단계를 표에 반영했다.
- `scripts/ci_scenario_roots.py`: 13개 모두 감사 루트 일치, rc=0.
- `ci_gate.sh --only roots`: S1~S3 3/3, M9 match. M1 핀 시험 2건 통과. M1 18단계 감사 루트, S1~S3 q94 핀, 기존 시험 기대값은 바뀌지 않았다.
- `ci_gate.sh --only p23,gitleaks,rerecord`, `GATE_DIFF_BASE=716bcf8 ci_gate.sh --only diffcheck`: 통과.
- `ci_gate.sh --only pytest`: 1508 passed, 0 failed, 1 skipped.
- `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_doc_commands_dryrun.py`, `mesh/tests/test_rules_registry.py`: 통과.

## 시험·속성 ID·변이 검사

- 속성 ID는 (속성 ID 없음)이다. 새 시험을 더하지 않았으므로 `security/properties.md`에 정의를 추가하지 않았다. 문서 대조 작업이라 감사 루트 재현성 시험을 둘 대상이 없다.
- `gateway/gateway`를 바꾸지 않았으므로 변이 검사가 필요하지 않다.

## 커밋

브랜치 `q613-freeze-checklist-diff`, push하지 않았다.

- `c2f5f57` 보고서 초안
- `4e1b3fb` 1209 점검표 수정
- `b85ff0a` 대조 표
- `8c3e5a7` 보고서 작성(`8c3e5a79365c33f3eda023aaa8ab9385c15106df`). 이 SHA 기록 줄은 다음 커밋에 들어간다.
