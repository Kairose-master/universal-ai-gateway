보안 감사 대상

- `deploy/BUILDER.md`에서 배포 포트, 실행 변수 기본값, 요청 시간 제한을 점검한다. 이 파일을 커밋했다.
- `handoff/q594-report.md`에 행별 근거와 검증 결과를 기록했다. 이 보고서는 작업 사본에 별도로 둔다.

동결일은 2026-12-09다. 작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 결과는 `b2f8c56848b92e6e8226d9a2228573344ed2a7a4`다. `integration/r21`과 `feat/r21-multihost`가 가리킨 기준 커밋이다.

## 행별 근거

`handoff/memory-split/walkthrough-triage.md`의 후보 3을 반영했다.

| 행 | 수정 위치 | 감사 지점과 근거 |
| --- | --- | --- |
| B1 | `deploy/BUILDER.md:37` | 호스트 포트 8766에서 데모를 점검하고 컨테이너는 8765에서 받는다. `deploy/builder_app.py:179`에서 리슨 포트 기본값을, `docs/builder.md:127`에서 호스트와 컨테이너 포트 매핑을 확인했다. |
| B9 | `deploy/BUILDER.md:54` | 데모 앱의 본문 상한 1024바이트와 처리 시간 제한 5초는 `gateway/gateway/api.py:56`, `gateway/gateway/api.py:57`, `gateway/gateway/api.py:152`에서 확인했다. 어댑터의 POST 처리와 기본 상한 30초는 `deploy/builder_app.py:62`, `deploy/builder_app.py:74`, `deploy/builder_app.py:145`에서 확인했다. |
| B6 | `deploy/BUILDER.md:58` | `deploy/run_local.sh:4`에서 `PYTHON` 기본값 `python`을, `deploy/run_local.sh:26`에서 사용처를, `deploy/env_check.py:37`과 `deploy/env_check.py:38`에서 빈 값과 공백만 있는 값의 거부 조건을 확인했다. |
| B7 | `deploy/BUILDER.md:16` | `gateway/adapters/mcp_server.py:68`, `gateway/adapters/mcp_server.py:71`, `gateway/adapters/mcp_server.py:319`에서 `GATEWAY_MCP_HTTP_PORT`와 기본값 8765를 확인했다. |
| B8 | `deploy/BUILDER.md:17` | `gateway/gateway/start_http.py:27`과 `gateway/gateway/start_http.py:28`에서 `GATEWAY_HOST` 기본값 `0.0.0.0`과 `GATEWAY_PORT` 기본값 8000을 확인했다. |

## 검증

- 지정된 가상환경에서 `-q -n 4`로 `gateway/tests/test_env_vars_doc_complete.py`, `gateway/tests/test_design_docs_property_refs.py`, `gateway/tests/test_docs_property_ids_defined.py`, `deploy/tests`를 실행해 205건이 통과했다.
- (속성 ID 없음). 커밋 범위는 배포 문서 한 파일이다. 변이 검사는 해당하지 않는다.
- 기준 커밋과의 파일 목록 대조로 M1 18단계 감사 루트, 공식 S1~S3 q94 핀, 기존 시험 기대값의 변경이 없음을 확인했다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`는 1,507건 통과, 1건 건너뜀으로 종료했다.

변경 커밋은 `2390c8c0e4fdb650424b77ad336b3ba2a97ce20b`다.
