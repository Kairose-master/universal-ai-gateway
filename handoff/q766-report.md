보안 감사 대상

변경 파일은 `deploy/plaza_mcp.py`, `deploy/builder_app.py`, `deploy/tests/test_plaza_mcp.py`, `deploy/BUILDER.md`, `deploy/env_template.py`, `security/properties.md`, 이 보고서다. 요청별 주인 인증, 확인 사유 전달, MCP 본문·시간 경계, 감사 재현성을 검토한다.

작업 시작 시 `wt-r21` HEAD는 `386330fd9972d31d4824f89c16994015dfb7fc74`, 작업 기준 `integration/r21`은 `8dd0d3390c64545b80f149837003278c94bf0f83`이다.

공급자 가이드에 따르면 Git 소스 빌드는 브랜치, Dockerfile 경로, 컨테이너 포트와 환경 변수 10개, 시크릿 5개를 설정할 수 있다. 이미지 등록도 같은 런타임 설정을 지원한다. 직접 띄운 서버는 Streamable HTTP를 제공하고 릴리즈 검수와 배포를 거친다. 외부 연결은 공인 주소와 최대 10개 인증 헤더를 사용해 도구 목록을 가져온다. 릴리즈 Endpoint 가이드의 Agent 호출 예시와 구분해 이 작업은 로컬 MCP 요청을 검증한다.

## 기존 경계

- `build_app`은 고정 데모 기동 조건을 적용한다. `BuilderApp`은 두 상태 확인 경로 중 `/healthz`를 직접 처리하고 표면별 경로를 검사한다. MCP POST는 본문 기본 65,536바이트와 처리 시간 기본 30초를 적용한다. 기존 데모의 광장 웹 API는 별도 본문 상한 4,096바이트를 적용한다.
- `StreamableHTTPGateway`는 Bearer 토큰을 확인한 뒤 토큰별 MCP SDK 세션 관리자에 위임한다. `build_server`는 저수준 `Server`에 도구 목록과 호출 콜백을 연결한다. `MCPAlias`는 기존 MCP의 JSON 및 SSE 이름을 선택적으로 변환한다.
- `RunStore`는 시드 42의 실행 객체와 공개 감사 행·요약을 연결한다. 초기화는 새 실행을 먼저 만들고 이전 노드를 종료한 뒤 이전 실행 디렉터리를 제거한다. `HarnessPlazaRun.confirm`은 대기 중인 주인과 호출 주인이 다르면 `not_your_confirmation`을 반환한다. 15단계의 `missing_owner_signature`와 17·18단계의 `no_write_down`은 실제 노드가 내린 판정이다.
- 현재 `deploy/Dockerfile`과 빌드 컨텍스트 허용 목록에는 광장 런타임이 빠져 있다. 지정된 수정 범위에서 빌더 등록용 전송 규격과 로컬 기동을 검증한다.

제품 코드 `gateway/gateway` 변경이 없어 변이 검사는 필요하지 않다.

## 실제 루프백 HTTP 검증

로컬 Uvicorn 프로세스 두 개를 각각 빈 포트에 띄우고 정상 종료했다. 연결형은 인라인 토큰 표, 무세션형은 권한 0600의 임시 토큰 표 파일을 사용했다. 전체 실행에는 10.65초가 걸렸다.

### 연결형 준비 요청

| 요청 | HTTP | 실제 핵심 값 |
| --- | --- | --- |
| GET /healthz | 200 | `{"ok":true,"mode":"demo-fixed"}` |
| GET /health | 200 | `{"ok":true}` |
| GET /plaza/api/state | 404 | `{"error":"not_found"}` |
| GET /demo/health | 404 | `{"error":"not_found"}` |
| GET /mcp/ | 404 | `{"error":"not_found"}` |
| tools/list 헤더 없음 | 401 | `authentication_failed` |
| tools/list invalid | 401 | `authentication_failed` |
| initialize owner-A | 200 | `harness-plaza / 2025-03-26` |
| notifications/initialized owner-A | 202 | `초기화 알림 수락` |
| tools/list owner-A | 200 | `plaza_state, plaza_attach, plaza_advance, plaza_confirm, plaza_audit, plaza_reset` |
| initialize owner-B | 200 | `harness-plaza / 2025-03-26` |
| notifications/initialized owner-B | 202 | `초기화 알림 수락` |
| tools/list owner-B | 200 | `plaza_state, plaza_attach, plaza_advance, plaza_confirm, plaza_audit, plaza_reset` |
| initialize owner-C | 200 | `harness-plaza / 2025-03-26` |
| notifications/initialized owner-C | 202 | `초기화 알림 수락` |
| tools/list owner-C | 200 | `plaza_state, plaza_attach, plaza_advance, plaza_confirm, plaza_audit, plaza_reset` |
| 다른 주인의 세션으로 tools/list | 404 | `다른 주인의 세션 거부` |

