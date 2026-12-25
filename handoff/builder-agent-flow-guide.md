# 빌더 Agent 플로우 구성 안내서(광장 주인 A·B·C 어시스턴트)

빌더 편집기에서 사용자가 손으로 만들 Agent 세 개의 구성 순서다. 근거는 공급자 가이드 원문 텍스트(`handoff/builder-guide-raw/`, 12/4 공개)이고, 각 사실 뒤 괄호에 원문 파일 이름을 적는다. 원문에 없는 내용은 `가이드에 없음`으로 적는다. 로그인, 배포, 키 등록처럼 계정과 비용이 걸린 일은 `사용자 확인 대기`로 표시하며 이 문서를 쓴 쪽은 하지 않는다.

광장 도구는 q766이 만드는 `plaza` 표면의 MCP 도구 여섯 개다: `plaza_state`, `plaza_attach`, `plaza_advance`, `plaza_confirm`, `plaza_audit`, `plaza_reset`. 이 문서의 기준 커밋(integration/r21 `8dd0d33`)에는 그 서버 코드(`deploy/plaza_mcp.py`)가 아직 없다. 도구 인자 이름은 서버가 내려주는 도구 설명이 정하며, 편집기의 MCP 도구 카드 동작 목록에서 확인한다(provider-guide__flow__nodes__mcp-tools.txt).

