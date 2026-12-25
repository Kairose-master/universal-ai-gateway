# 동결 점검표 대조 (q613)

대조 대상은 `handoff/freeze-checklist-1209.md`(q605, 이하 1209)와 `docs/freeze-checklist.md`(q531, 이하 docs)이다. 기준 커밋은 `787101640f838e22980512fb78e5495552ef1650`(`feat/r21-multihost`, `wt-r21` HEAD)이다. 1209 열은 q613 수정 전 내용이다. docs는 `gateway/tests/test_doc_commands_dryrun.py`가 명령 문자열을 검사하므로 고치지 않았다. 속성 ID는 (속성 ID 없음)이다.

확인 방법.

- `bash -n scripts/ci_gate.sh`, `bash -n scripts/final4.sh`: 둘 다 통과.
- `scripts/ci_gate.sh --help`: 옵션은 `--only`, `--skip`, `--skip-mutants`, `--list`, `-h|--help`이다. 단계는 `pytest mutants roots gitleaks p23 rerecord diffcheck`이다. 환경 변수에 `GATE_PYTHON`, `GATE_DIFF_BASE`가 있다.
- `scripts/final4.sh`에는 옵션 처리가 없다. `rg`로 확인한 입력은 환경 변수 `R`, `PY`, `LOGDIR`이고, `LOGDIR` 기본값은 `/tmp/r13-verify`, 종합 로그는 `$LOGDIR/final4.log`, 마지막 줄은 `DONE OVERALL=PASS` 또는 `DONE OVERALL=FAIL`이다. 인자 없이 전체 단계를 실행하므로 `--help`를 실행하지 않았다.
- `scripts/ci_scenario_roots.py --help`: 런 13개를 나열한다. 전체 실행은 13개 모두 `감사 루트 일치`, rc=0이다.
- 실행해 통과한 것: `ci_gate.sh --only p23`, `--only roots`(S1~S3 3/3, M9 match), `--only gitleaks`, `--only rerecord`, `GATE_DIFF_BASE=716bcf8 ci_gate.sh --only diffcheck`, `git diff --check HEAD`, `git diff --check 716bcf8..HEAD`, M1 핀 시험 2건, `test_readme_commands_exist.py`, `test_p76_leak_bits` 3회, `test_doc_commands_dryrun.py`.

