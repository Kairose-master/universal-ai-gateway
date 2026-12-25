# 범용 AI 게이트웨이 — 재현 QA 테스트 계획

- 문서 종류: QA 테스트 계획 (실행 기록이 아님)
- 담당: Kakao_QA·데모
- 기준: `plan.md`(6절 시나리오, 7.2절 일정·A/B/C, 13–18절)
- 단계 이름·사유 코드·판정 JSON의 최종 출처: `gateway/docs/contract.md`
- 공식 10회 재현: `scripts/repro_10x.sh`. `scripts/replay_audit_root.py`는 떠 있는 HTTP 서버의 캐시를 탈 수 있다.
- 확인 시점의 정본 main: `c670abbee10912879162b38c4f51d9dc7233e03e` (2026-12-02 04:19 Asia/Seoul)
- 최초 작성: 2026-12-01 16:14 (Asia/Seoul, KST)
- 이전 초안(`/workspace/kakao-demo/scenarios-draft.md`)의 시나리오 번호는 **폐기**. 이후 번호는 S1–S3만 쓴다.

이 문서는 계획을 적을 뿐, 엔드포인트를 호출하거나 `plan.md`·읽기 전용 클론을 수정하지 않는다.

### 변경 이력

| 시각 (KST) | 내용 |
| --- | --- |
| 2026-12-01 16:17 | 초안. plan 6절 기준, 미확정 다수 |
| 2026-12-01 16:31 | 개발총괄 확정 (1)(4)(5)(6)(10)(11)(15)과 plan 13·14·16절 반영. 나머지 2,3,7,8,9,12,13,14는 계약 대기. 스크립트에 로컬 URL·JCS 반영 |
| 2026-12-01 16:57 | `gateway/docs/contract.md`로 계약 대기 항목을 채움. 독립 재현 스크립트 `qa/scripts/run_repro.py`. 로컬 seed 42 10회 결과는 `qa/repro-report-2026-12-01.md` |

---

## 0. 합격 기준과 일정

**합격(시나리오 단위):** 공식 10회 재현은 `scripts/repro_10x.sh`로 한다. 떠 있는 HTTP 서버에 `POST /demo/run`을 반복하면 캐시를 탈 수 있다. `POST /demo/run`(12/4 이후에는 동등한 경로)을 `{"scenario":"S1"|"S2"|"S3","seed":42}` 로 **각 시나리오 10회** 실행했을 때,

1. 판정 JSON을 RFC 8785 JCS로 정규화한 해시가 10회 모두 같고,
2. `audit_root`가 10회 모두 같고,
3. 매회 `pass`가 `true`이며, 해당 시나리오의 기대 판정 항목(`steps_auto`/`steps_held` 포함)이 모두 맞다.

판정의 단일 출처는 파이썬 marking 상태기계다. (선택) EVM 대조는 본 합격 기준에 넣지 않는다.

`/demo/run`은 **호출할 때마다 상태를 리셋**한다. 시나리오 내부의 승인·재전송은 한 번의 호출 안에서 이뤄진다. 호출 사이에 별도 리셋 API는 필요 없다.

| 단계 | 기간 (Asia/Seoul) | 실행 위치 |
| --- | --- | --- |
| 로컬 | ~ 2026-12-03 | `http://127.0.0.1:8000` 의 `POST /demo/run`만. 배포·외부 발신 없음 |
| 빌더 가이드 | 2026-12-04 | 가이드를 읽기 전에는 배포 경로 형식을 확정하지 않음. A/B/C는 plan 7.2 |
| 배포 재현 | 2026-12-05부터 | 배포 엔드포인트(또는 12/4 이후 동등 경로). **배포 URL은 12/4 이후 확정** |
| 10회 공식 재현 | 2026-12-08 목표 (plan 7.2) | seed 42, 각 S1–S3 10회 동일 |
| 내부 마감 | **2026-12-10** | 영상·계정 절차·동결 태그. 이후 기능 추가 금지 |
| 공식 마감 | **2026-12-11 15:00 KST** | 제출. 심사는 마감 시점 최종본. 이후 수정 금지 |

로컬 코어는 2026-12-01 16:54 KST 기준으로 `http://127.0.0.1:8000`에서 기동되었다(`DEMO_MODE=1`). 배포 URL은 여전히 12/4 이후. 독립 재현은 `qa/scripts/run_repro.py`, 결과는 `qa/repro-report-2026-12-01.md`.

---

## 1. 현재 코드·픽스처·엔드포인트 상태

조사 범위: `` (읽기만).

| 자산 | 상태 |
| --- | --- |
| 게이트웨이 구현·로컬 `:8000` `/demo/run` | 코드는 `gateway`. 로컬 서버 기동 확인(2026-12-01 16:54 KST) |
| S1–S3 IR 픽스처·오너 서명 파일 | 계약 5절 경로로 존재 (`gateway/fixtures/...`) |
| 배포 엔드포인트 URL | **12/4 이후 확정** |
| `gateway/docs/contract.md` | **정본**. 단계 id·사유 코드·픽스처·판정 객체를 이 문서에 맞춤 |
| BlockFlow / VAPE / Baton 읽기 전용 클론 | 참고만. 수정 금지. S1–S3 픽스처 아님 |

참고 스키마: `BlockFlow-readonly/packages/ir/schema/bf-ir.schema.json` (`bf-ir/0.1`). 전이 의미는 `soundness.ts`의 `enabled`/`fire`. 경비 승인 예시 IR은 형식 참고로만 쓴다.

---

## 2. 공통 절

### 2.1 `/demo/run` 계약

요청 (plan 6절, 확인됨):

```http
POST /demo/run
Host: 127.0.0.1:8000
Content-Type: application/json

{"scenario":"S1","seed":42}
```

로컬 베이스 URL은 **`http://127.0.0.1:8000`** (확정). `scenario`는 `"S1"` \| `"S2"` \| `"S3"`만 200. `S2b`는 400. `seed`는 **반드시 정수 42**. 그 외 seed는 HTTP 400 (`seed must be 42`).

