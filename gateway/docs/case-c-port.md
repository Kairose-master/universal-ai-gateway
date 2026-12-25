# Case C 빌더 내부 도구

이 문서는 공모전 빌더가 외부 호출을 허용하지 않을 때, `gateway.portable`의 순수 함수를 빌더 내부 도구로 등록하기 위한 입력·출력 계약이다. 대상은 12/4 가이드를 읽은 뒤 Case C를 고르는 구현자다. Case C의 위치는 `plan.md` §7.2다.

S1·S2를 우선 구성하고, S3는 직접 접속 거부와 모의 결제로 축소한다. 브라우저 런타임은 영상과 로그로 보완한다. 이 도구들은 아직 빌더에 등록되어 있지 않다.

각 함수는 JSON 객체 또는 그 객체를 담은 JSON 문자열을 받아 JSON 객체를 반환한다. 아래에서 선택 항목을 생략하면 기존 함수의 기본값을 적용한다. 워크플로가 세션별 taint, marking, 커넥터별 상태, 감사 레코드를 관리하고 후속 호출에 전달한다.

## `labels_check` — 레이블과 taint

입력 공통 필드는 `{"operation": string, "label": {"conf": string, "integ": string}}`이며, 현재 taint가 있으면 같은 형태의 `session_taint`를 전달한다. `gateway.labels.Label.as_dict()`의 출력 키는 `conf`, `integ`다. `gateway.types.ConfLevel`은 `L1_TEAM`, `L2_ACQUAINTANCE`, `L3_PRIVATE`이고, `IntegLevel`은 `HIGH`, `LOW`다. `Label` 생성 시 선택 입력 `provenance`에 `EXTERNAL`을 주면 무결성이 `LOW`로 설정된다.

| `operation` | 추가 입력 | 호출과 결과 |
| --- | --- | --- |
| `read_reason` | `clearance` | `read_reason`이 `ok` 또는 `no_read_up` 반환 |
| `write_reason` | `destination` 레이블, 선택 `in_place` 불리언 | `session_taint`와 `label`을 `join_labels`한 값으로 `write_reason`이 `ok`, `no_write_down`, `no_write_up` 중 하나 반환 |
| `observe` | 없음 | `Taint.observe`로 현재 taint를 결합하고 `ok` 반환 |
| `read` | `clearance` | `Taint.read`가 `ok`일 때만 taint 갱신, 거부 시 `no_read_up` 반환 |
| `calendar_read_reason` | `actor_id`, `owner_id` | `calendar_read_reason`이 `ok` 또는 `no_read_up` 반환. 오케스트레이터를 제외한 일정 소유자는 `L3_PRIVATE`, 나머지는 `L1_TEAM` 적용 |

출력은 `{"reason_code": string, "session_taint": {"conf": string, "integ": string}}`이다. `reason_code`에는 `gateway.types.ReasonCode`의 문자열 값을 쓴다. `read_reason`은 호출의 `label`과 `clearance`를 쓴다. `write_reason`은 전달된 `session_taint`와 `label`을 조인한 뒤 목적지를 판정한다. `session_taint`를 생략하면 기본 레이블(L1_TEAM, HIGH)과 조인한다.

## `risk_tier` — 위험 등급

입력은 `{"tool": string|null}`, 출력은 `{"risk_tier": "T0"|"T1"|"T2"|null}`이다. `gateway.enforce.tier_of`는 `gw.browser.act`에 `T0`을 반환하고, 나머지 문자열은 `gateway.types.risk_tier_of`에 위임한다. 이 함수는 `T0_TOOLS`, `T1_TOOLS`, `T2_TOOLS`에서 도구를 찾는다. 미등록 도구와 `null` 입력의 결과는 `null`이다.

## `plan_verify` — 플랜 검증

입력의 `ir`은 `bf-ir/0.1` 객체다. 파이썬에서 직접 호출할 때는 `gateway.plan_ir.PlanIR` 인스턴스도 받을 수 있다. 선택 `signatures`는 기존 번들 객체이며, `algorithm`, `ir_hash`, `signatures` 배열을 사용한다. 배열 항목은 `lane`, `owner_id`, `public_key_hex`, `signature_hex`를 가진다. 빌더가 관리하는 신뢰 공개키는 `gateway.crypto.KeyRegistry`의 `extra_pubkeys` 형태(오너 ID에 대응하는 공개키 문자열)로 넘긴다. 데모 픽스처 공개키를 신뢰하는 경우에만 `demo_mode: true`를 전달한다. 워크플로 설정에서 이 두 값을 관리한다.

