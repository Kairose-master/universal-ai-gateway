보안 감사 대상

변경 파일:

- `gateway/scripts/scenario_b3_copurchase.py`
- `gateway/tests/test_x402_b3_variants.py` (신규)
- `security/properties.md` (14절 표에 P906~P909 정의 4행)
- `handoff/q506-report.md`

`gateway/gateway/x402_binding.py`는 고치지 않았다. 고친 줄 수는 0이다. `gateway/gateway` 아래의 차이는 없다. `enforce.py`, 인증·서명 검증 코드, 공식 S1~S3 핀은 그대로다.

감사자가 볼 곳:

- `eip155:84532` 설정에서는 x402 형식 검사(`gateway/gateway/x402/types.py`의 `_party`)가 수취인과 지불인에 `0x`와 40자리 hex를 요구한다. 그래서 시나리오의 수취인을 `SEPOLIA_PAYEE`로 바꾼다. 값은 `"0x" + sha256(b"B3 mock merchant 01").hexdigest()[:40]`이고 대응하는 체인 키는 없다. 지불인 주소는 `demo_signer(seed, network)`가 시연 공개키 hex 앞 40자에 `0x`를 붙여 만든다. 서명은 기존 모의 Ed25519이고 퍼실리테이터는 루프백 `MockFacilitator`다.
- 수취인 선택은 `payee_for(payment, network)` 한 곳이다. `--payment x402 --x402-network eip155:84532`일 때만 `SEPOLIA_PAYEE`이고 나머지는 `PAYEE`(`mock-merchant-01`)다. `copurchase_plan`은 이 두 값 외의 수취인을 `ValueError`로 거부한다.
- 수취인이 계획 인자에 들어가므로 `eip155:84532` 실행의 감사 루트는 기본값과 다르다. 시드 42의 값은 v2와 v1이 같고 `sha256:9bafb38144f0007fc9952b26d745915e4ac0d2e98815c8b7137afb2488b72858`이다. 감사 레코드에 헤더 이름과 버전이 들어가지 않으므로 v1과 v2의 루트가 같다.
- `mock:test`에는 v1 이름이 없다(`networks.MOCK_TEST.v1_name is None`). `--x402-version 1 --x402-network mock:test`는 `check_x402_options`가 거부하고 CLI는 argparse 오류(종료 코드 2)로 끝난다. `MockMerchant`도 같은 조합을 거부한다.
- v1 경로의 헤더 이름, `maxAmountRequired` 대조, 재결제 거부는 `x402_binding`의 기존 v1 분기(`_load_requirements`, `_same_terms`, `_submit`, 응답 헤더 선택)가 처리한다. 이번 변경은 시나리오가 그 분기에 `version=1`, `network=eip155:84532`를 넘기게 한 것이다.
- 외부 URL 0건의 확인(P908)은 `socket.socket.connect`와 `socket.getaddrinfo`를 감싸 실행 중 대상 호스트를 모은다. 판매 서버 스레드에서 퍼실리테이터로 가는 연결도 같은 프로세스여서 포함된다.

## 기준

`git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD`는 `01c106b22a286ce7468aa23ea50fb05c5d60d570`이다. `01c106b`를 포함한다. 작업 사본은 `/workspace/kakao-gateway/wt-q506`이고 브랜치는 `q506-x402-v1-sepolia-variants`다. push하지 않았다.

## 변경

`scenario_b3_copurchase.py`에 `--x402-version {1,2}`(기본 2)와 `--x402-network {mock:test,eip155:84532}`(기본 `mock:test`)를 더했다. `run_b3`는 키워드 인자 `x402_version`, `x402_network`를 받는다. `_X402World`는 두 값을 `MockMerchant`와 `X402Session`에 넘긴다. 판매 서버와 퍼실리테이터는 두 설정 모두 127.0.0.1의 모의다.

