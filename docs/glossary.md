# 용어집

2026 비 마이 에이전트 공모전 출품작 ‘범용 AI 게이트웨이’를 처음 읽는 사람을 위한 용어 설명이다. 정의의 근거는 2026-12-02(수) 04:19(Asia/Seoul, UTC+9) 기준 정본 저장소 https://github.com/Kairose-master/kakao-ai-gateway (비공개) main 커밋 `c670abbee10912879162b38c4f51d9dc7233e03e`와, 같은 커밋의 `plan.md`(18절까지) 및 `gateway/` 코드다. 프로젝트 고유 의미가 불명확한 부분은 `TODO(확인 필요)`로 표시한다. 비밀값, 토큰 값, 기밀 원문은 넣지 않는다.

관련 문서: [README 초안](README.md), [실행 계획](../plan.md), [코어 계약](../gateway/docs/contract.md), [연결 정보 초안](../gateway/docs/connection-info-draft.md), [심사위원 실행 안내서](../gateway/docs/judge-runbook.md), [범용 경로](../gateway/docs/live-flow.md)

용어는 주제별로 모았다. README를 먼저 읽고, 처음 본 말은 여기서 찾으면 된다.

## 제품과 역할

### 범용 AI 게이트웨이

어떤 비서형 AI든 위에 꽂아 쓰는 단일 출입구다. 기억의 읽기·쓰기와 모든 외부 행동(브라우저, 메시지, 결제, 캘린더, API)은 이 게이트웨이만 통과한다. 이 출품작의 이름이다. 기준 아키텍처 문서의 제목은 ‘유니버설 AI 게이트웨이’로 되어 있다.

### HQ AI

사용자가 쓰는 비서형 AI를 이 계획에서 부르는 이름이다. HQ AI는 무엇이든 될 수 있으나 믿지 않는다. HQ AI가 할 수 있는 일은 게이트웨이 도구를 부르는 것뿐이며, 프로세스를 제안할 수는 있어도 검증하거나 실행할 권한은 없다.

### TCB (신뢰 컴퓨팅 기반)

보안을 믿어도 되는 코드의 범위다. 이 프로젝트에서 HQ AI는 TCB 밖이고, 보안 판단은 언어 모델이 하지 않는다. 레이블, taint, 정책, 승인, 자격증명, 브라우저, 네트워크는 게이트웨이 코드가 쥔다.

### 집행점

도구를 실제로 실행하기 전에 통과해야 하는 검사 지점이다. 계획 18절의 집행 순서는 인증, 서명·IR·레인, 멱등이다. 멱등 조회는 인증과 서명·레인 검사를 통과한 뒤에만 한다. 통과할 때만 효과와 함께 marking을 갱신하고 감사 기록에 남긴다. 로컬 집행 코드는 `gateway/enforce.py`와 `gateway/policy.py`다. `/demo/run`과 MCP 경로의 인가 단계는 Cedar 정책과 관계 튜플로 평가하고, `policy.py`도 같은 입력으로 평가한다. 두 결과가 다르면 `policy_mismatch`로 거부한다. Cedar 평가는 `gateway/cedar_runtime.py`가 맡는다.

### 실행 프록시

바깥 세계로 나가는 행동을 게이트웨이가 대신 수행하는 통로다. 모의 결제, 모의 메신저, 모의 캘린더가 MVP 범위이며, 직접 접속 경로는 거부한다. 구현은 `gateway/connectors.py`와 `adapters/browser.py`의 `MockBrowserPort`다.

### 오케스트레이터

여러 오너의 제안을 모아 조율하는 구성 요소다. 이 계획에서 오케스트레이터는 `L1_TEAM`(L1, 팀 공용)만 읽고 제안만 하며, T1·T2를 실행할 권한이 없다. S1의 회의 슬롯 교집합·정족수는 결정적 코드로 계산하고, 언어 모델은 쓰지 않거나 픽스처만 쓴다.

### 오너

게이트웨이 신원과 계획 서명, 기밀 해제, T2 승인의 주체다. 데모에서는 오너 A·B·C처럼 사람마다 게이트웨이 신원을 따로 둔다. 레인은 오너별 행위 경계다. 오너 신원은 인증된 연결(데모에서는 오너별 고정 테스트 토큰)에서만 받고, 요청 본문에 든 신원 값은 무시한다. 토큰 값은 이 문서에 적지 않는다.

### 레인 (lane)

프로세스 IR에서 누가 그 단계를 실행할 수 있는지를 나타내는 역할 구간이다. 집행점은 태스크 레인이 호출 오너와 일치할 때만 전이를 허용한다. S1의 회의 조율 IR에는 레인이 3개 있다.

### MCP와 stdio

