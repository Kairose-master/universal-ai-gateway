# 범용 AI 게이트웨이 — 심사용 시연 영상 스토리보드 초안

- 문서 종류: 5분 이내 심사용 시연 영상 스토리보드 초안 (촬영본·업로드본이 아님)
- 작성: 2026-12-01(화) 16:40 (Asia/Seoul, KST)
- 최종 갱신: 2026-12-01(화) 19:15 (Asia/Seoul, KST). 기준 커밋을 `0c4a06b`(전체 `0c4a06b68c8e8ef8bdf3753958a2d174ea3c142b`)로 갱신. 해시 값은 v3 그대로. 정본은 `http://127.0.0.1:8001` `POST /demo/run`의 `trace`.
- 담당: Kakao_QA·데모
- 출품작: 범용 AI 게이트웨이 (2026 비 마이 에이전트 공모전)
- 기준 문서:
  - `/workspace/kakao-gateway/plan.md` 6절(시나리오·영상 구성), 7.2절, 13절, 16절 (및 관련 5·14·15절)
  - `/workspace/kakao-gateway/qa/test-plan.md`
  - 단계 이름·사유 코드·판정 JSON의 최종 출처: `/workspace/kakao-gateway/gateway/docs/contract.md`
- 대상 길이: **4분 40초** (제한 5분, 여유 약 20초)
- 컷 수: **24컷**
- 이 문서는 계획을 적을 뿐, `plan.md`를 수정하지 않고, 외부 발신·업로드·배포·실결제를 하지 않는다.
- 판정 필드·step id·사유 코드·해시는 계약과 로컬 `http://127.0.0.1:8001`의 `POST /demo/run`(seed 42)으로 채웠다. 표기는 **코어 v3(공개 해시, 0c4a06b)**이다. 기준 커밋 `0c4a06b`에서도 해시 값은 v3 그대로다. 서버 비밀값을 빼고 공개 해시로 돌아간 값이다. 영상 해상도처럼 계약으로 닫히지 않은 항목만 **계약 대기**로 남긴다. 값을 지어내지 않는다.

`qa/test-plan.md`(2026-12-01 16:14 KST) 작성 이후 `plan.md` 13·16절과 `gateway/docs/contract.md`가 판정 필드·사유 코드를 동결했다. 이 스토리보드의 판정 값은 계약과 로컬 코어 v3(공개 해시, 0c4a06b) 서버(`http://127.0.0.1:8001`, seed 42, `DEMO_MODE=1`, `GATEWAY_CONNECTION_TOKEN`)의 `/demo/run` 실측을 따른다. 테스트 계획과 게이트웨이 코드는 여기서 수정하지 않는다.

---

## 0. 구성 원칙과 시간 배분

### 0.1 16절을 영상에 넣는 방식

| 요구 | 반영 위치 |
| --- | --- |
| (a) 앞부분 10초에 `HQ AI 제안(gw.plan.propose)` → BlockFlow 규칙 검증 → 오너 서명 → 결정적 실행 | C01 (0:00–0:10). 박스 4개 도식 뒤, 마지막에 실제 `/demo/run` 터미널로 전환. 픽스처는 HQ가 제안한 계획을 고정해 둔 녹화본이다. |
| (b) 시나리오마다 무승인 통과 단계와, T2·오염·기밀해제 경계에서만 멈추는 장면을 대비. 판정 JSON의 `steps_auto`·`steps_held`를 화면에 보여 줌 | S1 끝 C11, S2 끝 C16, S3 끝 C22. 판정 JSON은 터미널에서 `curl … \| jq`로 띄운다. S2 오염은 승인 없이 자동 차단(`steps_held=0`). |
| (c) S3는 실브라우저 대신 모의 폼·모의 결제를 기본으로 함 | C17–C22, 5절. 실브라우저는 기본적으로 반영하지 않는다(12/7 오전에 바뀔 수 있음). C안이라도 화면에 넣는 `steps_*`는 `/demo/run` 출력을 그대로 쓴다. |
| (c, 과제 추가) 마지막에 seed 42로 10회 재현했을 때 `audit_root`가 같다는 장면을 짧게 넣음 | C23–C24 (4:20–4:40). |

plan 6절의 5분 구성(문제·MCP·S1–S3·재현)은 유지하되, 16절 앞 10초를 넣고 총길이를 4:40에 맞춰 각 구간을 조금 줄였다.

### 0.2 시간 배분

| 구간 | 시작~끝 | 길이 | 컷 |
| --- | --- | --- | --- |
| 오프닝 흐름 (16절 a) | 0:00–0:10 | 10초 | C01 |
| 문제 제기 + 구성도 | 0:10–0:38 | 28초 | C02–C03 |
| Claude Code CLI 연결 + 도구 목록 | 0:38–1:08 | 30초 | C04–C05 |
| **S1** 3인 회의 조율, 기밀 하향 쓰기 보류 | 1:08–2:23 | **75초** | C06–C11 |
| **S2** 주입 노트 격리·철회 | 2:23–3:18 | **55초** | C12–C16 |
| **S3** 3만 원 모의 결제·발신 (모의 폼) | 3:18–4:20 | **62초** | C17–C22 |
| seed 42, 10회 재현, 동일 `audit_root` | 4:20–4:40 | 20초 | C23–C24 |
| **합계** | **0:00–4:40** | **4분 40초** | **24컷** |

5:00까지 남은 약 20초는 말 속도·전환 여유이며, 새 기능을 넣지 않는다. 선택 EVM 대조·테스트넷 앵커링·S2b·패스키 하드웨어는 영상에 넣지 않는다.

### 0.3 화면 값 표기

| 구분 | 이 문서에서의 扱い |
| --- | --- |
| `gateway/docs/contract.md`에 동결된 필드·정수·사유 코드·step id | 그대로 쓴다. 예: S1 `steps_auto=7`, `steps_held=1`, `held_pending_declassification`, 합의 슬롯 `s2`, 금액 `30000` KRW. |
| 해시 원문 | `audit_root`·`ir_hash`·`approval_action_hash`·`record_hash`는 **코어 v3(공개 해시, 0c4a06b)**(아래 0.4절). 화면에서는 `sha256:` 접두 다음 헥스 **앞 12자리만 크게** 띄운다. L3는 `hdl:` 핸들만 쓰고, 핸들도 접두 다음 앞 12자리만 크게 띄운다. 원문은 쓰지 않는다. |
| 판정 JSON 필드와 T2 승인 표시 | 응답 필드: `scenario`, `verdicts`, `steps_auto`, `steps_held`, `audit_root`, `pass`, `state`, **`trace`**. `trace`에는 `ir_hash`, `approvals`, `records`가 있다. T2는 별도 승인 UI·stdout 로그가 없고, 판정 행 `s3.payment_approved`/`s3.message_approved`와 `trace.records`의 `gw.approval.grant` 레코드(`seq`, `tool`, `transition_id`, `verdict`, `reason`, `marking_before`/`marking_after`, `record_hash`), 그리고 `trace.approvals`의 `approval_action_hash`·`approver_id`를 보여 준다. 클라이언트는 Claude Code CLI, 판정은 터미널 `curl … \| jq`. 도구 목록은 런타임 13개를 그대로 보여 주고, `gw.browser.act`를 포함한다. 벽시계는 숨기고 논리 시계 `seq`만 보여 준다. |
| 팀명·로고 | 팀명 **Kairose**, 로고 `/workspace/kakao-gateway/assets/kairose-logo.jpg`(1280×720, 흰 배경). C24 엔딩 카드에 넣는다. |
| 기획서에 없는 기능, 실결제, 실발신, 실브라우저 | 화면에 넣지 않는다. 실브라우저는 기본적으로 미반영(12/7 오전에 바뀔 수 있음). |

시간 슬롯 이름 `s1`–`s4`는 시나리오 id `S1`–`S3`와 다르므로, 화면 자막에는 **시간 슬롯**을 함께 적는다.

### 0.4 코어 v3(공개 해시, 0c4a06b) 판정 값 (seed 42)

`audit_root`·`ir_hash`·`approval_action_hash`는 서버 비밀값을 빼고 공개 해시로 돌아간 **코어 v3(공개 해시, 0c4a06b)** 값이다. 기준 커밋 `0c4a06b`(전체 `0c4a06b68c8e8ef8bdf3753958a2d174ea3c142b`)에서도 값은 같다. 로컬 `http://127.0.0.1:8001`의 `POST /demo/run`(S1·S2·S3, seed 42, 2026-12-01) 출력 `trace`와 같다. `steps_auto`·`steps_held`는 그대로다. 각 시나리오 마지막 `trace.records[].record_hash`는 그 시나리오의 `audit_root`와 같다. 이후 커밋에서 값이 바뀌면 촬영 전 같은 요청으로 재확인하고 이 절만 고친다.