기본값의 출력은 기준과 바이트까지 같다. 기준 작업 사본(`wt-int21`)과 이 작업 사본에서 `--json`, `--json --payment x402`, 인자 없음, `--payment x402` 네 가지 stdout을 `cmp`로 비교했고 차이는 0이다. 시드 42 기본값의 감사 루트는 mock과 x402 모두 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`이다.

| 설정 | pass | 감사 루트 | 402 | verify | settle | 헤더 |
|---|---|---|---|---|---|---|
| mock | true | `ef43fa5b…e7d0` | - | - | - | - |
| x402 v2 `mock:test` | true | `ef43fa5b…e7d0` | 1 | 1 | 1 | 1 |
| x402 v2 `eip155:84532` | true | `9bafb381…2858` | 1 | 1 | 1 | 1 |
| x402 v1 `eip155:84532` | true | `9bafb381…2858` | 1 | 1 | 1 | 1 |

세 x402 설정 모두 `partial_calls`와 `headers_at_partial`은 0이고 `b3.payment_retry`는 `idempotent_replay`다.

## 시험

`gateway/tests/test_x402_b3_variants.py`:

| 시험 | 속성 | 확인 |
|---|---|---|
| `test_p906_v1_headers_after_all_lanes_and_t2` | P906 | v1, `eip155:84532`. 일부 서명 release와 T2 승인 전 결제에서 판매 서버 호출과 헤더 생성 0건. 402는 `PAYMENT-REQUIRED` 헤더 없이 JSON 본문이고 `x402Version` 1, `maxAmountRequired`가 승인 금액, `amount` 키 없음, 네트워크 `base-sepolia`. 재요청 헤더는 `X-PAYMENT`이고 `PAYMENT-SIGNATURE` 없음. 응답은 200과 `X-PAYMENT-RESPONSE`이고 `PAYMENT-RESPONSE` 없음. 재결제는 `idempotent_replay`, settle 1건. |
| `test_p907_v1_rejects_raised_amount` | P907 | v1에서 승인 금액 + 1 원자 단위의 402는 `approval_action_hash_mismatch`. 402 1건, 헤더·verify·settle 0건. |
| `test_p908_sepolia_config_stays_on_loopback` | P908 | v2, `eip155:84532` 설정의 B3가 통과. 연결·이름 조회 대상은 비어 있지 않고 모두 루프백. |
| `test_p909_v1_sepolia_same_seed_repeats_the_audit_root` | P909 | 시드 42, v1, `eip155:84532`를 두 번 실행한 감사 루트가 같다. 시나리오 두 번 실행은 이 시험 하나다. |

`/home/box/gate-venv-t/bin/python -m pytest tests/test_x402_b3_variants.py tests/test_x402_binding.py tests/test_scenario_b3.py tests/test_docs_property_ids_defined.py tests/test_design_docs_property_refs.py tests/test_demo_c16_scenario.py::test_s1_p19_q94_roots_unchanged_by_c16 -n 4`는 `129 passed`다. P900~P905의 기대값은 그대로이고 통과했다.

`GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t GATE_OUT=/tmp/q506-ci scripts/ci_gate.sh --only pytest`의 pytest 로그는 `1476 passed, 1 skipped, 29 xfailed in 39.53s`다. 게이트 표는 pytest PASS, 1476 passed, 0 failed, 1 skipped, 0 errors, OVERALL PASS다. 로그는 `/tmp/q506-ci`다.

M1 18단계 감사 루트와 공식 S1~S3 핀(q94)의 기대값은 그대로다. `test_s1_p19_q94_roots_unchanged_by_c16`은 통과했다.

## 변이

필요 없음. 제품 코드 `gateway/gateway`의 차이가 0이다. `x402_binding.py`를 고치지 않았으므로 지시에 따라 `handoff/hr/mutlock2.sh` 실행을 생략했다.

## 남은 점

- `mock:test`와 v1의 조합은 네트워크 표에 v1 이름이 없어 지원하지 않는다. 지원하려면 `gateway/gateway/x402/networks.py`의 수정이 필요하고 이번 범위 밖이다.
- 실제 Base Sepolia 체인, 지갑 키, 외부 퍼실리테이터 호출은 없다.

커밋: 변경 커밋은 1c5e304f0723950d5abb264c873b35dea9b13df8이다. 이 줄은 뒤따르는 커밋에서 적었다.