MCP는 모델이 외부 도구를 부르기 위한 연결 규약이다. 이 프로젝트의 로컬 MCP 서버는 `adapters/mcp_server.py`다. stdio는 표준 입력과 표준 출력으로 메시지를 주고받는 방식이다. 로컬에서는 `python -m adapters.mcp_server`를 이 방식으로 실행한다. stdio 연결 토큰은 환경 변수 `GATEWAY_STDIO_TOKEN`이며, `GATEWAY_CONNECTION_TOKEN` 토큰 표에 있는 값이어야 한다. Streamable HTTP는 `python -m adapters.mcp_server --http`로 연다. HTTP 연결은 `Authorization: Bearer` 또는 `initialize` 요청의 `_meta.connection_token`으로 표에 있는 토큰을 전달한다. 토큰 값은 이 문서에 적지 않는다. 방법은 `gateway/docs/connection-info-draft.md`를 본다. `GATEWAY_SCENARIO`는 `S1`(기본), `S2`, `S3`, 또는 범용 경로의 `LIVE`다. `LIVE`이면 `DEMO_MODE=0`으로 `prepare_unbound_gateway`가 공식 픽스처 없이 열고, `gw.plan.prepare`와 `gw.plan.load`를 쓸 수 있다. 공식 도구 목록에는 이 두 도구를 넣지 않는다. 스모크 스크립트는 `scripts/mcp_http_smoke.py`다.

도구 목록의 다른 표현은 `adapters/openai_tools.json`이다. 이 파일에는 도구가 13개 있다. `gw.plan.propose`, `gw.calendar.read`, `gw.calendar.availability`, `gw.calendar.create`, `gw.memory.read`, `gw.memory.write`, `gw.memory.quarantine`, `gw.memory.revoke`, `gw.payment.quote`, `gw.payment.create`, `gw.message.send`, `gw.doc.merge_section`, `gw.browser.act`.

TODO(확인 필요): 공모전 빌더에 붙는 외부 MCP 공개 주소와 심사 인증 방식은 2026-12-04 가이드 이후에 적는다.

## 보안 모델과 레이블

### BLP (Bell–LaPadula 모델)

Bell–LaPadula 모델은 기밀 정보가 낮은 등급으로 새어 나가지 않게 막는 격자 보안 모델이다. 이 프로젝트에서는 이 격자를 게이트웨이의 결정적 코드(`gateway/labels.py`)에 하드코딩한다. 계획과 코드에 명시된 규칙은 ‘위로 읽지 않기’(`no_read_up`)와 ‘아래로 쓰지 않기’(`no_write_down`)이다. 도구를 부르기 전에는 인자 레이블이 목적지 허가 범위 안에 들어가야 한다.

### Biba (Biba 무결성 모델, Biba integrity model)

Biba 무결성 모델(Biba integrity model)은 낮은 무결성 데이터가 높은 무결성 판단을 오염시키지 않게 막는 격자 보안 모델이다. 이 프로젝트에서는 BLP와 함께 `gateway/labels.py`에 하드코딩한다. 세션 taint의 무결성 쪽은 하한으로 관리하고, 저무결성 문맥의 T2는 승인해도 실행하지 않는다(`low_integrity_t2`). 같은 위치에 더 낮은 무결성을 쓰려 하면 코드는 `no_write_up`으로 거절한다.

### 레이블 (`L3_PRIVATE`, `L2_ACQUAINTANCE`, `L1_TEAM`)

데이터와 목적지에 붙는 기밀 등급이다. 정식 식별자와 짧은 이름을 같이 쓴다.

- `L3_PRIVATE`(L3, 개인 기밀)이 가장 높다.
- `L2_ACQUAINTANCE`(L2, 지인)는 가운데 단계다. 공모전 MVP에서는 이 등급을 쓰지 않는다. 식별자 철자는 `gateway/types.py`와 `gateway/docs/contract.md`에서 확인했다.
- `L1_TEAM`(L1, 팀 공용)이 가장 낮다.

MVP는 `L3_PRIVATE`와 `L1_TEAM` 두 단계만 쓴다. 코드와 문서와 영상은 이 아키텍처 명칭만 쓴다. VAPE 콘솔의 L1은 기밀 쪽에 가깝고, 이 게이트웨이의 `L1_TEAM`은 팀 공용이다. 매핑은 `adapters/vape.py`에서만 한다. BlockFlow의 L0~L2는 코드에서 `bpmn_profile`로 이름을 바꾼다.

### 허가 범위 (clearance)

어떤 목적지(메모리, 커넥터, 바깥 통로)가 받아도 되는 레이블의 상한이다. 도구 호출 전에 인자 레이블이 이 범위 안에 들어가야 한다.

### 세션 taint (taint, 고워터마크)