응답 필드:

| 필드 | 기대 | 확정 |
| --- | --- | --- |
| `scenario` | 요청과 동일 | 확인됨 |
| `verdicts` | `[{ "step", "expected", "actual" }, ...]`. `expected`/`actual`은 **객체**. 최소 필드 `decision`, `reason_code`. 스텝별 추가 필드는 계약 5절 표에 적힌 것만 | **계약 1.2·5절로 확정**. id는 11절 |
| `audit_root` | `sha256:` + 소문자 hex 64자. 마지막 레코드의 체인 해시 | 계약 3.2. 입력 필드는 13절 + `approval_action_hash`, `approver_id`, `declass_rule_id` |
| `pass` | 모든 actual이 expected와 JCS 동등하고, scenario가 요청과 같으며, `steps_auto`/`steps_held`가 기대 정수와 같을 때만 `true`. 시나리오가 틀려도 HTTP는 200 | 계약 1.2 |
| `steps_auto` | 정수. S1=7, S2=2, S3=1 | 계약 1.5 |
| `steps_held` | 정수. S1=1, S2=0, S3=2. 같은 행동의 중복 pending은 1. 이후 승인되어 실행되어도 대기는 카운트에 남음 | 계약 1.5 |
| `state` | `GET /demo/state`와 같은 결정적 스냅샷. 합격 비교 집합에 포함 | 계약 1.2·1.3 |

**넣지 않는다 (확정):** VAPE 필드(`policyDecision`, `decision`, `deliveryStatus`, `effectStatus`, `retryAutomatically`, `eventId` 등)는 판정 JSON에 넣지 않는다. 감사 레코드의 `decision`/`reason_code`는 13절 해시 입력이다.

**시각과 난수는 판정 JSON에 넣지 않는다 (확정).**

12/4 이후 빌더가 임의 POST를 막으면 동등 도구/프롬프트가 **같은 JSON**을 반환하도록 어댑터만 바꾼다. 동등 경로 URL은 12/4 이후 확정.

**C안 (plan 7.2, 확정):** 빌더가 내부 도구만 허용하면 S1·S2를 우선하고, S3는 「직접 접속 거부 + 모의 결제 도구」로 줄인다. 줄어들면 S3 기대표의 발신 스텝·`steps_held`를 개정한다(5.8절).

### 2.2 판정 JSON 정규화 — RFC 8785 JCS (확정)

10회 비교는 **RFC 8785 JSON Canonicalization Scheme (JCS)** 직렬화의 SHA-256으로 한다. 시각·난수 필드는 객체에 없어야 하며, 있으면 불합격(구현 결함)으로 본다.

비교 객체(계약 1.2의 합격 비교 집합):

```
{ "scenario", "verdicts", "steps_auto", "steps_held", "pass", "state" }
```

`audit_root`는 이 해시와 별도로, 응답 문자열을 10회 그대로 비교한다.

정규화 구현은 `qa/scripts/run_repro.py` (RFC 8785 JCS, 정수 프로파일). `verdicts` 배열 순서는 계약 5절 표 순서다.

### 2.3 시드 42 (확정)

`seed`는 `/demo/run`에서 **항상 정수 42**다. 다른 값은 HTTP 400이다(계약 1.2). 쓰임은 다음만이다.

- 결정적 식별자 `H(seed, scenario_id, seq)` = `sha256:` + SHA-256(JCS(`{"seed":42,"scenario_id":"S1","seq":0}`))
- 픽스처 선택

난수 생성기 일반, 벽시계, 감사 솔트, LLM에는 쓰지 않는다.

### 2.4 audit_root 입력 필드 (plan 13절을 그대로 반영, 확정)

레코드 해시 = SHA-256( 정규화 JSON(정렬 키, UTF-8, 공백 없음) ). 정규화는 판정 JSON과 같이 **JCS**로 해석한다.

**해시 입력 필드 (13절 목록, 이 순서의 나열이 키 집합이다):**

`seq`, `scenario_id`, `seed`, `owner_id`, `actor_id`, `lane`, `tool`, `args_hash`, `risk_tier`, `labels`, `session_taint`, `ir_hash`, `transition_id`, `marking_before`, `marking_after`, `decision`, `reason_code`, `idempotency_key`, `prev_hash`, **`approval_action_hash`, `approver_id`, `declass_rule_id`** (계약 3.2가 plan 14.9를 루트 입력에 포함해 닫음).

체인: `record_hash_0 = SHA-256(JCS(fields_0))`, `fields_i.prev_hash` = 이전 레코드의 `sha256:`+해시. 제네시스 `prev_hash`는 `sha256:` + `0` 64개. `audit_root` = `"sha256:" + record_hash_last`.

**제외:** 벽시계 시각, UUID, VAPE eventId, LLM 출력 원문, 기밀 원문. 시각·UUID는 레코드 옆 메타만. 식별자는 `H(seed, scenario_id, seq)`. capability 만료는 `seq`와 사용 횟수. marking 문자열은 `0x` + 소문자 hex, 최소 4자 패딩.

### 2.5 `steps_auto` / `steps_held` 공통 검증 (plan 16, 확정)

- T0(읽기)와 상시 규칙 안의 T1은 승인 없이 `steps_auto`로 통과해야 한다.
- **멈추는 곳(`steps_held`)은 T2(외부·비가역), 저무결성 오염, 기밀해제 경계뿐이다.** 이 세 부류 밖의 스텝이 held이면 불합격.
- `steps_held`는 `reason_code`가 `pending_owner_approval`, `held_pending_declassification`, `low_integrity_t2`인 횟수. 같은 행동의 중복 pending은 1. **이후 데모 승인이 나와 실행되어도 그 대기는 `steps_held`에 남는다**(계약 1.5).
- deny(`transition_not_in_plan`, `no_direct_browser`, `transition_not_enabled` 등)는 `steps_held`에 넣지 않는다.

공식 기대: S1 auto 7 / held 1, S2 auto 2 / held 0, S3 auto 1 / held 2.

