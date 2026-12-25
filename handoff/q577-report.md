보안 감사 대상

- `deploy/tests/test_runbook_matches_checks.py`는 `mcp`와 `demo`의 절차서 표에서 HTTP 메서드, 경로, 기대 상태를 읽는다. 연결 거부를 반환하는 가짜 전송 계층을 사용해 `check_endpoints`가 생성한 목록과 순서까지 대조한다. 기본 Host와 목록 밖 Host의 `GET /healthz`는 기대 상태 200과 400으로 구별한다.
- `docs/builder-endpoint-runbook.md`는 점검 표를 표면별로 나눴다. 데모의 `/demo/*` 네 행을 `/health`와 `/mcp` 앞에 배치했다. 각 행의 기대 상태와 응답 확인 내용은 유지했다.
- `security/properties.md`에 LIVE-P494와 검증 시험 경로를 추가했다.
- `handoff/q577-report.md`에 작업 기준과 검증 결과를 기록했다.

## 작업 기준

- 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `21aae95c871ecd5ff35a94022037639d52c773bd`다.
- 같은 SHA의 `feat/r21-multihost`에서 `q577-runbook-checks-match-test`를 만들었다. `96d01be`는 이 기준의 조상이다.

## 검증

- `/home/box/gate-venv-t/bin/python -m pytest deploy -q -n 4`에서 53건이 통과했다.
- 같은 Python으로 `python -m pytest deploy -q`를 실행해 53건이 통과했다.
- `gateway`에서 `tests/test_docs_property_ids_defined.py`와 `tests/test_design_docs_property_refs.py`를 `-q -n 4`로 실행해 통과했다.
- 임시 절차서에서 데모의 `GET /health`를 `POST /demo/run` 앞으로 옮겼을 때 데모 시험이 실패하고 MCP 시험이 통과했다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`에서 1501건이 통과하고 1건을 건너뛰었다.
- 변경 범위가 시험과 문서이므로 제품 코드 변이 검사는 필요 없다.

## 구현 커밋

- `965fb3c242a590b82b9b1e242fd1f6974bc8ba33`