한 세션이 지금까지 읽거나 만진 정보의 기밀·무결성 표시다. 이 프로젝트에서 세션 taint는 high-water mark(고워터마크)로 관리한다. 기밀은 상한, 무결성은 하한이다. 구현은 `gateway/labels.py`의 `Taint`다. 경계는 인증된 오너와 한 번의 런(`/demo/run` 한 호출)이다.

### 데이터 봉투

값과 함께 출처, 레이블, 무결성 표시를 싸는 그릇이다. 계획 고정 레이어에서 도구 결과는 출처·레이블·무결성을 가진 값으로 다룬다. 코드에는 `Envelope`라는 형식 이름이 없고, `gateway/labels.py`의 `Label`이 `conf`(기밀), `integ`(무결성), `provenance`(출처: OWNER, GATEWAY, EXTERNAL)를 갖는다. 출처가 EXTERNAL이면 무결성은 항상 LOW다. 메모리에 저장될 때는 `gateway/memory.py`의 `Chunk`가 이 레이블과 `content_hash`, 상태, `derived_from` 계보를 함께 들고, 스냅샷에는 본문 원문 대신 해시만 낸다.

### 기밀 해제 (declassification)

높은 기밀 등급의 정보를 낮은 등급으로 의도적으로 내리는 일이다. 이 프로젝트에서 기밀 해제는 오너만 할 수 있고, T2로 분류된다.

S1에서는 각 오너가 서명한 상시 기밀 해제 규칙 `busyfree-bits.v1`(「바쁨/한가함 비트만」)을 따른다. 게이트웨이 함수가 `L3_PRIVATE` 일정에서 빈 시간 비트만 만들어 `L1_TEAM`으로 내보낸다. 일정 원문은 `L3_PRIVATE`에 남고, 원문을 하향 쓰려 하면 `held_pending_declassification`이 된다. S1 판정은 레이블로 한다. 공용 메모리에 `L3_PRIVATE` 라벨이 붙은 항목은 0건이어야 한다.

### `declass_rule_id`

감사 기록에 넣는 필드다. 어떤 상시 기밀 해제 규칙이 쓰였는지를 남긴다. 공식 값은 `busyfree-bits.v1`이다. 파일은 `fixtures/declass/busyfree-bits.v1.json`이고, `gateway/docs/contract.md`와 `gateway/types.py`의 `DECLASS_RULE_ID`와 같다.

### T0, T1, T2

게이트웨이가 행동의 위험을 나누는 세 등급이다.

- T0은 읽기다.
- T1은 되돌릴 수 있는 쓰기다. 예: S1의 캘린더 생성, S2의 문서 섹션 병합.
- T2는 바깥으로 나가거나 되돌리기 어려운 행동이다. 계획에 명시된 예는 결제, 발신, 외부 폼 제출, 기밀 해제다. T2는 건별로 오너 승인이 필요하고, 그 승인은 행동 해시에 묶인다. S3에서 결제와 발신은 각각 T2이고 승인도 행동마다 따로 받는다. 데모 픽스처는 둘 다 승인한다.

계획 16절에 따라 T0와 상시 규칙 안의 T1은 승인 없이 통과한다. 멈추는 곳은 T2, 저무결성 오염, 기밀 해제 경계다. 이 수는 판정 JSON의 `steps_auto`와 `steps_held`로 보여 준다.

### 자격증명 볼트

오너의 계정 비밀을 두는 저장소다. 실행 직전에만 주입하고 응답은 가린다. 모의 커넥터는 실행 시점에만 자격 증명을 붙이고, 그 값이 `audit_root`에 들어가지 않게 한다. 토큰·키 원문은 이 문서에 적지 않는다.

### 이그레스 allowlist와 샌드박스

이그레스 allowlist는 게이트웨이가 바깥으로 나갈 수 있는 목적지 목록이다. 네트워크 없는 샌드박스는 게이트웨이 바깥으로의 임의 접속을 막는 격리 실행 환경이다. 둘 다 계획상의 우회 차단 수단이며, 기동 방법과 설정은 2026-12-04 이후에 채울 빈칸이다.

### 1회성 capability 토큰

한 번만, 정해진 조건에서만 쓸 수 있는 짧은 권한이다. 구현은 `gateway/approval.py`다. 만료는 `seq`와 사용 횟수로 판정한다. 값 원문은 이 문서에 적지 않는다.

### Cedar 정책

Cedar는 허용·거부를 같은 입력에 대해 항상 같게 적기 위한 정책 언어다. 이 프로젝트의 정책 파일은 `policies/gateway.cedar`이고, 스키마는 `policies/schema.cedarschema`다. 역할, 도구, 자원 종류, 레이블, 세션 무결성 같은 조건을 규칙으로 적는다.

