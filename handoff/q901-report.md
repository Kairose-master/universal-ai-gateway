보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `handoff/memory-split/x402-demo-script.md` | 장면 표 10행 v2, 11행 v1. 명령, 화면 값, 루트 접두 `9bafb381`, 예상 초 5. 1행부터 9행의 칸은 그대로다. |
| `handoff/memory-split/recording-order-r22-final.md` | 5분 편집안의 부록 행 두 개. 본편 초 0, 부록 초 5. 본편 합 300은 그대로다. |
| `gateway/tests/test_x402_sepolia_demo_scene.py` | LIVE-P746. 대본의 새 행 루트 접두와 시드 42 두 실행의 감사 루트. |
| `security/properties.md` | LIVE-P746 정의. 허용 네트워크와 mainnet 거부 문장은 그대로다. |
| `handoff/q901-report.md` | 기준 SHA, 실행 값, 시험, 커밋 SHA. |

감사자가 볼 지점: 새 장면 행의 명령, 화면 값, 루트 접두가 시드 42 실행과 같은지. 본편 초 합 300이 유지되는지. 기존 장면 행의 문자가 유지되는지.

## 목표

x402 시연 대본에 B3 v1·v2 `eip155:84532` 재생 장면을 더하고, 화면 값과 감사 루트 접두를 시드 42 실행으로 채운다. 녹화자가 대본만 보고 테스트넷 장면을 찍을 수 있게 한다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `5059c7397407392c9b54c6d50eaeb0b3ccfa4f20`이다. 작업 사본을 만드는 시점의 같은 명령은 `d3cc029ea04d6474f89f1f58f51688a0a7d05249`이다. 브랜치 `q901-x402-sepolia-demo-scene`은 그 커밋에서 갈라졌다. 이 커밋은 `feat/r21-multihost` 팁이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. 동결일은 2026-12-09이다.

로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이다. q899의 Sepolia 재생은 그 커밋에 없다. 작업 사본 경로는 `/workspace/kakao-gateway/wt-q901`이다. push하지 않는다.

속성 ID는 (속성 ID 없음)이다. 정의는 `security/properties.md`의 LIVE-P746이다.

## 변경 예정 파일

- `handoff/memory-split/x402-demo-script.md`
- `handoff/memory-split/recording-order-r22-final.md`의 부록 행
- `gateway/tests/test_x402_sepolia_demo_scene.py`
- `security/properties.md`
- `handoff/q901-report.md`

## 확인할 항목

- 시드 42로 B3 v1·v2 `eip155:84532`를 각각 두 번 실행한 감사 루트 접두
- 19000번대 루프백 뷰어의 요약 카드 네트워크, 흐름 문구, 수취인 표시
- 대본 새 행의 명령, 화면 값, 루트 접두, 예상 초
- 본편 300초 유지와 부록 초 배정
- 기존 장면 행, 허용 네트워크 표, mainnet 거부 유지
- LIVE-P746 시험과 속성 정의 시험
- M1 18단계 감사 루트와 공식 S1~S3 핀, 기존 B3 핀 유지
- 변이 검사 필요 여부

## 실행 기록

시드 42, `--payment x402`, `--x402-network eip155:84532`. v1과 v2를 각각 두 번 실행했다. 표준 오류는 비어 있고 종료 코드는 0이다. 네 파일의 JSON 바이트는 3587로 같고, 파일 내용도 같다. `pass`는 true, `payment_amount`는 40126, `x402.network`는 `eip155:84532`이다. 감사 루트는 `sha256:9bafb38144f0007fc9952b26d745915e4ac0d2e98815c8b7137afb2488b72858`이다. 접두는 `9bafb381`이다. 기록의 `plan.payee`는 `0x519d13cb…e9550`이다.

| 실행 | 벽시계(초) | 감사 루트 접두 |
| --- | ---: | --- |
| v1 1회 | 1.386 | `9bafb381` |
| v1 2회 | 1.270 | `9bafb381` |
| v2 1회 | 1.289 | `9bafb381` |
| v2 2회 | 1.264 | `9bafb381` |

뷰어는 한 번에 하나, fork 뒤 `setsid`로 새 세션에서 `127.0.0.1`에 띄웠다. 페이지를 읽은 뒤 그 PID를 프로세스 그룹 ID로 SIGTERM을 보냈고 wait 상태는 15이다. 확인 뒤 두 PID는 없다.

