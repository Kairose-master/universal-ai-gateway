보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `web/x402view/server.py` | 완료 기록 검사의 네트워크별 수취인 형식 표. `mock:test`는 `mock-merchant-01`만 받는다. `eip155:84532`는 `0x`와 40자리 hex를 받는다. 허용 네트워크 표, base-mainnet 종료 코드 2, 루프백 밖 Host 거부는 그대로다. |
| `web/x402view/tests/test_summary_network.py` | LIVE-P733. v1·v2 `eip155:84532` 기록이 재생되고 요약 카드 네 곳과 흐름 문구 두 곳이 기록 네트워크와 같다. 다른 시험의 기대값은 그대로다. |
| `web/x402view/tests/test_sepolia_replay.py` | LIVE-P744. 허용 밖 수취인 형식과 base-mainnet 거부, 시드 42 B3 Sepolia 기록의 감사 루트 일치. |
| `security/properties.md` | LIVE-P744 정의. LIVE-P733 문장은 재생 결과와 맞춘다. |
| `handoff/x402-status-1206.md` | 24행. Sepolia 두 기록의 재생 결과. |
| `handoff/q899-report.md` | 기준 SHA, 수정 전 측정, 거부 규칙, 시험, 커밋 SHA. |

감사자가 볼 지점: 완료 기록 검사만 수취인 형식 표를 본다. `ALLOWED_RECORDING_NETWORKS`는 `mock:test`, `eip155:84532`이다. `base-mainnet`은 바인드 전에 종료 코드 2이다. 루프백 밖 Host는 400 `{"error":"invalid_host"}`이다. 기존 시험의 기대값, M1 18단계 감사 루트, 공식 S1~S3 핀은 유지한다. 흐름 문구의 수취인 코드는 `index.html`의 `mock-merchant-01`이다. 그 칸은 완료 기록 검사 밖이다.

## 목표

허용 네트워크가 `eip155:84532`이고 수취인이 `0x`와 40자리 hex인 완료 기록을 재생한다. v2 `mock:test`는 수취인 `mock-merchant-01`만 연다. 테스트넷 경로의 B3 v1·v2 기록을 화면에서 볼 수 있게 한다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `1a7eb3cc26bb69927fe7012845e49a7bb6b1468e`이다. 이 커밋은 `feat/r21-multihost` 팁이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. 동결일은 2026-12-09이다.

로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이다. 이 커밋은 위 팁의 조상이다. q891의 `web/x402view/tests/test_summary_network.py`와 LIVE-P733은 로컬 `integration/r21`에 없다. 작업 사본 `/workspace/kakao-gateway/wt-q899`의 브랜치 `q899-x402-sepolia-viewer-replay`는 `1a7eb3cc26bb69927fe7012845e49a7bb6b1468e`에서 분기했다.

속성 ID는 (속성 ID 없음)이다. 정의는 `security/properties.md`의 LIVE-P744이다.

## 변경 예정 파일

- `web/x402view/server.py`의 완료 기록 검사
- `web/x402view/tests/test_summary_network.py`
- `web/x402view/tests/test_sepolia_replay.py`
- `security/properties.md`
- `handoff/x402-status-1206.md`
- `handoff/q899-report.md`

## 확인할 항목

- 시드 42 기록 세 건의 수정 전 종료 코드, 요약 카드, 흐름 문구
- 수정 후 v1·v2 `eip155:84532` 재생과 네트워크 일치
- `mock:test`의 수취인 `mock-merchant-01` 유지
- 허용 밖 수취인 형식 거부
- base-mainnet 종료 코드 2
- 루프백 밖 Host 거부
- 허용 네트워크 표 유지
- 시드 42를 두 번 실행한 B3 Sepolia 감사 루트 일치
- LIVE-P733, LIVE-P744, 속성 정의 시험
- M1 18단계 감사 루트와 공식 S1~S3 핀, B3 x402 핀 유지
- 변이 검사 필요 여부