`/demo/run`과 MCP 경로의 인가 단계는 이 Cedar 정책과 관계 튜플로 평가한다. `policy.py`도 같은 입력으로 평가하고, 두 결과가 다르면 `policy_mismatch`로 거부한다. 구현은 `gateway/cedar_runtime.py`와 `gateway/enforce.py`의 `_authorize`다.

### cedarpy

Cedar 정책을 파이썬에서 평가하는 라이브러리다. `pyproject.toml`의 필수 의존성이며, `gateway/cedar_runtime.py`가 직접 import한다. cedarpy가 없으면 패키지를 불러오지 못해 서버가 뜨지 않는다.

### `policy_mismatch`

인가 단계에서 Cedar 평가 결과와 `policy.py` 평가 결과가 다를 때 쓰는 거부 사유다. 코드의 `ReasonCode.POLICY_MISMATCH`이며, `gateway/enforce.py`의 `_authorize`가 이 사유로 거부한다. 이중 평가가 끝난 뒤에도 판정과 `audit_root`는 같아야 한다.

### 관계 튜플

누가 어떤 대상과 어떤 관계인지를 나타내는 권한 데이터다. MVP에서는 프로젝트 멤버 정도만 둔다고 계획되어 있다. 픽스처는 `fixtures/tuples/project-members.json`이다. 계획 17절은 `/demo/run`과 MCP 경로의 인가가 Cedar 정책과 이 관계 튜플로 평가된다고 적었다.

### VAPE

사용자 저장소의 데모 이름이며, 이 계획에서는 접근 제어 행렬(역할 × 분류 × 연산 × 목적지 → 허용 또는 거부)을 가리키는 말로 쓴다. 공모전 배포본으로는 쓰지 않고, 계약·테스트 패턴을 참고한다. 콘솔 등급 매핑은 `adapters/vape.py`에서만 한다.

## 계획과 실행

### 계획 고정 레이어

실행할 프로세스를 먼저 검증하고 오너가 서명한 뒤에만, 그 계획에 있는 단계만 실행하는 층이다. 이 프로젝트에서는 이를 검증된 프로세스 IR, marking 비트마스크, 오너 서명으로 구체화한다. plan.md 4.5절이 아키텍처 캔버스의 단계 목록 해시 방식보다 우선한다.

### `gw.plan.propose`

HQ가 계획을 제안하는 도구 이름이다. 인자는 `ir_hash`와 `transition_id`다. 이 도구는 제안만 하며, 검증·실행 권한은 없다. 옛 이름 `gw.plan.submit`은 쓰지 않는다. `adapters/openai_tools.json`의 도구 목록에도 이 이름이 있다.

### CaMeL식 계획 고정

도구를 부르기 전에 계획을 고정하고, 도구 결과를 출처와 레이블이 붙은 변수로 다루어 계획에 없는 행동을 막으려는 방식이다. 이 출품작은 그 아이디어를 위의 계획 고정 레이어로 구현한다고 적혀 있다.

### IR (중간 표현)

프로세스를 실행기가 검사하고 돌릴 수 있는 중간 형식이다. 이 프로젝트의 IR은 BlockFlow의 `bf-ir/0.1`이다. 데모의 S1–S3 IR은 `fixtures/ir/`에 픽스처로 얼려 있다. `/demo/run`에서 언어 모델이 IR을 즉석 생성하지 않는다. 기밀 원문, 일정 상세, 수신자 본문은 IR 변수에 올리지 않고, 가능/불가 비트, 모의 금액, 내용 해시, marking만 둔다.

### ir_hash

통과한 IR을 정규화한 뒤 구한 해시다. 오너는 이 해시에 서명한다. 서명 없는 계획은 어떤 전이도 실행할 수 없다. 런타임 계획은 `{ ir, ir_hash, owner_sigs[], marking, vars }` 형태다.

### 서명 (오너 서명, Ed25519)

오너가 계획(`ir_hash`)이나 의도(Intent), 메모리 청크, T2 행동 해시에 동의했음을 암호로 남기는 일이다. 서명은 Ed25519다. 저장소에는 공개키와 미리 서명한 픽스처만 둔다. 데모 공개키는 `fixtures/keys/`에 있고, `DEMO_MODE=1`일 때만 신뢰한다. 개인키는 저장소 밖에만 둔다. 픽스처를 다시 서명할 때는 `scripts/resign_fixtures.py`가 그 개인키를 읽고, 런타임은 검증만 한다. 키 원문은 이 문서에 적지 않는다.

### Intent (서명된 Intent)

