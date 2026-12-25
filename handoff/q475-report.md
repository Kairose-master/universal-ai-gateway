# q475 B3 공동 구매 분담 정산

기준은 `integration/r21`의 `70d0f1e`다. `e4629bf`는 그 조상이다. `mesh/mcp_adapter.py`가 있다. 작업 브랜치는 `q475-b3-copurchase-scenario`다. 작업 사본은 `/workspace/kakao-gateway/wt-q475-b3`다. `/workspace/kakao-gateway/wt-q475`는 `q475-a1-register-scripts-recording` 작업 사본이라 이 경로를 썼다. 브랜치 `q475-b3-copurchase-scenario`는 추가 시점에 `70d0f1e`를 가리켰다. push하지 않았다.

## 변경

- `gateway/scripts/scenario_b3_copurchase.py`: 시나리오 B3. 레인 A·B·C가 품목 하나, 분담표, 합계를 가진 계획 한 건을 제안한다. 레인 A·B만 서명한 뒤 레인 주인 `release`의 사유는 `unsigned_plan`이고 결제 커넥터 횟수는 0이다. 레인 C가 서명한 뒤 `release`하면 `create_payment`가 모의 `gw.payment.create` 1건을 실행한다. 금액은 분담표 합계와 같은 정수 KRW다. 같은 멱등 키의 다시 호출은 `idempotent_replay`이고 결제 커넥터 횟수는 1이다. 각 주인의 L3 개인 한도 문자열은 기밀 장부에 등록한다. 공개 출력, 감사 요약, 결과 JSON에서 그 문자열의 검색 건수는 0이다.
- `gateway/tests/test_scenario_b3.py`: P300, P301, P302, P303.
- `security/properties.md`: P300–P303 정의. 속성 ID 정의 시험이 이 표를 읽는다.
- `handoff/q475-report.md`: 이 보고서.

`gateway/gateway`는 그대로다. 제안자 `release`와 제안자 `gw.payment.create`의 사유는 `orchestrator_no_exec`다. MCP 노출은 이 작업에 없다.

결제는 `create_payment(..., method="mock")`이다. `method`의 현재 값은 `mock`이다. 첫 호출의 사유는 `pending_owner_approval`이고 그때 결제 커넥터 횟수는 0이다. 함수가 지불 레인 주인(owner-A)의 서명을 만들어 같은 멱등 키로 다시 호출하면 횟수는 1이 된다.

결과 JSON의 필드는 `scenario`, `seed`, `steps`, `plan`, `plan_summary`, `audit_summary`, `audit_root`, `payment_count`, `payment_amount`, `personal_limit_exposures`, `pass`다. `--json`은 `store_true`이고 도움말은 `Emit a single JSON document`다. `--seed`는 정수이고 기본값은 42다.

시드 42의 분담은 A 10042, B 13042, C 17042, 합계 40126 KRW다. 이 실행의 감사 루트는 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`다. P302는 두 실행의 루트를 비교한다.

## 시험

| 시험 | 속성 | 확인 |
|---|---|---|
| `test_p300_partial_release_is_unsigned_and_unpaid` | P300 | 레인 A·B 서명 뒤 레인 주인 release의 사유는 `unsigned_plan`이고 결제 건수는 0이다. |
| `test_p301_full_signature_pays_the_share_total_once` | P301 | 세 레인 서명 뒤 모의 결제는 1건이고 금액은 분담 합계와 같은 정수 KRW다. 같은 멱등 키의 다시 호출에서 결제 건수는 1이다. |
| `test_p302_same_seed_repeats_the_audit_root` | P302 | 시드 42로 두 번 실행하면 감사 루트가 같다. 같은 시드의 감사 루트 비교 시험은 이 한 건이다. |
| `test_p303_personal_limit_strings_are_absent` | P303 | 픽스처의 L3 개인 한도 문자열은 공개 출력, 감사 요약, 결과 JSON에서 0건이다. |

`/home/box/gate-venv-t/bin/python -m pytest tests/test_scenario_b3.py tests/test_docs_property_ids_defined.py tests/test_design_docs_property_refs.py tests/test_demo_c16_scenario.py::test_s1_p19_q94_roots_unchanged_by_c16 -q -n 4`는 통과했다.

`GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t scripts/ci_gate.sh --only pytest`의 pytest 로그는 `1438 passed, 29 xfailed in 22.49s`다. 게이트 표는 pytest PASS, 1438 passed, 0 failed, 0 skipped, 0 errors, OVERALL PASS다. 로그는 `/tmp/q475-ci`다.

M1 18단계 감사 루트와 공식 S1~S3 핀(q94)의 기대값은 그대로다. `gateway/gateway` 변경이 없어 `handoff/hr/mutlock2.sh`는 실행하지 않았다.

커밋: 3f2faa5c81e0819ed672d615b1e1afc3d9985fd7
