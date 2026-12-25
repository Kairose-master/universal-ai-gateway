# 보안 감사 요청 r25 (feat/r25-builder-connect, 빌더 1.0.5 연결 실패 대응 안 A)

- 요청: Kakao_개발총괄, 2026-12-11 KST. 워크트리 `/tmp/r25`, 브랜치 `feat/r25-builder-connect`(원격 push 완료, main 미반영).
- **감사 대상: `4b216325`**. 이후 커밋은 `handoff/` 문서뿐이다. 기준은 main `54a06373`(r24 판정 OK)이고 범위는 `54a06373..4b216325`이다.
- 배경: 릴리즈 1.0.5가 "MCP Server에 연결하지 못해 도구를 호출할 수 없었다"는 사유로 반려됐다. 검수기가 시크릿과 인증 헤더 없이 컨테이너를 띄워 `initialize`·`tools/list`를 보낸다고 보고 무인증 탐색 경계를 바꿨다.
- `gateway/` 트리는 바뀌지 않았다(P23 `2ede608bbb1d51fb63faeb088d87e4b54e7eabd6`).

## 재현 (main 54a06373, 이미지 복사 트리, Dockerfile ENV와 같은 환경)

| 조건 | 결과 |
| --- | --- |
| `GATEWAY_CONNECTION_TOKEN` 없음 | 기동 중 종료(exit 1), `RuntimeError: GATEWAY_CONNECTION_TOKEN is required`. 포트가 열리지 않는다 |
| 토큰 있음, 인증 헤더 없음 | 기동한다. `initialize`·`notifications/initialized`·`tools/list`·`tools/call` 모두 401 |

## 변경 내용

| 파일 | 내용 |
| --- | --- |
| `deploy/discovery_gate.py` (새 파일) | `StreamableHTTPGateway`를 상속한 `DiscoveryGateway`. `/mcp`로 온 요청 중 유효한 Bearer 토큰이 없는 POST만 본다. 본문(16 KiB 이하)이 JSON-RPC 객체 하나이고 메서드가 `initialize`·`notifications/initialized`·`ping`·`tools/list`이면 직접 응답한다. 그 밖의 메서드, 배치, 깨진 본문, 큰 본문, GET·DELETE·OPTIONS는 기존과 같은 401(`WWW-Authenticate: Bearer`, `authentication_failed`)이다. 직접 응답은 세션 ID를 발급하지 않고 게이트웨이 상태도 만들지 않는다. `tools/list`는 인증 연결과 같은 도구 목록(16개)을 `tools/list` 핸들러에서 얻는다. 유효한 토큰이 붙은 요청은 `super().__call__`로 가서 기존 경로와 같다 |
| `deploy/builder_app.py` | `GATEWAY_CONNECTION_TOKEN`이 비어 있으면 종료하지 않는다. 프로세스 안에서만 만든 무작위 토큰 표(`secrets.token_urlsafe(48)`×4)로 게이트웨이 객체를 구성하고 구성 직후 환경변수를 지운다. `DiscoveryGateway(..., token_table_absent=True)`로 인증된 경로를 닫아 둔다. 시작 로그에 한 줄을 더한다(값 없음). `StreamableHTTPGateway` 자리에 `DiscoveryGateway`를 쓴다 |
| `scripts/mcp_conformance_check.py` | `auth_401` 점검이 `initialize` 대신 `tools/call`로 인증 경계를 본다 |
| `scripts/builder_connect_probe.py` (새 파일) | 이미지 복사 트리에서 Dockerfile과 같은 환경으로 띄워 무인증 응답을 기록한다 |
| `Dockerfile`, `deploy/Dockerfile`, `.dockerignore`, `deploy/Dockerfile.dockerignore` | 새 모듈 `deploy/discovery_gate.py`를 복사 목록과 허용 목록에 추가(루트와 deploy 쪽 동일) |
| `deploy/tests/test_discovery_gate.py` (새 파일) | LIVE-P777~P779 |
| `security/properties.md`, `deploy/BUILDER.md`, `docs/builder-endpoint-runbook.md`, `handoff/index.md` | 속성 행, 인증 설명, 색인 |

## 보안 경계 (감사를 요청하는 점)