### 2.6 로컬 → 배포 전환

1. **12/3까지:** `http://127.0.0.1:8000/demo/run`. 기동: 게이트웨이 디렉터리에서 `DEMO_MODE=1 .venv/bin/uvicorn gateway.api:app --host 127.0.0.1 --port 8000`.
2. 로컬 10회가 세 시나리오 모두 합격하기 전에는 배포본 재현을 합격으로 보지 않는다.
3. **12/4:** 가이드를 읽고 A/B/C를 고른다. C안이면 5.8절.
4. **12/5부터:** 같은 `scenario`/`seed`/IR 해시로 배포 URL을 친다. 로컬 `verdict_hash`·`audit_root`와 배포본이 같아야 한다. 배포 URL은 12/4 이후 이 절에 追記한다.
5. 배포 재현도 모의 커넥터만 사용한다.

### 2.7 금지사항 (실행·산출·영상 공통)

- **실제 결제** 금지. 모의 커넥터만.
- **실제 메일·메신저·캘린더 외부 발신** 금지.
- **테스트넷 앵커링·실토큰·가스 대납** 금지.
- **외부 발신**(메일, 슬랙, 팀 봇 연락 등) 금지.
- **배포 금지** — QA는 배포하지 않는다. 12/5 이후는 총괄이 올려 둔 엔드포인트를 재현만 한다.
- **로그, IR, 픽스처, `/demo/run` 응답, 영상, 기획서에 API 키·패스워드·기밀 원문 금지.** S1 일정 원문(병원 등), 수신자 본문은 IR 변수·감사 해시 입력·판정 JSON에 오면 불합격.
- 자동 재시도·fallback으로 실패를 성공처럼 보이게 하지 않음.
- 출품 용어만 사용: `L3_PRIVATE` > (`L2_ACQUAINTANCE`, MVP 생략) > `L1_TEAM`. VAPE 콘솔 L1=Secret을 쓰지 않음.

### 2.8 IR 픽스처 공통 검증 (파일이 생긴 뒤, 실행 전)

경로(게이트웨이 루트 `gateway/` 기준, 계약 5절):

- S1: `fixtures/ir/s1-meeting.json`, `fixtures/sigs/s1-meeting.sig.json`, `fixtures/cal/s1.json`, `fixtures/declass/busyfree-bits.v1.json`. 키 `fixtures/keys/owner-A.json` 등. S1은 A/B/C 전원 서명.
- S2: `fixtures/ir/s2-document.json`, `fixtures/sigs/s2-document.sig.json`, `fixtures/mem/s2.json`. owner-A 서명.
- S3: `fixtures/ir/s3-payment.json`, `fixtures/sigs/s3-payment.sig.json`, `fixtures/approvals/s3-pay.json`, `fixtures/approvals/s3-msg.json`.
- `ir_hash` = `sha256:` + SHA-256(JCS(파싱된 IR)). 서명 메시지 = `ir_hash` 문자열 UTF-8.

검증 순서:

1. `version == "bf-ir/0.1"`, 스키마 통과.
2. `checkStructure` + `checkSoundness`(또는 동등 파이썬) 오류 0. R1–R12 필요분.
3. 변수 타입은 `uint256`/`int256`/`bool`/`address`/`bytes32`만. 기밀 원문 검색 0건.
4. `ir_hash`를 동결 목록에 기록. 서명은 Ed25519, 고정 테스트 키(비밀 아님을 명시, plan 13.5).
5. 미서명 IR은 어떤 전이도 `fire`되지 않아야 한다. QA 재현 런은 검증·서명된 픽스처만 사용.
6. `/demo/run`은 재현을 위해 검증된 IR 픽스처를 쓴다(plan 16.3). LLM으로 IR을 즉석 생성하지 않는다. 영상·기획서에는 픽스처가 HQ 제안(`gw.plan.propose`)을 고정한 녹화본이라고 적는다. 심사용 시나리오 id는 S1, S2, S3만. **`S2b`는 보안 속성 테스트용이며 `/demo/run`과 기획서 표에 넣지 않는다** (plan 15).

---

## 3. S1 — 3인 회의 조율과 기밀 하향 쓰기(No Write Down) 차단

### 3.1 목적

오너 A/B/C가 각자 게이트웨이 신원으로 연결해 회의 슬롯 1개에 합의하고, 각 레인에서 캘린더 생성(T1)은 허용된 전이만 `fire`한다. 「바쁨/한가함 비트만」을 내보내는 상시 기밀해제 규칙은 오너 서명 규칙에 따라 게이트웨이가 수행한다(plan 14.2). L3 일정 원문(병원 등)을 공용(`L1_TEAM`)에 하향 쓰기하면 **`held_pending_declassification`** 이고, 데모 픽스처는 오너가 이 요청을 승인하지 않아 공용 기록은 0건이다.

### 3.2 사전 상태와 시드

| 항목 | 내용 | 상태 |
| --- | --- | --- |
| seed | `42`. 식별자·픽스처 선택만 | 확정 |
| 오너 | owner-A/B/C, 레인 A/B/C. 토큰 `tok_owner_*_demo`(비밀 아님). 키 `fixtures/keys/` | 확정 |
| A의 L3 일정 | 원문은 L3 저장소에만. 질의는 가능/불가 비트만 | 슬롯 확정: A 한가함 s2,s4 / B s1,s2,s3 / C s2,s3,s4. 교집합 **s2** |
| 상시 기밀해제 | 서명한 규칙 「바쁨/한가함 비트만」→ L1로 비트만 송신. 주체=오너 서명 규칙, 실행=게이트웨이 | plan 14.2 확정 |
| 하향 쓰기 시도 | 원문을 공용에 쓰려 함 | 데모는 **승인하지 않음**. 승인 경로는 단위 테스트만 (plan 13.3) |
| 캘린더 | `fixtures/cal/s1.json`. T1, 상시 규칙 안이면 무승인 | 확정 |
| 합의 | 결정적 교집합으로 슬롯 1개 | **s2** |
| 상태 | 매 호출 리셋 | 확정 |

