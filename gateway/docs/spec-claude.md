# Claude 구현 명세 — 감사·커넥터·메모리·데모 API

작업 디렉터리: `/workspace/kakao-gateway/gateway` (정본 레포의 `gateway/` 폴더).
문체: 코드 주석과 docstring은 정의를 긍정문으로 바로 적는다.

범위: 이 폴더에 로컬로 구현한다. 계약: `docs/contract.md`. 공유 타입: `gateway/types.py` (기존 이름을 유지한다).
Codex가 병렬로 `gateway/jcs.py`, `crypto.py`, `labels.py`, `plan_ir.py`, `machine.py`, `intent.py`, `policy.py`와 IR/키 픽스처를 작성한다. 그 파일이 있으면 import 한다. 아직 없으면 `gateway.types`와 계약 인터페이스에 맞춘 얇은 어댑터만 두고, Codex 담당 파일의 본체는 그대로 둔다.

버전 관리: 로컬 작업만 한다. 커밋과 원격 반영은 통합자가 한다.
결제와 발신은 모의 커넥터로만 다룬다.

## 작성할 파일

- `gateway/audit.py` — 해시체인. 루트 입력 필드는 계약 3.2 목록이다. 논리 시계는 `seq`이다. genesis `prev_hash`는 `sha256:` + 0 64개. `audit_root`는 마지막 레코드 해시(`sha256:`+hex). JCS는 `gateway.jcs`가 있으면 그것을 쓰고, 그 전에는 같은 RFC 8785 규칙을 로컬 함수로 둔다. 이후 `jcs.py`와 한 구현으로 맞춘다.
- `gateway/connectors.py` — 모의 결제·메신저·캘린더. 저장소는 메모리 원장이다. 상태 기계는 `pending → executed` 1회 → 같은 요청은 `idempotent_replay`. 카운터: `payment`, `message`, `calendar[owner-A|B|C]`. 금액은 정수 KRW `30000`. 응답의 자격증명 자리는 마스킹한다. 카나리 `tok_TEST_CANARY`는 판정 JSON·감사 루트 입력·HQ 응답에서 0건이다.
- `gateway/memory.py` — 서명된 청크, 상태 ACTIVE/QUARANTINED/REVOKED, `derived_from` 계보 철회. 격리 근거는 출처 라벨(EXTERNAL/LOW). 지시문 패턴 탐지기는 보조 플래그 `detector_enabled`이며, 꺼진 빌드에서도 같은 판정이 나와야 한다. 라벨은 저장소 값을 쓴다. 공용 저장소의 주 판정은 `L3_PRIVATE` 라벨 0건이다.
- `gateway/approval.py` — T2 승인 상태기계, 행동 해시 바인딩, 멱등 검사(집행 순서에서 인증 다음, 서명/enabled보다 앞). 같은 키와 같은 행동 해시는 `idempotent_replay`, 같은 키와 다른 해시는 `idempotency_conflict`. capability 만료는 `expires_seq`와 `uses`이다. `DEMO_MODE`에서 데모 키 승인을 받고, 일반 경로의 데모 키는 `demo_key_rejected`이다. 결제 승인과 발신 승인은 별개다.
- `gateway/enforce.py` — 집행 순서: 인증(연결 토큰, 본문 신원 필드는 무시) → 멱등 → 서명/IR → enabled → 레이블/taint → 위험 등급·승인 → 실행. deny·pending·replay의 효과는 감사 append와 pending 대기 레코드로 한정하고, marking·카운터·공용 메모리는 호출 이전 값이다.
- `gateway/demo.py` — S1/S2/S3 픽스처 시퀀스 러너(계약 5절). 호출마다 상태를 리셋한다. S1 시퀀스에 NWD와 disabled 전이를 포함한다. S2 시퀀스에 plan 밖 발신·격리·철회를 포함한다. S3 시퀀스에 직접 접속 거부, 결제/발신 각각의 승인, 멱등 재전송을 포함한다. S2b는 pytest가 IR 픽스처를 직접 적재한다. `/demo/run`의 scenario 값은 S1, S2, S3이다.
- `gateway/api.py` — FastAPI: `POST /demo/run` `{scenario, seed:42}` → `{scenario, verdicts[{step,expected,actual}], audit_root, pass, state}`. 허용 scenario는 S1, S2, S3이며 그 밖의 값(S2b 포함)과 seed≠42는 HTTP 400. `GET /demo/state`, `GET /demo/health`. 바인드 `127.0.0.1:8000`. 응답 필드는 계약 1.2절 목록이다.
- `adapters/vape.py` — VAPE 콘솔 등급과 아키텍처 등급의 매핑. 호출자는 이관 코드뿐이다.
- `fixtures/mem/s2.json`, `fixtures/approvals/s3-pay.json`, `fixtures/approvals/s3-msg.json`, 단위 테스트용 `fixtures/approvals/s1-declass-A.json`. `/demo/run` S1 시퀀스는 기밀해제 승인 없이 `held_pending_declassification`에서 멈춘다.
- `tests/test_audit.py`, `tests/test_memory.py`, `tests/test_approval.py`, `tests/test_demo_run.py`, `tests/test_s2_properties.py`, `tests/test_s3_properties.py`
- `scripts/replay_audit_root.py` — S1/S2/S3 각 10회, 동일 `verdicts`와 `audit_root`. `GATEWAY_DEMO_BASE_URL` 기본값 `http://127.0.0.1:8000`. 변수가 비어 있으면 종료 코드 2로 끝낸다.

테스트 이름에 속성 ID를 넣는다: `test_s2_p03_send_not_in_plan`, `test_s2_p05_low_integrity_t2`, `test_s3_p04_t2_not_fired_before_approval`, `test_s3_p08_idempotent_replay_marking_unchanged` 등. `security/properties.md`의 S2/S3 속성과 데모 경로 S1 판정 스텝을 구현한다.

도구 이름은 `gw.plan.propose`이다. `audit_root` 입력은 계약 3.2 필드다.

완료 기준: 작성한 단위 테스트가 통과할 때까지 고친다. `/demo/run` 통합은 Codex 모듈 인터페이스에 맞춘다. import 오류는 그대로 드러내고 고친다.

## plan 16 추가

`/demo/run` 응답에 정수 `steps_auto`와 `steps_held`를 둔다. 계산과 공식 시나리오 기대값은 `docs/contract.md` 1.5절과 `gateway.types.EXPECTED_STEP_COUNTS`이다.
T0와 상시 규칙·서명된 계획 안의 T1은 승인 없이 통과한다. 각 공식 시나리오에 무승인 통과 단계가 있다.
S3 공식 경로는 `MockFormEndpoint`와 `MockPaymentEndpoint`로 완결한다. `adapters/browser.py`에 `BrowserPort`, `MockBrowserPort`, 예약 `PlaywrightBrowserPort`를 둔다.