1. **무인증 노출 면.** 무인증으로 얻는 정보는 `initialize` 결과(서버 이름·버전·capabilities)와 `tools/list`(도구 이름·설명·입력 스키마)다. r24의 정비된 설명이고 비밀값은 없다. `tools/call`은 어떤 경우에도 무인증으로 도달하지 못한다. 직접 응답은 세션과 묶음을 만들지 않아 무인증 호출자가 자원을 늘릴 수 없다(F-24 구조가 이 경로에 없다).
2. **토큰 표 없음 상태의 fail closed.** 이 상태에서는 인증 검사 자체가 항상 거부한다(`_authenticated`가 False). 게이트웨이 객체가 쓴 임시 토큰은 로그·환경·응답 어디에도 나오지 않고 아무도 모른다. LIVE-P779는 표시가 켜진 앱에서 게이트웨이의 유효한 토큰으로도 `tools/call`이 401임을 확인한다. 임시 표는 약한 토큰 검사(`check_tokens`)를 통과하는 길이다.
3. **인증 약화 여부.** 인증 경로의 코드는 바뀌지 않았다. 바뀐 점은 "토큰이 없을 때 종료"가 "토큰이 없을 때 탐색만 응답"이 된 것이다. 이 변경이 `GATEWAY_CONNECTION_TOKEN` 필수 속성(`gateway/` 시험)에 닿지 않는 이유는 `gateway/`가 그대로이고 `deploy.builder_app`만 임시 표를 넣어 그 검사를 통과시키기 때문이다. 이 우회가 허용되는지 판단을 요청한다.
4. **환경변수 변경.** `build_app()`이 `os.environ["GATEWAY_CONNECTION_TOKEN"]`을 잠시 설정했다 지운다. 같은 프로세스의 다른 스레드가 그 사이 읽을 수 있으나 기동 중 한 번뿐이다. `gateway.types`의 캐시(`_connection_tokens`)에는 임시 표가 남는다. 이 캐시는 세션 격리 묶음 생성 같은 인증된 경로에서 읽히는데 그 경로는 닫혀 있다.
5. **modern 프로토콜 클라이언트.** `initialize`는 핸드셰이크 버전(2024-11-05~2025-11-25) 중에서 협상하고 요청한 버전이 아니면 2025-11-25로 답한다. 이 환경의 MCP SDK `Client`(무인증)는 `list_tools` 16개를 받고 `call_tool`은 `authentication_failed`로 거부됐다.
6. **응답 형식.** 직접 응답은 JSON(`application/json`)이다. 인증 연결의 응답은 SSE이다.

## 검수 재현 점검 (LIVE-P776)

`scripts/builder_review_check.py`: 설명 PASS 0건, 최상위본문 PASS 0건, 구조화본문 PASS 0건, 도구수 PASS 0건(16개), **OVERALL PASS**.

## 게이트 (보안검증과 같은 환경: `/home/box/gate-venv-t`, nonet3 LD_PRELOAD, `env -i`, `HOME=/tmp/h29`, 직렬, 코드 `4b216325`)

로그: `/tmp/r25-logs/sec/`

| 게이트 | 결과 |
| --- | --- |
| ci_gate `--skip-mutants` | OVERALL PASS. pytest **1976 pass / 0 fail / 22 skip**, roots 3/3(M9 match), gitleaks 0, P23 `2ede608b` match |
| mesh/tests | 200 passed, 5 xfailed |
| deploy/tests | 176 passed, 1 failed. 실패는 `test_live_p718_gateway_dependency_pins`(이 환경의 설치 버전, r23b·r24와 같음) |
| ci_attacks `--jobs 1 --check` | collected 1374, passed 1362, xfail_strict 12, xpass 0, check same |
| M9·M10 | 둘 다 핀과 일치 |
| 게이트 뒤 `git status` | 빈 출력 |

고정 환경 final4와 repro는 이번 라운드에서 돌리지 않았다(시간상 보안검증 환경 하나만).

## 안 B

체험 게이트웨이 안은 구현하지 않았다. 설계는 `handoff/r25-builder-connect-report.md`의 3절에 있다.

## 이월

F-18, F-20~F-22, F-24, P718(보안검증 환경), Docker 실제 빌드(박스에 docker 권한 없음).