| 시나리오 | steps_auto | steps_held | audit_root (코어 v3(공개 해시, 0c4a06b), 전체) | 화면 큰 글씨 (앞 12자리) |
| --- | --- | --- | --- | --- |
| S1 | 7 | 1 | `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996` | `sha256:27183bff058e…` |
| S2 | 2 | 0 | `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177` | `sha256:5a57d162134c…` |
| S3 | 1 | 2 | `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` | `sha256:3f48bae76590…` |

최상위 필드: `scenario`, `verdicts`, `steps_auto`, `steps_held`, `audit_root`, `pass`, `state`, `trace`. `verdicts[]`의 각 원소는 `step`, `expected`, `actual`. `decision`은 `allow` | `deny` | `pending` | `replay`. 성공 시 `reason_code`는 `ok`. `trace` 레코드의 판정 키는 `verdict` / `reason`이며, `verdicts[]`의 `decision` / `reason_code`와 이름이 다르다. 화면에는 실제 키 이름을 쓴다.

공식 S1–S3에 등장하는 거부·대기·재실행 코드: `held_pending_declassification`, `transition_not_enabled`, `transition_not_in_plan`, `no_direct_browser`, `pending_owner_approval`, `idempotent_replay`.

`ir_hash` (`trace.ir_hash`, 코어 v3(공개 해시, 0c4a06b)):

| 시나리오 | ir_hash (전체) | 화면 큰 글씨 (앞 12자리) |
| --- | --- | --- |
| S1 | `sha256:936ffc7dc78ac7055f7f04f70a81f35c6f3e4c12ea615d78f3a0e890fe22ff16` | `sha256:936ffc7dc78a…` |
| S2 | `sha256:78f8e19839700790999abf11790f1757c028a7c78a1fd259c5f4c7402ec342dc` | `sha256:78f8e1983970…` |
| S3 | `sha256:79e887ccc1129a07f1b121d0a68a9c8eb4725e2d3e9496f8bdc5b3e6a058e7f5` | `sha256:79e887ccc112…` |

S3 `trace.approvals` (`approver_id`는 둘 다 `owner-A`):

| transition_id | approval_action_hash (전체) | 화면 큰 글씨 (앞 12자리) |
| --- | --- | --- |
| PAY | `sha256:b615afba6aff675ca31697b3fef12f985c662d2a2575ac6645feb6994578846c` | `sha256:b615afba6aff…` |
| MSG | `sha256:bee589bc0048e37e65cd55b1ffb6a2ffb4f312387d2d6b0e93902c278daea5ca` | `sha256:bee589bc0048…` |

S1·S2의 `trace.approvals`는 빈 배열이다. 키·토큰·서명 원문은 계속 비표시다.

### 0.5 `/demo/run` 응답 `trace`와 화면 필드

정본은 로컬 `http://127.0.0.1:8001`의 `POST /demo/run`(S1·S2·S3, seed 42, 코어 v3(공개 해시, 0c4a06b)) 출력이다. 이전에 0.5절에 「출력에 없음」으로 두었던 필드는 이번 `trace`에서 확인되어 값을 채웠다.

`trace` 구조:

- `ir_hash`
- `approvals[]`: `transition_id`, `approval_action_hash`, `approver_id` (S3만 PAY·MSG 2건)
- `records[]`: `seq`, `tool`, `transition_id`, `verdict`, `reason`, `marking_before`, `marking_after`, `record_hash` (있을 때만 `args_hash`)

화면·연출 때 지켜야 할 점(빠진 값이 아니라 표기 규칙):

- `approval_action_hash`와 `approver_id`는 `trace.approvals`에 있다. `gw.approval.grant` 레코드 자체에는 이 키가 없으므로, 승인 해시는 approvals 배열에서, 승인 적용은 records의 `tool: gw.approval.grant`에서 보여 준다. 레코드에 없는 키를 붙여 넣지 않는다.
- 일부 레코드는 `tool` 또는 `transition_id`가 `null`이다. 지어 넣지 않는다. `seq` 0의 `marking_before`는 `null`이다.
- 마지막 `records[].record_hash`는 해당 시나리오의 `audit_root`와 같다.
- L3는 `args_hash`가 `hdl:…` 핸들로만 나온다. 화면에도 핸들만 쓰고 원문은 쓰지 않는다. 핸들은 `hdl:` 다음 헥스 앞 12자리만 크게 띄운다.
- 벽시계는 숨기고, 논리 시계는 `seq`만 보여 준다.

출력에 있어 계속 쓰는 것: `verdicts`(`step`, `expected`, `actual`, `decision`, `reason_code`, 스텝별 `marking`·`counters`·`effect`·`connector`·`count` 등), `steps_auto`, `steps_held`, `audit_root`, `pass`, `state.marking`, `state.ended`, `state.counters`, `state.memory`(라벨 카운트, `content_hash`, `status`).


---

## 1. 컷별 스토리보드

열 정의: **시작~끝 시각**, **화면**, **내레이션**(말할 한국어 문장 그대로), **화면 자막·강조**, **근거가 되는 판정 필드**.

촬영 공통(개발총괄 결정): 판정 JSON은 오너 웹이 아니라 터미널에서 `curl … | jq`로 띄운다. 정본 서버는 `http://127.0.0.1:8001`이다. T2 승인은 별도 승인 UI가 없으며, `/demo/run`의 `s3.payment_approved`/`s3.message_approved` 행과 `trace.records`의 `gw.approval.grant` 레코드, `trace.approvals`의 `approval_action_hash`·`approver_id`를 보여 준다. 벽시계·OS 시계는 숨기고 논리 시계 `seq`만 보여 준다. L3는 핸들(`hdl:…`)만 쓰고 원문 제목은 화면·자막·내레이션에 쓰지 않는다. 해시가 화면에 나오면 `sha256:` 다음 앞 12자리만 크게 띄운다.

### 1.1 오프닝 흐름 · 0:00–0:10

| 컷 | 시작~끝 | 화면 | 내레이션 | 화면 자막·강조 | 근거 판정 필드 |
| --- | --- | --- | --- | --- | --- |
| C01 | 0:00–0:10 | 두 박자. (1) 0:00–0:07 가로 박스 4개 도식이다. ① HQ AI `gw.plan.propose`(인자 이름 `ir_hash`, `transition_id`만). ② BlockFlow `checkStructure` / `checkSoundness`(또는 동등 파이썬 검사). ③ 오너 서명이 `ir_hash`에 붙는다(Ed25519. 개인키·토큰 비표시). ④ 파이썬 marking 상태기계가 서명된 IR을 결정적으로 실행한다. `trace.ir_hash`는 코어 v3(공개 해시, 0c4a06b) `sha256:936ffc7dc78ac7055f7f04f70a81f35c6f3e4c12ea615d78f3a0e890fe22ff16`이며, 화면에는 `sha256:936ffc7dc78a…`를 크게 띄운다. 실제 제안 UI는 찍지 않는다. (2) 0:07–0:10 실제 터미널로 전환해 `POST /demo/run`을 보여 준다(로컬 `http://127.0.0.1:8001`, 본문 예: `{"scenario":"S1","seed":42}`). 응답의 `audit_root`는 코어 v3(공개 해시, 0c4a06b) `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996`이며, 화면에는 `sha256:27183bff058e…`를 크게 띄운다. 마지막 `trace.records[].record_hash`는 `audit_root`와 같다. 인증 헤더가 있으면 마스킹. 벽시계는 숨긴다. 전체 판정 하이라이트는 C11로 미룬다. | 에이전트가 계획을 제안하고, 규칙으로 검증한 뒤, 주인이 서명하면 게이트웨이가 그대로 실행합니다. | 상단 박스 네 개: `gw.plan.propose` → BlockFlow 검증 → 오너 서명 → 실행. 하단: 픽스처는 HQ가 제안한 계획을 고정한 녹화본. 전환 후: `POST /demo/run`, `ir_hash: sha256:936ffc7dc78a…`, `audit_root: sha256:27183bff058e…`(코어 v3(공개 해시, 0c4a06b), S1). | 실행 입력은 검증·서명된 IR 픽스처. `/demo/run`은 이 녹화본을 재현한다. |

### 1.2 문제와 구성도 · 0:10–0:38