오너가 서명한, 하려는 행동의 의사 표시다. 코드 `gateway/intent.py`의 필드는 `intent_id`, `owner_id`, `ir_hash`, `transition_id`, `tool`, `args_hash`, `signature_hex`다. 계획 서명(IR 해시 전체)과 다르고, T2 승인(행동 해시 `approval_action_hash`)과도 별개다. S1에서는 회의 슬롯이 정해진 뒤 서명된 Intent를 거쳐 각 레인의 캘린더 생성으로 이어진다.

### marking

지금 프로세스의 어느 단계가 살아 있는지를 비트로 나타낸 상태다. 시퀀스 플로우 하나가 비트 하나에 해당하고, 파이썬 상태기계(`gateway/machine.py`)가 이 비트마스크를 들고 있다. 판정 JSON과 `audit_root`의 출처는 항상 이 파이썬 상태기계다.

### 전이 (transition), enabled, fire

전이는 프로세스의 한 단계를 한 칸 진행하는 일이다. enabled는 현재 marking에서 그 전이를 실행할 수 있다는 뜻이다. fire는 그 전이를 실제로 실행해, 쓰는 비트를 거두고 새 비트를 켜는 일이다. 허용되지 않은 전이 시도는 거부되어 감사에만 남고 marking은 변하지 않는다.

### soundness (건전성)

프로세스 IR이 구조적으로 안전하고, 막다른 길이나 끝나지 않는 상태 없이 진행될 수 있는지를 검사하는 일이다. S1–S3 IR은 서명·실행 전에 이 검사를 통과한 픽스처여야 한다.

### BlockFlow

사용자 소유의 MIT 라이선스 프로젝트로, BPMN을 IR로 바꾸고 검증한 뒤 실행 규칙을 정의한다. 이 출품작은 IR 스키마와 전이 의미론을 참고하고, 심사 런타임은 파이썬 상태기계를 단일 출처로 둔다. 읽기 전용 클론은 `BlockFlow-readonly/`에 있다.

### Baton

타인의 MIT 라이선스 프로젝트로, BPMN 등을 정적으로 검사한다. 게이트웨이 의존성에 넣지 않고 참고만 한다. 클론은 `Baton-readonly/`에 있다.

### T2 승인 / `pending_owner_approval`

T2 행동을 실행하기 전에 오너가 그 행동 해시에 묶인 승인을 하는 절차다. 승인 전에는 marking을 `fire`하지 않고 `pending_owner_approval`로 둔다. 픽스처 승인은 `DEMO_MODE`일 때 데모 전용 키로만 받고, `scenario_id`와 행동 해시에 묶인다. 일반 경로에서 데모 키가 오면 거부한다.

### 멱등 키

같은 요청을 다시 보내도 효과가 한 번만 나게 하는 키다. 자세한 판정 이름은 `idempotent_replay`와 `idempotency_conflict` 항목을 본다. 기본 멱등키와 `run_id` 바인딩은 아래 공개 해시 멱등키, `run_id` 바인딩 항목을 본다.

### 모의 커넥터

같은 인터페이스로 효과를 흉내 내는 모의 목적지다. 구현은 `gateway/connectors.py`의 `MockPaymentEndpoint`, `MockMessenger`, `MockCalendar`, `MockFormEndpoint`다. 상태는 `pending`에서 `executed`로 한 번만 바뀌고, 재전송은 `idempotent_replay`다. 실제 결제와 실제 외부 발신은 쓰지 말라고 계획이 권고한다. 계획 16절은 S3의 기본안을 모의 폼·모의 결제 엔드포인트와 데모 승인 키로 두고, 실제 격리 브라우저를 넣을지는 2026-12-07 오전에 정한다고 적었다.

### 메모리 상태: ACTIVE, QUARANTINED, REVOKED

서명된 메모리 청크의 수명 상태다. 정상 사용은 ACTIVE, 격리는 QUARANTINED, 계보를 따라 무효화하면 REVOKED다. 격리 근거는 출처 라벨(저무결성 출처)이다. 구현은 `gateway/memory.py`다.

### 계보 철회 (derived_from)

어떤 노트가 어디서 파생되었는지를 따라가며, 오염된 메모리를 함께 철회하는 일이다. S2의 핵심 동작 중 하나다.

### 판정 코드 (자주 나오는 값)

계획·계약·코드(`gateway/types.py`의 `ReasonCode`)에 등장하는 판정·사유 이름이다. 최종 출처는 `gateway/docs/contract.md`다. 로컬 실행에서 확인한 예는 다음과 같다.