### 무세션형 준비 요청

| 요청 | HTTP | 실제 핵심 값 |
| --- | --- | --- |
| GET /healthz | 200 | `{"ok":true,"mode":"demo-fixed"}` |
| GET /health | 200 | `{"ok":true}` |
| GET /plaza/api/state | 404 | `{"error":"not_found"}` |
| GET /demo/health | 404 | `{"error":"not_found"}` |
| GET /mcp/ | 404 | `{"error":"not_found"}` |
| tools/list 헤더 없음 | 401 | `authentication_failed` |
| tools/list invalid | 401 | `authentication_failed` |
| initialize owner-A | 200 | `harness-plaza / 2025-03-26` |
| notifications/initialized owner-A | 202 | `초기화 알림 수락` |
| tools/list owner-A | 200 | `plaza_state, plaza_attach, plaza_advance, plaza_confirm, plaza_audit, plaza_reset` |
| initialize owner-B | 200 | `harness-plaza / 2025-03-26` |
| notifications/initialized owner-B | 202 | `초기화 알림 수락` |
| tools/list owner-B | 200 | `plaza_state, plaza_attach, plaza_advance, plaza_confirm, plaza_audit, plaza_reset` |
| initialize owner-C | 200 | `harness-plaza / 2025-03-26` |
| notifications/initialized owner-C | 202 | `초기화 알림 수락` |
| tools/list owner-C | 200 | `plaza_state, plaza_attach, plaza_advance, plaza_confirm, plaza_audit, plaza_reset` |

### 시드 42 실행

아래 상태는 각 실행에서 관찰한 MCP HTTP 상태다. 판정 뒤 슬래시에 적은 상태는 하네스 노드의 실제 응답이다.

| 요청 | 연결형 1 | 연결형 2 | 무세션형 | 세 실행의 실제 핵심 값 |
| --- | --- | --- | --- | --- |
| plaza_state owner-A | 200 | 200 | 200 | `시드 42, 다음 1, 완료 False` |
| plaza_advance owner-A | 200 | 200 | 200 | `blocked` |
| plaza_attach owner-A | 200 | 200 | 200 | `not_your_attachment` |
| plaza_attach owner-A | 200 | 200 | 200 | `owner-A / openai` |
| plaza_attach owner-B | 200 | 200 | 200 | `owner-B / anthropic` |
| plaza_attach owner-C | 200 | 200 | 200 | `owner-C / mcp` |
| plaza_state owner-A | 200 | 200 | 200 | `시드 42, 다음 1, 완료 False` |
| plaza_advance owner-A | 200 | 200 | 200 | `waiting_confirm, 다음 3, 판정 1:ok/200, 2:pending_owner_approval/202` |
| plaza_confirm owner-B | 200 | 200 | 200 | `not_your_confirmation` |
| plaza_confirm owner-B | 200 | 200 | 200 | `not_your_confirmation` |
| plaza_state owner-A | 200 | 200 | 200 | `시드 42, 다음 3, 완료 False` |
| plaza_confirm owner-A | 200 | 200 | 200 | `ready, 다음 4, 판정 3:ok/200` |
| plaza_advance owner-A | 200 | 200 | 200 | `waiting_confirm, 다음 6, 판정 4:ok/200, 5:pending_owner_approval/202` |
| plaza_confirm owner-B | 200 | 200 | 200 | `ready, 다음 7, 판정 6:ok/200` |
| plaza_advance owner-A | 200 | 200 | 200 | `waiting_confirm, 다음 9, 판정 7:ok/200, 8:pending_owner_approval/202` |
| plaza_confirm owner-C | 200 | 200 | 200 | `ready, 다음 10, 판정 9:ok/200` |
| plaza_advance owner-A | 200 | 200 | 200 | `waiting_confirm, 다음 13, 판정 10:ok/200, 11:ok/200, 12:ok/200` |
| plaza_confirm owner-A | 200 | 200 | 200 | `waiting_confirm, 다음 13, 판정 대기` |
| plaza_confirm owner-B | 200 | 200 | 200 | `waiting_confirm, 다음 13, 판정 대기` |
| plaza_confirm owner-C | 200 | 200 | 200 | `ready, 다음 14, 판정 13:ok/200` |
| plaza_advance owner-A | 200 | 200 | 200 | `waiting_confirm, 다음 15, 판정 14:ok/200` |
| plaza_confirm owner-A | 200 | 200 | 200 | `waiting_confirm, 다음 15, 판정 대기` |
| plaza_confirm owner-B | 200 | 200 | 200 | `ready, 다음 16, 판정 15:missing_owner_signature/403` |
| plaza_advance owner-A | 200 | 200 | 200 | `waiting_confirm, 다음 18, 판정 16:ok/200, 17:no_write_down/403` |
| plaza_confirm owner-A | 200 | 200 | 200 | `waiting_confirm, 다음 18, 판정 대기` |
| plaza_confirm owner-B | 200 | 200 | 200 | `waiting_confirm, 다음 18, 판정 대기` |
| plaza_confirm owner-C | 200 | 200 | 200 | `done, 다음 None, 판정 18:no_write_down/403` |
| plaza_audit owner-A | 200 | 200 | 200 | `검증 True, 행 53, 링크 16` |
| plaza_reset owner-A | 200 | 200 | 200 | `시드 42, 다음 1, 완료 False` |
| plaza_audit owner-A | 200 | 200 | 200 | `검증 True, 행 0, 링크 0` |
| 전체 결과 SHA-256 | — | — | — | `sha256:5c6988cc206e3239cb7d3776cd5736d32457aef1b15bc593e9fedc63dc1dce59` |