## 수정 전 측정

기록은 `/tmp/q899-run`에 시드 42로 만들었다. 뷰어는 한 번에 하나, 새 프로세스 그룹으로 띄웠다. 응답을 낸 그룹에는 종료 신호를 보냈고 종료 코드는 -15이다. Sepolia 두 프로세스와 base-mainnet 프로세스는 기동 거부로 스스로 끝났고 남은 PID는 없다.

세 기록의 `pass`는 true이다. v2 `mock:test` 감사 루트는 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`이다. v1·v2 `eip155:84532` 감사 루트는 `sha256:9bafb38144f0007fc9952b26d745915e4ac0d2e98815c8b7137afb2488b72858`이다. Sepolia 수취인은 `0x519d13cb…e9550`이다.

| 시드 42 기록 | 포트 | PID | 결과 | 요약 카드 네트워크 | 흐름 문구 네트워크 |
| --- | --- | --- | --- | --- | --- |
| v2 `mock:test` | 19095 | 591409 | HTTP 200, 15878바이트 | `mock:test` 4곳 | `mock:test` 2곳 |
| v1 `eip155:84532` | 19096 | 591426 | 종료 2 | 화면 없음 | 화면 없음 |
| v2 `eip155:84532` | 19097 | 591444 | 종료 2 | 화면 없음 | 화면 없음 |

Sepolia 표준 오류는 `실행 기록, 포트 또는 루프백 바인딩을 확인한다.`이다. 표준 출력은 비어 있다. v2 `mock:test`에서 Host `outside.example`은 HTTP 400, 본문 `{"error":"invalid_host"}`이다.

`x402.network`를 `base-mainnet`으로 바꾼 v2 기록 사본을 포트 19098, PID 591445로 기동하면 종료 코드 2이다. 표준 오류는 `실행 기록의 네트워크는 mock:test 또는 eip155:84532여야 한다.`이다. 표준 출력은 비어 있다.

## LIVE-P733 기대 변경

q891의 LIVE-P733은 v1·v2 `eip155:84532`에서 `완료된 B3 x402 실행 기록이 필요하다.`를 확인했다. 완료 기록 검사가 그 네트워크의 `0x`와 40자리 hex 수취인을 받은 뒤, 두 경우는 재생되고 요약 카드 네 곳과 흐름 문구 두 곳이 기록의 `x402.network`와 같다. `test_live_p733_same_seed_audit_root`와 다른 기존 시험의 기대값은 그대로다.

`test_live_p521_summary_cards`는 `eip155:84532`와 수취인 `mock-merchant-01`로 요약 카드를 연다. 수취인 형식 표의 `eip155:84532` 행은 그 수취인을 유지한다.

## 수취인 형식

| 네트워크 | 수취인 |
| --- | --- |
| `mock:test` | `mock-merchant-01` |
| `eip155:84532` | `mock-merchant-01`, `0x` 뒤 40자리 hex |

`mock:test`에 `0x` 주소, 빈 문자열, 다른 수취인 이름을 넣으면 `완료된 B3 x402 실행 기록이 필요하다.`이다. `eip155:84532`에서 길이가 다른 hex, `0X` 접두, hex 밖 문자, 접두 없는 40자리 hex도 같은 문장이다. `test_live_p521_summary_cards`가 쓰는 `eip155:84532`와 `mock-merchant-01` 조합은 표에 남아 있다.

## 수정 후 측정

같은 `/tmp/q899-run` 기록으로 뷰어를 다시 띄웠다. 한 번에 하나, 새 프로세스 그룹이다. 응답을 낸 그룹에는 종료 신호를 보냈고 종료 코드는 -15이다. base-mainnet 프로세스는 기동 거부로 스스로 끝났다. 측정 뒤 이 PID는 없다.

| 시드 42 기록 | 포트 | PID | 결과 | 요약 카드 네트워크 | 흐름 문구 네트워크 |
| --- | --- | --- | --- | --- | --- |
| v2 `mock:test` | 19095 | 606509 | HTTP 200, 15878바이트 | `mock:test` 4곳 | `mock:test` 2곳 |
| v1 `eip155:84532` | 19096 | 606512 | HTTP 200, 15896바이트 | `eip155:84532` 4곳 | `eip155:84532` 2곳 |
| v2 `eip155:84532` | 19097 | 606515 | HTTP 200, 15896바이트 | `eip155:84532` 4곳 | `eip155:84532` 2곳 |

세 기록 모두 Host `outside.example`은 HTTP 400, 본문 `{"error":"invalid_host"}`이다. 흐름의 수취인 코드는 세 기록 모두 `mock-merchant-01`이다. Sepolia 기록의 `plan.payee`는 `0x519d13cb…e9550`이다.

`base-mainnet` 사본은 포트 19098, PID 606518, 종료 코드 2이다. 표준 오류는 `실행 기록의 네트워크는 mock:test 또는 eip155:84532여야 한다.`이다. 표준 출력은 비어 있다. `ALLOWED_RECORDING_NETWORKS`는 `mock:test`, `eip155:84532`이다.

## 시험

pytest는 `/home/box/gate-venv-t/bin/python -m pytest`이고 `-n 2 -p no:cacheprovider`이다. 작업 디렉터리는 저장소 루트이다. 아래는 순서대로 한 번씩 실행했다.

| 대상 | 결과 |
| --- | --- |
| `web/x402view/tests/test_sepolia_replay.py` | 종료 0. 3 passed in 3.55s. |
| `web/x402view/tests/test_summary_network.py` | 종료 0. 4 passed in 5.18s. |
| `web/x402view/tests/test_view.py` `web/x402view/tests/test_host_network.py` | 종료 0. 10 passed in 5.99s. |
| `web/x402view/tests/test_check_flag.py` `test_contrast.py` `test_receipt_timeline.py` `test_x402_status_layout.py` | 종료 0. 8 passed in 1.49s. |
| `web/x402view/tests/test_filter_export.py` | 종료 0. 4 passed in 2.29s. |
| `gateway/tests/test_properties_table_format.py` `test_properties_test_paths.py` `test_properties_nodes_exist.py` `test_report_headers.py` `test_report_commit_shas.py` `test_docs_property_ids_defined.py` `test_design_docs_property_refs.py` | 종료 0. 123 passed. |
| `scripts/ci_scenario_roots.py B3-x402 B3-x402-v1 B3-x402-sepolia` | 종료 0. 세 줄 `감사 루트 일치`. |

같은 시드의 B3 Sepolia 감사 루트 비교는 `test_live_p744_same_seed_audit_root` 한 건이다. 기본 v2 비교는 기존 `test_live_p733_same_seed_audit_root`이다. v1·v2 Sepolia 핀은 `sha256:9bafb38144f0007fc9952b26d745915e4ac0d2e98815c8b7137afb2488b72858`이다. 기본 v2 핀은 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`이다.

`gateway/gateway`, 시나리오 스크립트, `scripts/scenario_roots.json`의 diff는 비어 있다. M1 18단계 감사 루트와 공식 S1~S3 핀은 그대로다. 제품 코드 `gateway/gateway`를 바꾸지 않아 변이 검사는 필요 없다. `handoff/hr/mutlock2.sh` 대상이 아니다. 전체 게이트는 실행하지 않았다.

## 커밋

- 보고서 초안 `b17b3a851a5aaa90e5b47a07b6477b588555bb38`
- 수정 전 측정 `e06ae288e1a7f6c1cdb950f4d5b936d75b65ad92`
- 완료 기록 검사 `ca65b572895dbf333800fa8d1566b50521d00617`
- LIVE-P733 `7600102a0034050d5e1648c4900e55196896ae82`
- LIVE-P744와 재생 결과 `1a3d348f832ac40f2c093c741e38fdfadde70111`