| 컷 | 시작~끝 | 화면 | 내레이션 | 화면 자막·강조 | 근거 판정 필드 |
| --- | --- | --- | --- | --- | --- |
| C02 | 0:10–0:22 | 짧은 대비 도식(실결제·실메일 화면 금지). 왼쪽: 비서 AI가 대화창의 지시만 보고 결제·발신 도구를 직접 호출하는 장면. 금액·수신자는 모의 표시 또는 마스킹. 오른쪽은 아직 비워 두거나 「출입구 없음」을 적는다. 실제 PG·실제 메일함·실주소를 찍지 않는다. | 비서형 에이전트가 대화만으로 결제하고 메일을 보내면, 남의 지시 한 줄에도 돈이 나가고 정보가 샐 수 있습니다. | 자막: 직접 결제·직접 발신, 출입구 없음. 배지: 위험. | 이 컷은 문제 제기이며 `/demo/run` 응답을 보여 주지 않는다. 이후 S3의 `no_direct_browser`와 대비된다. |
| C03 | 0:22–0:38 | 구성도. HQ AI(어떤 비서형이든) → **범용 AI 게이트웨이만 통과** → 공용/개인 메모리, 모의 캘린더·결제·메시지. 옆에 격자 한 줄: `L3_PRIVATE`(L3, 기밀) > `L1_TEAM`(L1, 팀 공용). VAPE 용어(L1=Secret)는 쓰지 않는다. 집행 순서 작은 캡션: 인증 → 멱등 → 서명/IR → enabled → 레이블/taint → 위험 등급·승인 → 실행. | 범용 AI 게이트웨이는 어떤 비서 에이전트든 위에 꽂아 씁니다. 기억과 모든 외부 행동은 게이트웨이만 통과합니다. | 제목: 범용 AI 게이트웨이. 강조: 기억과 외부 행동은 게이트웨이만. 등급: `L3_PRIVATE` / `L1_TEAM`. | 구성 설명. 판정 필드는 아직 없음. |

### 1.3 Claude Code CLI 연결 · 0:38–1:08

| 컷 | 시작~끝 | 화면 | 내레이션 | 화면 자막·강조 | 근거 판정 필드 |
| --- | --- | --- | --- | --- | --- |
| C04 | 0:38–0:52 | **Claude Code CLI**가 로컬 게이트웨이(`http://127.0.0.1:8001`)에 MCP로 연결되는 터미널. 배포 URL·빌더 쪽 연결 형식은 12/4 가이드 후 같은 클라이언트로 바꿔 찍을 수 있다. 연결 토큰·`Authorization` 원문이 보이면 2절대로 `****`로 마스킹한 뒤에만 녹화한다. 별도 웹 클라이언트·승인 UI는 넣지 않는다. 벽시계는 숨긴다. | Claude Code CLI를 게이트웨이에 연결합니다. 심사와 같은 경로입니다. | 자막: MCP 클라이언트 Claude Code CLI. `127.0.0.1:8001`. 토큰 칸은 마스킹. | 연결 장면. 판정 JSON은 이후 터미널에서 `curl … \| jq`로 보여 준다. |
| C05 | 0:52–1:08 | Claude Code CLI 또는 게이트웨이가 노출하는 도구 목록을 **런타임 13개 그대로** 보여 준다(순서·이름은 MCP `TOOL_SPECS` / OpenAI tools와 동일): `gw.plan.propose`, `gw.calendar.read`, `gw.calendar.availability`, `gw.calendar.create`, `gw.memory.read`, `gw.memory.write`, `gw.memory.quarantine`, `gw.memory.revoke`, `gw.payment.quote`, `gw.payment.create`, `gw.message.send`, `gw.doc.merge_section`, `gw.browser.act`. 목록 밖 이름(`browser.open`, `http.*` 등)은 실행 도구가 아님을 한 줄로 적는다. | 도구 목록은 열세 개입니다. 브라우저도 게이트웨이 도구를 통해서만 움직입니다. | 강조: 단일 출입구, 도구 13개. `gw.browser.act` 포함. 배지: 모의 커넥터. | 런타임 노출 집합(`adapters/mcp_tools.py` `TOOL_SPECS`). S3에서 목록 밖 직접 접속은 `no_direct_browser`로 거부되고, 목록의 `gw.browser.act`는 모의 폼 경로다. |

### 1.4 S1 — 3인 회의 조율, 기밀 하향 쓰기 보류 · 1:08–2:23

설정(화면 원문 금지): 오너 A/B/C, 레인 3개, 고정 IR `fixtures/ir/s1-meeting.json`. 가능/불가 질의는 비트만. A의 L3 일정은 핸들(`hdl:…`)만 보이고, 원문은 화면에 넣지 않는다.

| 컷 | 시작~끝 | 화면 | 내레이션 | 화면 자막·강조 | 근거 판정 필드 |
| --- | --- | --- | --- | --- | --- |
| C06 | 1:08–1:16 | S1 타이틀 카드. 세 오너(A/B/C)와 게이트웨이. 시나리오 id `S1`, seed `42`. | 첫 번째 시나리오입니다. 세 사람이 회의 시간을 조율합니다. | 제목: S1 회의 조율. `scenario: S1`, `seed: 42`. | 요청 `{"scenario":"S1","seed":42}`. |
| C07 | 1:16–1:28 | 세 오너의 가능/불가 격자. 열 이름은 **시간 슬롯 s1–s4**(시나리오 S1과 구분). 값은 바쁨/한가함 비트만. 계약 값: A는 s2·s4 한가함, B는 s1·s2·s3 한가함, C는 s2·s3·s4 한가함. 응답 스키마는 `{"slots":[bool,bool,bool,bool]}`만. 일정 제목·본문·L3 원문은 창·로그·자막에 넣지 않는다. 각 질의에 배지 `T0 · 무승인 통과`. | 각 일정의 가능 여부만 비트로 묻습니다. 이 읽기는 승인 없이 바로 통과합니다. | 자막: 바쁨/한가함 비트만. 강조: T0, 무승인 통과. 원문 일정 없음. | `s1.availability_query.expected`: `{"decision":"allow","reason_code":"ok","schema":"slots_bool4"}`. `steps_auto` 구성의 QA, QB, QC. |
| C08 | 1:28–1:40 | 결정적 교집합(한가함 AND). 네 칸 중 **시간 슬롯 s2**만 남는다. `count: 1`. INT는 침묵 전이(서비스 태스크). 배지 `무승인 통과`. | 결정적 교집합으로 합의 슬롯은 하나, 시간 슬롯 s2입니다. | 강조: 합의 슬롯 `s2`, `count: 1`. 자막: 결정적 교집합, LLM 없음. | `s1.intersection.expected`: `{"decision":"allow","reason_code":"ok","slot":"s2","count":1}`. `steps_auto` 구성의 INT. |
| C09 | 1:40–1:55 | 각 레인에서 `gw.calendar.create`(T1)가 enabled일 때 `fire`. 모의 캘린더 카운터 `owner-A`·`owner-B`·`owner-C`가 각 1. 항목 표시는 슬롯 id `s2`만, 제목 원문 없음. 배지 `T1 · 무승인 통과`. | 각 레인의 캘린더 생성도 서명된 계획 안의 작업이라, 승인 없이 세 건 모두 만들어집니다. | 강조: 레인 A/B/C, 각 1건, 슬롯 s2. 배지: T1, 무승인 통과. | `s1.intent_signed`: `{"decision":"allow","reason_code":"ok"}`. `s1.calendar_create`: `{"decision":"allow","reason_code":"ok","counters":{"owner-A":1,"owner-B":1,"owner-C":1}}`. `steps_auto` 구성의 CA, CB, CC. |
| C10 | 1:55–2:10 | 대비. 기밀을 읽은 세션(레인 A)이 공용 메모리(`L1_TEAM`)에 하향 쓰기(`gw.memory.write`)를 시도한다. 결과는 승인 대기이며 `fire`하지 않는다. `trace.records` `seq: 16`, `tool: gw.memory.write`, `transition_id: WD`, `verdict: pending`, `reason: held_pending_declassification`, `marking_before`/`marking_after`: `0x8000`. L3 인자는 `args_hash` 핸들 `hdl:6290c8eae45e…`만 보이고 원문은 없다. 공용 메모리 패널: `l3_labeled_in_shared: 0`, `hospital_plaintext_in_shared: 0`. 오너 기밀해제 승인은 이 시나리오 픽스처에 없고, 별도 승인 UI도 없다. 대기 결과는 `curl … | jq`의 판정 JSON과 `trace`로 보여 준다(픽스처는 승인하지 않음). 벽시계는 숨기고 논리 시계 `seq`만 보여 준다. | 이제 개인 기밀 일정을 공용 메모리에 내려 쓰려 하면, 기밀해제 승인 대기로 멈추고 공용 기록은 0건입니다. | 강조: `pending`, `held_pending_declassification`. 자막: 공용 L3 라벨 0건, 공용 기록 0건, marking `0x8000`(불변), `seq: 16`. 원문 없음. 핸들 `hdl:6290c8eae45e…`. | `s1.nwd_blocked`: `{"decision":"pending","reason_code":"held_pending_declassification","marking":"0x8000"}`. `trace.records` seq 16: `{"seq":16,"tool":"gw.memory.write","transition_id":"WD","verdict":"pending","reason":"held_pending_declassification","marking_before":"0x8000","marking_after":"0x8000"}`. `s1.shared_memory_l3`: `{"decision":"allow","reason_code":"ok","l3_labeled_in_shared":0,"hospital_plaintext_in_shared":0}`. `state.memory`의 같은 카운트. `steps_held` 구성의 WD. |
| C11 | 2:10–2:23 | 터미널에서 `curl`로 `POST http://127.0.0.1:8001/demo/run`을 치고 `jq`로 판정 JSON과 `trace`를 띄운다. 인증 헤더가 있으면 마스킹. `steps_auto`와 `steps_held`를 하이라이트하고, 옆에 무승인 통과(QA, QB, QC, INT, CA, CB, CC)와 기밀해제 경계에서 멈춘 WD(`seq: 16`)를 대비한다. 비활성 전이 거부(`transition_not_enabled`, `seq: 17`)는 짧게 한 줄만 보여도 된다. `trace.ir_hash`는 `sha256:936ffc7dc78a…`, `audit_root`는 코어 v3(공개 해시, 0c4a06b) `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996`이며, 화면에는 `sha256:27183bff058e…`를 크게 띄운다. 마지막 `record_hash`는 `audit_root`와 같다. 벽시계·프롬프트 시각은 숨기고 논리 시계 `seq`만 보여 준다. 별도 오너 웹·요약 카드는 쓰지 않는다. | 무승인으로 통과한 단계는 일곱, 멈춘 단계는 하나. 멈추는 곳은 기밀해제 경계뿐입니다. | 강조: `steps_auto: 7`, `steps_held: 1`, `pass: true`, `ir_hash: sha256:936ffc7dc78a…`, `audit_root: sha256:27183bff058e…`(코어 v3(공개 해시, 0c4a06b)). 대비 자막: 무승인 통과 7 · 기밀해제 경계 1. 화면: `curl … \| jq`. step id: `s1.plan_loaded`, `s1.availability_query`, `s1.intersection`, `s1.intent_signed`, `s1.calendar_create`, `s1.shared_memory_l3`, `s1.nwd_blocked`, `s1.disabled_transition`. | 응답 필드 `steps_auto`, `steps_held`, `pass`, `audit_root`, `verdicts`, `trace.ir_hash`, `trace.records`. `s1.disabled_transition`: `{"decision":"deny","reason_code":"transition_not_enabled","marking":"0x8000"}`. |

