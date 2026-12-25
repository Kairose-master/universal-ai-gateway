보안 감사 대상

- `handoff/audit-request-coverage.md`에 `716bcf8..HEAD` 대조 결과와 누락 4건의 표를 둔다.
- `handoff/q572-report.md`에 작업 기준과 검증 결과를 기록한다.

감사자가 봐야 할 지점:

1. 요청서 `handoff/security-audit-r22-request.md`는 그대로이다. 외부로 보내지 않았다.
2. `git diff --name-only 716bcf8..HEAD`에서 `gateway/gateway/`, `mesh/`, `web/`, `deploy/`, `scripts/`, `.github/`, `cloud/` 아래 파일 중 시험을 뺀 49개를 요청서 표의 파일 열과 대조했다. `cloud/` 변경은 0건이다. 표에 없는 파일은 4개이고 표는 `handoff/audit-request-coverage.md`에 있다.
3. `.github/workflows/live-p23.yml`의 `expected_tree`는 `9099738853ecf514800854c5ce651bdd1b120076`이다. `git rev-parse HEAD:gateway`와 같다. 속성 ID는 LIVE-P23이다. 요청서 재현 절의 expected와 actual은 `45f2ddf`의 `7a42755f8d7cf4df1dc6b571c8a170b0ea238aa7`이다.
4. `deploy/Dockerfile`과 `deploy/Dockerfile.dockerignore`는 `808b448`에서 `deploy/endpoint_check.py`를 이미지 `deploy/` 복사 경로와 빌드 컨텍스트 허용 목록에 넣는다. 속성 ID는 (속성 ID 없음)이다. 시험은 `deploy/tests/test_builder_dockerfile.py`의 `test_builder_copies_endpoint_check`이다.
5. `deploy/smoke_local.py`는 `4a4a2bd`에서 `check_demo`가 시나리오 반복 전에 `endpoint_check.check_endpoints(client, surface="demo")`를 호출한다. 실패하면 메서드, 경로, 예상 상태, 실제 상태, 응답 길이로 `RuntimeError`를 낸다. 속성 ID는 LIVE-P472이다. 시험은 `deploy/tests/test_smoke_local.py`의 `test_live_p472_smoke_uses_demo_endpoint_result`이다.

## 기준

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `4fd436b698fed5f049c034497a77e7f49537c9ca`이다. 그 시점의 `integration/r21`과 `feat/r21-multihost`도 이 커밋이고, `919c868`의 후손이다. 작업 사본은 `/workspace/kakao-gateway/wt-q572`이고 브랜치는 `q572-audit-request-coverage`이다. 동결은 2026-12-09이다. `716bcf8..HEAD` 로그에 q560~q568 커밋은 없다. push하지 않았다.

수정한 수용 파일은 `handoff/audit-request-coverage.md` 한 개이다. README.md, mesh/README.md, proposal, mesh/scenarios, scripts/ci_scenario_roots.py, web/x402view는 고치지 않았다. 새 속성 ID는 없다. LIVE-P23과 LIVE-P472는 `security/properties.md`에 있다. `security/properties.md`는 고치지 않았다.

## 시험

제품 코드와 시험을 수정하지 않았다. 시나리오 시험을 새로 두지 않았다.

- `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest deploy/tests/test_builder_dockerfile.py deploy/tests/test_smoke_local.py -q -n 4`는 3 passed이다.
- `/home/box/gate-venv-t/bin/python scripts/ci_audit_roots.py`는 S1·S2·S3 OK, `ROOTS 3/3 match`이다. 루트는 요청서에 적은 q94 값과 같다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t GATE_DIFF_BASE=716bcf8 GATE_OUT=/tmp/q572-pytest scripts/ci_gate.sh --only pytest`는 OVERALL PASS이다. pytest 로그는 1501 passed, 1 skipped, 29 xfailed이다. 로그 디렉터리는 `/tmp/q572-pytest`이다.
- 이 pytest에 `gateway/tests/test_doc_roots_are_pinned.py`의 M1 재실행 대조가 들어 있고 통과했다.
- M1 18단계 감사 루트와 공식 S1~S3 핀의 기대값은 바꾸지 않았다.
- `gateway/gateway` 제품 코드를 바꾸지 않았다. 변이 검사 `handoff/hr/mutlock2.sh`는 필요 없어 실행하지 않았다.

## 커밋

대조 파일과 보고서 본문 커밋은 `632db099b5d896f8094f51f4d1258393dc33bbca`이다. 이 SHA 기록은 그 다음 커밋이다. push하지 않았다.