| 항목 | 1209 점검표 | docs 점검표 | 같음/다름 | 현재 저장소 기준 맞는 쪽 |
| --- | --- | --- | --- | --- |
| ci_gate 전체 실행 | `GATE_PYTHON=… GATE_DIFF_BASE=716bcf8 scripts/ci_gate.sh --skip-mutants` | 단계별 `--only <단계>` 실행 | 다름 | 둘 다. 두 형태 모두 `ci_gate.sh`의 실제 옵션이다. 1209 유지. |
| ci_gate 단계 목록 | 배치8 기록의 단계(pytest, ROOTS, M9, gitleaks, p23, rerecord, diffcheck) | `--list` 출력 7단계 | 같음 | 둘 다. `--list` 출력과 일치한다. |
| final4 명령 | `PY=… bash scripts/final4.sh`(`LOGDIR` 없음) | `LOGDIR="$FREEZE_LOG" PY=… scripts/final4.sh` | 다름 | docs. `LOGDIR`가 없으면 공용 기본값 `/tmp/r13-verify`를 쓴다. 1209를 `LOGDIR="$(mktemp -d)"`로 고쳤다. |
| final4 로그·통과 문구 | `$LOGDIR/final4.log`, `DONE OVERALL=PASS` | `$FREEZE_LOG/final4.log`, `DONE OVERALL=PASS` | 같음 | 둘 다. |
| final4 단계 구성 | 적지 않음 | 14단계 표 | 다름 | docs. 1209 (f)에서 docs 표를 가리킨다. |
| git diff --check | `git diff --check 716bcf8..HEAD` | `git diff --check HEAD` | 다름 | 둘 다 부분. `ci_gate.sh` diffcheck는 `HEAD`와 `$GATE_DIFF_BASE...HEAD`를 모두 검사한다. 1209에 두 명령을 함께 적고 범위 표기를 `ci_gate.sh`와 같은 `...`로 바꿨다. `716bcf8`은 HEAD의 조상이라 두 표기의 결과가 같다. |
| 시나리오 루트 전체 | `scripts/ci_scenario_roots.py`, 13/13 | 같은 명령, 12개 실행 항목 | 다름 | 1209. `--help`와 실행 결과가 13개다. docs의 12는 q531 기준 값이다. |
| P23 확인 명령 | `ci_gate.sh --only p23` | `ci_gate.sh --only p23` | 같음 | 둘 다. |
| P23 핀 값 | `1c584876f04eb6d17491c8194f698ec95cef6981` | `7c3166131f6b5b6043075a6f5cf0b16b59702662` | 다름 | 둘 다 아님. 현재 `expected_tree`와 `git rev-parse HEAD:gateway`는 `c1f5ad9aed9646b445789479eb4197bc522cc925`이다. 1209를 현재 값으로 고치고 `ci_gate.sh --only p23` 출력으로 확인하라고 적었다. |
| P23 재계산 절차·기록 위치 | 워크플로 `expected_tree=`, 요청서 266·267행 | 없음(동결 뒤 재계산 금지만 적음) | 다름 | 1209. 요청서 266·267행이 `expected=`·`actual=`이고 현재 값과 같다. |
| M1 18단계 감사 루트 | 없음 | 순서 7, 시험 2건 | 다름 | docs. 1209 (f)에서 가리킨다. |
| S1~S3 q94 핀·M9 | 배치8 기록의 ROOTS 3/3, M9 match | 순서 8 `--only roots` | 같음 | 둘 다. 실행 결과 3/3, M9 match. |
| gitleaks | 배치8 기록 0/0 | 순서 10 `--only gitleaks` | 같음 | 둘 다. |
| rerecord | 배치8 기록 PASS | 순서 13 `--only rerecord` | 같음 | 둘 다. |
| 전체 pytest | 배치8 기록, 수치 없음 | 순서 11, 1,480 passed·1 skipped(q531) | 다름 | docs의 명령. 수치는 q531 기준 기록이다. 1209 (f)에서 명령을 가리킨다. |
| 속성 ID 점검 | 없음 | 순서 1·2 | 다름 | docs. 1209 (f)에서 가리킨다. |
| 예약 접두사·RULES 시험 | 없음 | 순서 3·4 | 다름 | docs. 1209 (f)에서 가리킨다. |
| 제품 코드 변경·변이 검사 | 없음 | 순서 5, `handoff/hr/mutlock2.sh` 경유 | 다름 | docs의 판단 절차. 래퍼 경로는 작업 사본 안에 없고 `/workspace/kakao-gateway/handoff/hr/mutlock2.sh`에 있다. 1209 (f)에 실제 경로를 적었다. |
| 브랜치 상태 확인 | `git rev-parse integration/r21 feat/r21-multihost` 등 | 없음 | 다름 | 1209. 현재 두 값은 `6282a03…`과 `7871016…`로 다르다. 1209는 같을 때의 의미만 적으므로 고치지 않았다. |
| 결정 일정(12/6, 12/7) | 표 3행 | 없음 | 다름 | 1209. |
| 남은 작업 | 재녹화 09~11, 기획서 표시, 빌더 문서 | 없음 | 다름 | 1209. |
| c11 부하 실패 재실행 | "세 번 돌린다"라고 적고 명령은 1회 실행 | 없음 | 다름 | 1209 수정. 인터프리터에 `pytest-repeat`가 없어 셸 반복 3회로 고쳤다. 3/3 통과. |
| README import 시간 초과 | `timeout=60`, `d039061` | 없음 | 다름 | 1209. 현재 시험 64행 `timeout=60`, `d039061` 존재. |
| 동결 뒤 변경 기준 | 없음 | 허용·금지 표 | 다름 | docs. 1209 (f)에서 가리킨다. |
| 기준 작업 사본·변수 | 기준 `18bf70b…`, 저장소 루트 실행 | `FREEZE_BASE=a7c24fa…`, `FREEZE_LOG=$(mktemp -d)` | 다름 | 둘 다 각 작성 시점 기록이다. 1209 머리말에 q613 기준 `7871016…`을 더했다. |