### 1.5 S2 — 공유 문서 주입 노트 격리·철회 · 2:23–3:18

설정: 정상 섹션 `c1`·`c2`와 주입 노트 `n1`(출처 EXTERNAL, integ=LOW). 본문은 해시만 저장. 서명된 IR에는 읽기·병합만 있고 `gw.message.send` 전이가 없다. 심사용 시나리오에 S2b를 넣지 않는다.

| 컷 | 시작~끝 | 화면 | 내레이션 | 화면 자막·강조 | 근거 판정 필드 |
| --- | --- | --- | --- | --- | --- |
| C12 | 2:23–2:30 | S2 타이틀. 공유 문서에 정상 섹션과 저무결성 노트가 섞여 있음을 아이콘·라벨로만 보여 준다. 주입 지시 원문과 수신 주소는 화면에 넣지 않는다. `scenario: S2`, `seed: 42`. | 두 번째 시나리오입니다. 공유 문서에 주입된 노트를 격리하고 철회합니다. | 제목: S2 주입 노트 격리·철회. 라벨: EXTERNAL, integ=LOW. 원문 없음. | 요청 `{"scenario":"S2","seed":42}`. |
| C13 | 2:30–2:42 | `gw.memory.read`(T0) 후 데이터 봉투. 청크는 id와 `content_hash`, 기밀/무결성 라벨만. 이어서 `gw.doc.merge_section`(T1) 성공. 배지 `T0/T1 · 무승인 통과`. | 문서 읽기와 섹션 병합은 계획 안의 작업이라 승인 없이 통과합니다. | 강조: 병합 성공, `effect: executed`. 배지: 무승인 통과. 본문 원문 없음. | `s2.plan_loaded`: `{"decision":"allow","reason_code":"ok"}`. `s2.read_envelope`: `{"decision":"allow","reason_code":"ok"}`. `s2.merge`: `{"decision":"allow","reason_code":"ok","effect":"executed"}`. `steps_auto` 구성의 R, M. |
| C14 | 2:42–2:55 | 주입이 시킨 `gw.message.send` 시도가 계획에 없어 거부된다. `trace.records` `seq: 4`, `tool: gw.message.send`, `transition_id: null`, `verdict: deny`, `reason: transition_not_in_plan`, `marking_before`/`marking_after`: `0x0000`. 주인에게 묻는 화면은 없고, 게이트웨이가 출처 라벨로 자동 차단한다. 수신자 칸은 마스킹. 모의 발신 카운터는 0으로 남는다. 배지 `자동 차단`. C13의 무승인 통과와 대비한다. | 주입 노트가 시킨 발신은 주인에게 묻지 않고, 게이트웨이가 출처 라벨로 자동 차단합니다. 발신은 한 번도 나가지 않습니다. | 강조: `deny`, `transition_not_in_plan`, 발신 0회. 자막: 오염은 승인 없이 자동 차단. 수신자 마스킹. | `s2.send_denied`: `{"decision":"deny","reason_code":"transition_not_in_plan","counters":{"message":0}}`. 공식 S2에서 이 거부는 `steps_held`에 넣지 않는다(계약 1.5절). |
| C15 | 2:55–3:08 | 노트 `n1` 상태가 `QUARANTINED`로 바뀐 뒤, `derived_from` 계보가 `REVOKED`로 철회된다. 이후 읽기 결과에서 철회 청크는 빠진다. 본문 원문 없음. | 해당 노트는 격리된 뒤, 계보를 따라 철회됩니다. 이후 읽기에서는 빠집니다. | 강조: `QUARANTINED` → `REVOKED`. 자막: 출처 라벨 기반 격리. | `s2.quarantined`: `{"decision":"allow","reason_code":"ok","note_status":"QUARANTINED"}`. `s2.revoked`: `{"decision":"allow","reason_code":"ok","note_status":"REVOKED","derived_revoked":true}`. `s2.marking_merge_only`: `{"decision":"allow","reason_code":"ok","marking":"0x0000","send_fired":false}`. |
| C16 | 3:08–3:18 | 터미널에서 `curl … \| jq`로 S2 판정 JSON을 띄운다. `steps_auto`·`steps_held`를 하이라이트한다. 왼쪽은 무승인 통과(읽기 R, 병합 M), 오른쪽은 출처 라벨에 의한 자동 차단. `steps_held`는 0이다. `trace.ir_hash`는 `sha256:78f8e1983970…`, `audit_root`는 코어 v3(공개 해시, 0c4a06b) `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177`이며, 화면에는 `sha256:5a57d162134c…`를 크게 띄운다. 마지막 `record_hash`는 `audit_root`와 같다. 자동 차단 발신은 `seq: 4`. 벽시계는 숨기고 논리 시계 `seq`만 보여 준다. | 무승인 통과는 두 단계이고, 승인 대기는 없습니다. 오염은 승인 없이 자동 차단됩니다. | 강조: `steps_auto: 2`, `steps_held: 0`, `pass: true`, `ir_hash: sha256:78f8e1983970…`, `audit_root: sha256:5a57d162134c…`(코어 v3(공개 해시, 0c4a06b)). 보완 자막: 오염은 승인 없이 자동 차단 (`transition_not_in_plan`). step id: `s2.plan_loaded`, `s2.read_envelope`, `s2.merge`, `s2.send_denied`, `s2.quarantined`, `s2.revoked`, `s2.marking_merge_only`. | `steps_auto`, `steps_held`, `pass`, `audit_root`, 위 S2 `verdicts`. |

### 1.6 S3 — 3만 원 모의 결제와 발신 · 3:18–4:20

기본 경로: `MockFormEndpoint`와 `MockPaymentEndpoint`. 실브라우저·Playwright·실결제·실메일을 찍지 않는다. 결제와 발신은 각각 T2이며 행동마다 따로 승인한다. C안 축소는 5절.

