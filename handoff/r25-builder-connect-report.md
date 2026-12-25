> 진행: 08:40 KST 안 A 구현·게이트(보안검증 환경 PASS)·요청서 작성 완료. 다음: 보안검증 요청 전달, 릴리즈 1.0.6 제출은 사용자 확인 후.

# r25 빌더 연결 실패(1.0.5 반려) 대응

릴리즈 1.0.5(main 54a06373, 루트 Dockerfile, 포트 8765)가 "MCP Server에 연결하지 못해 도구를 호출할 수 없었다"는 사유로 반려됐다. 검수기가 시크릿과 인증 헤더 없이 컨테이너를 띄워 연결한다고 보고, 시크릿이 없을 때의 종료 여부와 무인증 `initialize`·`tools/list` 응답을 재현한다.

## 1. 재현

이미지 복사 트리(`scripts/image_tree_smoke.copy_image`)에서 Dockerfile ENV와 같은 환경(`DEMO_MODE=1`, `GATEWAY_SCENARIO=S1`, 포트, 호스트)으로 `python -m deploy.builder_app`을 실행했다. 점검기는 `scripts/builder_connect_probe.py`다. 대상은 main `54a06373`.

| 조건 | 결과 |
| --- | --- |
| `GATEWAY_CONNECTION_TOKEN` 없음 | 기동 중 종료(exit 1). `RuntimeError: GATEWAY_CONNECTION_TOKEN is required`(`gateway/demo.py require_startup_env`). 포트가 열리지 않아 연결이 안 된다. `DEMO_MODE`까지 없으면 `fixed demo mode requires DEMO_MODE=1`로 exit 1 |
| 토큰 있음, 인증 헤더 없음 | 기동한다. `initialize`·`notifications/initialized`·`tools/list`·`tools/call` 모두 401 `authentication_failed` |

두 경우 모두 검수기의 연결 시도가 도구 목록까지 닿지 못한다.

## 2. 안 A 구현

- 새 모듈 `deploy/discovery_gate.py`의 `DiscoveryGateway`가 유효한 Bearer 토큰이 없는 `/mcp` POST 중 `initialize`·`notifications/initialized`·`ping`·`tools/list`만 직접 응답한다. 세션 ID와 게이트웨이 상태를 만들지 않는다. 그 밖의 요청은 기존과 같은 401이다.
- `deploy/builder_app.py`: `GATEWAY_CONNECTION_TOKEN`이 비면 종료하지 않고 "토큰 표 없음" 상태로 뜬다. 게이트웨이 객체는 프로세스 안에서 만든 무작위 토큰으로 구성하고 환경변수는 구성 뒤 지운다. 이 상태에서 인증된 경로는 항상 닫혀 있다.
- 이미지 복사 목록 4개 파일에 새 모듈을 추가했다. 이미지 복사 트리에서 실제 기동해 확인했다.

재현과 같은 환경에서 안 A 결과(`scripts/builder_connect_probe.py`):

| 조건 | 기동 | initialize | notifications/initialized | tools/list | tools/call |
| --- | --- | --- | --- | --- | --- |
| 토큰 표 없음 | 뜬다 | 200 | 202 | 200(16개) | 401 |
| 토큰 있음, 헤더 없음 | 뜬다 | 200 | 202 | 200(16개) | 401 |

MCP SDK `Client`(무인증)는 `list_tools` 16개를 받고 `call_tool`은 `authentication_failed`로 거부됐다.

## 3. 안 B 설계 (구현하지 않음)

안 A에 더해, 토큰 없는 호출자에게 격리된 체험 게이트웨이를 주어 도구 호출까지 허용하는 안이다. 검수기가 `tools/call`을 호출해 응답을 평가할 수 있다는 점이 안 A와 다르다.

### 동작

1. `DiscoveryGateway.__call__`에서 인증되지 않은 `tools/call`을 401로 돌려보내는 대신 "체험 경로"로 보낸다. 체험 경로는 `BUILDER_TRIAL_MODE=1`일 때만 열린다(기본 0).
2. 체험 경로는 `Mcp-Session-Id`(서버가 `initialize`에서 발급) 단위로 `SessionResolver`와 같은 구조의 묶음을 만든다. 묶음은 `deploy/session_isolation.SessionBundle`을 재사용한다. 게이트웨이는 시나리오 S1의 시드 상태로 새로 만들고, 호출자 신원은 체험 전용 행위자 하나로 고정한다.
3. 도구 실행은 `adapters.mcp_tools.dispatch`를 그대로 쓴다. 체험 신원의 허용 범위는 정책으로 줄인다. 읽기 도구(`gw.calendar.read`, `gw.memory.read` 등)와 `gw.plan.propose`는 목 데이터로 응답한다. `gw.payment.create`·`gw.message.send`·`gw.browser.act` 같은 T2 도구는 항상 승인 대기(`pending_owner_approval`)로 보류하고 실행하지 않는다. mesh 메시징은 세션 노드 안에서만 오가고 밖으로 나가지 않는다.
4. 응답은 안 A·r24와 같은 `result_guard`를 거친다. 체험 응답에는 `trial: true` 표시를 넣는다.

### 바꿀 파일

