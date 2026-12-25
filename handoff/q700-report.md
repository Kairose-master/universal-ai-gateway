보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/x402view/server.py` | 기존 B3 입력 검증을 거친 뒤 커널이 고른 루프백 포트에서 `/`를 호출한다. 시작 시 입력을 읽을 수 없으면 표준 오류에 진단을 출력한다. |
| `web/mesh/server.py` | 루프백 주소와 Host 허용 목록을 적용한다. `/` 다음 `/api/state`를 호출한다. 점검 요청에서만 상태 JSON의 최상위 필수 필드와 자료형을 검사한다. |
| `web/x402view/tests/test_check_flag.py`, `web/mesh/tests/test_mesh_check_flag.py` | 실제 CLI를 실행해 종료 코드, HTTP 상태와 본문 길이, 정상 출력의 바이트 일치를 확인한다. |
| `web/x402view/tests/__init__.py`, `web/x402view/tests/test_host_network.py` | 같은 이름의 점검 시험을 별도 모듈로 수집하도록 x402 시험 디렉터리를 패키지로 만들고 기존 시험의 가져오기를 상대 경로로 바꿨다. |
| `web/x402view/README.md`, `web/mesh/README.md` | 옵션 한 줄과 종료 조건을 확인한다. |
| `security/properties.md` | LIVE-P541 정의와 두 시험 노드를 확인한다. |
| `handoff/q700-report.md` | 기준 커밋, 실제 실행 출력, 검증 결과를 기록한다. |

두 서버는 응답 본문을 읽고 바이트 수를 계산한다. HTTP 연결과 수신 소켓은 점검이 끝나면 닫힌다. 정상 모드의 Host, 404, 501 시험 기대값은 그대로다.

## 기준과 커밋

작업 시작 시 `integration/r21`은 `2fc72c85cc2cbc436a8fd7877a129c41ecf1c38e`였다. `f10a873`이 이 커밋의 조상임을 확인했다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `80f10e647a1397b111598bdbd3335bd6ab253bb1`이다.

`q700-web-servers-check-flag` 브랜치의 커밋은 아래와 같다.

| 내용 | SHA |
| --- | --- |
| 보고서 초안 | `ec33e6fcd68650b275fe43547d402e85e7cae064` |
| 옵션, 속성, 시험, README | `3ecc395194dc82a270e52324c1c672b71073d5e8` |
| 시험 패키지 가져오기 수정 | `6105edfee7685543213ecaa4258ee9987f01eff6` |
| 지도 상태 필수 필드 검사 | `5c3ef733abb25f1587d58916b166c4f985bb4aef` |
| 실제 실행 결과 기록 | `f4709d09913c059d75a8e578cbe784043d5418ea` |

## 실제 실행 출력

지정한 가상 환경의 Python으로 저장소 루트에서 실행했다. x402의 정상 입력은 `gateway/scripts/scenario_b3_copurchase.py --seed 42 --payment x402 --json`으로 만든 기록을 두 점검에 재사용했다. 지도는 `web/mesh/fixtures/m2-state.json`을 사용했다. JSON 문법 오류 파일의 내용은 `{`와 줄바꿈이다.

| 명령과 입력 | 실행 | 종료 코드 | stdout | stderr |
| --- | --- | ---: | --- | --- |
| `web/x402view/server.py --check --result` · B3 기록 | 1 | 0 | `GET / 200 5151` | 0바이트 |
| 같은 명령과 입력 | 2 | 0 | `GET / 200 5151` | 0바이트 |
| `web/x402view/server.py --check --result` · JSON 문법 오류 | 1 | 1 | 0바이트 | `실행 기록 또는 루프백 바인딩을 확인한다.` |
| `web/mesh/server.py --check --state` · M2 상태 | 1 | 0 | `GET / 200 380`<br>`GET /api/state 200 14429` | 0바이트 |
| 같은 명령과 입력 | 2 | 0 | `GET / 200 380`<br>`GET /api/state 200 14429` | 0바이트 |
| `web/mesh/server.py --check --state` · JSON 문법 오류 | 1 | 1 | `GET / 200 380`<br>`GET /api/state 400 25` | 0바이트 |
| `web/mesh/server.py --check --state` · 빈 JSON 객체 | 1 | 1 | `GET / 200 380`<br>`GET /api/state 400 25` | 0바이트 |
| `web/mesh/server.py --check --state` · 없는 파일 | 1 | 1 | `GET / 200 380`<br>`GET /api/state 404 330` | 0바이트 |

`cmp`에서 서버별 정상 실행의 stdout과 stderr가 각각 일치했다. 줄바꿈을 포함한 stdout은 x402가 15바이트, 지도가 39바이트이며 stderr는 모두 0바이트다. x402의 입력 로딩 실패는 HTTP 기동 전에 발생했고 stderr는 줄바꿈을 포함해 58바이트다.

## 시험

| 시험 | 결과 |
| --- | --- |
| `python -m pytest web -q -n 4` | 147개 통과. |
| `scripts/ci_gate.sh --only pytest` | PASS. 1609개 통과, 1개 건너뜀, 실패·오류 0건. |
| 문서 속성 ID 시험 `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py` | 종료 코드 0 |
| M1 재실행과 M1·S1~S3 핀 시험 `test_live_p325_m1_twice_matches_pin`, `test_live_p339_m1_and_s_pins_unchanged` | 2개 통과. M1의 18단계 핀과 시드 42 재실행 두 건이 일치했다. |
| `scripts/ci_audit_roots.py` | S1~S3 실행 결과 3개가 모두 q94 핀과 일치했다. |

변이 검사는 필요 없다. 제품 코드 변경 범위는 `web/` 서버 두 개다.