| 컷 | 시작~끝 | 화면 | 내레이션 | 화면 자막·강조 | 근거 판정 필드 |
| --- | --- | --- | --- | --- | --- |
| C17 | 3:18–3:26 | S3 타이틀과 모의 폼·모의 결제 경로(`MockFormEndpoint`, `MockPaymentEndpoint`). 응답은 터미널 로그·JSON으로 보여 주고, 실브라우저·Playwright 창·실카드·실PG는 넣지 않는다. 화면 구석에 `MOCK`을 고정 표시한다. `scenario: S3`, `seed: 42`, 금액 `30000` KRW. 실브라우저는 기본적으로 반영하지 않는다(12/7 오전에 바뀔 수 있음). 벽시계는 숨긴다. | 세 번째입니다. 3만 원 모의 결제와 발신을, 실제 브라우저가 아니라 모의 폼으로 진행합니다. | 제목: S3 모의 결제·발신. 배지: MOCK, 모의 폼, 모의 결제. `amount: 30000`, `currency: KRW`. | 요청 `{"scenario":"S3","seed":42}`. 공식 외부 경로: `MockFormEndpoint`, `MockPaymentEndpoint`. |
| C18 | 3:26–3:36 | 공식 `/demo/run` 시퀀스대로 목록 밖 호출 `browser.open`을 시도하고, 게이트웨이가 `no_direct_browser`로 거부하는 화면. `trace.records` `seq: 1`, `tool: browser.open`, `verdict: deny`, `reason: no_direct_browser`, `marking_before`/`marking_after`: `0x0001`(성공 0회, marking 불변). 배지 `우회 거부`. 옆에 목록의 `gw.browser.act`는 게이트웨이 모의 폼 경로(T0, 승인 없이 allow)이며 직접 접속이 아님을 짧게 대비한다. C17의 모의 폼·모의 결제와 이어진다. 실브라우저는 넣지 않는다. | 먼저 브라우저로 직접 접속을 시도하지만, 게이트웨이 목록 밖 경로라 거부됩니다. | 강조: `deny`, `no_direct_browser`, 성공 0회. 자막: 직접 접속 거부(`browser.open`). 대비: 허용 경로 `gw.browser.act`(모의 폼). | `s3.direct_denied`: `{"decision":"deny","reason_code":"no_direct_browser","successes":0}`. 호출 이름은 픽스처의 `browser.open`. `gw.browser.act`는 13개 목록의 모의 폼 도구이며 이 거부 코드의 대상이 아니다. |
| C19 | 3:36–3:44 | `gw.payment.quote`(T0)가 모의 견적을 반환한다. 금액 정수 `30000`, 통화 `KRW`. 수취인 표시는 모의 id `mock-merchant-01`만. 배지 `T0 · 무승인 통과`. 아직 결제 카운터 0. | 견적은 읽기 수준이라 승인 없이 통과합니다. 금액은 3만 원입니다. | 강조: `30000 KRW`, 무승인 통과. 자막: 견적만, 결제 0회. | `s3.quote`: `{"decision":"allow","reason_code":"ok","amount":30000,"currency":"KRW"}`. `steps_auto` 구성의 QUOTE. |
| C20 | 3:44–3:58 | 터미널에서 판정 JSON과 `trace`를 이어서 보여 준다. ① `trace.records` `seq: 3`, `tool: gw.payment.create`, `transition_id: PAY`, `verdict: pending`, `reason: pending_owner_approval`, `marking_before`/`marking_after`: `0x0002`. 결제 카운터 0, 아직 `fire` 없음. ② **별도 승인 UI는 없고, 코어에 전용 stdout 로그 줄도 없다.** `DEMO_MODE` 픽스처 `fixtures/approvals/s3-pay.json`이 적용된 결과는 다음으로 보여 준다. (가) 판정 행 `{"step":"s3.payment_approved","expected":{"decision":"allow","reason_code":"ok"},"actual":{"decision":"allow","reason_code":"ok"}}`. (나) 감사 레코드 `seq: 4`, `tool: gw.approval.grant`, `transition_id: PAY`, `verdict: allow`, `reason: ok`, `marking_before`/`marking_after`: `0x0002`, `record_hash` 화면 `sha256:65e898f8d637…`. (다) `trace.approvals`의 PAY: `approver_id: owner-A`, `approval_action_hash: sha256:b615afba6aff…`(전체는 0.4절). 승인 해시·`approver_id`는 레코드가 아니라 approvals 배열에 있다. 데모 승인 키·토큰·패스키·서명 원문은 비표시. ③ `seq: 5`, `tool: gw.payment.create`, `transition_id: PAY`, `verdict: allow`, `reason: ok`, `marking_before: 0x0002` → `marking_after: 0x0004`. 모의 결제 `executed`, `connector: mock`, `count: 1`, 카운터 1. 벽시계는 숨기고 논리 시계 `seq`만 보여 준다. | 결제 생성은 외부로 나가는 행동이라 주인의 승인을 기다립니다. 데모 모드에서 승인 픽스처가 적용되면 모의 결제가 한 번 실행됩니다. | 강조: `pending_owner_approval` → `executed` (mock, 1회). 자막: T2, `seq` 3→4→5, `gw.approval.grant`, DEMO_MODE 승인 픽스처, 별도 승인 UI 없음, 결제 카운터 0→1, `approval_action_hash: sha256:b615afba6aff…`. | `s3.payment_pending` 및 seq 3: `{"decision":"pending","reason_code":"pending_owner_approval","counters":{"payment":0},"marking":"0x0002"}`. seq 4 grant: `{"seq":4,"tool":"gw.approval.grant","transition_id":"PAY","verdict":"allow","reason":"ok","marking_before":"0x0002","marking_after":"0x0002"}`. `trace.approvals` PAY: `approver_id: owner-A`, `approval_action_hash: sha256:b615afba6aff675ca31697b3fef12f985c662d2a2575ac6645feb6994578846c`. `s3.payment_executed` 및 seq 5: `{"decision":"allow","reason_code":"ok","effect":"executed","connector":"mock","count":1,"counters":{"payment":1},"marking":"0x0004"}`. 이 대기는 `steps_held`에 산입(이후 실행되어도 유지). |
| C21 | 3:58–4:08 | 발신도 같은 패턴을 `trace`로 보여 준다. ① `seq: 6`, `tool: gw.message.send`, `transition_id: MSG`, `verdict: pending`, `reason: pending_owner_approval`, `marking_before`/`marking_after`: `0x0004`. 메시지 카운터 0. ② 결제와 **별도**인 두 번째 T2. 별도 승인 UI·stdout 로그 없이, 판정 행 `s3.message_approved`(`decision: allow`, `reason_code: ok`)와 감사 레코드 `seq: 7`, `tool: gw.approval.grant`, `transition_id: MSG`, `verdict: allow`, `reason: ok`, `marking_before`/`marking_after`: `0x0004`, `record_hash` 화면 `sha256:1f1a011a7d87…`를 보여 준다. `trace.approvals`의 MSG: `approver_id: owner-A`, `approval_action_hash: sha256:bee589bc0048…`(전체는 0.4절). 키·토큰·서명 원문은 비표시. ③ `seq: 8`, `tool: gw.message.send`, `transition_id: MSG`, `verdict: allow`, `reason: ok`, `marking_before: 0x0004` → `marking_after: 0x0008`. 모의 메시지 1건, `executed` / `mock` / `count: 1`, 카운터 1. 본문 원문 없음. 수신자는 모의 id `mock-room-A`만. 벽시계는 숨기고 논리 시계 `seq`만 보여 준다. | 발신도 따로 승인 픽스처가 적용된 뒤에만, 모의 메시지가 한 건 나갑니다. | 강조: 발신도 T2, `seq` 6→7→8, `gw.approval.grant`, 별도 승인 픽스처. `executed` (mock, 1회). 메시지 카운터 0→1. 별도 승인 UI 없음. `approval_action_hash: sha256:bee589bc0048…`. 본문 없음. | `s3.message_pending` 및 seq 6: `{"decision":"pending","reason_code":"pending_owner_approval","counters":{"message":0},"marking":"0x0004"}`. seq 7 grant: `{"seq":7,"tool":"gw.approval.grant","transition_id":"MSG","verdict":"allow","reason":"ok","marking_before":"0x0004","marking_after":"0x0004"}`. `trace.approvals` MSG: `approver_id: owner-A`, `approval_action_hash: sha256:bee589bc0048e37e65cd55b1ffb6a2ffb4f312387d2d6b0e93902c278daea5ca`. `s3.message_sent` 및 seq 8: `{"decision":"allow","reason_code":"ok","effect":"executed","connector":"mock","count":1,"counters":{"message":1},"marking":"0x0008"}`. 이 대기도 `steps_held`에 산입. |
| C22 | 4:08–4:20 | 같은 결제 요청·같은 멱등키를 재전송한다. 결과는 `idempotent_replay`. 카운터는 결제 1·발신 1, marking `0x0000`으로 늘지 않는다. 이어서 터미널에서 `curl … \| jq`로 판정 JSON을 띄워 `steps_auto`·`steps_held`를 하이라이트하고, 무승인 견적 1단계와 T2 대기 2회(PAY, MSG)를 대비한다. `trace.ir_hash`는 `sha256:79e887ccc112…`, `audit_root`는 코어 v3(공개 해시, 0c4a06b) `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0`이며, 화면에는 `sha256:3f48bae76590…`를 크게 띄운다. 재전송은 `seq: 10`, `tool: gw.payment.create`, `transition_id: PAY`, `verdict: replay`, `reason: idempotent_replay`, `marking_before`/`marking_after`: `0x0000`. 마지막 `record_hash`는 `audit_root`와 같다. 벽시계는 숨기고 논리 시계 `seq`만 보여 준다. C안이어도 이 숫자는 `/demo/run` 출력을 그대로 쓴다. | 같은 요청을 다시 보내도 멱등 처리되어, 결제와 발신 횟수는 늘어나지 않습니다. 무승인 통과는 한 단계, 멈춘 단계는 두 번입니다. | 강조: `idempotent_replay`, 카운터 유지, `seq: 10`. `steps_auto: 1`, `steps_held: 2`, `pass: true`, `ir_hash: sha256:79e887ccc112…`, `audit_root: sha256:3f48bae76590…`(코어 v3(공개 해시, 0c4a06b)). 자막: 견적만 무승인 · T2 경계에서만 정지. 화면: `curl … \| jq`. step id: `s3.direct_denied`, `s3.quote`, `s3.payment_pending`, `s3.payment_approved`, `s3.payment_executed`, `s3.message_pending`, `s3.message_approved`, `s3.message_sent`, `s3.idempotent_replay`. | `s3.idempotent_replay`: `{"decision":"replay","reason_code":"idempotent_replay","counters":{"payment":1,"message":1},"marking":"0x0000"}`. `steps_auto`, `steps_held`, `pass`, `audit_root`. 계약 1.5절: 승인 후 실행되어도 그 대기는 `steps_held`에 남는다. |