선택 `check_fire` 객체에는 `transition_id`, `owner_id`와 선택 `tool`, `args`, `variables`, `marking`, `ended`를 전달한다. `args`와 `variables`는 객체이며, `marking`은 정수 비트마스크 또는 `Machine`의 마킹 표기와 같은 16진수 문자열이다. 요청에 마킹을 포함하면 `Machine.restore`로 복원한다. 생략 시 초기 마킹을 쓰고, `ended`의 기본값은 `false`다.

`gateway.machine.Machine` 생성 시 `PlanIR.verify_signatures`를 호출한다. `check_fire`가 있으면 `Machine.check_fire`가 서명, 전이 존재 여부, silent 여부, 도구, 활성 여부, 레인, 인자를 확인한다. 출력은 `{"reason_code": string, "marking": string, "ended": boolean}`이며, 마킹과 종료 상태는 검증에 사용한 값이다. 결과 코드는 `ok`, `unsigned_plan`, `bad_signature`, `transition_not_in_plan`, `silent_transition_not_callable`, `transition_not_enabled`, `orchestrator_no_exec`, `lane_mismatch`, `args_not_in_plan`이다.

## `mock_execute` — 메모리 모의 실행

입력의 공통 필드는 `{"kind": string, "payload": object}`다. `payment`, `calendar`, 일반 커넥터는 `idempotency_key`가 필요하다. `form` 견적은 멱등키 없이 호출한다. `state`는 선택이며 같은 종류의 커넥터에서 받은 값을 전달한다. 출력은 `{"result": object, "state": object}`다. 모든 호출은 메모리에서 처리한다.

| `kind` | `payload` | `result` | `state` |
| --- | --- | --- | --- |
| `payment` 및 일반 커넥터(예: `message`) | `execute`에 전달할 객체. `MockPaymentEndpoint.execute`는 정수 `amount` 필수 | `MockConnector.execute`의 `effect`, `connector`, `count`, `kind`, `upstream` (`authorization`은 마스킹된 값, `ok`는 불리언) | `count`, `_requests` (멱등키에 대응하는 `status`, `payload`, `result`) |
| `calendar` | `owner_id`, `slot` | `MockCalendar.create`의 `effect`, `connector`, `count`, `slot` | `counts` (오너 ID에 대응하는 횟수), `_done` (멱등키에 대응하는 결과 객체) |
| `form` | `payee`, 선택 `currency` (기본 `KRW`) | `MockFormEndpoint.quote`의 정수 `amount`와 문자열 `currency` | `prices` (수취인에 대응하는 정수 금액), `submissions` |

`execute`와 `create`에서 최초 실행의 `effect`는 `executed`, 같은 키를 재사용할 때는 `idempotent_replay`다. `gateway.connectors.mask_secrets`를 결과와 반환 상태에 적용한다.

## `audit_append` — 감사 레코드 추가

입력은 `{"scenario_id": string, "seed": integer, "values": object}`다. 선택 `records`를 생략하면 빈 체인으로 시작한다. 선택 `prev_hash`를 전달하면 `gateway.audit.verify_chain`으로 계산한 체인 끝 해시와 대조한다. 레코드의 시나리오와 시드도 입력과 일치해야 한다.

`gateway.audit.AuditLog.append`가 `seq`, `scenario_id`, `seed`, `prev_hash`를 채운다. `values`에는 아래 `gateway.types.AUDIT_FIELDS` 중 이 네 필드를 제외한 키만 전달한다. 생략한 값은 `null`로 채운다. 예약 필드와 `timestamp`, `plaintext` 등 감사 루트에 속하지 않는 입력 키는 거부한다. `labels`와 `session_taint`는 각각 `null` 또는 `{"conf": string, "integ": string}` 형식이다.

```text
seq, scenario_id, seed, owner_id, actor_id, lane, tool, args_hash, risk_tier,
labels, session_taint, ir_hash, transition_id, marking_before, marking_after,
decision, reason_code, idempotency_key, prev_hash, approval_action_hash,
approver_id, declass_rule_id
```

출력은 `{"record": object, "records": array, "prev_hash": string, "audit_root": string}`이다. `record`와 `records`의 각 레코드는 위 필드만 가진다. 추가된 레코드의 `prev_hash`에는 직전 해시(첫 레코드는 0으로 채운 제네시스 해시)를 쓴다. 출력 최상위의 `prev_hash`와 `audit_root`는 `gateway.audit.chain_hash`가 계산한 새 끝 해시다. 해시 형식은 `sha256:` 뒤에 16진수 64자리다.
