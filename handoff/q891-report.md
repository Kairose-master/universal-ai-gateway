보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `gateway/scripts/scenario_b3_copurchase.py` | `_x402_summary`의 `network`. 값은 `X402Session.network`이다. 결과 JSON의 `x402`에만 들어간다. |
| `web/x402view/tests/test_summary_network.py` | LIVE-P733. xfail 표시는 없다. 기본 v2는 요약 카드와 흐름 문구를 보고, Sepolia 두 기록은 `x402.network`와 뷰어 완료 기록 거부를 본다. |
| `security/properties.md` | LIVE-P733 문장. 시험 경로는 유지한다. |
| `handoff/x402-status-1206.md` | 24행. 세 기록의 `x402.network`와 재생 결과. |
| `handoff/q891-report.md` | 기준 커밋, 감사 루트, 화면 측정, 시험, 커밋 SHA. |
| `handoff/index.md` | 이 보고서의 색인 한 행. |

B3 x402 기록은 실행에 쓴 네트워크를 `x402.network`로 낸다. 기본 v2 화면의 요약 카드와 흐름 문구는 그 값과 같다. 허용 네트워크 표, base-mainnet 기동 거부, B3 감사 루트 핀, 뷰어의 Sepolia 수취인 검사는 유지한다.

작업 시작 때 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `ab1beb440f62c73d4463ab5a687bff594134d3a8`이다. 작업 사본 `q891-b3-record-network-field`는 이 커밋에서 시작한다. 이 커밋은 `f10a87364a1d8675483d64fc48c9004e0a211f36`과 `integration/r21`의 자손이다. q887의 `test_summary_network.py`와 LIVE-P733 정의가 이 커밋에 있다. 동결일은 2026-12-09이다.

## 감사 루트

`audit_root`는 `gw.audit.audit_root`이다. `_x402_summary`의 반환값은 `_finish`가 결과 JSON의 `x402`에 넣는다. 감사 레코드 필드는 `gateway.types.AUDIT_FIELDS`이고 결과 JSON은 그 입력에 없다.

저장소 파일을 바꾸기 전에 프로세스 안에서 `_x402_summary` 반환에 `network`를 더해 시드 42를 실행했다. 세 감사 루트는 핀과 같았고 `pass`는 true였다. 패치한 기본 v2를 다시 실행한 루트도 같았다.

코드를 넣은 뒤 `scripts/ci_scenario_roots.py B3-x402 B3-x402-v1 B3-x402-sepolia`는 종료 코드 0이고 세 줄 모두 `감사 루트 일치`이다.

| 기록 | 감사 루트 |
| --- | --- |
| B3-x402 | `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0` |
| B3-x402-v1 | `sha256:9bafb38144f0007fc9952b26d745915e4ac0d2e98815c8b7137afb2488b72858` |
| B3-x402-sepolia | `sha256:9bafb38144f0007fc9952b26d745915e4ac0d2e98815c8b7137afb2488b72858` |

측정 배치에서 기본 v2의 두 번째 실행은 종료 코드 1, `pass` false, 감사 루트 `sha256:bdb7d7e7a5f1a0bd6eb434db120e7c8733d23fe259c6a03cd4e4ed680db28005`, 표준 오류 1343바이트였다. 같은 명령을 그 뒤에 6회 실행했고 종료 코드 0, 루트 접두사 `ef43fa5b`였다. 핀 대조 스크립트도 일치했다.

## 기록 필드

`_x402_summary`는 `world.session.network`를 `network`로 넣는다. 시드 42 기록의 값은 v2 `mock:test`에서 `mock:test`, v1 `eip155:84532`와 v2 `eip155:84532`에서 `eip155:84532`이다.

## 뷰어의 Sepolia 수취인 검사

`web/x402view/server.py`의 `render_page`는 `plan.payee`가 `mock-merchant-01`인 완료 기록만 연다. 그 외에는 `ValueError` `완료된 B3 x402 실행 기록이 필요하다.`를 내고, CLI는 바인드 전에 종료 코드 2와 `실행 기록, 포트 또는 루프백 바인딩을 확인한다.`를 낸다. Sepolia 기록의 수취인은 `0x519d13cb…e9550`이다. 이 검사는 바꾸지 않았다. `server.py`의 diff는 비어 있다.

