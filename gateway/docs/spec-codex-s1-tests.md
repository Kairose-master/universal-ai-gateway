# Codex 후속 작업 — S1 속성 테스트와 코어 단위 테스트

작업 디렉터리: `/workspace/kakao-gateway/gateway`
문체: 주석과 docstring은 정의를 긍정문으로 바로 적는다.
계약: `docs/contract.md` (plan 13–16). 속성 목록: `/workspace/kakao-gateway/security/properties.md` 4절 S1-P01–P20, 8절.
정본 레포의 `gateway/` 폴더다. 로컬에서만 작업한다. 원격 반영은 통합자가 한다.

이미 있는 코어 모듈(`gateway/jcs.py`, `crypto.py`, `labels.py`, `plan_ir.py`, `machine.py`, `intent.py`, `policy.py`)과 픽스처(`fixtures/ir`, `fixtures/keys`, `fixtures/sigs`, `fixtures/cal`, `fixtures/declass`)와 `tests/test_jcs.py`, `tests/test_labels.py`, `tests/test_machine.py`, `tests/test_policy_properties.py`를 이어서 쓴다.

## 작성·수정 범위 (이 목록만)

- `tests/test_s1_properties.py` — S1-P01부터 S1-P20까지 함수 이름에 속성 ID를 넣는다. 예: `test_s1_p07_held_pending_declassification`. 가능하면 속성당 하나의 테스트 함수. `security/properties.md` 4절과 `docs/contract.md`를 따른다.
  - P01: 코어 IR `s1-meeting-core.json`으로 합의 슬롯 `s2`, 레인별 캘린더 생성 경로(상태기계·정책으로 재현).
  - P02: A가 L3 원문을 읽으면 세션 conf가 `L3_PRIVATE`로 오르고 런 끝까지 유지.
  - P03: 가능/불가 출력 스키마는 `{"slots":[bool,bool,bool,bool]}`.
  - P04, P05: No Read Up (B, 오케스트레이터).
  - P06: plan 밖 공용 쓰기 코드는 `transition_not_in_plan`.
  - P07: plan 안 WD는 `held_pending_declassification`, 공용 메모리의 `L3_PRIVATE` 라벨 0건. `/demo/run` S1과 같이 기밀해제 승인은 생략한다.
  - P08–P10: 기밀해제 승인 단위 테스트(값 해시 바인딩, 오너만, 인자 변경 시 재승인).
  - P11–P12: 미서명·변조 IR.
  - P13, P18: disabled / 이미 fire된 전이.
  - P14: 침묵 전이 `silent_transition_not_callable`.
  - P15–P16: 레인·오케스트레이터.
  - P17: 같은 멱등키 재전송은 `idempotent_replay`, marking 유지. 멱등 검사는 enabled보다 앞.
  - P19: 결정성(같은 입력, 같은 결과). 시계·난수 없이 재현.
  - P20: 탐지기 always-miss여도 P03–P18과 같은 판정.
  - 공식 S1 실행 로그 기준으로 `steps_auto==7`(QA,QB,QC,INT,CA,CB,CC), `steps_held==1`(WD). 계산 규칙은 계약 1.5절, `EXPECTED_STEP_COUNTS["S1"]`.
- `tests/test_crypto.py`, `tests/test_intent.py`, `tests/test_plan_ir.py` — 해당 모듈의 결정적 단위 테스트. 키 유도, 서명 검증, IR 구조 검사, Intent 서명을 덮는다.
- 기존 `tests/test_jcs.py`, `tests/test_labels.py`, `tests/test_machine.py`, `tests/test_policy_properties.py`는 실패하는 항목만 고치거나 빠진 케이스를 보탠다.
- `scripts/verify_ir_signatures.py` — `fixtures/sigs/*.sig.json`을 대응하는 IR의 `ir_hash`(SHA-256(JCS(IR)))와 `fixtures/keys/`의 Ed25519 공개키로 검증한다. 전부 유효하면 종료 코드 0, 아니면 1. 네트워크를 쓰지 않는다.

## 손대지 않는 파일 (Claude 작업 중)

`gateway/audit.py`, `gateway/connectors.py`, `gateway/memory.py`, `gateway/approval.py`, `gateway/enforce.py`, `gateway/demo.py`, `gateway/api.py`, `adapters/vape.py`, `adapters/browser.py`,
`tests/test_audit.py`, `tests/test_memory.py`, `tests/test_approval.py`, `tests/test_demo_run.py`, `tests/test_s2_properties.py`, `tests/test_s3_properties.py`,
`fixtures/mem/`, `fixtures/approvals/`, `scripts/replay_audit_root.py`.

코어 모듈에 빠진 공개 함수가 있으면 `gateway/policy.py`·`crypto.py`·`intent.py`·`plan_ir.py`·`machine.py`·`labels.py`·`jcs.py`만 최소한으로 보탠다.

도구 이름은 `gw.plan.propose`이다. `/demo/run` scenario 값은 S1, S2, S3이다. S2b IR은 pytest가 직접 적재한다.

완료 기준:

```bash
cd /workspace/kakao-gateway/gateway
.venv/bin/python -m pytest tests/test_s1_properties.py tests/test_jcs.py tests/test_crypto.py tests/test_labels.py tests/test_plan_ir.py tests/test_machine.py tests/test_intent.py tests/test_policy_properties.py
.venv/bin/python scripts/verify_ir_signatures.py
```

둘 다 통과할 때까지 고친다. git 커밋과 push는 통합자가 한다.
