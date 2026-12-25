보안 감사 대상

변경 파일:

- `gateway/gateway/x402_binding.py` (신규)
- `gateway/gateway/enforce.py` (`gw.payment.create` 분기 3줄 추가, `PaymentDenied` 처리 10줄 추가, import 1줄 교체. 파일 차이 삽입 14, 삭제 1)
- `gateway/scripts/scenario_b3_copurchase.py`
- `gateway/tests/test_x402_binding.py` (신규)
- `security/properties.md`
- `handoff/q482-report.md`

감사자가 볼 곳:

- 결제 헤더는 `effect`가 레인 서명, T2 capability, 승인 해시 대조, 재결제 거부, 402 조건 일치를 통과한 뒤에만 중첩 함수로 만든다. `build_payment_header`와 `_payment_header`는 모듈 속성이 아니다.
- 승인 해시의 원상은 원자 단위 금액 문자열, 자산 주소, CAIP-2 네트워크, `payTo`다. 이 해시를 T2 승인의 nonce로 둔다. `policy.py`의 `action_hash`는 그대로다.
- `effect`는 게이트웨이가 넘긴 capability의 `kind`, `action`, `transition_id`, `action_hash`, `nonce`를 본다. `policy.approval_reason`의 재호출은 없다. 제품 경로의 호출점은 `enforce._commit_effect`의 `gw.payment.create` 한 곳이다.
- 402의 금액, 자산, 네트워크, 수취인이 원상과 다르면 `approval_action_hash_mismatch`다. 헤더 생성 횟수는 0이다. 같은 승인 해시는 `spent`와 nonce 집합에서 두 번째 효과를 거절한다. 게이트웨이 멱등 키의 재생은 효과 전에 `idempotent_replay`다.
- 허용 네트워크는 `eip155:84532`, `base-sepolia`, `mock:test`다. `eip155:8453`, `eip155:1`, `base`, `ethereum`, `mainnet`은 요청 이름과 설정 문자열의 토큰에서 `schema_violation`이다. 루프백이 아닌 URL도 설정에서 거부한다.
- 환율 표는 `x402_binding.FX_TABLE` 한 곳이다. 값은 `("KRW", "USDC", 1000, 6)`이다. 40126 KRW는 원자 단위 `40126000`이다. 이 모듈은 외부 시세, 지갑 키 파일, 환경 변수 키를 읽지 않는다. 서명기는 호출자가 넘긴 `MockSigner`만 받는다.
- 판매 서버와 퍼실리테이터 호출은 세션에 적힌 루프백 URL이다. 결속 소스에 `x402.org`가 없다.
- `x402_payment`가 있으면 `x402_binding.effect`를 호출한다. 속성이 비어 있으면 기존 `connectors.payment.execute(self._connector_key(call), {**self._constants(call.node or {})})` 문장을 실행한다. 공식 S1~S3는 이 속성을 붙이지 않는다.
- 거부 시 `PaymentDenied`는 전이 marking과 capability 사용 횟수를 되돌리고 사유를 결과에 남긴다. 예외를 다시 던지지 않는다. 새 `ReasonCode`는 없다.
- 시드 42의 x402 B3 감사 루트는 모의 KRW B3와 같다. `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`. x402 결과의 KRW 커넥터 `payment_count`는 0이고 `payment_amount`는 40126이다.
- 시연 키는 `signer_material(seed)`의 SHA-256이다. 결과 JSON, 감사 요약, 공개 출력, CLI stdout, stderr에서 그 hex는 0건이다.
- 변이가 필요하다. 대상은 `gateway/gateway/enforce.py`의 결제 분기와 신규 `gateway/gateway/x402_binding.py`다. 신규 파일은 기존 변이 코퍼스에 없다. `enforce.py`의 기존 앵커는 유지됐다. 실행은 `handoff/hr/mutlock2.sh`만 썼다.

## 기준

기준 브랜치는 `integration/r21`이다. 작업 사본을 만들 때의 HEAD는 `56d5e35`다. `70d0f1e`는 그 조상이다. `mesh/mcp_adapter.py`가 있다. `gateway/gateway/x402/`가 있다. B3 시나리오가 있다. 작업 브랜치는 `q482-x402-binding`이다. 작업 사본은 `/workspace/kakao-gateway/wt-q482`다. push하지 않았다.

## 변경

`gateway/gateway/x402_binding.py`가 결제 헤더를 게이트웨이 승인 뒤에 묶는다. `effect`는 `gw.payment.create`의 x402 효과다. 세션의 네트워크 판정, `signature_reason == OK`, 레인 존재, 적재된 계획, T2 `gw.payment.create` capability, 전이 ID, 승인 레코드의 `action_hash`와 nonce를 확인한다. nonce는 `hash_json`으로 만든 조건 원상의 해시다. 조건이 어긋나면 `PaymentDenied`이고 헤더 함수에 닿지 않는다. 통과한 뒤에 같은 해시와 같은 x402 nonce의 재사용을 거부하고, 그 다음에 루프백 판매 서버에서 402를 읽는다. 요구의 금액, 자산, 네트워크, `payTo`가 원상과 같을 때만 중첩 함수가 `build_payment_header`를 부른다. 성공 응답은 200과 `PAYMENT-RESPONSE`다. v1은 `X-PAYMENT`와 `X-PAYMENT-RESPONSE`다. 효과 반환 딕셔너리에는 헤더 값과 키 바이트가 없다.