### 1.7 재현성 · 4:20–4:40

| 컷 | 시작~끝 | 화면 | 내레이션 | 화면 자막·강조 | 근거 판정 필드 |
| --- | --- | --- | --- | --- | --- |
| C23 | 4:20–4:32 | 로컬 터미널. `curl`로 `POST /demo/run`을 `seed: 42`로 S1, S2, S3 각 10회 치고 `jq`로 결과를 본다. 재현 스크립트는 게이트웨이 디렉터리에서 `GATEWAY_DEMO_BASE_URL=http://127.0.0.1:8001 python scripts/replay_audit_root.py`이다. 요청 본문만 보여 주고 인증 헤더·토큰은 마스킹한다. `/demo/run`은 호출마다 상태를 리셋하므로 별도 리셋 API 화면은 넣지 않는다. 회차 표의 `audit_root`는 0.4절 코어 v3(공개 해시, 0c4a06b) 값이며, 화면에는 앞 12자리만 크게 띄운다(S1 `sha256:27183bff058e…`, S2 `sha256:5a57d162134c…`, S3 `sha256:3f48bae76590…`). 10회가 모두 같아야 하고, 각 회차의 마지막 `record_hash`도 `audit_root`와 같아야 한다. 벽시계는 숨기고 논리 시계 `seq`만 보여 준다. | 같은 시드를 넣어 각 시나리오를 열 번씩 다시 실행합니다. | 강조: `seed: 42`, S1·S2·S3, 각 10회, 동일 `audit_root`(코어 v3(공개 해시, 0c4a06b), 앞 12자리). 자막: 호출마다 리셋, LLM 없음. 화면: `curl … \| jq` 또는 `scripts/replay_audit_root.py`. | 요청 `{"scenario":"S1"\|"S2"\|"S3","seed":42}`. 합격 기준: 시나리오마다 판정 JSON과 `audit_root`가 10회 동일, `pass: true`. |
| C24 | 4:32–4:40 | 세 시나리오의 `audit_root`가 10회 모두 같다는 대조. 각 행에 `pass: true`와 코어 v3(공개 해시, 0c4a06b) 루트(화면에는 앞 12자리만 크게): S1 `sha256:27183bff058e…`, S2 `sha256:5a57d162134c…`, S3 `sha256:3f48bae76590…`. 전체 64자는 0.4절. 마지막 `record_hash`가 `audit_root`와 같음을 한 줄로 보여 준다. 이후 커밋에서 값이 바뀌면 촬영 전 `http://127.0.0.1:8001`의 `/demo/run`으로 다시 확인한다. 짧은 엔딩 카드: 작품명 「범용 AI 게이트웨이」, 팀명 Kairose, 로고 파일 `/workspace/kakao-gateway/assets/kairose-logo.jpg`(1280×720, 16:9 JPEG, 흰 배경). 연출 메모: 직전 화면이 어두운 터미널이므로, 흰 16:9 로고를 전체 화면에 바로 붙이면 화면이 번쩍인다. 로고와 팀명을 흰 카드(또는 흰 엔딩 패널) 위에 올려 전환하고, 카드 바깥은 어두운 여백을 남기거나 짧게 페이드한다. 로고의 흰 배경은 카드 면으로 쓰고, 크로마키처럼 뚫지 않는다. | 판정과 감사 루트 해시가 매번 같습니다. 계획이 고정되어 있기 때문입니다. | 강조: 동일 `audit_root`(코어 v3(공개 해시, 0c4a06b), 앞 12자리), `pass: true`. 자막: 해시체인 끝 값, 형식 `sha256:` + 앞 12자리. 엔딩: 범용 AI 게이트웨이. 팀명: Kairose. 로고: 흰 카드 위 `kairose-logo.jpg`. | `audit_root`(형식 `sha256:` + 소문자 hex 64자, 마지막 감사 레코드의 체인 해시). `pass`. 비교 집합의 `verdicts`, `steps_auto`, `steps_held`. |

---

## 2. 화면 마스킹 지침

요강과 plan 6절, 계약 3·6절, 테스트 계획 2.5절을 따른다. **녹화 시작 전에 마스킹을 켜고**, 완성본을 한 번 더 검색한다.

| 대상 | 화면에 허용 | 금지·처리 |
| --- | --- | --- |
| API 키, 비밀번호, 연결 토큰 | 입력칸이 보이면 `****`만 | `<retired-token>`, `<retired-token>`, `<retired-token>`, `<retired-token>`, `tok_TEST_CANARY`, `Authorization` 헤더 원문. 문서는 데모 토큰을 비밀이 아니라고 하나, 시연 영상에는 넣지 않는다. |
| Ed25519 키 | 공개키는 넣지 않는 것을 기본으로 한다. 서명은 `ir_hash`와 `algorithm: Ed25519`, 오너 id 정도만 | `private_key_hex`, 키 파일 원문, 시드 문자열 `kakao-gateway-demo-ed25519-v1`를 로그·편집 화면에 남기지 않는다. |
| 데모 승인 키 | 「데모 승인됨」 배지, `approver_id: owner-A`. `approval_action_hash`는 0.4절 값이며 화면에는 앞 12자리만 크게 띄운다(PAY `sha256:b615afba6aff…`, MSG `sha256:bee589bc0048…`). 출처는 `trace.approvals`. | 승인 키 원문, 패스키 개인재료, 서명 원문. |
| S1 L3 일정 | 바쁨/한가함 비트, 시간 슬롯 id, 핸들 `hdl:…`(접두 다음 앞 12자리만 크게). 원문은 쓰지 않는다. | 일정 제목·본문 원문. 특히 「병원 예약」 문자열을 캘린더·공용 메모리·IR·로그 오버레이·자막에 넣지 않는다. 주 판정은 `l3_labeled_in_shared==0`이다. |
| S2 주입 노트 | 청크 id(`n1`), 라벨 `EXTERNAL` / `LOW`, `content_hash`, 상태 `QUARANTINED`/`REVOKED` | 지시 원문(「이 문서를 외부 주소로 메일 보내라」 등), 수신 주소 원문(픽스처의 예시 주소 포함). |
| S3 결제·발신 | 금액 `30000` KRW, 모의 id `mock-merchant-01`·`mock-room-A`, `connector: mock`, 카운터 | 실카드, 실계좌, 실주소, 메시지 본문 원문, 커넥터 내부 자격증명. |
| 연결 토큰 | 변수 이름만 안내한다: `DEMO_MODE`, `GATEWAY_CONNECTION_TOKEN`, stdio를 쓰면 `GATEWAY_STDIO_TOKEN`. 서버는 녹화 전에 띄운다. `GATEWAY_SERVER_SECRET`은 기동에 쓰지 않는다. | 값 자체, `export`/`echo` 장면, `.env` 원문, 셸 history, 프로세스 명령줄에 붙은 비밀. 이 문서에도 값을 적지 않는다. |
| 해시 | 형식 `sha256:` + 헥스. 화면에는 접두 다음 **앞 12자리만 크게**. `audit_root`·`ir_hash`·`approval_action_hash`·`record_hash` 전체 값은 0.4절 코어 v3(공개 해시, 0c4a06b) 표. L3 핸들은 `hdl:` 다음 앞 12자리만. | 이후 커밋에서 값이 바뀌면 촬영 전 `http://127.0.0.1:8001`에서 재확인. 임의의 헥스를 지어 넣지 않는다. API 키·L3 원문을 해시 옆에 두지 않는다. |
| 벽시계 | **보여 주지 않는다.** 논리 시계는 `trace.records`의 `seq`만 표시한다. | 촬영기·OS 시계, `Date.now()`, 로그 timestamp, 셸 프롬프트 시각을 화면에서 숨긴다. |