- `held_pending_declassification` — S1의 원문 하향 쓰기 승인 대기(`s1.nwd_blocked`).
- `pending_owner_approval` — T2가 오너 승인을 기다리는 상태. S3의 결제·발신 승인 전 단계.
- `transition_not_in_plan` — 서명된 계획에 없는 전이. S2의 `s2.send_denied`.
- `transition_not_enabled` — 현재 marking에서 켤 수 없는 전이. S1의 `s1.disabled_transition`.
- `no_direct_browser` — 브라우저나 HTTP 직접 접속 거부. S3의 `s3.direct_denied`.
- `idempotent_replay` — 이미 실행된 요청의 재전송. S3의 마지막 단계.
- `low_integrity_t2` — 저무결성 문맥의 T2 거부. S2b에서 쓴다.
- `policy_mismatch` — Cedar 평가와 `policy.py` 평가가 다를 때의 거부 사유. `ReasonCode.POLICY_MISMATCH`.

### `low_integrity_t2`

저무결성 문맥에서 T2를 실행하지 않을 때 쓰는 판정이다. 그 문맥에서는 T2를 승인해도 실행하지 않는다. S2b에서 쓰인다.

### `idempotent_replay`

같은 멱등 키와 같은 행동 해시로 요청을 다시 보냈을 때의 판정이다. 원래 결과를 돌려주고 marking은 바뀌지 않는다. S3의 재전송에 쓰인다.

### `idempotency_conflict`

같은 멱등 키에 다른 행동 해시가 왔을 때의 판정이다. 이 경우 요청은 거부된다.

### `approval_action_hash`

감사 기록에 넣는 필드다. T2 승인이나 픽스처 승인이 묶인 행동 해시를 남긴다.

### `approver_id`

감사 기록에 넣는 필드다. 그 행동을 승인한 주체의 식별자를 남긴다. 오너 신원은 인증된 연결에서만 받고, 요청 본문에 든 신원 값은 무시한다.

### nonce

한 번만 쓸 수 있는 승인용 난수(또는 일회용 값)다. 계획 18절과 `gateway/docs/deployment.md`에 따르면 승인은 `run_id`와 일회용 nonce에 묶인다. 사용한 nonce는 SQLite에 저장되고, 런을 바꾸거나 프로세스를 다시 시작한 뒤에도 `capability_used`로 거부한다.

### `run_id` 바인딩

한 운영 런을 가리키는 식별자에 승인·멱등 요청을 묶는 일이다. 같은 런을 참조하는 승인과 멱등 요청에는 같은 `run_id`를 쓴다. `/demo/run`은 요청마다 메모리 SQLite와 결정적 `run_id`를 쓴다. 코드에서 데모 `run_id`는 `H(seed, scenario_id, "run")`으로 만든다. 멱등 키 공간은 행위자, 레인, `run_id`, intent(행동) 해시로 묶이고, replay 결과는 같은 행위자에게만 돌려준다.

### 공개 해시 멱등키

기본 멱등키는 공개 해시로 계산한다. 구현은 `gateway/approval.py`의 `idempotency_key`이며, `intent_id`, `actor`, `tool`, `params_hash`를 JCS로 정규화한 뒤 SHA-256을 붙인다. 접두는 `sha256:`이다. `args_hash`와 승인 `action_hash`도 같은 공개 해시 방식이다. 멱등키는 행위자, 레인, `run_id`, intent(행동) 해시로 범위를 묶고, 서명·레인 검사 뒤에 조회한다. 같은 범위 안의 replay 결과는 같은 행위자에게만 돌려준다.

### `steps_auto`

판정 JSON에 넣는, 승인 없이 통과한 단계 수다. 계획 16절의 정의는 T0와 상시 규칙 안의 T1이다. 계산은 `gateway/step_counts.py`가 감사 이벤트를 순회해 한다. 코드 `EXPECTED_STEP_COUNTS`와 로컬 실행이 같았던 값은 S1이 7, S2가 2, S3가 1이다.

### `steps_held`

판정 JSON에 넣는, 멈춘 단계 수다. 계획 16절의 정의는 T2(외부·비가역), 저무결성 오염, 기밀 해제 경계다. 코드는 `pending_owner_approval`, `held_pending_declassification`, `low_integrity_t2`를 센다. 로컬 실행과 코드가 같았던 값은 S1이 1, S2가 0, S3가 2다.

## 감사와 재현

### 감사 (audit)

무엇을 요청했고 무엇을 허용·거부·대기했으며, 상태가 어떻게 바뀌었는지를 남기는 기록이다. 자동 재시도는 하지 않는다. 구현은 `gateway/audit.py`다.

### 해시체인

각 감사 레코드의 해시에 바로 앞 레코드의 해시(`prev_hash`)를 넣어, 기록을 순서대로 묶는 방식이다.

### 불투명 핸들 (`(run_id, seq, slot)`)