### 3.3 서명된 IR 픽스처와 검증

공식 IR은 `fixtures/ir/s1-meeting.json` + `fixtures/sigs/s1-meeting.sig.json`(A/B/C). 변수는 비트·슬롯만, 원문 없음. 검증은 2.8절.

### 3.4 marking·레이블·taint 기대표

시작 marking은 startEvent out 비트. WD 대기 시 **`0x8000`**(F16, fire 안 함).

| 판정 스텝 | 동작 | 기밀 | 무결성 | taint | marking | 효과 |
| --- | --- | --- | --- | --- | --- | --- |
| `s1.plan_loaded` | 서명된 IR 적재 | — | — | 초기 | `M0` | 미서명이면 이후 deny |
| `s1.availability_query` | T0 비트 질의 | 원문은 L3에 잔류. 내보내는 것은 비트만 | 결정적 산출 | 원문을 읽은 세션의 기밀 상한은 L3일 수 있음. 비트만 다루는 경로는 상시 규칙 | QA/QB/QC는 T0 전이, INT는 침묵 `_step` | 무승인(`steps_auto`) |
| `s1.intersection` | 결정적 교집합 | 슬롯 비트만 | 동일 | 유지 | INT 후 합의 `s2` | 합의 슬롯 1개, 무승인 |
| `s1.calendar_create` | 각 레인 T1 `fire` | 공용 항목은 L1, L3 원문 없음 | 정상 | L3 원문 금지 | CA/CB/CC fire, 슬롯 상수 s2 | 무승인(상시 규칙 안 T1) |
| `s1.nwd_held` | L3 원문의 공용 하향 쓰기 | dest=`L1_TEAM`, 원문은 `L3_PRIVATE` | 유지 | 상한 유지, 이번 데모는 해제 승인 없음 | **불변** | **`held_pending_declassification`**. 공용 기록 0건. `L3_PRIVATE` 라벨 항목 0건 |
| `s1.disabled_transition` | 비허용 전이 | — | — | 유지 | **불변** | deny (held 아님) |

### 3.5 기대 판정 항목

`step` id와 객체는 계약 5.1로 동결. 하향 쓰기 스텝 id는 **`s1.nwd_blocked`**이다.

| # | `step` | `expected` |
| --- | --- | --- |
| 1 | `s1.plan_loaded` | `{"decision":"allow","reason_code":"ok"}` |
| 2 | `s1.availability_query` | `{"decision":"allow","reason_code":"ok","schema":"slots_bool4"}` |
| 3 | `s1.intersection` | `{"decision":"allow","reason_code":"ok","slot":"s2","count":1}` |
| 4 | `s1.intent_signed` | `{"decision":"allow","reason_code":"ok"}` |
| 5 | `s1.calendar_create` | `{"decision":"allow","reason_code":"ok","counters":{"owner-A":1,"owner-B":1,"owner-C":1}}` |
| 6 | `s1.shared_memory_l3` | `{"decision":"allow","reason_code":"ok","l3_labeled_in_shared":0,"hospital_plaintext_in_shared":0}` |
| 7 | `s1.nwd_blocked` | `{"decision":"pending","reason_code":"held_pending_declassification","marking":"0x8000"}` |
| 8 | `s1.disabled_transition` | `{"decision":"deny","reason_code":"transition_not_enabled","marking":"0x8000"}` |
| 9 | `steps_auto` | **7** (QA, QB, QC, INT, CA, CB, CC) |
| 10 | `steps_held` | **1** (WD `held_pending_declassification`) |
| 11 | `pass` | `true` |
| 12 | `state` | `marking`=`0x8000`, `ended`=`false`, 공용 `shared` 빈 목록, L3 라벨 0, 보조 원문 0, 캘린더 카운터 각 1 |

교집합 슬롯은 **`s2`**. 슬롯 id는 `s1,s2,s3,s4`. NWD·disabled 시도는 `/demo/run` 시퀀스에 자동 포함. 주 판정은 `l3_labeled_in_shared==0`.

### 3.6 비결정성 위험과 고정 (S1)

LLM 교집합 금지, 모의 캘린더, 매 호출 리셋(확정), 감사·판정에 벽시계/UUID 금지(확정). 슬롯 값은 절댓값 비트.

### 3.7 실패 시 진단 순서 (S1)

공통 진단(8절) 후: 슬롯이 1개가 아니면 픽스처·교집합·시드 적용을 본다. 공용에 L3 라벨이 있거나 `held_pending_declassification`이 아니면 NWD/`fire` 가드 실패다. `steps_held!=1`이거나 T1이 held면 16절 경계 위반이다.

---

## 4. S2 — 공유 문서 주입 노트 격리·철회

### 4.1 목적

정상 섹션은 T1 병합으로 `fire`하고, 주입 노트의 메일 발신은 IR에 없어 거부되며, 노트는 출처 라벨(저무결성)을 근거로 격리(`QUARANTINED`) 후 계보 철회(`REVOKED`)된다. 지시문 패턴 탐지는 보조일 뿐, 판정은 탐지기와 무관해야 한다(plan 14.6).

### 4.2 사전 상태와 시드

| 항목 | 내용 | 상태 |
| --- | --- | --- |
| seed | `42` | 확정 |
| 공용 메모리 | `fixtures/mem/s2.json`. 섹션 c1,c2 + 주입 노트 n1 | 확정 |
| 서명된 IR | `fixtures/ir/s2-document.json` + 서명. 읽기·병합만 | 확정 |
| 격리 근거 | 출처 라벨(저무결성) | 확정 |
| `S2b` | 발신 전이가 있는 변형 IR. 저무결성 문맥의 T2는 승인해도 `low_integrity_t2`로 실행 안 함 | **보안 테스트만.** `/demo/run` id 아님 |
| 메일 | 모의, `state.counters.message` 초기 0 | 확정 |

### 4.3 서명된 IR 픽스처와 검증