| 기록 | 포트 | PID | HTTP | 바이트 | 요약 카드 네트워크 | 흐름 문구 네트워크 | 수취인 표시 |
| --- | ---: | ---: | --- | ---: | --- | --- | --- |
| v1 | 19021 | 629527 | HTTP/1.0 200, `text/html; charset=utf-8` | 15896 | `eip155:84532` 4곳 | `eip155:84532` 2곳 | `mock-merchant-01` 1곳 |
| v2 | 19022 | 629535 | HTTP/1.0 200, `text/html; charset=utf-8` | 15896 | `eip155:84532` 4곳 | `eip155:84532` 2곳 | `mock-merchant-01` 1곳 |

두 페이지 바이트는 같다. 제목과 h1은 `B3 x402 모의 결제`이다. 머리글은 `모의 결제, 테스트넷 이름만 사용`이다. 노트는 `실행 기록 재생 · 네트워크 eip155:84532`이다. 402 줄은 요구 금액 `40,126,000` USDC 원자 단위 (`40,126` KRW), 네트워크 `eip155:84532`, 수취인 `mock-merchant-01`이다. `전원 서명 · 완료`, 재요청 `PAYMENT-SIGNATURE`, `HTTP 200 OK`, 결제 검증 `성공`, 정산 `성공`, `PAYMENT-RESPONSE`가 있다. 바닥글은 `헤더 · 미기록`, `키 · 미기록`이다. 페이지에 픽스처 주소 16진수는 없다.

순서표 5분 편집안의 B3 행은 본편 60초, 부록 5초다. 부록 5초는 결제 요약 필드 설명이다. 테스트넷 재생은 요약 카드 네트워크, 흐름 문구, 수취인 표시를 보여 주는 같은 단위라 부록 5초를 행마다 둔다. 본편 초는 0이다. 두 행의 부록 초 합은 10이다. 본편 합 65+45+35+30+30+60+35=300은 그대로다.

## 대본

`handoff/memory-split/x402-demo-script.md`에 10행 v2, 11행 v1을 더했다. 명령, 화면 값, 루트 접두 `9bafb381`, 예상 초 5는 위 실행과 같다. 1행부터 9행의 칸은 그대로다. `handoff/memory-split/recording-order-r22-final.md`의 5분 편집안에 부록 행 두 개를 더했다. 각 행의 본편 초는 0, 부록 초는 5이다.

## 시험

pytest는 `/home/box/gate-venv-t/bin/python -m pytest`이고 `-n 2 -p no:cacheprovider`이다. 작업 디렉터리는 저장소 루트이고 `PYTHONPATH=gateway:.`이다. 아래는 순서대로 한 번씩 실행했다. 종료 코드는 0이다.

| 대상 | 결과 |
| --- | --- |
| `gateway/tests/test_x402_sepolia_demo_scene.py` | 1 passed |
| `gateway/tests/test_properties_table_format.py` `test_properties_test_paths.py` `test_properties_nodes_exist.py` `test_report_headers.py` `test_report_commit_shas.py` `test_docs_property_ids_defined.py` `test_design_docs_property_refs.py` `test_x402_v1_mock_reject.py` | 124 passed |
| `gateway/tests/test_recording_order_commands.py` `test_m9_ports_consistent.py` | 2 passed |

같은 시드의 감사 루트 비교는 `test_live_p746_same_seed_audit_root` 한 건이다. v1과 v2를 각각 두 번 실행하고, 대본 10행·11행의 루트 접두와 대조한다.

`gateway/gateway`, `scripts/scenario_roots.json`, M1 픽스처의 diff는 비어 있다. M1 18단계 감사 루트와 공식 S1~S3 핀, 기존 B3 핀은 그대로다. 제품 코드 `gateway/gateway`를 바꾸지 않아 변이 검사는 필요 없다. `handoff/hr/mutlock2.sh` 대상이 아니다. `ci_gate.sh`는 실행하지 않았다.

## 커밋

- 보고서 초안 `818237b2b4b9d92a99499eab07334397c20840b7`
- 실행 기록 `781ceac614001a9ccffbc4d894bf5268d05502a8`
- 대본과 부록 행 `69232b81ef8a2aff5fab06f648d83a4d96d1ab69`
- LIVE-P746 `776a509e6bc9babbe273f0222800d66da0994b28`
- 시험 결과 `a1d7109716401544289462a30c188c6a9e271677`