`gateway/gateway/enforce.py`의 `gw.payment.create` 분기는 3줄을 더했다. `x402_payment`가 있으면 `x402_binding.effect`를 호출한다. 속성이 비어 있으면 기존의 execute 호출 문장을 실행한다. import는 `x402_binding`을 포함하도록 1줄을 바꿨다. `_finish_effect`에 `PaymentDenied` 처리 10줄을 넣었다. 전이가 방금 실행된 상태면 marking을 되돌리고 capability 사용 횟수를 되돌린 뒤 `result_reason`에 사유를 넣고 `data`는 `{"effect": "denied"}`다. 파일 차이는 삽입 14줄, 삭제 1줄이다.

`gateway/scripts/scenario_b3_copurchase.py`에 `--payment`를 더했다. 선택은 `mock`, `x402`이고 기본값은 `mock`이다. `mock`의 통과 조건과 결과 키는 그대로다. `x402`는 시드에서 만든 `MockSigner`와 루프백 `MockFacilitator`, `MockMerchant`를 붙인다. 네트워크는 `mock:test`다. 버전은 2다. 판매 금액은 분담 합계의 원자 단위다. 일부 레인 서명 뒤의 `release`와 T2 승인 전의 결제에서 판매 서버 402 횟수와 헤더 생성 횟수는 0이다. 전원 서명과 승인 뒤에 200과 `payment_response`를 받는다. 결과 JSON은 `x402` 요약이 있을 때만 그 키를 더한다.

`gateway/tests/test_x402_binding.py`는 P900, P901, P902, P903, P904, P905다. 같은 시드의 감사 루트 비교는 P904 한 건이다.

`security/properties.md` 13절은 결속 속성이 14절이라고 적는다. 14절 표에 P900, P901, P902, P903, P904, P905 정의를 한 줄씩 적었다.

## 시험

| 시험 | 속성 | 확인 |
|---|---|---|
| `test_p900_header_absent_before_all_lanes_sign` | P900 | 일부 서명과 T2 승인 전에는 헤더가 없고 판매 서버 호출은 0건이다. 헤더 함수는 모듈 속성이 아니다. |
| `test_p901_rejects_requirement_that_differs_from_approval` | P901 | 금액 `1`과 다른 수취인 요구는 `approval_action_hash_mismatch`다. 헤더, verify, settle은 0건이다. |
| `test_p902_rejects_mainnet_in_config` | P902 | `eip155:8453`, `eip155:1`, `base`는 요청과 설정에서 거부된다. `eip155:84532`, `base-sepolia`, `mock:test`는 허용된다. 원격 퍼실리테이터 URL은 거부된다. |
| `test_p903_rejects_repayment_with_the_same_approval` | P903 | 같은 승인의 두 번째 결제는 거부된다. settle, 402, 헤더는 1건이다. |
| `test_p904_same_seed_repeats_the_audit_root` | P904 | 시드 42로 x402 B3를 두 번 실행하면 감사 루트가 같다. |
| `test_p905_key_material_is_absent` | P905 | 시연 키 hex는 공개 출력, 감사 요약, 결과 JSON, CLI stdout, stderr, 로그에서 0건이다. |

시드 42의 분담은 A 10042, B 13042, C 17042, 합계 40126 KRW다. 모의 결제와 x402의 감사 루트는 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`다. x402의 `payment_required`, `verify`, `settle`, `headers_built`는 1이다. `partial_calls`와 `headers_at_partial`은 0이다.

`/home/box/gate-venv-t/bin/python -m pytest tests/test_x402_binding.py tests/test_scenario_b3.py tests/test_docs_property_ids_defined.py tests/test_design_docs_property_refs.py tests/test_demo_c16_scenario.py::test_s1_p19_q94_roots_unchanged_by_c16 -q -n 4`는 통과했다.

`GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t GATE_OUT=/tmp/q482-ci2 scripts/ci_gate.sh --only pytest`의 pytest 로그는 `1470 passed, 1 skipped, 29 xfailed in 27.30s`다. 게이트 표는 pytest PASS, 1470 passed, 0 failed, 1 skipped, 0 errors, OVERALL PASS다. 로그는 `/tmp/q482-ci2`다. 직전 실행 `/tmp/q482-ci`는 `-n 4`에서 무관한 3건이 시간 초과로 실패했다. 그 3건은 직렬 재실행에서 통과했다.

M1 18단계 감사 루트와 공식 S1~S3 핀(q94)의 기대값은 그대로다. `test_s1_p19_q94_roots_unchanged_by_c16`은 통과했다.

## 변이

필요함. 제품 코드 `gateway/gateway`의 `enforce.py`와 신규 `x402_binding.py`가 대상이다. 신규 파일은 변이 코퍼스에 없다. `run_mutants.py --check-applied`를 `handoff/hr/mutlock2.sh`로 실행했을 때 `CHECK total=231 not_applied=0`이다.

같은 래퍼로 `scripts/ci_mutants_sharded.py` 4샤드를 실행했다. 슬롯 2를 2026-12-03 23:43:25에 얻어 2026-12-04 00:50:13에 해제했다. `--src`는 작업 사본의 `gateway`다. `--work`는 `/tmp/q482-mutants/work`다. 결과는 `killed=230 total=231 not_applied=0 survived=N-E8c`다. `N-E8c`는 동등 변이 목록에 있다. 검출은 `KILLED(P0)` 18, `KILLED(live)` 164, `KILLED(full)` 48이다. `exit 0: pass killed=230 min_killed=230`이다.

커밋: fc5b613a4b308b9751723ef67da13c0fe3090bf1
