보안 감사 대상

- `handoff/proposal-numbers-check.md`: 기획서와 README의 숫자 주장 30행, 재측정 명령, 출력 한 줄, 일치 여부, 불일치 수정 문장. 기획서 본문은 그대로다.
- `handoff/q554-report.md`: 기준 커밋, 핀 유지, 변이 검사 생략.

감사자가 볼 지점: 시험 수 319와 mutation 24가 현재 1487과 18과 다른지, S1~S3 루트 접두 8자와 단계 수가 핀과 같은지, 카탈로그 52가 S1–S3 표 합인지, 기준 커밋 `2b49f76`이 현재 팁과 다른지, 확장 런 표 7행과 스크립트 12런이 다른지.

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 출력은 `ef4a43ba79f8875323cd45d385abee67abf27aa8`다. 작업 사본은 `/workspace/kakao-gateway/wt-q554`, 브랜치는 `q554-proposal-numbers-check`, 시작점은 `feat/r21-multihost`다. `integration/r21`(`wt-int21`) HEAD는 `45f2ddf63d0795aac709c1e7bd68d2612aa4a70e`다. 동결일은 2026-12-09다. push하지 않았다.

## 범위

바꾼 파일은 이 보고서와 `handoff/proposal-numbers-check.md`다. `proposal/*.md`와 `README.md`는 그대로 두었다. 제품 코드, 시험 기대값, 핀 파일은 그대로다.

속성 ID는 (속성 ID 없음)이다. 새 시험은 없다. `security/properties.md`는 수정하지 않았다. 시나리오 시험은 새로 두지 않았다. 같은 시드 두 번 실행은 M1 `mesh.run_demo` 두 번과 `scripts/ci_scenario_roots.py`의 런별 두 번이다. S1~S3는 시드 42로 각 10회다.

## 측정

`GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t GATE_JOBS=4 GATE_OUT=/tmp/q554-ci scripts/ci_gate.sh --only pytest`는 pytest PASS, 1487 passed, 0 failed, 1 skipped, 0 errors, OVERALL PASS다. 로그 요약은 `1487 passed, 1 skipped, 29 xfailed in 34.77s`다. 로그는 `/tmp/q554-ci`다.

`scripts/ci_audit_roots.py`는 `ROOTS 3/3 match`다. S1 접두 `27183bff` auto 7 held 1, S2 접두 `5a57d162` auto 2 held 0, S3 접두 `3f48bae7` auto 1 held 2다.

절대 `PYTHONPATH`의 `scripts/ci_scenario_roots.py`는 12런 모두 `감사 루트 일치`, 종료 코드 0이다.

M1 시드 42 두 실행의 `mesh-run.json`은 `cmp` 종료 코드 0이고, `mesh/fixtures/m1-state.sample.json`의 노드 루트와 같다. 단계는 18이다. 레코드는 gateway 30, shared 7, private-A 9, private-B 7이다. 이 레코드 수는 대조표의 측정 메모에 있다.

공식 S1~S3 핀과 M1 18단계 감사 루트, 기존 시험 기대값은 유지됐다. 측정이 핀과 같아 작업을 계속했다.

## 변이

`gateway/gateway` 트리 `82446495427cc4fc273c8bc48db9afc8b214167a`는 `fc5b613` 및 `38fd1df`와 같다. 이 작업의 제품 코드 변경은 0건이다. `handoff/hr/mutlock2.sh`는 실행하지 않았다.

## 커밋

대조표와 이 보고서를 넣은 커밋은 `48cd076003174d20c7c7190a2e9631b989f2a2fb`다. 이 SHA를 보고서에 적는 커밋에는 이 한 줄의 확정만 들어간다.