연결형 두 실행의 공개 감사 행과 노드별 감사 루트 전체가 일치했다. 무세션형의 감사 결과도 동일했다. 최종 상태, 18단계 결과, 전체 체인 검증을 핀 스크립트와 같은 정렬 JSON으로 묶어 계산한 SHA-256은 세 실행 모두 `owners3`와 일치했다.

빌더는 주인마다 SDK 세션 관리자를 둔다. 헤더 인증 뒤 SDK에 전달하는 요청에서 Authorization 헤더를 제거한다. 연결 식별자 없이 처리하는 모드에서도 인증은 요청마다 하고, 공유 실행의 변경과 감사 읽기는 한 잠금 안에서 처리한다. 기존 `RunStore`의 실행 초기화를 재사용하고 수명주기 종료 시 남은 노드를 종료한다. 유효한 토큰을 가진 세 주인 모두 상태·감사 조회, 진행, 초기화를 할 수 있다. 연결과 확인은 각자의 것만 할 수 있다.

환경 변수 템플릿에는 선택 항목 두 개를 추가했다. 기존 항목의 필수 여부와 출력 형식, 기존 시험 기대값을 그대로 사용했다.

## 회귀 확인

- 기준 커밋에서 읽어 온 빌더와 현재 빌더에 동일한 ASGI 요청을 보냈다. MCP 8건의 상태 및 본문 바이트가 일치했다. 확인 항목은 공통 상태 확인, 미등록 경로, MCP 상태 확인, 인증 누락, 초기화와 초기화 알림, 도구 목록이다.
- 데모 12건의 상태 및 본문 바이트가 일치했다. 공통 상태 확인, 미등록 경로, 데모 상태 확인, 승인 화면, 광장 화면, S1·S2·S3 데모 실행과 각 최종 상태를 비교했다.
- 전체 게이트 첫 실행의 실패 한 건은 `deploy/*.py`의 직접 실행에 `--help` 사용법을 요구하는 기존 검사에서 나왔다. 광장 모듈에 빌더 기동 경로를 표시하는 도움말을 추가했다. 기존 검사와 기대값은 유지했다.

## 변경 커밋

| 변경 | SHA |
| --- | --- |
| 보고서 초안 | `b737069` |
| 기존 경계 검토 | `453c8c3` |
| 광장 MCP 도구 | `2268f05` |
| 빌더 표면 연결 | `51dfe21` |
| 실제 HTTP 회귀 시험 | `1cfe9f9` |
| 보안 속성 | `5acd17e` |
| 운영 문서와 환경 변수 | `6de1f48` |
| 실제 HTTP와 감사 핀 기록 | `09d4ab1` |
| 광장 모듈 도움말 | `f5cd7a8` |

## 최종 시험

- 검증 대상 커밋은 `cbeb8d33bf1d57be4ab90f1db6f1c4d41817a6f4`이다.
- `/home/box/gate-venv-t/bin/python -m pytest deploy -q -n 4`는 115개 통과, 39.46초였다. 광장 MCP 시험만 실행한 결과는 3개 통과, 11.36초였다.
- 문서 속성 참조 두 파일, 하네스 광장 핀, 공식 S1~S3 q94 루트 시험은 127개 통과, 10.35초였다.
- `scripts/ci_gate.sh --only pytest`는 1,642개 통과, 실패 0개, 건너뜀 1개로 통과했다. 변이 단계는 실행하지 않았다.
- `git diff --check`를 통과했다. 지정한 작업 브랜치에 로컬로 커밋했다.