`x402.network`가 `base-mainnet`인 기록 사본을 포트 19094로 기동하면 종료 코드 2이고 표준 오류는 `실행 기록의 네트워크는 mock:test 또는 eip155:84532여야 한다.`이다. 표준 출력은 비어 있다.

## 화면 측정

기록과 뷰어는 `/tmp/q891-run`에서 새 프로세스 그룹으로 띄웠다. 뷰어는 한 번에 하나다. 응답을 낸 그룹에는 종료 신호를 보냈고 종료 코드는 -15이다. Sepolia 두 프로세스는 기동 거부로 스스로 끝났고 남은 PID는 없다.

| 시드 42 기록 | 포트 | PID | 결과 | 요약 카드 네트워크 | 흐름 문구 네트워크 |
| --- | --- | --- | --- | --- | --- |
| v2 `mock:test` | 19091 | 424436 | HTTP 200, 15878바이트 | `mock:test` 4곳 | `mock:test` 2곳 |
| v1 `eip155:84532` | 19092 | 424438 | 종료 2 | 화면 없음 | 화면 없음 |
| v2 `eip155:84532` | 19093 | 424450 | 종료 2 | 화면 없음 | 화면 없음 |

기본 v2에서 요약 카드와 흐름 문구는 같다. Sepolia 두 기록은 화면이 없다. 기록의 `x402.network`는 `eip155:84532`이다.

## 시험

작업 디렉터리는 저장소 루트 또는 `gateway/`이다. pytest는 `/home/box/gate-venv-t/bin/python -m pytest`이고 `-n 2 -p no:cacheprovider`이다. 아래는 순서대로 한 번씩 실행했다.

| 대상 | 결과 |
| --- | --- |
| `web/x402view/tests/test_summary_network.py` | 종료 0. 4 passed in 4.35s. xfail 0. |
| `web/x402view/tests/test_view.py` `web/x402view/tests/test_host_network.py` | 종료 0. 10 passed in 5.49s. |
| `gateway/tests/test_docs_property_ids_defined.py` `test_design_docs_property_refs.py` `test_properties_table_format.py` `test_report_headers.py` `test_report_commit_shas.py` | 종료 0. |
| `gateway/tests/test_properties_test_paths.py` `test_properties_nodes_exist.py` | 종료 0. |
| `tests/test_x402_binding.py::test_p904_same_seed_repeats_the_audit_root` `tests/test_x402_b3_variants.py::test_p909_v1_sepolia_same_seed_repeats_the_audit_root` | 종료 0. 2건 통과. |
| `scripts/ci_scenario_roots.py B3-x402 B3-x402-v1 B3-x402-sepolia` | 종료 0. 세 줄 `감사 루트 일치`. |

같은 시드의 감사 루트 비교는 `test_live_p733_same_seed_audit_root` 한 건이다. 제품 코드 변경은 `gateway/scripts/scenario_b3_copurchase.py`이다. `gateway/gateway`는 그대로다. 변이 검사는 필요 없다. `handoff/hr/mutlock2.sh` 대상이 아니다. 전체 게이트는 실행하지 않았다. M1 18단계 감사 루트와 공식 S1~S3 핀은 그대로다.

## 커밋

- 보고서 초안 `fd79b3226c2fb226ea1fbf67889424ff86b262e6`
- 감사 루트 확인 `477420624bbf7f9129ee26f6437e5c33aaf62ab1`
- `x402.network` 필드 `1bece871701f71ae0aec967a79857a022284f164`
- LIVE-P733과 상태표 24행 `eeec3a0f89dbedee6a31585ffeee42a088a0edd2`
- 화면 측정과 시험 결과 `9bd0b748fa2f8aa189578f9753fba624ed741070`
- 보고서 커밋 SHA `61749c283301dea09fa02e6dc009f4290c5ca26f`

이 작업에서 띄운 `mesh.node`는 없다. `/tmp/q891-run`과 측정 스크립트는 삭제했다.