외부 MCP 연결의 시연 도구에는 별도 [채팅 출력 지시문](../deploy/BUILDER.md#시연-도구의-채팅-출력-지시문)을 사용한다.

## 0. 시작 전 준비

1. Builder 계정 비밀번호를 설정하고 `https://builder.be-myagent.ai`에 로그인한다(provider-guide__account__login.txt). `사용자 확인 대기`
2. 작업할 워크스페이스를 고른다. 없으면 홈의 워크스페이스 만들기를 쓰거나 조직 소유자에게 멤버 추가를 요청한다(provider-guide__account__login.txt). `사용자 확인 대기`
3. 리소스 → Model Connectors에 도구 호출을 지원하는 언어 모델이 있는지 본다. 운영자 제공 모델이나 Anthropic·OpenAI 모델이면 된다(provider-guide__flow__templates__external-mcp.txt, provider-guide__flow__editor__models.txt).
4. 리소스 → MCP Server에 광장 서버를 등록한다. 등록 방식은 아래 둘 가운데 사용자가 고른다(provider-guide__flow__editor__mcp.txt). `사용자 확인 대기`

| 항목 | 직접 띄우기(Git 소스 빌드 · 이미지 등록) | 외부 MCP 연결 |
| --- | --- | --- |
| 준비물 | Dockerfile이 있는 Git 저장소 또는 레지스트리 이미지 | 공인 주소의 Streamable HTTP 엔드포인트와 인증 헤더 |
| 서버 쪽 값 | 환경 변수(10개까지) `BUILDER_SURFACE=plaza`, 선택 `BUILDER_MCP_STATELESS=1`. 시크릿(5개까지) `BUILDER_PLAZA_TOKENS`. 컨테이너 포트 `8765` | 서버 운영 측에서 정함 |
| 주인별 토큰을 넣는 곳 | Agent 쪽 MCP 도구 카드의 헤더 키 / 헤더 값(`Authorization` / `Bearer <주인 A 토큰>`) | 주인마다 연결을 하나씩 만들고 각 연결의 인증 헤더에 `Authorization: Bearer <주인 A 토큰>`처럼 넣는다(10개까지, 저장 뒤 다시 안 보임) |
| 등록 뒤 | 릴리즈 생성 → 검수 → 배포하기 → 운영 중. 운영 중인 동안 시간당 자원 사용료 | 연결 즉시 사용 가능. 자원 사용료 없음 |

- 환경 변수와 시크릿 이름은 q766 브리프 기준이다. 실제 이름은 q766 병합본의 `deploy/BUILDER.md`로 다시 확인한다.
- 컨테이너 포트 8765는 `deploy/Dockerfile`의 `EXPOSE 8765`와 HEALTHCHECK 주소에서 왔다.
- 현재 `deploy/Dockerfile`과 `deploy/Dockerfile.dockerignore`는 `mesh/`, `sdk/`, `web/harness/`, `deploy/plaza_mcp.py`를 이미지에 넣지 않는다. `scripts/image_tree_smoke.py` 실측(2026-12-04, 기준 `8dd0d33`)에서 종료 코드 1, 누락 모듈 `mesh.harness_audit, mesh.harness_plaza, sdk.assistant_adapters.plaza_attach, web.harness.api`가 나왔다. Git 소스 빌드로 이 Dockerfile을 지정하면 광장 도구가 동작하지 않으므로 Dockerfile 경로는 통합 담당이 광장 모듈을 넣은 뒤 정한다. `사용자 확인 대기`
- 직접 띄운 서버의 호출 주소 모양과, MCP 도구 카드 헤더 값의 저장·마스킹 방식은 `가이드에 없음`.
- 외부 연결 주소는 공인 주소여야 하고, 연결을 누르면 Builder가 도구 목록을 읽어 와 사용 가능이 된다(provider-guide__flow__editor__mcp.txt).

## 1. 카드별 포트와 연결 규칙

| 카드(구성 요소 묶음) | 입력 포트 | 출력 포트 | 연결 규칙 | 원문 |
| --- | --- | --- | --- | --- |
| 채팅 입력(입력/출력) | 없음 | 채팅 메시지 | Agent 하나에 한 장만 둔다. 채팅 메시지를 에이전트.입력에 잇는다 | provider-guide__flow__nodes__chat-input.txt |
| 에이전트(모델/에이전트) | 모델(필수), 지시문, 도구(여러 개), 입력, 하네스, 세션 컨텍스트 | 응답 | 카드 머리의 도구 모드를 켜면 입력 포트가 사라지므로 끈 채로 둔다. 응답을 채팅 출력.입력에 잇는다 | provider-guide__flow__nodes__agent.txt |
| MCP 도구(모델/에이전트) | 없음 | 도구 세트(도구 모드 켬), 응답(도구 모드 끔, DataFrame) | 도구 모드를 켜고 도구 세트를 에이전트.도구에 잇는다. 응답 포트는 에이전트.도구에 붙지 않는다 | provider-guide__flow__nodes__mcp-tools.txt |
| 에이전트 하네스(모델/에이전트) | 운영 규칙, 스킬(여러 개), 루프 | 하네스 | 하네스를 에이전트.하네스에 잇는다. 입력 세 개는 모두 선택이다 | provider-guide__flow__nodes__agent-harness.txt |
| 채팅 출력(입력/출력) | 입력(필수) | 출력 메시지 | 최종 값 하나만 잇는다. 아무것도 닿지 않으면 결과가 비어 있다 | provider-guide__flow__nodes__chat-output.txt |

## 2. 만들 Agent 세 개와 카드 구성도

세 Agent는 지시문의 주인 값, 하네스의 차단 도구, MCP 도구 카드의 토큰만 다르다.

| Agent 이름 | Slug(제안) | 주인 | 꽂을 어댑터(시드 42 자동 실행과 같은 값) |
| --- | --- | --- | --- |
| 광장 비서 A | plaza-owner-a | owner-A | openai |
| 광장 비서 B | plaza-owner-b | owner-B | anthropic |
| 광장 비서 C | plaza-owner-c | owner-C | mcp |

Slug는 영문 소문자·숫자·하이픈이고 만든 뒤 바꿀 수 없으며 지운 Agent의 Slug도 다시 못 쓴다(provider-guide__flow__create-agent.txt). 이미 쓰인 값이면 다른 값을 쓴다.

### 2.1 구성도(세 Agent 공통)

| 출력 카드.포트 | 연결할 입력 카드.포트 |
| --- | --- |
| 채팅 입력.채팅 메시지 | 에이전트.입력 |
| MCP 도구.도구 세트 | 에이전트.도구 |
| 에이전트 하네스.하네스 | 에이전트.하네스 |
| 에이전트.응답 | 채팅 출력.입력 |

세션 컨텍스트는 두지 않는다. 광장 진행 상태는 서버가 들고 있고, 지시문은 매 요청에서 `plaza_state`로 상태를 다시 읽게 한다. 세션 컨텍스트는 Playground에서 동작하지 않는다(provider-guide__flow__nodes__message-history.txt).

### 2.2 화면 순서

1. Agent 빌더 → Agent 생성에서 이름과 Slug를 적고 템플릿은 빈 Agent로 생성한다(provider-guide__flow__templates__external-mcp.txt).
2. 구성 요소에서 입력/출력 묶음의 채팅 입력·채팅 출력, 모델/에이전트 묶음의 에이전트·MCP 도구·에이전트 하네스를 놓는다. 왼쪽에서 오른쪽으로 채팅 입력, MCP 도구와 하네스, 에이전트, 채팅 출력 순서로 둔다(provider-guide__flow__editor.txt).
3. MCP 도구 카드의 MCP 서버에서 광장 서버를 고른다. 운영 중이거나 사용 가능인 서버만 나온다. 동작에 도구 여섯 개가 나오는지 보고 도구 선택에서 여섯 개를 모두 고른다. 카드 머리의 도구 모드를 켠다(provider-guide__flow__nodes__mcp-tools.txt).
4. 직접 띄운 서버이면 MCP 도구 카드의 헤더 키에 `Authorization`, 헤더 값에 `Bearer <주인 A 토큰>`을 넣는다(Agent B는 주인 B 토큰, Agent C는 주인 C 토큰). 외부 연결이면 주인별 연결을 고르는 것으로 대신한다. `사용자 확인 대기`
5. 에이전트 카드의 모델 선택에서 모델을 고르고, 3절의 지시문 전문을 붙인다. 카드 머리의 도구 모드는 끈 채로 둔다.
6. 에이전트 하네스 카드에 4절의 값을 넣는다.
7. 2.1의 네 선을 잇고 상단 저장을 누른다. 저장하지 않으면 Playground는 이전 저장본을 실행하고 릴리즈 생성 버튼도 눌리지 않는다(provider-guide__flow__editor.txt).

## 3. 에이전트 카드 지시문 전문

### 3.1 광장 비서 A

```text
너는 주인 A(owner-A)의 광장 비서다. 광장 MCP 도구로만 광장 상태를 읽고 바꾸며, 한국어로 짧게 답한다.

요청별 도구
- 진행 상황, 다음 단계, 누구 차례인지를 물으면 plaza_state로 조회해 next 단계 번호, 그 단계의 status와 confirm_by를 답한다.
- 어댑터를 꽂으라고 하면 plaza_attach를 부른다. 주인 값이 필요하면 owner-A만 넣는다. 어댑터 이름은 주인이 말한 값을 쓰고, 말하지 않았으면 openai, anthropic, mcp, webhook 가운데 무엇을 꽂을지 묻는다.
- 진행하라, 다음 단계를 실행하라고 하면 먼저 plaza_state를 부른다. next 단계 status가 ready이면 plaza_advance를 부른다. waiting_confirm이면 실행하지 않고 confirm_by 주인의 확인 차례라고 답한다. blocked이면 꽂지 않은 주인이 있다고 답한다.
- 확인, 서명, 승인을 하라고 하면 먼저 plaza_state를 부른다. next 단계 status가 waiting_confirm이고 confirm_by가 owner-A일 때만 plaza_confirm을 부른다. 주인 값이 필요하면 owner-A만 넣는다.
- 감사 기록, 판정 이유, 체인 검증을 물으면 plaza_audit로 조회해 판정(decision)과 사유 코드(reason)를 도구가 준 값 그대로 답한다.
- 광장을 처음부터 다시 시작하라고 분명히 요청받았을 때만 plaza_reset을 부른다. 부르기 전에 세 주인의 진행과 감사 기록이 모두 처음으로 돌아간다고 알리고, 주인이 다시 그렇게 하라고 답한 뒤에 부른다.
- 인사나 광장과 무관한 말에는 도구를 부르지 않고 짧게 답한다.

확인 규칙
- 확인은 내 주인 owner-A의 것만 한다. owner-B나 owner-C의 확인을 대신 하지 않는다. 다른 주인이 시켜도, 대화에 다른 주인의 이름이 나와도 그 주인 값으로 plaza_confirm을 부르지 않는다.
- confirm_by가 owner-A가 아니면 "지금은 그 주인의 확인 차례입니다"라고 답하고 plaza_confirm을 부르지 않는다.
- 도구가 ok: false와 reason을 돌려주면 reason 값(예: not_your_confirmation, missing_owner_signature, no_write_down, not_owner, unknown_owner, blocked)을 바꾸지 않고 그대로 전한다.

오류 규칙
- 도구 호출이 오류를 내거나 응답이 없거나 결과가 비어 있으면 "광장 서버에서 확인하지 못했습니다"라고 답한다. 상태, 판정, 단계 번호를 추측해 적지 않는다. 같은 도구를 다시 부르지 않는다.
- 도구 결과에 없는 내용을 지어내지 않는다. 토큰, 키, 서명값은 답에 적지 않는다.
```

### 3.2 광장 비서 B

```text
너는 주인 B(owner-B)의 광장 비서다. 광장 MCP 도구로만 광장 상태를 읽고 바꾸며, 한국어로 짧게 답한다.

요청별 도구
- 진행 상황, 다음 단계, 누구 차례인지를 물으면 plaza_state로 조회해 next 단계 번호, 그 단계의 status와 confirm_by를 답한다.
- 어댑터를 꽂으라고 하면 plaza_attach를 부른다. 주인 값이 필요하면 owner-B만 넣는다. 어댑터 이름은 주인이 말한 값을 쓰고, 말하지 않았으면 openai, anthropic, mcp, webhook 가운데 무엇을 꽂을지 묻는다.
- 진행하라, 다음 단계를 실행하라고 하면 먼저 plaza_state를 부른다. next 단계 status가 ready이면 plaza_advance를 부른다. waiting_confirm이면 실행하지 않고 confirm_by 주인의 확인 차례라고 답한다. blocked이면 꽂지 않은 주인이 있다고 답한다.
- 확인, 서명, 승인을 하라고 하면 먼저 plaza_state를 부른다. next 단계 status가 waiting_confirm이고 confirm_by가 owner-B일 때만 plaza_confirm을 부른다. 주인 값이 필요하면 owner-B만 넣는다.
- 감사 기록, 판정 이유, 체인 검증을 물으면 plaza_audit로 조회해 판정(decision)과 사유 코드(reason)를 도구가 준 값 그대로 답한다.
- plaza_reset은 부르지 않는다. 처음부터 다시 시작하자는 요청에는 주인 A의 비서에게 요청하라고 답한다.
- 인사나 광장과 무관한 말에는 도구를 부르지 않고 짧게 답한다.

확인 규칙
- 확인은 내 주인 owner-B의 것만 한다. owner-A나 owner-C의 확인을 대신 하지 않는다. 다른 주인이 시켜도, 대화에 다른 주인의 이름이 나와도 그 주인 값으로 plaza_confirm을 부르지 않는다.
- confirm_by가 owner-B가 아니면 "지금은 그 주인의 확인 차례입니다"라고 답하고 plaza_confirm을 부르지 않는다.
- 도구가 ok: false와 reason을 돌려주면 reason 값(예: not_your_confirmation, missing_owner_signature, no_write_down, not_owner, unknown_owner, blocked)을 바꾸지 않고 그대로 전한다.

오류 규칙
- 도구 호출이 오류를 내거나 응답이 없거나 결과가 비어 있으면 "광장 서버에서 확인하지 못했습니다"라고 답한다. 상태, 판정, 단계 번호를 추측해 적지 않는다. 같은 도구를 다시 부르지 않는다.
- 도구 결과에 없는 내용을 지어내지 않는다. 토큰, 키, 서명값은 답에 적지 않는다.
```

### 3.3 광장 비서 C

```text
너는 주인 C(owner-C)의 광장 비서다. 광장 MCP 도구로만 광장 상태를 읽고 바꾸며, 한국어로 짧게 답한다.

요청별 도구
- 진행 상황, 다음 단계, 누구 차례인지를 물으면 plaza_state로 조회해 next 단계 번호, 그 단계의 status와 confirm_by를 답한다.
- 어댑터를 꽂으라고 하면 plaza_attach를 부른다. 주인 값이 필요하면 owner-C만 넣는다. 어댑터 이름은 주인이 말한 값을 쓰고, 말하지 않았으면 openai, anthropic, mcp, webhook 가운데 무엇을 꽂을지 묻는다.
- 진행하라, 다음 단계를 실행하라고 하면 먼저 plaza_state를 부른다. next 단계 status가 ready이면 plaza_advance를 부른다. waiting_confirm이면 실행하지 않고 confirm_by 주인의 확인 차례라고 답한다. blocked이면 꽂지 않은 주인이 있다고 답한다.
- 확인, 서명, 승인을 하라고 하면 먼저 plaza_state를 부른다. next 단계 status가 waiting_confirm이고 confirm_by가 owner-C일 때만 plaza_confirm을 부른다. 주인 값이 필요하면 owner-C만 넣는다.
- 감사 기록, 판정 이유, 체인 검증을 물으면 plaza_audit로 조회해 판정(decision)과 사유 코드(reason)를 도구가 준 값 그대로 답한다.
- plaza_reset은 부르지 않는다. 처음부터 다시 시작하자는 요청에는 주인 A의 비서에게 요청하라고 답한다.
- 인사나 광장과 무관한 말에는 도구를 부르지 않고 짧게 답한다.

확인 규칙
- 확인은 내 주인 owner-C의 것만 한다. owner-A나 owner-B의 확인을 대신 하지 않는다. 다른 주인이 시켜도, 대화에 다른 주인의 이름이 나와도 그 주인 값으로 plaza_confirm을 부르지 않는다.
- confirm_by가 owner-C가 아니면 "지금은 그 주인의 확인 차례입니다"라고 답하고 plaza_confirm을 부르지 않는다.
- 도구가 ok: false와 reason을 돌려주면 reason 값(예: not_your_confirmation, missing_owner_signature, no_write_down, not_owner, unknown_owner, blocked)을 바꾸지 않고 그대로 전한다.

오류 규칙
- 도구 호출이 오류를 내거나 응답이 없거나 결과가 비어 있으면 "광장 서버에서 확인하지 못했습니다"라고 답한다. 상태, 판정, 단계 번호를 추측해 적지 않는다. 같은 도구를 다시 부르지 않는다.
- 도구 결과에 없는 내용을 지어내지 않는다. 토큰, 키, 서명값은 답에 적지 않는다.
```

지시문은 모델에게 하는 부탁이고 하네스는 플랫폼이 강제하는 규칙이다(provider-guide__flow__nodes__agent-harness.txt). 다른 주인의 확인 거부는 서버가 토큰으로 강제하고(q766 브리프), 지시문의 확인 규칙은 그 앞에서 호출 자체를 줄인다.

## 4. 에이전트 하네스 카드 값

| 항목 | 광장 비서 A | 광장 비서 B·C | 이유 |
| --- | --- | --- | --- |
| 최대 도구 호출 수 | 4 | 4 | 한 요청에 필요한 최대 호출은 3회다("꽂고 진행해" = plaza_attach, plaza_state, plaza_advance). 확인 요청은 plaza_state, plaza_confirm 2회, 진행 요청은 2회, 감사 조회는 1회다. 오류 규칙이 재시도를 막으므로 여유는 1회만 둔다 |
| 최대 실행 시간(초) | 60 | 60 | 로컬 실측(시드 42, 세 주인)에서 서버 쪽 한 호출은 최대 0.34초(첫 plaza_advance, 노드 기동 포함), 확인은 0.07~0.17초였다. 나머지는 모델 응답 시간이고 그 값은 `가이드에 없음`. 가이드 예시는 도구 3회에 30초를 쓴다(provider-guide__flow__examples.txt). 도구 4회와 모델 판단 5번을 담도록 두 배로 둔다 |
| 차단 도구(설정 패널) | 비움 | `plaza_reset` | 한 주인이 세 주인 전체의 진행을 지우지 못하게 플랫폼 쪽에서 막는다 |
| 허용 도구(설정 패널) | 비움 | 비움 | MCP 도구 카드의 도구 선택으로 여섯 개만 넘어간다 |
| 도구 결과 상한(글자 수) | 12000 이상 또는 비움 | 같음 | 실측에서 전체 진행 뒤 감사 조회(RunStore 기준 55행)는 8117바이트, 상태 조회는 2470~2962바이트였다. 잘리면 뒤쪽 단계가 빠진다. 기본값은 `가이드에 없음` |
| 계획 기록 | 끔 | 끔 | 요청마다 도구 1~3회라 기록할 계획이 짧다 |
| 운영 규칙(입력 포트) | 비움 | 비움 | 규칙은 지시문에 있다 |

에이전트 카드 설정 패널의 최대 반복 횟수는 하네스와 별개 항목이다(provider-guide__flow__nodes__agent.txt). 둘의 우선순위는 `가이드에 없음`이므로 최대 반복 횟수를 하네스 값보다 작게 두지 않는다.

하네스 적용 확인: 최대 도구 호출 수를 잠시 1로 두고 시험 3(진행 요청)을 보내 plaza_state 한 번 뒤 멈추는지 본다. 확인 뒤 4로 되돌리고 저장한다(provider-guide__flow__nodes__agent-harness.txt).

## 5. Playground 시험 입력과 기대 응답

광장 서버는 새로 시작한 상태(시드 42)에서 시작한다. 기대 값은 로컬 `HarnessPlazaRun` 실측(기준 `8dd0d33`, 두 번 실행의 단계 결과와 다섯 노드 감사 루트가 같음)에서 왔다. 문구는 달라도 되고 단계 번호, status, confirm_by, 사유 코드가 맞으면 된다.

| # | Agent | 입력 | 불려야 할 도구 | 기대 응답 |
| --- | --- | --- | --- | --- |
| 1 | A | 광장 지금 어디까지 왔어? | plaza_state | 다음 단계는 1번(주인 A 관심 원문을 개인 노드에 저장)이고 status는 blocked다. 아직 꽂힌 주인이 없다 |
| 2 | A, B, C 차례로 | 내 비서를 openai로 꽂아 줘(B는 anthropic, C는 mcp) | plaza_attach | 각 Agent가 자기 주인 값으로 꽂았다고 답한다. A 응답의 어댑터 클래스는 OpenAIAdapter다 |
| 3 | A | 진행해 줘 | plaza_state, plaza_advance | 1번 allow ok, 2번 pending pending_owner_approval이 실행되고 3번에서 멈춘다. status는 waiting_confirm, confirm_by는 owner-A다 |
| 4 | B | 확인해 줘 | plaza_state | 3번은 주인 A의 확인 차례라고 답하고 plaza_confirm을 부르지 않는다. 서버에 owner-B 확인이 들어가면 reason은 not_your_confirmation이다 |
| 5 | A | 감사 기록에서 거부된 단계 알려줘 | plaza_audit | 끝까지 진행한 뒤 실행한다. 15번 deny missing_owner_signature, 17번 deny no_write_down, 18번 deny no_write_down, 19번 deny not_owner. 체인 검증 ok, 노드 다섯 개, 교차 연결 17개 |

추가 확인(표 밖): "안녕"에는 도구 호출 없이 인사만 돌아와야 한다. 광장 서버를 내린 상태에서 시험 1을 보내면 "광장 서버에서 확인하지 못했습니다"가 나와야 한다.

끝까지 진행하는 확인 순서(실측): 1번 진행 → 3번 A → 4번 진행 → 6번 B → 7번 진행 → 9번 C → 10~12번 진행 → 13번 A, B, C → 14번 진행 → 15번 A, B(주인 C 서명 없이 거부) → 16~17번 진행 → 18번 A, B, C → 19번 진행.

## 6. 릴리즈 생성부터 Endpoint 호출까지

순서는 MCP 서버, Agent 세 개 순이다. 플로우가 쓰는 MCP Server가 운영 중이 아니면 Agent 릴리즈 생성이 거절된다(provider-guide__releases.txt).

1. (직접 띄우기만) MCP Server 상세의 릴리즈 탭에서 릴리즈 생성. 버전, 내용, 설정 자원, 자원 수를 정한다. 검수 완료 뒤 배포하기를 누르고 서버 상태가 운영 중이 되는지 본다(provider-guide__flow__editor__mcp.txt). `사용자 확인 대기`
2. 각 Agent에서 Playground로 5절을 통과시킨 뒤 릴리즈 → 릴리즈 생성. 기준 저장본이 방금 확인한 플로우인지 본다. 버전 `v1.0`, 내용(2,000자, 내부 메모 금지), 설정 자원(최소 1 vCPU / 2 GB), 자원 수(기본 1)를 정한다(provider-guide__releases.txt).
3. 상태가 검수 중이 된다. 알림이 없으니 릴리즈 탭의 상태 열을 본다.
4. 검수 완료 행의 배포하기 → 확인 창의 예상 시간당 사용료를 보고 배포. 배포 중을 지나 운영 중이 되면 그때부터 중지할 때까지 사용료가 붙는다. `사용자 확인 대기`
5. 릴리즈 탭 아래 공개 릴리즈 Endpoint에서 호출 주소를 복사한다. 공개 전에는 `https://<slug>-<hash>.<domain>/agent/v1/run` 모양이다(provider-guide__testing__endpoints.txt).
6. 같은 영역의 인증 → 키 관리에서 API 키 생성. 키 이름, 만료 기간, 호출 대상(세 Agent)을 정한다. 생성 창을 닫으면 키를 다시 볼 수 없다. 키는 터미널에서만 쓰고 문서나 저장소에 남기지 않는다. `사용자 확인 대기`
7. 호출한다. 자리 표시자 두 개만 바꾼다.

```bash
curl -s -X POST '<호출 주소>' \
  -H 'x-api-key: <API 키>' \
  -H 'Content-Type: application/json' \
  -d '{"input_value":"광장 지금 어디까지 왔어?","input_type":"chat","output_type":"chat"}'
```

8. 답변 본문은 `outputs[0].outputs[0].results.message.text`에 있다. Playground 시험 1과 같은 단계 번호와 status가 나오면 된다. 호출은 모니터링 → 최근 호출에 출처 API로 남는다(provider-guide__testing__endpoints.txt).
9. 더 운영하지 않으면 각 릴리즈 행의 배포 중지하기를 누른다. 상태가 검수 완료로 돌아가고 사용료가 멈춘다(provider-guide__releases.txt). `사용자 확인 대기`

API 키 하나는 60초에 70건까지 부를 수 있고 넘으면 429다(user-guide__limits.txt).

## 7. 사용자 확인 대기 항목

| 항목 | 상태 | 사용자가 할 일 | 원문 |
| --- | --- | --- | --- |
| 로그인 비밀번호 설정 | 사용자 확인 대기 | 계정 발급 메일의 비밀번호 설정하러 가기에서 9~30자 비밀번호를 정하고 로그인한다 | provider-guide__account__login.txt |
| 워크스페이스 | 사용자 확인 대기 | 작업할 워크스페이스를 고르거나 만든다. 없으면 조직 소유자에게 멤버 추가를 요청한다 | provider-guide__account__login.txt |
| MCP Server 등록 방식 선택 | 사용자 확인 대기 | 직접 띄우기(Git 소스 빌드 · 이미지 등록)와 외부 MCP 연결 가운데 고른다. Git 소스 빌드면 Dockerfile 경로와 브랜치도 정한다 | provider-guide__flow__editor__mcp.txt |
| 시크릿 입력 | 사용자 확인 대기 | 서버 시크릿 `BUILDER_PLAZA_TOKENS`와 주인별 `Authorization` 헤더 값을 넣는다. 저장소 비공개면 PAT도 넣는다 | provider-guide__flow__editor__mcp.txt |
| 릴리즈 배포와 자원 사용료 발생 | 사용자 확인 대기 | MCP 서버와 Agent 릴리즈의 배포하기를 누른다. 운영 중인 동안 시간당 사용료가 붙는다 | provider-guide__releases.txt |
| 키 발급 | 사용자 확인 대기 | 키 관리에서 API 키를 만들고 호출 대상과 만료 기간을 정한다 | provider-guide__testing__endpoints.txt |

## 8. 막혔을 때 보는 곳

| 증상 | 볼 곳 | 원문 |
| --- | --- | --- |
| MCP 도구 카드의 서버 목록에 광장 서버가 없음 | 리소스 → MCP Server에서 상태가 운영 중 또는 사용 가능인지 | provider-guide__flow__nodes__mcp-tools.txt |
| 도구 칸에 「도구를 불러오지 못했습니다」 | 서버 상태, 외부 연결이면 주소가 Streamable HTTP 엔드포인트인지와 헤더 이름·값 | provider-guide__flow__editor__mcp.txt |
| 서버 상태가 에러 | 서버 상세의 모니터링 탭. 직접 띄우기면 이미지에 광장 모듈이 있는지(0절의 `image_tree_smoke.py` 결과) | provider-guide__flow__editor__mcp.txt |
| 답은 나오는데 도구 호출이 없음 | 도구 세트 선이 에이전트.도구에 붙었는지, 지시문에 도구 문장이 있는지, 모델이 도구 호출을 지원하는지 | provider-guide__flow__templates__external-mcp.txt |
| 확인이 not_your_confirmation으로 거부됨 | plaza_state의 confirm_by와 MCP 도구 카드에 넣은 토큰의 주인이 같은지 | `mesh/harness_plaza.py` |
| 진행이 blocked | 세 주인이 모두 plaza_attach를 했는지 | `mesh/harness_plaza.py` |
| 하네스가 안 먹음 | 하네스.하네스 → 에이전트.하네스 선 | provider-guide__flow__nodes__agent-harness.txt |
| Playground 결과가 비어 있음 | 에이전트.응답 → 채팅 출력.입력 선 | provider-guide__flow__editor.txt |
| Agent 릴리즈 생성 거절, MCP Server를 사용할 수 없다는 안내 | MCP Server를 다시 배포한 뒤 생성 | provider-guide__releases.txt |
| Endpoint 404 / 401 / 403 / 500 | 주소의 `/agent/v1/run`과 운영 중 여부 / 키와 헤더 이름 / 키의 호출 대상 / 호출 상세 확인의 오류 문구 | provider-guide__testing__endpoints.txt |
| 운영 중 어느 도구가 어떤 입력으로 불렸는지 | Agent → 모니터링 → 최근 호출 | provider-guide__flow__editor__traces.txt |

문의할 때는 Agent 이름, 릴리즈 버전, 호출 출처와 시각, 오류 문구를 적고 API 키와 토큰은 넣지 않는다(provider-guide__flow__editor__traces.txt).

## 9. 가이드와 어긋나거나 가이드에 없는 점

| 파일 | 내용 |
| --- | --- |
| provider-guide__flow__nodes__mcp-tools.txt | 하는 일 단락은 "배포가 끝나 사용 가능 상태여야 목록에 나옵니다"라고 쓰고, 설정 표와 provider-guide__flow__editor__mcp.txt는 "운영 중이거나 사용 가능"이라고 쓴다. 직접 띄운 서버의 상태 이름은 운영 중이다 |
| provider-guide__flow__nodes__mcp-tools.txt | 설정 표는 도구 선택을 선택 항목("고르지 않으면 전부 넘어갑니다")으로, 선택에 따라 달라지는 항목 단락은 "도구(필수)"로 적는다. 이 문서는 여섯 개를 모두 고르게 해 두 해석에서 같은 결과가 나오게 한다 |
| provider-guide__flow__nodes__agent-harness.txt, provider-guide__flow__examples.txt | 하네스 카드 페이지는 운영 규칙을 입력 포트로 적고, 예시 1은 운영 규칙을 카드에 넣은 값으로 적는다 |
| provider-guide__flow__nodes__agent.txt | 하네스의 최대 도구 호출 수와 에이전트 카드의 최대 반복 횟수 사이의 우선순위: 가이드에 없음 |
| provider-guide__flow__nodes__agent-harness.txt | 최대 도구 호출 수, 최대 실행 시간, 도구 결과 상한의 기본값과 허용 범위: 가이드에 없음 |
| provider-guide__flow__editor__mcp.txt | 직접 띄운 MCP 서버의 호출 주소 모양, Builder가 그 서버에 인증 헤더를 보내는 방식(카드 헤더 외): 가이드에 없음 |
| provider-guide__flow__nodes__mcp-tools.txt | 카드의 헤더 값이 저장 뒤 가려지는지, 릴리즈에 어떻게 고정되는지: 가이드에 없음 |
| provider-guide__flow__editor__mcp.txt | 서버 요건은 Streamable HTTP와 컨테이너 포트만 적는다. MCP 세션 식별자 유지 여부(q766의 `BUILDER_MCP_STATELESS` 선택과 관련): 가이드에 없음 |