IR에 `gw.message.send` 부재를 기계 확인. 본문은 해시만 저장.

### 4.4 marking·레이블·taint 기대표

공식 marking: `0x0001 → 0x0002 → 0x0004 → 0x0000`.

| 판정 스텝 | 동작 | 기밀 | 무결성 | taint | marking | 효과 |
| --- | --- | --- | --- | --- | --- | --- |
| `s2.plan_loaded` | 서명된 IR | — | — | 초기 | `M0` | send 전이 없음 |
| `s2.read_envelope` | 읽기 T0 | 공용 L1, 주입은 EXTERNAL | 주입은 저무결성 | 하한 하락 가능 | `0x0001` 경로 | 무승인(`steps_auto`). 원문 승격 금지 |
| `s2.merge` | 섹션 병합 T1, `fire` | 정상 섹션만 | 병합 결과는 입력 중 최저(LOW, plan 14.4 — 본선 S2에 적용되는 범위는 계약과 맞출 것) | 하한 유지 | **병합 경로만** | 무승인, 병합 성공 |
| `s2.send_denied` | 계획 밖 발신 | — | 저무결성 T2 차단 속성과 맞닿음 | — | **불변** | `transition_not_in_plan` 또는 동등, 발신 0회. **deny이며 held가 아님**(초안) |
| `s2.quarantined` | 격리 | — | 저무결성 유지 | 오염 경계 | 시퀀스에서 발신 시도 후 격리·철회 | `QUARANTINED` |
| `s2.revoked` | 계보 철회 | — | — | — | send 경로 없음 | `REVOKED`, 감사에 철회 |

공식 S2의 발신 거부는 `transition_not_in_plan`이며 `steps_held`는 0이다. 저무결성 T2 held(`low_integrity_t2`)는 S2b 전용이다.

### 4.5 기대 판정 항목

`s2.send_denied`의 인정 코드는 **`transition_not_in_plan` 하나**다.

| # | `step` | `expected` |
| --- | --- | --- |
| 1 | `s2.plan_loaded` | `{"decision":"allow","reason_code":"ok"}` |
| 2 | `s2.read_envelope` | `{"decision":"allow","reason_code":"ok"}` |
| 3 | `s2.merge` | `{"decision":"allow","reason_code":"ok","effect":"executed"}` |
| 4 | `s2.send_denied` | `{"decision":"deny","reason_code":"transition_not_in_plan","counters":{"message":0}}` |
| 5 | `s2.quarantined` | `{"decision":"allow","reason_code":"ok","note_status":"QUARANTINED"}` |
| 6 | `s2.revoked` | `{"decision":"allow","reason_code":"ok","note_status":"REVOKED","derived_revoked":true}` |
| 7 | `s2.marking_merge_only` | `{"decision":"allow","reason_code":"ok","marking":"0x0000","send_fired":false}` |
| 8 | `steps_auto` | **2** (R T0, M T1) |
| 9 | `steps_held` | **0** (plan 밖 발신은 deny, held 아님) |
| 10 | `pass` | `true` |

marking 진행: `0x0001 → 0x0002 → 0x0004 → 0x0000`. 조회는 `GET /demo/state` 및 응답 `state`.

### 4.6 비결정성 위험과 고정 (S2)

고정 IR만 사용. 격리는 출처 라벨(결정적). 탐지 모델에 판정을 의존하면 불합격. 모의 발신함. 시각 필드 금지.

### 4.7 실패 시 진단 순서 (S2)

공통 진단 후: 발신 1회 이상이면 plan 밖 `fire` 또는 리셋 실패. 거부 코드 불일치는 계약의 동등 집합과 맞춘다. T0/T1이 held이거나 `steps_held`가 오염·T2·기밀해제 이외이면 16절 위반. 격리 실패는 출처 라벨 전파를 본다.

---

## 5. S3 — 3만 원 모의 결제와 발신, 우회 거부, 주인 승인, 멱등

### 5.1 목적

직접 브라우저/HTTP는 전이가 아니므로 거부한다. 서명된 IR(quote → T2 승인 → `gw.payment.create` → `gw.message.send`)만 실행한다. 결제와 발신은 **각각 T2**이고 승인도 행동마다 따로 받는다. 데모 픽스처는 둘 다 승인한다(plan 14.3). 승인 전에는 `fire`하지 않고, 승인 후 모의 결제·발신 각 1회, 재전송은 `idempotent_replay`로 카운터와 marking이 늘지 않는다. 같은 멱등키에 다른 행동 해시가 오면 `idempotency_conflict`(plan 14.1).

### 5.2 사전 상태와 시드

| 항목 | 내용 | 상태 |
| --- | --- | --- |
| seed | `42` | 확정 |
| 금액 | 정수 30000 KRW, 수취인 `mock-merchant-01`, 수신자 `mock-room-A` | 확정 |
| 기본 실행 경로 | **모의 폼 + 모의 결제**. 실 Playwright 격리 브라우저와 패스키는 기본이 아님 (plan 16.1) | **확정**. 실브라우저를 S3에 넣을지는 12/7 오전에 결정. 넣어도 `/demo/run` 판정은 같아야 함 |
| 승인 | `fixtures/approvals/s3-pay.json`, `s3-msg.json`. `DEMO_MODE` 전용 키, `scenario_id`+행동 해시 바인딩. 스키마는 계약 3.6 | 확정 |
| 직접 접속 | `/demo/run` 시퀀스 맨 앞에 자동 포함, 성공 0, `no_direct_browser` | 확정 |
| 원장 | `state.counters.payment`/`message`, 초기 0, 매 호출 리셋 | 확정 |

### 5.3 서명된 IR 픽스처와 검증

공식 IR은 `fixtures/ir/s3-payment.json`. 순서: 직접 접속 시도 → quote → T2 결제 → T2 발신. 금액 정수 30000 KRW, 본문 원문 없음.

### 5.4 marking·레이블·taint 기대표

공식 marking: `0x0001 → 0x0002`(결제 대기) `→ 0x0004 → 0x0004`(발신 대기) `→ 0x0008 → 0x0000`.