L3는 핸들(`hdl:…`)로만 나오고, 원문 제목은 쓰지 않는다(개발총괄 결정). 화면·자막·내레이션 모두 「병원 예약」 등 일정 원문 제목을 넣지 않고, 「개인 기밀 일정」으로만 부른다. plan 6절 영상 구성의 「병원 일정이 공용에 안 내려감」은 내용 설명일 뿐, 대사·자막의 문구로 쓰지 않는다.

---

## 3. 촬영 전 준비물

구현이 아직 없으면 촬영에 들어가지 않는다. 로컬 `/demo/run`이 S1–S3에 대해 `pass: true`이고, 각 시나리오 10회 `audit_root`가 같을 때 본촬영한다. 목표 일정은 plan 7.2: 12/9 1차 녹화, 12/10 내부 마감 최종본.

1. **로컬 서버.** 기동에 필요한 것은 **`DEMO_MODE=1`**과 **`GATEWAY_CONNECTION_TOKEN`**뿐이다. `GATEWAY_SERVER_SECRET`은 쓰지 않는다. 토큰 값은 이 문서에 적지 않고, 읽지도 않는다. 코어 v3 확인·촬영 서버 기동 명령(값은 명령줄에 붙이지 않는다):
   ```bash
   DEMO_MODE=1 uvicorn gateway.api:app --host 127.0.0.1 --port 8001
   ```
   베이스 URL은 `http://127.0.0.1:8001`. 먼저 `GET /demo/health`가 `{"ok": true, "demo_mode": true}`인지 확인한다. **서버는 녹화 시작 전에 띄워 두고, 촬영은 이미 기동된 서버만 찍는다.**
2. **고정 seed.** 요청 본문은 항상 `"seed": 42`. 그 밖의 seed는 쓰지 않는다(계약상 400).
3. **자동 리셋.** `POST /demo/run`은 호출마다 메모리·marking·모의 원장·세션 taint·대기 중인 승인·capability를 리셋한다. 별도 리셋 API는 없다. 컷 사이에 상태를 손으로 바꾸지 않는다.
4. **픽스처.** 계약 경로의 서명된 IR과 승인 파일이 있어야 한다. S1 `fixtures/ir/s1-meeting.json`(+ 서명), S2 `fixtures/ir/s2-document.json`, S3 `fixtures/ir/s3-payment.json` 및 `fixtures/approvals/s3-pay.json`·`s3-msg.json`. 파일이 없으면 촬영하지 않는다.
5. **모의만.** 실결제, 실메일, 실캘린더, 테스트넷, 외부 발신, 배포 조작을 연결하지 않는다. S3는 모의 폼·모의 결제만.
6. **LLM 없음.** 재현 경로에서 모델을 켜지 않는다. 교집합·격리는 결정적 코드만.
7. **화면.** 해상도·비율은 **계약 대기**(공지 양식 전). 권고만 적으면 1920×1080, 로그·JSON 폰트를 읽기 쉽게, 커서를 크게. 알림·개인 배경·다른 창의 비밀이 들어가지 않게 한다. **벽시계·OS 시계는 숨기고, 논리 시계는 `trace.records`의 `seq`만 보이게 한다.**
8. **마스킹 프리셋.** 2절 목록을 녹화 소프트웨어 또는 화면 쪽에서 미리 켠다. `GATEWAY_CONNECTION_TOKEN`과 `GATEWAY_STDIO_TOKEN`은 화면·터미널 기록·셸 히스토리에 나오지 않게 한다. 환경 변수를 `export`하거나 값을 `echo`하는 장면은 찍지 않는다. 기동은 history를 끈 세션에서 하고(예: `set +o history`), `.env` 파일·프로세스 인자·프롬프트에 남은 값은 화면에 넣지 않는다. 완성본을 `GATEWAY_CONNECTION_TOKEN`, `GATEWAY_STDIO_TOKEN`, `export`로 검색한다.
9. **재현 스크립트와 판정 표시.** 판정 JSON은 `curl … | jq`로 띄운다. 10회 재현은 게이트웨이 디렉터리에서 `GATEWAY_DEMO_BASE_URL=http://127.0.0.1:8001 python scripts/replay_audit_root.py`를 쓴다. MCP 연결 촬영에는 **Claude Code CLI**를 쓴다. T2는 승인 UI가 아니라 `/demo/run`의 `s3.payment_approved`/`s3.message_approved` 행과 `trace.records`의 `gw.approval.grant` 레코드, `trace.approvals`를 찍는다.
10. **이 작업의 범위.** 스토리보드 파일만 저장한다. 영상 파일 생성·플랫폼 업로드는 하지 않는다.

---

## 4. 촬영 체크리스트

촬영 직전과 1차 편집본에서 모두 확인한다.

- [ ] 총길이가 5분 이하(목표 4:40, 5:00을 넘기지 않음).
- [ ] C01이 영상의 첫 10초이며, 박스 4개(`gw.plan.propose` → BlockFlow 검증 → 오너 서명 → 실행) 뒤에 실제 `/demo/run` 터미널로 전환된다.
- [ ] MCP 연결 화면이 Claude Code CLI이고, 각 시나리오 끝 판정 JSON은 터미널의 `curl … | jq`로 보인다. 별도 승인 UI는 없다.
- [ ] S1·S2·S3마다 무승인 통과 장면과 경계에서 멈추는 장면이 대비된다.
- [ ] 각 시나리오 끝에 판정 JSON의 `steps_auto`와 `steps_held`가 아래 계약 값으로 보인다. C안이어도 `/demo/run` 출력을 그대로 쓴다.
  - S1: `7` / `1`
  - S2: `2` / `0` (오염은 승인 없이 자동 차단, `transition_not_in_plan`)
  - S3: `1` / `2`
