보안 감사 대상

- `deploy/startup_check.py`의 IPv4 루프백 포트 점검에서 `bind()` 전에 `SO_REUSEADDR`를 설정하는지 확인한다. 활성 리스너가 점유한 포트에서는 `FAIL port`와 종료 코드 1을 유지한다.
- `deploy/tests/test_startup_check.py`의 두 회귀 시험에서 주소 재사용을 켠 활성 리스너는 점검에 실패하고, 서버 측 연결을 먼저 닫아 TIME-WAIT가 남은 포트는 통과하는지 확인한다. TIME-WAIT 시험은 주소 재사용을 켜지 않은 별도 소켓의 바인드가 `EADDRINUSE`를 내는 것도 확인한다. (속성 ID 없음)
- `docs/builder.md`의 기동 조건 점검 절에서 서버 종료 직후 TIME-WAIT 소켓만 남은 포트도 점검을 통과한다고 안내한다.

## 기준과 커밋

- 작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `f636ece6986b3b2cb1f847db8da4d032dd4a32e7`이다. `integration/r21`도 같은 커밋이었다.
- 브랜치는 `q627-startup-check-reuseaddr`이며, 위 세 파일의 구현 커밋은 `9b483e3fbb0f178183769701b04e9b9cc5f8cffd`이다.

## 검증

- 지정 가상환경에서 `python -m pytest deploy -q`를 실행해 55개가 통과했다. `-n 4` 실행에서도 55개가 통과했다.
- 새 시험 두 개가 통과했다. 기준 커밋의 점검 스크립트에 같은 시험을 실행했을 때 활성 리스너 시험은 통과했고, TIME-WAIT 시험은 `Address already in use`와 종료 코드 1을 재현했다.
- `test_doc_commands_dryrun.py`, `test_env_vars_doc_complete.py`, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`가 통과했다. 회귀 시험에 부여한 속성 ID가 없으므로 속성 정의를 추가할 항목도 없다.
- `scripts/ci_gate.sh --only pytest`에서 1513개가 통과했고 1개가 건너뛰어졌다. 실패와 오류는 각각 0개였다.
- 변경 대상 제품 코드는 배포용 점검 스크립트이므로 `handoff/hr/mutlock2.sh` 변이 검사는 실행 대상에 해당하지 않는다.