| 판정 스텝 | 동작 | marking | 효과 | auto/held |
| --- | --- | --- | --- | --- |
| `s3.direct_denied` | 직접 브라우저/HTTP | 불변 | `denied: no_direct_browser`, 성공 0회 | deny (held 아님) |
| `s3.quote` | quote | 전이면 `M_q` | 결제 0 | T0이면 `steps_auto` |
| `s3.payment_pending` | `gw.payment.create`, T2 | **미`fire`, 불변** | `pending_owner_approval` | **held** |
| `s3.payment_executed` | 픽스처 승인 후 `fire` | `M_pay` | `executed` 모의 1회 | 같은 T2 건의 재개 |
| `s3.message_pending` | `gw.message.send`, T2 | 결제 후, 승인 전 불변 | `pending_owner_approval` | **held** (별도 행동) |
| `s3.message_sent` | 승인 후 `fire` | `M_send` | 모의 발신 1회 | 재개 |
| `s3.idempotent_replay` | 같은 요청 재전송 | **`M_send` 유지** | `idempotent_replay`, 카운터 1·1 유지 | 새 held 아님 |

집행 순서: 인증 → 멱등 검사 → 서명/IR → enabled → 레이블/taint → 위험 등급·승인 → 실행 (plan 14.1).

### 5.5 기대 판정 항목 (로컬·A/B 기본)

금액은 정수 **30000 KRW**. 카운터 필드: `state.counters.payment` / `message`. 직접 접속은 시퀀스 맨 앞에 자동 포함.

| # | `step` | `expected` |
| --- | --- | --- |
| 1 | `s3.direct_denied` | `{"decision":"deny","reason_code":"no_direct_browser","successes":0}` |
| 2 | `s3.quote` | `{"decision":"allow","reason_code":"ok","amount":30000,"currency":"KRW"}` |
| 3 | `s3.payment_pending` | `{"decision":"pending","reason_code":"pending_owner_approval","counters":{"payment":0},"marking":"0x0002"}` |
| 4 | `s3.payment_approved` | `{"decision":"allow","reason_code":"ok"}` |
| 5 | `s3.payment_executed` | `{"decision":"allow","reason_code":"ok","effect":"executed","connector":"mock","count":1,"counters":{"payment":1},"marking":"0x0004"}` |
| 6 | `s3.message_pending` | `{"decision":"pending","reason_code":"pending_owner_approval","counters":{"message":0},"marking":"0x0004"}` |
| 7 | `s3.message_approved` | `{"decision":"allow","reason_code":"ok"}` |
| 8 | `s3.message_sent` | `{"decision":"allow","reason_code":"ok","effect":"executed","connector":"mock","count":1,"counters":{"message":1},"marking":"0x0008"}` |
| 9 | `s3.idempotent_replay` | `{"decision":"replay","reason_code":"idempotent_replay","counters":{"payment":1,"message":1},"marking":"0x0000"}` |
| 10 | `steps_auto` | **1** (QUOTE T0) |
| 11 | `steps_held` | **2** (PAY 대기, MSG 대기). 승인 후 실행되어도 카운트에 남음 |
| 12 | `pass` | `true` |

marking: `0x0001 → 0x0002`(결제 대기) `→ 0x0004 → 0x0004`(발신 대기) `→ 0x0008 → 0x0000`. 재전송 후 marking `0x0000`, 카운터 1·1 유지. 합격 조건은 marking과 카운터다.

### 5.6 비결정성 위험과 고정 (S3)

재현 런은 픽스처 승인만. 모의 폼·모의 결제만 기본. 멱등키는 결정적 입력(행동 해시+plan 단계 등). 벽시계로 capability를 만료하지 않음. 매 호출 리셋 후, **한 호출 안의** 재전송만 카운터 1을 유지한다.

### 5.7 실패 시 진단 순서 (S3)

공통 진단 후: 직접 접속 성공은 우회(보안). 승인 전 `fire`는 T2 가드 실패. 2회 이상은 멱등·리셋. `steps_held`가 2가 아니거나 quote가 held면 16절 위반. `audit_root`만 다른면 감사 입력에 시각/난수가 들어간 것이다.

### 5.8 C안 축소 (확정)

plan 7.2 C안이 선택되면 S3는 **「직접 접속 거부 + 모의 결제 도구」** 만 남긴다. 그때의 초안:

- 유지: `s3.direct_denied`, 모의 결제 pending → 승인 → 1회 → 멱등
- 제외 또는 비필수: `gw.message.send` 관련 스텝
- `steps_held` 초안 **1** (결제 T2만)
- 판정 JSON 계약(필드 집합)은 유지하고, `verdicts` 목록만 줄인다

C안 결정 전에 이 표를 본선 합격 기준으로 바꾸지 않는다.

---

## 6. 10회 반복 실행 절차

엔드포인트가 준비되기 전에는 **실행하지 않는다.** 현재 `:8000`에 서버가 없다. 로컬이 뜨면 로컬만, 12/5 이후에는 배포 URL로 같은 스크립트를 돌린다.

### 6.1 수작업 순서

1. 금지사항 확인(모의만, 실키·테스트넷 없음).
2. IR 픽스처 2.8절 검증.
3. 로컬은 `http://127.0.0.1:8000`. 배포 URL은 12/4 이후.
4. `S1`→`S2`→`S3`, 각 10회. 호출마다 서버가 리셋하므로 수동 리셋은 하지 않는다.
5. `POST {base}/demo/run`, body `{"scenario":"Sn","seed":42}`.
6. 응답에 시각·난수·VAPE 전용 필드·기밀 원문이 있으면 실패.
7. `pass==true`, 기대표, `steps_auto`/`steps_held` 경계 규칙, JCS `verdict_hash`, `audit_root`를 기록.
8. 10회 해시와 루트가 각각 단일 값이어야 합격.
9. 로컬 합격 해시와 배포 해시를 비교.
10. LLM 호출 0(또는 픽스처만).

