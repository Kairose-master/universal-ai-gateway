보안 감사 대상

- `.github/workflows/deploy-smoke.yml`의 기본 MCP 단계 끝에서 기존 컨테이너와 합성 토큰 표를 사용해 `docker exec`로 `deploy/endpoint_check.py --base http://127.0.0.1:8765 --surface mcp`를 실행한다. 점검의 비정상 종료는 단계 실패로 이어진다.
- `gateway/tests/test_deploy_smoke_workflow.py`에서 기본 MCP 단계와 데모 단계의 실행 명령을 각각 확인한다. 감사 요청서에 기록된 pytest 노드 이름을 유지했다.
- `security/properties.md`의 LIVE-P490은 두 표면을 모두 빌더 컨테이너 안에서 점검한다고 명시한다.
- `handoff/q596-report.md`에 시험 결과와 변경 커밋을 기록한다.

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `b2f8c56848b92e6e8226d9a2228573344ed2a7a4`다. 작업 사본은 같은 SHA의 `feat/r21-multihost`에서 만들었다. 근거 표는 `handoff/memory-split/walkthrough-triage.md`의 빌더 점검 항목이며, 동결일은 2026-12-09다.

## 검증

- 워크플로 시험, 속성 ID 정의 시험, 설계 문서 속성 참조 시험, 엔드포인트 표면 시험은 4개 작업자로 실행해 122건 통과했다.
- 호스트의 루프백에서 `deploy/smoke_local.py`의 합성 토큰 표 생성과 프로세스 기동 방식을 재사용해 기본 MCP 표면을 점검했다. `endpoint_check.check_endpoints(..., surface="mcp")` 11건이 모두 통과했다. `GET /healthz`는 200, 인증 없는 `POST /mcp`는 401이었다.
- 로컬 환경에 Docker 실행 파일이 없다. 빌더 이미지 안에서의 실행은 CI의 Builder container smoke 워크플로에서 확인한다.
- M1 18단계 감사 루트, 공식 S1~S3 q94 핀, 기존 시험 기대값을 유지했다. 신규 속성 ID는 (속성 ID 없음)이다. `gateway/gateway` 변경이 없어 변이 검사는 필요하지 않았다.