| 파일 | 변경 |
| --- | --- |
| `deploy/discovery_gate.py` | 무인증 `tools/call`을 체험 경로로 위임하는 분기, 체험 세션 발급과 상한 |
| `deploy/trial_gateway.py` (새 파일) | 체험 묶음 생성, 체험 신원, T2 항상 보류 정책, 외부 발신 차단 |
| `deploy/session_isolation.py` | 체험 묶음의 상한과 유휴 만료를 일반 묶음과 분리하는 최소 변경 |
| `deploy/builder_app.py` | `BUILDER_TRIAL_MODE` 연결 |
| `Dockerfile`, `.dockerignore`(루트·deploy 4개) | 새 모듈 복사 목록 |
| `gateway/` | 가능하면 바꾸지 않는다. 체험 신원을 `REQUIRED_TOKEN_ACTORS`에 넣거나 `Gateway`가 신원 표 밖의 행위자를 받게 하는 변경이 필요하면 P23(`gateway/` 트리 `2ede608b`)이 바뀐다. 이를 피하려면 체험 신원을 기존 행위자(예: `owner-C`)의 임시 별칭으로 두고 정책을 `deploy/` 쪽에서 덧씌운다 |
| 시험 | 체험 경계 속성 시험(LIVE-P780대), `builder_review_check.py`에 체험 호출 점검 추가 |

### 위험 요소

| 위험 | 내용 | 완화 |
| --- | --- | --- |
| 자원 소진 | 무인증 호출자가 세션을 무제한으로 만든다. 기존 `BUILDER_SESSION_MAX`(32)는 프로세스 전체 하나라 체험 세션이 인증 세션을 밀어낸다(F-24와 같은 구조) | 체험 묶음 상한과 인증 묶음 상한을 따로 둔다. IP별이 아니라 전역 체험 상한(예: 8)과 짧은 유휴 만료(60초대), 요청 크기·속도 제한 |
| 신원 혼동 | 체험 호출이 기존 주인(owner-A 등)의 상태를 읽거나 쓴다 | 체험 묶음은 시드에서 새로 만든 별도 게이트웨이이고 영속 저장소·감사 경로를 공유하지 않는다. 기본 격리(`BUILDER_SESSION_ISOLATION=1`)가 꺼진 구성에서는 체험을 열지 않는다 |
| 정보 노출 | 체험 응답이 실제 시드·서명키·감사 루트를 드러낸다 | 목 데이터만 쓰고 `record_hash`·`intent_sig`는 체험 전용 키로 서명한다. 응답에 `trial: true` |
| 외부 발신 | T2가 실제 결제·발신으로 이어진다 | T2는 항상 보류. 체험 게이트웨이에는 외부 도구 등록(`external_tools`)을 주지 않고 mesh는 세션 노드 안에서만 동작 |
| 인증 약화 | 체험 경로가 인증된 경로의 우회로가 된다 | 체험 경로는 유효한 토큰이 붙은 요청에서는 열리지 않고 기존 경로를 쓴다. "토큰 표 없음" 표시와 `BUILDER_TRIAL_MODE`가 모두 켜졌을 때만 체험이 열리는 안도 가능하다 |
| 검수 평가 | 체험 응답의 `pending_owner_approval` 등이 검수기에 오류로 읽힌다 | 응답 요약에 "체험 세션, 외부 발신 없음"을 고정 문구로 넣는다 |
| 감사 일관성 | 체험 호출이 감사 루트(M9·M10)를 바꾼다 | 체험 묶음은 감사 로그에 쓰지 않거나 별도 파일에 쓴다. 고정 시나리오 루트는 영향을 받지 않아야 한다 |

### 일정과 판단

구현은 새 모듈 하나, 기존 모듈 세 곳의 작은 변경, 시험 약 5건이다. 보안 판정이 필요한 새 경계(무인증 상태 생성)가 생기므로 안 A의 요청서와 별도로 감사 라운드가 하나 더 필요하다. 마감까지 시간을 보면 안 A를 먼저 제출하고, 안 A가 같은 사유로 다시 반려되면 안 B를 추진하는 순서가 안전하다.

## 4. 시험과 게이트

- LIVE-P777(토큰 표 없음 기동과 fail closed), P778(토큰 표 있을 때 무인증 탐색, 목록 동일), P779(없음 표시가 유효 토큰도 거부): `deploy/tests/test_discovery_gate.py` 3건 통과.
- `scripts/builder_review_check.py`: OVERALL PASS(설명·최상위본문·구조화본문·도구수 모두 0건, 도구 16개).
- 보안검증 환경 직렬 게이트(코드 `4b216325`): ci_gate 1976/0/22 PASS, mesh 200 pass / 5 xfail, deploy 176 pass / 1 fail(P718 환경), ci_attacks 1374 수집 / 1362 pass / xfail_strict 12 / check same, M9·M10 일치, P23 `2ede608b` 불변.
- 영향받은 기존 시험: `scripts/mcp_conformance_check.py`의 `auth_401`이 무인증 `initialize`에 401을 기대했다. `tools/call` 기준으로 바꿨다. `gateway/tests/test_mcp_conformance_check.py`와 `test_builder_mcp_smoke.py`는 그대로 통과한다.

## 5. 요청서

`handoff/security-request-r25.md`. 보안검증에는 보내지 않았다.
