보안 감사 대상

- `web/x402view`의 요약 생성 코드에서 실행 기록의 네트워크를 읽는 경로를 확인한다.
- `web/x402view/tests/test_summary_network.py`에서 세 기록의 표시 일치와 같은 시드의 감사 루트를 확인한다.
- `security/properties.md`에 LIVE-P733을 정의하고 `handoff/x402-status-1206.md`와 이 보고서에 실행 결과를 기록한다.

목표는 B3 x402 요약 카드와 흐름 문구에 동일한 기록 값을 표시하는 것이다. 기록에 값이 없을 때의 표시, Host 검증, 허용 네트워크, 기동 거부 및 기존 감사 핀을 확인한다.

- 작업 시작 integration/r21은 `66c7e54a4c80e57707c178f7e061e537c75725c4`다.
- 작업 시작 wt-r21 HEAD는 `d7845102060a607eadd3eacadd65936f7f1bca46`다.
- 확인할 기록은 v2 mock:test, v1 eip155:84532, v2 eip155:84532다.

## 기준 실행

초안 커밋은 `3484be8d`다. 기준 커밋에 `f10a873`이 포함되어 있다.

| 시드 42 기록 | 뷰어 PID | 결과 | 요약 카드 네트워크 | 흐름 문구 네트워크 | 감사 루트 접두사 |
| --- | --- | --- | --- | --- | --- |
| 기본 v2 mock:test | 345249 | HTTP 200 | 미기록 4곳 | mock:test 2곳 | ef43fa5b |
| v1 eip155:84532 | 345268 | 종료 2 | 화면 없음 | 화면 없음 | 9bafb381 |
| v2 eip155:84532 | 345283 | 종료 2 | 화면 없음 | 화면 없음 | 9bafb381 |

`gateway/scripts/scenario_b3_copurchase.py`의 `_x402_summary`는 결제 카운터와 응답 상태를 만들고 `_finish`는 이를 `x402`에 넣는다. 세 JSON 전체에서 네트워크 키와 네트워크 문자열을 찾지 못했다. `web/x402view/server.py`의 `render_page`는 `x402.network`를 읽는다. 필드가 비어 있는 기존 기록에서 `index.html`의 요약 카드 네 곳은 `recorded_network`의 기본값 `미기록`을, 흐름 문구 두 곳은 `network`의 기본값 `mock:test`를 표시한다. 값이 있는 기록의 읽기 경로는 이미 연결되어 있다.

Sepolia 두 실행의 `plan.payee`는 `0x519d13cb…e9550`(전체 주소는 `handoff/x402-status-1206.md` 24행)이다. `render_page`의 완료 기록 검사가 `mock-merchant-01`만 받으므로 바인드 전에 종료했다. 임시 폴더의 원본 JSON을 사용했고, 뷰어는 각각 새 그룹에서 실행했다. HTTP 응답을 낸 그룹에는 종료 신호를 보내 회수했고, 두 거부 프로세스도 종료를 확인했다. 임시 폴더를 삭제했다.

재현 명령은 작업 사본 루트에서 실행한다. 첫 번째 줄에 `--x402-version 1 --x402-network eip155:84532` 또는 `--x402-version 2 --x402-network eip155:84532`를 추가해 Sepolia를 재현한다. 두 번째 줄을 별도 프로세스 그룹에서 실행하고 출력된 주소에서 `/`를 조회한다.

```bash
record_dir=$(mktemp -d /tmp/q887-repro.XXXXXX)
/home/box/gate-venv-t/bin/python gateway/scripts/scenario_b3_copurchase.py --payment x402 --seed 42 --json > "$record_dir/b3.json"
/home/box/gate-venv-t/bin/python web/x402view/server.py --result "$record_dir/b3.json" --port 0
```

## 판정과 확인 결과

세 기록의 화면 표시 일치 수용 기준은 미충족이다. 기본 기록의 `미기록`을 유지했다. 표시를 완료하려면 B3 기록 생성기가 네트워크 필드를 내보내고 뷰어의 Sepolia 수취인 검사를 소유 범위에서 검토해야 한다. 보고서에 적은 두 재현 조건에만 엄격한 xfail을 적용했다.

| 시험 대상 | 실행 결과 |
| --- | --- |
| `web/x402view/tests/test_summary_network.py -q -n 2 --dist loadfile -rx` | 감사 루트 비교 1건 통과, 표시 3건 엄격한 xfail |
| `web/x402view/tests/test_view.py web/x402view/tests/test_host_network.py -q -n 0` | LIVE-P450·P451·P361·P362·P521·P530과 Host·네트워크 거부를 포함해 10건 통과 |
| `gateway/tests/test_docs_property_ids_defined.py`, `gateway/tests/test_design_docs_property_refs.py`, `gateway/tests/live/test_official_roots.py` 및 P904·P909 감사 루트 시험, `-q -n 2` | 122건 통과 |
| `mesh/tests/test_scenario_m9.py::test_live_p339_m1_and_s_pins_unchanged gateway/tests/test_scenario_roots.py::test_live_p420_scenario_variant_roots_match_twice -q -n 0` | 2건 통과. M1 18단계, S1~S3 및 B3 변형 핀 확인 |
| `deploy/tests/test_plaza_e2e.py::test_live_p590_plaza_e2e -q -n 0` | 실제 빌더와 하네스의 정적 화면 및 광장 API를 거치는 통합 시험 1건 통과 |
| 기본 B3 기록 복사본에 `x402.network=base-mainnet`을 지정해 뷰어 CLI 실행 | 바인드 전 종료 코드 2 |

제품 코드 변경이 없어 변이 검사가 필요 없다. 전체 게이트는 실행하지 않았다. 실행에 사용한 임시 디렉터리를 삭제했고 이 작업 사본에서 실행한 `mesh.node`가 남아 있지 않음을 확인했다.

## 변경 커밋

- 보고서 초안 `3484be8d630fa3921f3a21513621d1ba3dad242d`
- 기준 실행과 입력 경로 조사 `31e32ae03f1cd8276487740107c09736dab02d79`
- LIVE-P733 정의와 시험 `1eaa01dac8c54d39b4048c5f611cc2d72a22b176`
- x402 상태표 `a510f2593858dbbdf79b6ad4d47eebad116de855`
