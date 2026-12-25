# Codex 구현 명세 — 레이블·계획 고정·정책

작업 디렉터리: `/workspace/kakao-gateway/gateway` (정본 레포의 `gateway/` 폴더).
문체: 코드 주석과 docstring은 정의를 긍정문으로 바로 적는다.

범위: 이 폴더에 로컬로 구현한다. 참고 클론은 읽기 전용이다 (`/workspace/kakao-gateway/BlockFlow-readonly`의 `packages/validator/src/soundness.ts`, `/workspace/kakao-gateway/plan.md`, `/workspace/kakao-gateway/security/properties.md`).
계약: `docs/contract.md`. 공유 타입: `gateway/types.py` (기존 이름을 유지하고, 필요하면 상수만 추가).

버전 관리: 로컬 작업만 한다. 커밋과 원격 반영은 통합자가 한다.
결제와 발신은 모의 커넥터로만 다룬다.

## 작성할 파일

다른 구현 파일은 Claude가 병렬로 작성한다. 아래 목록만 만들고 고친다.

- `gateway/jcs.py` — RFC 8785 JCS. 허용 JSON 타입은 정수·문자열·불리언·null·배열·객체. `dumps(obj) -> bytes`(UTF-8).
- `gateway/crypto.py` — SHA-256 접두 `sha256:`, `H(seed, scenario_id, seq)`, 공개키 레지스트리와 Ed25519 검증. 런타임에는 서명 기능이 없다. 데모 공개키는 `DEMO_MODE=1`일 때만 신뢰한다.
- `gateway/labels.py` — ConfLevel/IntegLevel 격자, No Read Up/Down, No Write Up, 세션 taint(기밀 상한, 무결성 하한), `label(args) ⊑ clearance(dest)`. 라벨 출처는 게이트웨이 저장소다.
- `gateway/plan_ir.py` — `bf-ir/0.1` 로드, maskOf, 구조 검사(시작 1, 종료≥1, 태스크 in/out 1, 레인, XOR default, AND 무조건, flow≤256, id/비트 유일). `enabled`/consume/produce는 soundness.ts와 같다. 런타임은 파이썬만 사용한다.
- `gateway/machine.py` — marking 비트마스크 상태기계. `enabled`, `fire`(서명이 있는 계획, enabled 전이만 marking을 갱신). 침묵 전이는 게이트웨이 `_step`이 결정적으로 수행한다. 해시는 `seq`와 JCS 입력만 사용한다.
- `gateway/intent.py` — 서명된 Intent (Ed25519, 고정 데모 키).
- `gateway/policy.py` — T0/T1/T2, 기밀해제(오너, T2), 상시 규칙 `busyfree-bits.v1`(비트만 L1, 원문은 L3 저장소). plan 안 하향 쓰기 결과는 `held_pending_declassification`이고 fire 전이다. plan 밖 쓰기의 우선 코드는 `transition_not_in_plan`. 저무결성 T2 결과는 `low_integrity_t2`이며 승인 레코드가 있어도 실행은 보류된다.
- `fixtures/ir/s1-meeting.json`, `s1-meeting-core.json`, `s2-document.json`, `s2b-document-send.json`, `s3-payment.json`, `s3-payment-ext.json` — 계약 5절 비트 배치.
- `fixtures/keys/owner-A.json` 등 (계약 3.3).
- `fixtures/sigs/*.sig.json` — 계약 3.4. S1은 A/B/C 전원.
- `fixtures/declass/busyfree-bits.v1.json`
- `fixtures/cal/s1.json` — 슬롯 s1–s4, 교집합 s2. A의 s1 원문 「병원 예약」은 L3 저장소에 둔다. IR 변수는 비트·해시·금액만 담는다.
- `tests/test_jcs.py`, `tests/test_labels.py`, `tests/test_machine.py`, `tests/test_policy_properties.py`

테스트 이름에 속성 ID를 넣는다: `test_s1_p02_taint_rises`, `test_s1_p07_held_pending_declassification`, `test_s1_p11_unsigned_plan`, `test_s1_p13_disabled_transition_rejected` 등. 레이블·taint·NWD·NRU·미서명·disabled·침묵 전이·스키마 속성을 순수 정책 함수로 재현한다.

도구 이름은 `gw.plan.propose`이다. `/demo/run`의 scenario 값은 S1, S2, S3이다. S2b IR은 pytest가 픽스처로 직접 적재한다.

완료 기준: `cd /workspace/kakao-gateway/gateway && python -m pytest tests/test_jcs.py tests/test_labels.py tests/test_machine.py tests/test_policy_properties.py` 가 통과할 때까지 고친다.

## plan 16 추가

`/demo/run` 응답에 정수 `steps_auto`와 `steps_held`를 둔다. 계산과 공식 시나리오 기대값은 `docs/contract.md` 1.5절과 `gateway.types.EXPECTED_STEP_COUNTS`이다.
T0와 상시 규칙·서명된 계획 안의 T1은 승인 없이 통과한다. 각 공식 시나리오에 무승인 통과 단계가 있다.
S3 공식 경로는 `MockFormEndpoint`와 `MockPaymentEndpoint`로 완결한다. `adapters/browser.py`에 `BrowserPort`, `MockBrowserPort`, 예약 `PlaywrightBrowserPort`를 둔다.
