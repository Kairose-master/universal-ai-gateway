보안 감사 대상

- `scripts/ci_gate.sh`에서 `--list`가 단계 실행과 결과 디렉터리 설정에 앞서 종료하는지, 도움말이 같은 단계 배열을 사용하는지 확인한다.
- `gateway/tests/test_ci_gate_list.py`에서 스크립트의 단계 함수 이름과 출력 목록을 대조하고 종료 코드와 결과 디렉터리 생성 여부를 확인한다.
- `docs/freeze-checklist.md`의 ci_gate 행에서 단계 목록 명령을 확인한다.
- `security/properties.md`의 LIVE-P493 정의와 시험 경로를 대조한다.
- `handoff/q576-report.md`에서 작업 기준과 시험 결과를 확인한다.

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 결과는 `96d01be54075a2b546e76d319bf43621304506d5`다. 지정된 worktree 생성 명령이 선택한 `feat/r21-multihost` 커밋은 그 후속인 `21aae95c871ecd5ff35a94022037639d52c773bd`다. 동결일은 2026-12-09다.

작업 기준에 `--list` 옵션이 이미 있었다. 도움말도 기존 단계 배열을 사용하도록 바꾸고 LIVE-P493 시험과 동결 점검표 명령을 추가했다. M1 감사 루트와 공식 S1~S3 핀 및 기존 시험 기대값은 그대로다. 제품 코드 변경이 없어 변이 검사가 필요 없다.

- `scripts/ci_gate.sh --list`는 pytest, mutants, roots, gitleaks, p23, rerecord, diffcheck를 각각 한 줄에 출력하고 코드 0으로 종료했다.
- `bash -n scripts/ci_gate.sh`와 `git diff --check`가 통과했다.
- `test_ci_gate_list.py`, `test_freeze_checklist_steps.py`, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`를 지정된 Python과 `-q -n 4`로 실행해 통과했다.
- 지정된 Python으로 `scripts/ci_gate.sh --only pytest`를 실행해 1,502건 통과, 1건 건너뜀을 확인했다.

변경 커밋은 `5ba9061e1a88a119111ef7f82f51a874d34195a6`다.