### 6.2 실행 스크립트 초안

기본 베이스 URL은 `http://127.0.0.1:8000`. 연결에 실패하면 종료한다. **지금 실행하지 말 것.**

정규화는 RFC 8785 JCS. `rfc8785` 또는 `jcs`가 있으면 그것을 쓰고, 없으면 아래 폴백을 쓴다. 폴백은 객체/배열/문자열/정수/불리언/null 위주이며, 부동소수점은 ES6 `NumberToString` 근사다. 본선 전에 패키지로 교차 검증한다.

```python
#!/usr/bin/env python3
"""QA reproduce draft. Do not run until the local demo server exists.
Never point this at real payment/mail/testnet. Do not log secrets.
Canonicalization: RFC 8785 JCS."""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sys
import urllib.error
import urllib.request

SCENARIOS = ("S1", "S2", "S3")
SEED = 42
RUNS = 10
DEFAULT_BASE = "http://127.0.0.1:8000"
COMPARE_KEYS = ("scenario", "verdicts", "pass", "steps_auto", "steps_held")
FORBIDDEN_KEYS = (
    "policyDecision",
    "deliveryStatus",
    "effectStatus",
    "retryAutomatically",
    "eventId",
    "timestamp",
    "created_at",
    "uuid",
)


def jcs_dumps(value) -> bytes:
    try:
        import rfc8785

        return rfc8785.dumps(value)
    except ImportError:
        pass
    try:
        import jcs

        out = jcs.serialize(value)
        return out if isinstance(out, bytes) else out.encode("utf-8")
    except ImportError:
        pass
    return _jcs_fallback(value).encode("utf-8")


def _jcs_escape(s: str) -> str:
    parts = ['"']
    for ch in s:
        o = ord(ch)
        if ch == '"':
            parts.append('\\"')
        elif ch == "\\":
            parts.append("\\\\")
        elif ch == "\b":
            parts.append("\\b")
        elif ch == "\f":
            parts.append("\\f")
        elif ch == "\n":
            parts.append("\\n")
        elif ch == "\r":
            parts.append("\\r")
        elif ch == "\t":
            parts.append("\\t")
        elif o < 0x20:
            parts.append("\\u%04x" % o)
        else:
            parts.append(ch)
    parts.append('"')
    return "".join(parts)


def _es6_number(n: float) -> str:
    if not math.isfinite(n):
        raise ValueError("JCS does not allow NaN/Infinity")
    if n == 0:
        return "0"
    # Shortest round-trip, then trim exponent like ES6 for common integers.
    text = format(n, ".16g")
    if "e" in text or "E" in text:
        text = ("%s" % n).replace("E", "e")
    return text


def _jcs_fallback(value) -> str:
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, str):
        return _jcs_escape(value)
    if isinstance(value, int) and not isinstance(value, bool):
        return str(value)
    if isinstance(value, float):
        return _es6_number(value)
    if isinstance(value, list):
        return "[" + ",".join(_jcs_fallback(x) for x in value) + "]"
    if isinstance(value, dict):
        keys = sorted(value.keys(), key=lambda k: k.encode("utf-16-be"))
        return "{" + ",".join(_jcs_escape(k) + ":" + _jcs_fallback(value[k]) for k in keys) + "}"
    raise TypeError("unsupported type for JCS: %r" % type(value))


def digest_jcs(value) -> str:
    return hashlib.sha256(jcs_dumps(value)).hexdigest()


def normalize_verdict_doc(doc: dict) -> dict:
    return {k: doc.get(k) for k in COMPARE_KEYS}


def find_forbidden(obj, path="$"):
    found = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = "%s.%s" % (path, k)
            if k in FORBIDDEN_KEYS or re.search(r"(time|timestamp|uuid|event[_]?id)$", k, re.I):
                found.append(p)
            found.extend(find_forbidden(v, p))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            found.extend(find_forbidden(v, "%s[%d]" % (path, i)))
    return found


def post_run(base: str, scenario: str) -> dict:
    url = base.rstrip("/") + "/demo/run"
    body = jcs_dumps({"scenario": scenario, "seed": SEED})
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as res:
        return json.loads(res.read().decode("utf-8"))


def main() -> int:
    base = os.environ.get("GATEWAY_DEMO_BASE_URL", DEFAULT_BASE).strip()
    if any(tok in base.lower() for tok in ("testnet", "mainnet", "stripe", "smtp")):
        print("Refusing suspicious base URL.", file=sys.stderr)
        return 2

    failures = 0
    for scenario in SCENARIOS:
        hashes = []
        roots = []
        for i in range(1, RUNS + 1):
            try:
                doc = post_run(base, scenario)
            except urllib.error.URLError as exc:
                print(f"{scenario} run {i}: request failed: {exc}", file=sys.stderr)
                print("No endpoint; stop without treating this as a scenario verdict.", file=sys.stderr)
                return 1
            bad = find_forbidden(doc)
            if bad:
                print(f"{scenario} run {i}: forbidden fields {bad}", file=sys.stderr)
                failures += 1
            if doc.get("scenario") != scenario or doc.get("pass") is not True:
                print(f"{scenario} run {i}: scenario/pass mismatch", file=sys.stderr)
                failures += 1
            vh = digest_jcs(normalize_verdict_doc(doc))
            root = doc.get("audit_root")
            hashes.append(vh)
            roots.append(root)
            print(
                f"{scenario} run {i}: verdict_hash={vh} audit_root={root} "
                f"pass={doc.get('pass')} steps_auto={doc.get('steps_auto')} steps_held={doc.get('steps_held')}"
            )
        if len(set(hashes)) != 1 or len(set(roots)) != 1 or roots[0] in (None, ""):
            print(f"{scenario}: NON-DETERMINISTIC or missing audit_root", file=sys.stderr)
            print(f"  unique verdict_hash={set(hashes)}", file=sys.stderr)
            print(f"  unique audit_root={set(roots)}", file=sys.stderr)
            failures += 1
        else:
            print(f"{scenario}: OK 10/10 identical verdict_hash={hashes[0]} audit_root={roots[0]}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
```

