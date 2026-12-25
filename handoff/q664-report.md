보안 감사 대상

## 변경 파일

- `handoff/recording-day-timing.md`
- `handoff/memory-split/rehearsal-recording-day.md`
- `handoff/q664-report.md`

제품 코드, `security/properties.md`, 핀, 시험 기대값은 이 브랜치에 없다.

## 감사 지점

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `716fe5086901c61e695a9e92286536cc2083f235`이다. 이 커밋은 그때의 `integration/r21` HEAD이고 `feat/r21-multihost`와 같다. `f10a873`의 후손이다. 작업 사본은 `/workspace/kakao-gateway/wt-q664`, 브랜치는 `q664-recording-day-timing`이다. push하지 않았다. 동결일은 2026-12-09이다.

[시간표](recording-day-timing.md)는 `handoff/memory-split/recording-order-r22-final.md`의 촬영 순서 행과 2026-12-07 주인 2명 행을 `/tmp/q664-takes`에서 한 차례 실행한 초이다. 시각은 2026-12-04 09:10:56 +0900부터 09:11:29 +0900까지다. 소요 초는 프로세스 시작부터 종료까지다. 서버는 순서표가 여는 주소를 받은 뒤 띄운 PID만 SIGTERM으로 끝냈다. 대기 초는 수신 주소 출력까지이고 소요 초에 포함된다. 첫 응답 초는 첫 HTTP 응답까지이고 소요 초에 포함된다. 누적 분은 소요 초의 합이다. 채팅은 `127.0.0.1:19066`, 지도는 `127.0.0.1:19067`, x402 화면은 `127.0.0.1:19068`이다. M9는 순서표의 9100, 9101, 9111, 9112, 9113을 쓰고 명령이 끝나며 닫았다.

명령 소요 합은 25.216초, 0.420분이다. 숫자 예상 초의 합은 355초이고 그 구간의 여유 초 합은 340.674초다. M9 아홉 장면은 예상 초가 기록 없음이라 여유 초를 0.000으로 두고 소요 10.890초를 촬영 블록에 더한다. 촬영 블록 합은 365.890초, 6.098분이다. 주인 2명 구간은 7.694초이고 3명 M9 10.890초를 대체하면 촬영 블록 합은 362.694초, 6.045분이다.

A1 healthz 네 포트는 종료 코드 7이다. 도구 호출은 입력하지 않았다. `/workspace/kakao-gateway-secrets`는 읽지 않았다. 서버 PID 2755056, 2756062, 2756288, 2756614, 2759525는 종료 코드 -15이고 종료 확인의 `kill -0`은 실패했다. 채팅의 단계 1~18, 나란히 보기 8·13·16·18, `/api/state`는 200이다.

M1 실행 루트는 private-A `sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088` 9건, gateway `sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849` 30건, shared `sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3` 7건, private-B `sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa` 7건, 교차 연결 14다. `mesh-run.json`은 `mesh/fixtures/m1-state.sample.json`과 바이트가 같다. M3·M4·M7·M9 상태 파일은 `web/mesh/fixtures`의 해당 파일과 바이트가 같다. 두 B3 루트는 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`이다. `scripts/ci_scenario_roots.py M9` stdout는 `M9 감사 루트 일치`이다. `M9-2owner` stdout는 `M9-2owner 감사 루트 일치`이다. 이번 실행의 402 줄 포트는 45019이다. 공식 S1~S3 핀 파일은 수정하지 않았다.

`rehearsal-recording-day.md`에서 이번 소요와 다른 순서표 구간의 실행 시간과 준비 초만 바꿨다. 대상은 M1, A1, A2, A4, B4, M9-0, M9-1, M9-5, M9-7, M9-8, B3, x402 화면, 감사 루트 대조의 실행 시간과 준비 2.192초, 0.069초, 0.043초, 0.061초, 0.062초이다. M9-2, M9-3, M9-4, M9-6의 0.000초와 M9-4의 0.003초는 같다. 지시서 구간의 초, 03:29 실행 시각, PID, 8766·8767·8768, 402 포트 37907은 그 기록이라 그대로 두었다.

속성 ID는 (속성 ID 없음)이다. 새 시험은 없다. `security/properties.md`는 수정 범위 밖이라 정의 행을 추가하지 않았다. 같은 시드 42를 두 번 돌려 감사 루트가 같은 확인은 `scripts/ci_scenario_roots.py M9` 한 명령이다. 순서표의 M9-2owner 행도 그 스크립트를 한 번 실행했다.

`gateway/gateway` 제품 코드 변경이 없다. `handoff/hr/mutlock2.sh`는 이 체크아웃에 없고 실행하지 않았다. 변이 단계는 실행하지 않았다. `scripts/ci_gate.sh --only pytest`만 돌렸다.

`gateway/tests/test_docs_property_ids_defined.py`와 `gateway/tests/test_design_docs_property_refs.py`는 `-q -n 4`에서 종료 코드 0이다. 게이트 1차 로그 `/tmp/tmp.zo81m673SO`는 1599 passed, 1 failed, 1 skipped이다. 실패는 `tests/test_scenario_roots_env_independence.py::test_live_p506_scenario_roots_env_independence[M3-A]`이고 reject 루트가 핀과 달랐다. 같은 M3 네 조합을 따로 `-n 4`로 실행하면 4개 통과한다. 2차 로그 `/tmp/tmp.jPjsSd4KYQ`는 2026-12-04T09:20:16+09:00에 시작해 09:21:36에 끝났고 1600 passed, 0 failed, 1 skipped, OVERALL PASS이다. 시험 기대값과 핀은 고치지 않았다.

## 커밋

- 보고서 초안 `ca2500aa9cff542aa6b03bc7a62eabe9ed42110e`
- 시간표와 리허설 소요 `bfc3816f96d47296ab04b3c2da3344b7919c6da7`