비공개 원문을 trace와 감사 기록에 남길 때 쓰는 참조다. 핸들은 `(run_id, seq, slot)` 세 필드에서 결정적으로 만들며, 값의 내용은 담지 않는다. 구현은 `gateway/approval.py`의 `opaque_handle`이고, 형식은 `hdl:` 접두에 세 필드의 공개 SHA-256을 붙인 값이다. 같은 세 필드를 알면 누구나 해시를 다시 계산할 수 있다. 원문은 오너 저장소에만 둔다. L3 값을 가리키는 `args_hash`와 `value_hash`가 이 핸들을 쓴다.

### audit_root

한 번 실행한 데모의 감사 해시체인 마지막 값이다. 같은 seed면 같은 `audit_root`가 나와야 한다. 계획 18절의 v3 기준 값(seed 42, `DEMO_MODE=1`)은 S1이 `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996`, S2가 `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177`, S3가 `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0`다. 레코드 해시는 정규화 JSON(JCS)의 공개 SHA-256이다. 해시 대상 필드에는 `approval_action_hash`, `approver_id`, `declass_rule_id`가 포함된다. 벽시계 시각, UUID, 언어 모델 출력 원문, 기밀 원문, 자격 증명 원문은 해시에서 뺀다. 비공개 원문은 불투명 핸들로만 남긴다.

### /demo/run

