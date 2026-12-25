보안 감사 대상

- `gateway/tests/test_freeze_checklist_1209_commands.py`의 명령 추출, Bash 구문, 파일 경로 및 옵션 검사.
- `security/properties.md`의 속성 정의와 시험 노드 연결.
- `handoff/q620-report.md`의 기준 커밋과 검증 기록.

동결일은 2026-12-09이다. 작업 시작 시 integration/r21과 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 결과는 모두 `787101640f838e22980512fb78e5495552ef1650`이었다.

## 시험 결과

- `LIVE-P499`은 백틱으로 감싼 명령 블록 4개와 표의 명령 열 5개를 검사한다. 현재 점검표에서 저장소 스크립트 호출은 표에도 있어 명령 열을 포함했다.
- `bash -n`으로 구문을 검사한다. 옵션은 스크립트 본문의 토큰으로 대조한다. 점검표 명령의 실행 결과와 옵션 인수 값은 검사 범위 밖이다. 별도 환경에서 제공하는 `handoff/hr/mutlock2.sh`는 파일이 있는 경우에 경로와 옵션을 검사한다.
- 지정된 가상환경에서 `-q -n 4`로 신규 시험과 `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`를 실행했다. 118개가 통과했다.
- 표의 `scripts/ci_gate.sh --skip-mutants`를 임시로 `scripts/ci_gate.sh --skip-mutantz`로 바꿨다. 시험은 종료 코드 1과 `handoff/freeze-checklist-1209.md:11 scripts/ci_gate.sh에 --skip-mutantz 옵션 없음`을 출력했다. 재현 직후 원문을 복원했다.
- LIVE-P ID 중복 검사 출력은 비어 있었고 `git diff --check`는 통과했다.
- 변경은 시험과 속성 정의에 한정되어 변이 검사가 필요하지 않았다.
- `scripts/ci_gate.sh --only pytest`는 `OVERALL: PASS`를 출력했다. pytest 로그는 1509개 통과, 1개 건너뜀, 예상 실패 29개를 기록했다. 로그는 `/tmp/q620-gate.uUpbnK/pytest.log`에 있다.

## 커밋

시험과 속성 정의 커밋은 `8e691790ce4ad82bc93d2c820890d47e090c69fe`이다.