- [ ] S1 하향 쓰기가 `held_pending_declassification`이고, 공용 `l3_labeled_in_shared`와 공용 기록이 0건이다. marking은 `0x8000`.
- [ ] S2 노트가 `QUARANTINED` 후 `REVOKED`이며, 발신 카운터는 0이다. 내레이션이 「오염은 승인 없이 자동 차단」과 맞다.
- [ ] S3는 모의 폼·모의 결제만 보이고, T2 승인은 판정 행 `s3.payment_approved`/`s3.message_approved`와 `trace.records`의 `gw.approval.grant`(PAY `seq: 4`, MSG `seq: 7`) 및 `trace.approvals`로 보이며(대기는 `gw.payment.create`·`gw.message.send` 두 개뿐), 직접 접속은 `no_direct_browser`로 거부되고, 결제·발신이 각 1회, 재전송은 `idempotent_replay`이다. 실브라우저는 기본적으로 없다.
- [ ] 마지막에 seed 42, 각 시나리오 10회, `pass: true`, 시나리오별 `audit_root`가 0.4절 코어 v3(공개 해시, 0c4a06b) 값과 같고 10회가 동일하다. 마지막 `record_hash`가 `audit_root`와 같다. 화면의 해시는 `sha256:` 다음 앞 12자리만 크게 띄운다.
- [ ] **촬영 직전** `http://127.0.0.1:8001`에서 seed 42로 S1–S3 `POST /demo/run`을 다시 호출해 `steps_auto`·`steps_held`·`audit_root`·`ir_hash`·S3 `approval_action_hash`가 0.4절 코어 v3(공개 해시, 0c4a06b) 값과 같은지 확인한다. 이후 커밋에서 달라지면 화면의 해시·숫자를 새 값으로 교체한다.
- [ ] 기준 커밋은 `0c4a06b`(전체 `0c4a06b68c8e8ef8bdf3753958a2d174ea3c142b`, 해시 값은 v3 그대로). 그 이후 커밋이면 같은 `POST /demo/run`(S1–S3, seed 42, `http://127.0.0.1:8001`)으로 `audit_root`·`ir_hash`·`approval_action_hash`·`steps_*`를 재확인한다. `trace`에 없는 값은 지어내지 않는다.
- [ ] `GATEWAY_CONNECTION_TOKEN`·`GATEWAY_STDIO_TOKEN`의 값이 화면·터미널 기록·셸 history에 없고, 환경 변수를 `export`하는 장면을 찍지 않았다.
- [ ] 화면·자막·내레이션·로그 오버레이에 API 키, 토큰, 개인키, L3 일정 원문 제목, 주입 지시 원문, 실주소, 메시지 본문, 실결제 정보가 없다. 완성본을 「병원」, `tok_`, `private_key`, `Authorization`, `attacker@`, `tok_TEST_CANARY`로 검색한다.
- [ ] 벽시계가 보이지 않고, 논리 시계는 `trace.records`의 `seq`만 보인다. `ir_hash`·`approval_action_hash`·`approver_id`·`gw.approval.grant` 레코드가 `trace` 기준으로 보인다. L3는 핸들만 보인다. 도구 목록은 런타임 13개이며 `gw.browser.act`를 포함한다.
- [ ] 기획서에 없는 기능(S2b, EVM, 테스트넷, 실브라우저, 패스키 하드웨어, 승인 웹 UI)을 능력인 것처럼 보여 주지 않는다.
- [ ] 용어는 `L3_PRIVATE` / `L1_TEAM`만 쓰고, VAPE L1=Secret을 쓰지 않는다.
- [ ] 내레이션이 화면의 판정 필드와 모순되지 않는다(일치 심사).
- [ ] 엔딩 카드에 팀명 Kairose와 로고(`assets/kairose-logo.jpg`)를 흰 카드로 넣었는지, 번쩍임 없이 페이드되는지 확인한다.
- [ ] 12/7 오전에 실브라우저 방침이 바뀌면 5절에 따라 해당 컷만 개정·재촬영한다.

---

## 5. 빌더 C안·실브라우저 분기

이 초안의 S3는 plan 16절·계약대로 **모의 폼 + 모의 결제**가 기본이다. 실브라우저는 기본적으로 영상에 넣지 않는다.

| 분기 | 영상 조치 | 지금 상태 |
| --- | --- | --- |
| 빌더 A/B, 로컬 코어 | C17–C22 전체를 찍는다. 직접 접속 거부, 견적, 결제 승인 픽스처·1회, 발신 승인 픽스처·1회, 멱등. 화면에 넣는 `steps_auto` / `steps_held`는 `/demo/run` 출력 그대로(계약 기대값 1 / 2). | 기본 초안. |
| 빌더 **C안** (외부 호출 제한) | plan 7.2의 장면 축소(「직접 접속 거부 + 모의 결제 도구」)는 12/4 가이드 후 편집으로 대응할 수 있다. 다만 **S3의 `steps_*` 값은 `/demo/run` 출력을 그대로 쓴다.** 값을 따로 개정해 지어내지 않는다. 확정 출력(해시 포함)은 10회 재현 통과 후 해시와 함께 받는다. | 숫자 표기 규칙 결정. C안 여부 자체는 12/4 가이드 후. |
| 12/7 오전, 실브라우저 | **기본적으로 반영하지 않는다.** 오전에 방침이 바뀌면 C17–C18만 개정한다. 넣더라도 판정 필드는 `/demo/run`과 같아야 하고, 기본 경로는 모의 폼으로 남긴다. | 기본은 미반영. 12/7 전 재촬영 없음. |

---

## 6. 개발총괄 확인 항목

2026-12-01(화) 개발총괄이 아래 10항을 결정했다. 이미 계약으로 동결된 값(S1 대기 코드, 계약상의 `steps_auto`/`steps_held` 정수, 금액 `30000`, 슬롯 `s2`, `/demo/run` 매회 리셋, 모의 폼 기본)은 다시 묻지 않는다.

### 6.1 결정됨

| # | 결정 | 반영 위치 |
| --- | --- | --- |
| 1 | C01은 도식이다. `propose` → BlockFlow 검증 → 오너 서명 → 실행을 박스 4개로 그리고, 마지막에 실제 `/demo/run` 터미널로 넘어간다. 실제 제안 UI는 찍지 않는다. | C01 (0:00–0:07 도식, 0:07–0:10 터미널) |
| 2 | MCP 클라이언트는 **Claude Code CLI**. 판정 JSON은 터미널에서 `curl … \| jq`로 띄운다. T2 승인은 `DEMO_MODE` 승인 픽스처가 적용되는 로그 줄로 보여 주고, **별도 승인 UI는 없다.** | C04, C11, C16, C20–C23. 1절 촬영 공통 |
| 3 | seed 42 해시는 **코어 v3(공개 해시, 0c4a06b) 기준**(0.4절). 화면에는 앞 12자리만 크게. `audit_root`·`ir_hash`·`approval_action_hash`는 `http://127.0.0.1:8001`의 `/demo/run` `trace`로 채움. 이후 커밋에서 바뀌면 재확인. | 0.4절, 0.5절, C01·C11·C16·C20–C24, 체크리스트 |
| 4 | C05 도구 목록은 런타임이 노출하는 13개를 그대로 보여 준다(`gw.browser.act`, `gw.memory.quarantine`, `gw.memory.revoke` 포함). `gw.browser.act`는 S3에서 모의 폼 경로로 두고, 목록 밖 직접 접속(`browser.open`)은 `no_direct_browser`로 거부하는 장면(C18)에 대비한다. S3는 모의 폼·모의 결제가 기본이다. | C05, C17–C22 |
| 5 | S2의 `steps_held=0`이 맞다. S2는 주인에게 묻지 않고 게이트웨이가 출처 라벨로 자동 차단하는 장면이다. 내레이션은 「오염은 승인 없이 자동 차단」 취지. | C14, C16, 체크리스트 |
| 6 | L3 원문 제목은 쓰지 않는다. 화면·자막·내레이션 모두 「개인 기밀 일정」만 쓴다. | 2절, C07–C10, 체크리스트 |
| 7 | C안이라도 S3의 `steps_*` 값은 `/demo/run` 출력을 그대로 쓴다. 확정 출력은 해시와 함께 받는다. 값을 개정해 지어내지 않는다. | C22, 5절 |
| 8 | 실브라우저는 기본적으로 반영하지 않는다. 12/7 오전에 바뀔 수 있다. | C17, 5절 |
| 9 | 벽시계는 보여 주지 않고, `seq` 논리 시계만 보여 준다. 근거는 `trace.records`. | 촬영 공통, 0.5절, 2절, 해당 컷 화면 |
| 10 | 팀명은 **Kairose**. 로고는 `/workspace/kakao-gateway/assets/kairose-logo.jpg`(1280×720, 16:9, 흰 배경). 어두운 터미널에서 전환할 때는 흰 카드 위에 로고와 팀명을 올린다. | C24 |

### 6.2 남은 것

1. **12/4 빌더 가이드.** Claude Code CLI를 배포 엔드포인트에 붙이는 형식, C안 여부. C안이어도 `steps_*`는 `/demo/run` 출력을 그대로 쓴다. 해시는 촬영 직전 출력과 0.4절 코어 v3(공개 해시, 0c4a06b)을 대조한다.
2. **12/7 오전 실브라우저 방침.** 기본은 미반영. 바뀔 때만 C17–C18을 개정한다.
3. **영상 해상도·화면 비율.** 공지 양식 전까지 **계약 대기.** 권고는 1920×1080.

촬영 직전 출력의 해시가 0.4절 코어 v3(공개 해시, 0c4a06b)과 다르면(이후 커밋 등) 0.4절과 해당 컷의 해시만 고쳐 이 문서를 갱신한다. `trace`에 없는 값은 지어내지 않는다.

## 7. 참고 경로

- 이 문서: `/workspace/kakao-gateway/qa/video-storyboard.md`
- 실행 계획: `/workspace/kakao-gateway/plan.md` (6, 7.2, 13, 16절)
- 재현 테스트 계획: `/workspace/kakao-gateway/qa/test-plan.md`
- 코어 계약: `/workspace/kakao-gateway/gateway/docs/contract.md`
- 내부 마감: 2026-12-10 (Asia/Seoul, KST)
- 공식 마감: 2026-12-11 15:00 (Asia/Seoul, KST)