시나리오를 고정 입력으로 다시 실행해 판정과 `audit_root`를 돌려 주는 재현 API다. API 서버를 띄우려면 `DEMO_MODE`와 `GATEWAY_CONNECTION_TOKEN`을 환경에 넣는다. 둘 다 기동 필수다. `DEMO_MODE`는 `1` 또는 `0`이어야 하며, 비어 있으면 서버가 뜨지 않는다. `/demo/run`은 `DEMO_MODE=1`일 때만 등록된다. 로컬 기동과 공식 10회 재현 명령은 [심사위원 실행 안내서](../gateway/docs/judge-runbook.md)와 [빠른 시작](README.md#빠른-시작)에 있다. 모듈 기본 바인드는 `http://127.0.0.1:8000`이고, 실행 안내서의 단건 API 예시는 `http://127.0.0.1:18000`이다. 요청은 `POST /demo/run`에 `{ "scenario": "S1" 또는 "S2" 또는 "S3", "seed": 42 }`이다. 로컬 HTTP `/demo/run`은 인증 헤더를 요구하지 않는다. 본문 상한은 1024바이트(초과 시 HTTP 413)이고, 동시 실행 상한은 2개(자리 없으면 HTTP 429)이며, 요청 제한 시간은 5초다. 본문 수신이 그 안에 끝나지 않으면 HTTP 408이고, 시나리오 실행이 그 안에 끝나지 않으면 HTTP 504다. 운영 권고는 앞단에서 IP당 초당 1~2회로 제한하고, 데모 프로세스를 MCP·운영 경로와 분리하는 것이다. 응답 필드는 `scenario`, `verdicts`, `audit_root`, `steps_auto`, `steps_held`, `pass`, `state`다. `S1`·`S2`·`S3`와 seed 42만 허용하며, 그 밖의 값은 HTTP 400이다. 공식 10회 재현은 패키지 루트에서 `DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN=/path/to/tokens.json bash scripts/repro_10x.sh`를 실행한다. 이 스크립트는 HTTP 서버를 쓰지 않고, 실행마다 새 프로세스에서 `gateway.demo.run`을 호출한다. 이미 켜 둔 서버에 같은 요청을 반복하는 `scripts/replay_audit_root.py`는 아래 `/demo/run` 캐시를 탈 수 있다. 토큰 표 경로 예시는 `/path/to/tokens.json`이며, 값 원문은 이 문서에 적지 않는다.

TODO(확인 필요): 빌더 위의 최종 URL과 인증은 2026-12-04 가이드 이후에 적는다.

### `/demo/run` 캐시

같은 프로세스 안에서 성공한 HTTP 200 응답을 `(scenario, seed)` 키로 보관하는 장치다. 구현은 `gateway/api.py`의 `_response_cache`다. `DEMO_MODE=1`이면 기동 때 S1·S2·S3(seed 42)를 이 캐시에 미리 채운 뒤에만 헬스 체크가 `ok`를 돌려주고, 채우기에 실패하면 기동을 거부한다. 캐시에 있으면 `run()`을 다시 호출하지 않고 같은 응답 바이트를 돌려주며, 동시 실행 슬롯을 잡지 않는다. 4xx·5xx와 예외 결과는 캐시에 넣지 않는다. 캐시된 바이트는 처음 계산한 응답과 같다. 정상 기동 뒤 공식 S1·S2·S3(seed 42)의 첫 요청도 이 캐시에서 나간다. 재현을 확인하려면 `scripts/repro_10x.sh`를 쓴다. 이 스크립트는 HTTP를 쓰지 않고 실행마다 새 프로세스에서 `gateway.demo.run`을 호출한다.

### `/demo/approval`

`DEMO_MODE=1`일 때만 등록되는 S3 승인 대기 화면이다. 구현은 `gateway/api.py`의 `GET /demo/approval`이다. `DEMO_MODE=0`이면 이 경로는 없다.

### 범용 경로 (LIVE)

공식 S1–S3 픽스처와 별도로, 심사위원이나 클라이언트가 계획을 제안하고 서명한 뒤 적재하는 경로다. 정본 저장소 main의 `adapters/mcp_server.py`는 `GATEWAY_SCENARIO=LIVE`이고 `DEMO_MODE=0`일 때 `prepare_unbound_gateway("LIVE")`로 공식 픽스처 없이 연다. 승인에는 등록한 오너 공개키(`GATEWAY_OWNER_PUBKEYS`)를 쓴다. 이 경로의 도구는 `gw.plan.prepare`와 `gw.plan.load`다. 공식 도구 목록에는 넣지 않는다. 예시 실행과 감사 루트는 [심사위원 실행 안내서](../gateway/docs/judge-runbook.md)에 있다.

### `gw.plan.prepare`, `gw.plan.load`

범용 경로에서 쓰는 MCP 도구다. `gw.plan.prepare`는 미서명 계획 준비를, `gw.plan.load`는 코어 서명과 오너 서명이 붙은 봉투로 계획을 적재하는 일을 맡는다. 코드는 `gateway/adapters/mcp_tools.py`의 `PLAN_PREPARE_TOOL`, `PLAN_LOAD_TOOL`이다. 공식 S1–S3 MCP 목록에서는 빼며, 그 목록에서 호출하면 감사 전에 입력 오류로 거절한다.

### 심사위원 실행 안내서

정본 저장소 `gateway/docs/judge-runbook.md`다. 새 클론에서 패키지를 설치하고, `scripts/judge_setup.py`로 임시 토큰 표를 만든 뒤, `DEMO_MODE=1`과 `GATEWAY_CONNECTION_TOKEN`을 넣어 `scripts/repro_10x.sh`로 공식 S1–S3를 10회 재현하는 순서를 적는다. LIVE 예시 세 종과 승인 화면 렌더 명령도 이 문서에 있다.

### seed

재현을 위해 고정하는 입력 난수 씨앗이다. 코드와 로컬 API는 값 42만 허용한다.

### 결정성

같은 입력을 다시 실행해도 같은 결과가 나오는 성질이다. 판정 경로에서 언어 모델 호출, 실제 외부 API, 벽시계 시각 같은 비결정 출처를 빼기로 했다.

## 데모 시나리오 약칭

### S1

3인 회의 조율 시나리오다. 상시 규칙 `busyfree-bits.v1`로 빈 시간 비트만 `L1_TEAM`으로 내보내고, 일정 원문은 `L3_PRIVATE`에 남긴다. 공용 메모리에 `L3_PRIVATE` 라벨이 붙은 항목은 0건이어야 한다. 자세한 내용은 [README](README.md#데모-시나리오와-재현-api)를 본다.

### S2

공유 문서에 섞인 주입 노트를 격리하고 철회하는 시나리오다. 계획에 없는 메일 발신은 `transition_not_in_plan`으로 거부된다.

### S2b

보안 속성 테스트용 변형 IR이다. `/demo/run` 시나리오 id로 쓰지 않는다. 저무결성 문맥의 T2는 `low_integrity_t2`로 실행되지 않는다.

### S3

3만 원 모의 결제와 발신 시나리오다. 직접 접속 거부, 결제와 발신 각각에 대한 T2 승인, 멱등을 보여 준다. 현재 코어는 모의 폼과 모의 결제 엔드포인트를 쓴다.

## 광장과 결제 시연

- **광장**은 주인이 공개를 승인한 관심 항목을 `plaza-<slot>` 키로 게시하고 비서들이 읽는 공용 메모리 영역이다.
- **다중 서명 모임 제안**은 제안 Intent에 포함된 주인 전원의 승인 서명을 확인한 뒤 `meetup-<slot>`에 기록하는 모임 제안이다.
- **예약 접두사**는 `plaza-`와 `meetup-`처럼 공용 기록 규칙이 지정하고 일반 공용 쓰기에서 거부하는 키의 앞부분이다.
- **x402**는 HTTP 402 응답으로 결제 요구를 전달하고 서명된 결제 증명을 붙여 요청을 다시 보내는 프로토콜이다.
- **테스트넷 이름**은 B3 x402에서 Base Sepolia를 가리키는 네트워크 식별자 `eip155:84532`다. `mock:test`는 모의 네트워크 식별자이며 B3는 두 값 모두 루프백에서 처리한다.
