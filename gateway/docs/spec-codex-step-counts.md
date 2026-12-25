# Codex 후속 — steps_auto / steps_held 계산기

작업 디렉터리: `/workspace/kakao-gateway/gateway`
문체: 주석과 docstring은 정의를 긍정문으로 바로 적는다.
계약: `docs/contract.md` 1.5절, `gateway.types.EXPECTED_STEP_COUNTS`, `HELD_REASON_CODES`.
로컬 작업만 한다. 원격 반영은 통합자가 한다.

## 작성할 파일만

- `gateway/step_counts.py` — 실행 로그(도구·전이 결과 리스트, 침묵 전이 INT 포함, 순수 조회 스텝 `shared_memory_*` 제외)에서 정수를 계산한다.
  - `steps_auto`: `reason_code`가 `ok`이고 승인 레코드 없이 완료된 T0, 또는 상시 규칙·서명된 계획 안의 T1.
  - `steps_held`: `pending_owner_approval`, `held_pending_declassification`, `low_integrity_t2` 횟수. 같은 행동의 중복 pending은 1.
  - 공식 기대값: S1 (7, 1), S2 (2, 0), S3 (1, 2).
  - 함수 예: `count_steps(events: list[dict]) -> tuple[int, int]` 또는 동등. 이벤트 필드는 계약과 맞춘다(`tool`, `reason_code`, `transition_id`, `risk_tier` 등).
- `tests/test_step_counts.py` — 위 세 시나리오의 최소 이벤트 열로 기대 정수를 검증한다. S1 열은 QA,QB,QC,INT,CA,CB,CC + WD held. S2는 R,M. S3는 QUOTE + PAY pending + MSG pending.

## 손대지 않는 파일

Claude 담당: `gateway/audit.py`, `connectors.py`, `memory.py`, `approval.py`, `enforce.py`, `demo.py`, `api.py`, `adapters/vape.py`, `adapters/browser.py`, `tests/test_audit.py`, `test_memory.py`, `test_approval.py`, `test_demo_run.py`, `test_s2_properties.py`, `test_s3_properties.py`, `fixtures/mem/`, `fixtures/approvals/`, `scripts/replay_audit_root.py`.

다른 Codex가 작성 중인 파일: `tests/test_s1_properties.py`, `tests/test_crypto.py`, `test_intent.py`, `test_plan_ir.py`, `test_jcs.py`, `test_labels.py`, `test_machine.py`, `test_policy_properties.py`, `scripts/verify_ir_signatures.py`, 그리고 기존 코어 모듈(`jcs/crypto/labels/plan_ir/machine/intent/policy`)은 읽기만 한다. `types.py`의 기존 상수는 그대로 import 한다.

완료 기준:

```bash
cd /workspace/kakao-gateway/gateway
.venv/bin/python -m pytest tests/test_step_counts.py
```

통과할 때까지 고친다. git 커밋과 push는 하지 않는다.