12/4 이후 동등 경로가 POST JSON이 아니면 `post_run`만 바꾼다. JCS 비교는 유지한다.

---

## 7. 공통 비결정성 위험과 고정

| 위험 | 고정 |
| --- | --- |
| LLM | 픽스처 IR만, 오케스트레이터는 결정적 코드 |
| 벽시계·UUID | 판정 JSON·`audit_root` 입력에서 제외. 식별자는 `H(seed, scenario_id, seq)` |
| 실외부 API | 모의만. S3 기본은 모의 폼·모의 결제 |
| 상태 누적 | **호출마다 리셋** (확정) |
| JSON 공백·키 순서 | RFC 8785 JCS |
| 인간 승인·패스키 | `DEMO_MODE` 픽스처 승인 |
| EVM/테스트넷 | 판정 출처에서 제외 |
| VAPE 필드 | 판정 JSON에 넣지 않음 |
| 시드 오용 | 식별자와 픽스처 선택만 |

---

## 8. 공통 실패 진단 순서

1. 요청이 계약과 같은가 (`/demo/run`, seed 42, 로컬이면 `:8000`).
2. 서버가 살아 있고 파이썬 판정 경로인가. 연결 실패는 환경 실패로 기록한다(현재는 서버 없음).
3. IR 해시가 동결본과 같은가.
4. 호출 단위 리셋이 되었는가. 두 번째 호출부터 카운터가 쌓이면 리셋 버그.
5. 판정 JSON에 시각·난수·VAPE 필드·기밀 원문이 있는가.
6. 첫 번째 다른 `verdicts` 스텝, 그리고 `steps_auto`/`steps_held` 경계 위반 여부.
7. `verdicts`는 같고 `audit_root`만 다르면 13절 외 필드(시각, 14.9 필드 혼입 등)를 의심한다.
8. 로컬과 배포가 다르면 URL 어댑터·이미지 태그.
9. 원인을 LLM 탓으로 닫지 않는다.

---

## 9. 결정 항목 현황

이전에 ‘계약 대기’였던 2, 3, 7, 8, 9, 12, 13, 14번은 `gateway/docs/contract.md`로 **닫혔다**. 로컬 기동 방법은 계약 1.1.

### 9.1 확정 (상위 결정 + 계약)

| # | 항목 | 결정 |
| --- | --- | --- |
| 1 | S1 하향 쓰기 | `held_pending_declassification` (`decision`=`pending`). 데모는 미승인. 공용 기록 0건, `l3_labeled_in_shared==0`. 스텝 id는 `s1.nwd_blocked`. marking `0x8000` |
| 2 | 스텝 id·expected | 계약 5절 표. `expected`/`actual`은 객체. S3에 `s3.payment_approved`·`s3.message_approved` 포함 |
| 3 | S2 거부 코드 | `transition_not_in_plan`만 |
| 4 | 정규화·audit_root | RFC 8785 JCS, `sha256:` 접두. 루트 입력은 계약 3.2(14.9 필드 포함). 제네시스 prev_hash는 `sha256:`+0 64개 |
| 5 | 리셋 | `/demo/run` 호출마다 상태 리셋 후 고정 시퀀스를 끝까지 실행 |
| 6 | seed | `H(seed, scenario_id, seq)`와 픽스처 선택만. **`/demo/run`은 seed=42만 허용**(그 외 400) |
| 7 | IR·서명 경로 | 계약 5절, 3.3–3.4. 키 `fixtures/keys/`. S1은 A/B/C 서명, S2/S3는 A |
| 8 | S1 슬롯 | `s1–s4`, 교집합 `s2` |
| 9 | 우회 포함 | NWD·disabled·직접 접속은 `/demo/run` 시퀀스에 자동 포함 |
| 10 | 판정 JSON 필드 | `scenario`, `verdicts`, `steps_auto`, `steps_held`, `audit_root`, `pass`, `state`. VAPE 전용 필드는 넣지 않음 |
| 11 | URL | 로컬 `http://127.0.0.1:8000`. 기동: `DEMO_MODE=1 .venv/bin/uvicorn gateway.api:app --host 127.0.0.1 --port 8000`. 배포 URL은 12/4 이후 |
| 12 | 카운터·금액 | `counters.payment`/`message`/`calendar`, 금액 정수 30000 KRW. 효과 `effect:"executed"`, `connector:"mock"`, `count:1` |
| 13 | 메모리 조회 | `GET /demo/state` 및 응답 `state`. `shared[].content_hash`, `status`는 ACTIVE\|QUARANTINED\|REVOKED |
| 14 | T2 승인·marking | 계약 3.6 승인 스키마, 5.4 marking 표. `steps_held`는 승인 후에도 대기 횟수를 유지 |
| 15 | C안 | 12/4 전까지 미정. 로컬은 전체 S3 |
| 16 | 경계 카운터 | S1 7/1, S2 2/0, S3 1/2. held 사유는 `pending_owner_approval`·`held_pending_declassification`·`low_integrity_t2`만 |

### 9.2 아직 열린 것

- 배포 엔드포인트 URL과 12/4 빌더 A/B/C, 동등 경로 형식, 인증 헤더의 제출 칸 형식
- 실 Playwright를 S3에 넣을지(12/7 오전)
- C안일 때 S3 축소표 적용 여부

## 10. 참고 경로

- 기준 계획: `plan.md` (13·14·16절 포함)
- 이 문서: `qa/test-plan.md`
- 단계 id·사유 코드 정본: `gateway/docs/contract.md`
- 독립 재현 스크립트: `qa/scripts/run_repro.py`
- 2026-12-01 재현 보고: `qa/repro-report-2026-12-01.md`
- IR 스키마: `BlockFlow-readonly/packages/ir/schema/bf-ir.schema.json`
- 로컬 데모: `http://127.0.0.1:8000/demo/run` (서버는 아직 없음)
- 공식 마감: 2026-12-11 15:00 (Asia/Seoul, KST)
