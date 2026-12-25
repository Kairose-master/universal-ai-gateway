보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/mesh/server.py` | `/api/state`의 ETag, `If-None-Match` 304, `since` 증분 본문. 조건부 헤더가 없는 본문은 상태 파일 바이트. 허용 Host, 404, 501은 기존 응답. |
| `web/mesh/live.py` | `LivePoller._http`가 노드 ETag를 저장하고 `If-None-Match`를 보낸다. 304는 이전 JSON을 성공으로 되돌린다. 실패 누적과 `stale_nodes` 계산은 기존 분기. |
| `web/mesh/tests/test_state_etag.py` | 본문 동일, 304, 상태 변경, `since` 세 경우, 폴러 304, 같은 상태의 ETag 일치를 본다. |
| `security/properties.md` | LIVE-P565 정의와 시험 노드. |
| `handoff/web-mesh-state-etag.md` | 해시, 304, `since`, 폴러 동작을 본다. |
| `handoff/q724-report.md` | 기준 커밋, 변경 전 실측, 구현 후 로컬 서버 표, 시험 결과를 본다. |

`web/mesh/static`은 고치지 않는다. 화면 폴링은 이 브리프 범위 밖이다.

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `6e4bccb7b0ad8a8d3d319647c96d90e3ed9482e9`이다. 제목은 `P23 핀 갱신, batch10 보고서 7차 병합 반영`이다. `integration/r21`과 `feat/r21-multihost`가 같은 커밋이다. `f10a873`은 이 커밋의 조상이다. 작업 사본은 `/workspace/kakao-gateway/wt-q724`, 브랜치는 `q724-web-mesh-state-etag`이다. 동결일은 2026-12-09이다. push하지 않는다.

추가 속성 ID는 (속성 ID 없음)이다. 이 브리프가 정의한 속성은 LIVE-P565 하나다. 시나리오 실행을 더하지 않는다. M1 18단계 감사 루트와 공식 S1~S3 핀 파일은 고치지 않는다.

`gateway/gateway` 제품 코드의 차이는 0줄이다. 변이 검사는 필요하지 않다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다.

## 변경 전 상태 경로

`Handler.serve`는 `urlsplit`의 경로만 본다. `/api/state`는 `server.state_file`을 `read_bytes`로 읽어 `200`과 `application/json; charset=utf-8`, `Content-Length`, `Cache-Control: no-store`로 돌려준다. 질의 문자열은 응답 본문에 반영되지 않는다. `--check`의 `CheckHandler`만 `steps`, `nodes`, `shared_entries`, `checks`, `taint` 타입을 확인하고, 어긋나면 `400`과 `{"error":"invalid_state"}` 25바이트를 낸다. 그 외 핸들러는 파일 바이트를 그대로 낸다. ETag와 `If-None-Match`는 없다.

`end_headers`는 CSP와 `X-Content-Type-Options: nosniff`를 붙인다. 없는 경로는 `send_error(404)`, 구현하지 않은 메서드는 표준 라이브러리의 501 HTML이다. Host 거부는 `parse_request`에서 `400`과 `{"error":"invalid_host"}`이다.

2026-12-04에 `127.0.0.1:18724`로 `web/mesh/fixtures/m2-state.json`을 연 실측이다. 프로세스는 측정 후 종료했다.

| 요청 | 상태 | 본문 바이트 | 관찰 |
| --- | --- | --- | --- |
| `GET /api/state` | 200 | 14429 | 픽스처 바이트와 같다. ETag 헤더는 없다. |
| `GET /api/state?since=1` | 200 | 14429 | 질의 없이 받은 본문과 같다. |
| `HEAD /api/state` | 200 | 0 | `Content-Length`는 14429이다. |
| `GET /no-such` | 404 | 330 | 표준 라이브러리 HTML. `Error code: 404`. |
| `POST /api/state` | 501 | 357 | 표준 라이브러리 HTML. `Unsupported method ('POST')`. |
| `GET /api/live-state` | 404 | 21 | `MESH_BUNDLE`이 없을 때 `{"error":"not found"}`. |

m2 픽스처의 `steps`는 1부터 18까지다.

## 변경 전 폴러

`web/mesh/live.py`의 `LivePoller`는 1초 간격으로 묶음의 노드를 읽는다. 감사 파일이 있으면 파일을 읽고, 게이트웨이와 공용은 파일이 없으면 `GET /v1/audit`를 호출한다. 이어서 게이트웨이 `GET /v1/state`와 공용 `POST /v1/shared/read`를 호출한다. `_http`는 `mesh.common.call`의 상태 코드와 JSON 객체만 받는다. 상태 코드가 200이 아니거나 객체가 아니면 `OSError("node read failed")`로 올려 그 노드의 연속 실패를 1 늘린다. 성공한 노드는 실패 횟수를 지운다. `stale_nodes`에는 실패한 노드 이름, 연속 실패 횟수, 마지막 성공 단계 번호가 들어간다. 루프의 예외는 `live poll failed: 예외이름`을 출력하고 `_latest_ok`를 끈다. 상태 JSON에는 시계를 넣지 않는다. 조건부 요청 헤더는 없다.

LIVE-P529 시험은 `web/mesh/tests/test_live_map.py::test_live_p529_stale_nodes_recover_with_reproducible_responses`이다. 공용 노드를 닫으면 마지막 읽기와 성공 단계 번호를 유지하고 실패 횟수가 폴링마다 1 증가한다. 다시 열면 목록이 비고 응답이 처음과 같다.

LIVE-P527은 채팅 중계다. `web/chat/live.py`의 `RelayPoller`가 `_call_node`를 덮어 연결 거부, 시간 초과, 응답 형식 오류를 `relay_errors`에 남긴다. 이 브리프는 `web/chat/live.py`를 고치지 않는다. 메시 폴러의 `_http`만 ETag를 다룬다.

## 구현

`fe0517607f260859913ab70900d9ce8987e06742`는 `GET /api/state`와 `HEAD /api/state`에 ETag를 붙인다. 상태 파일이 JSON 객체이면 `sort_keys=True`, `separators=(",", ":")`, `ensure_ascii=False`로 직렬화한 UTF-8 바이트의 SHA-256을 큰따옴표로 감싸 헤더에 넣는다. 시각과 파일 수정 시각은 해시 입력에 없다. `If-None-Match`를 쉼표로 나눈 항목이 그 값과 같으면 304, `Content-Length: 0`, 빈 본문이다. 조건부 헤더가 없거나 값이 다르면 200이고 본문은 상태 파일 바이트이다.

`15b533aad696de8db36b4764f037f493da7573c2`는 `since`를 읽는다. `since` 키가 없으면 파일 바이트를 그대로 낸다. 값은 `0` 또는 선행 0이 없는 10진 정수 하나다. 이벤트는 `steps` 항목 가운데 `step`이 0 이상의 정수인 것이다. 그 정수보다 큰 항목만 `{"steps":[...]}`로 정렬해 200을 낸다. 이 본문 바이트가 ETag 입력이다. 마지막 번호와 같으면 `{"steps":[]}`이다. 형식이 아니면 400과 `{"error":"since는 0 이상의 정수여야 한다."}`이다. 마지막 번호보다 크면 400과 `{"error":"since가 이벤트 범위를 벗어났다."}`이다.

`5bcda29bb9f9f717e4f0cc43b514a88d2511f243`는 `LivePoller._http`가 200 응답의 ETag와 JSON을 노드·메서드·경로별로 저장하게 한다. 다음 요청은 `If-None-Match`로 그 태그를 보낸다. 304이면 저장한 JSON을 상태 200으로 돌려 이전 상태를 유지한다. 저장이 없는 304는 `OSError("node read failed")`이다. 500을 비롯한 비정상 상태는 기존 실패 누적과 `stale_nodes` 분기를 탄다. 채팅 중계의 `RelayPoller._call_node`는 그대로다.

`e4f0591f579f2c5514c60f494a1f5374bf94b609`는 `web/mesh/tests/test_state_etag.py`와 LIVE-P565 정의를 넣는다. `1728696b3a5ee14fff302b90a6c4f22dbc1fcab0`는 `handoff/web-mesh-state-etag.md`에 같은 동작을 적는다.

`gateway/gateway`의 차이는 0줄이다. `deploy/builder_app.py`, `web/tests/test_host_reject_contract.py`, `web/mesh/static`의 차이도 0줄이다. 변이 검사는 필요하지 않다. `ci_gate.sh`의 mutants 단계, `run_mutants.py`, `ci_mutants_sharded.py`는 실행하지 않았다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다.

## 로컬 서버 실측

2026-12-04에 PID 4109146이 `127.0.0.1:18724`에서 기동 로그 `Listening on ('127.0.0.1', 18724)`를 냈다. 상태 파일은 `web/mesh/fixtures/m2-state.json`의 복사본으로 시작했다. m2의 `steps`는 1부터 18까지다. 측정이 끝난 뒤 그 PID에 SIGTERM을 보냈고 종료 상태는 -15이며 프로세스는 남아 있지 않았다.

| 요청 | 상태 | 본문 바이트 | Content-Length | ETag | 본문 SHA-256 앞 16자 |
| --- | --- | ---: | ---: | --- | --- |
| `GET /api/state` 첫 요청 | 200 | 14429 | 14429 | `"02fea4f769af9ba603cceaf957820a66b905801c526e1218f0eef56a760b9712"` | `e9a079abc7bb8415` |
| 같은 상태의 두 번째 `GET /api/state` | 200 | 14429 | 14429 | 위와 같다 | `e9a079abc7bb8415` |
| `If-None-Match`에 그 ETag | 304 | 0 | 0 | 위와 같다 | `e3b0c44298fc1c14` |
| `GET /api/state?since=17` | 200 | 473 | 473 | `"29660b2ef190236a252674d56f2456a4574acab4b32da42d8f80146fa30ed392"` | `29660b2ef190236a` |
| `GET /api/state?since=18` | 200 | 12 | 12 | `"4430e7786edc0f8419f02e909c15422ebf572287a58132d8f6f33250ce053121"` | `4430e7786edc0f84` |
| `GET /api/state?since=19` | 400 | 54 | 54 | 없음 | `edfd0a35dcbaa60c` |
| `GET /api/state?since=abc` | 400 | 53 | 53 | 없음 | `80ab9223770226f9` |
| `GET /api/state?since=-1` | 400 | 53 | 53 | 없음 | `80ab9223770226f9` |
| 시드 43으로 파일을 다시 쓴 뒤 이전 ETag로 `GET` | 200 | 14428 | 14428 | `"3327aeba01448021bade4f49b97a07be1de28f7161d97b2e7599dab25001cd4c"` | `5838694c1b94c228` |
| 새 ETag로 `If-None-Match` | 304 | 0 | 0 | 새 ETag | `e3b0c44298fc1c14` |
| `GET /no-such` | 404 | 330 | 330 | 없음 | `c96cf8ce66abd860` |
| `POST /api/state` | 501 | 357 | 357 | 없음 | `9db63badfe22ae31` |
| 변경 뒤 `HEAD /api/state` | 200 | 0 | 14428 | 새 ETag | `e3b0c44298fc1c14` |

`since=17`의 본문은 `steps`가 18인 객체 하나다. `since=18`의 본문은 `{"steps":[]}`이다. `since=19`의 본문은 `{"error":"since가 이벤트 범위를 벗어났다."}`이다. `since=abc`와 `since=-1`의 본문은 `{"error":"since는 0 이상의 정수여야 한다."}`이고 두 본문의 SHA-256이 같다. 404와 501 본문은 표준 라이브러리 HTML이다. 첫 200 본문은 픽스처 바이트와 같다.

## 시험

| 실행 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest web/mesh -q -n 4 -p no:cacheprovider` | 34 passed, 6.03s, 종료 코드 0 |
| `/home/box/gate-venv-t/bin/python -m pytest web -q -n 4 -p no:cacheprovider --deselect web/tests/test_host_reject_contract.py::test_live_p492_host_reject_contract` | 159 passed, 1 error, 20.99s, 종료 코드 1 |
| `web/chat/tests/test_check_flag.py` `web/mesh/tests/test_check_flag.py` `web/x402view/tests/test_check_flag.py` 수집 | 4 tests collected, 1 error, 종료 코드 2 |
| `timeout 25`으로 `web/tests/test_host_reject_contract.py::test_live_p492_host_reject_contract` | 1 failed, 24.85s. `timeout` 종료 코드 124 |
| `gateway/tests/test_docs_property_ids_defined.py` `test_design_docs_property_refs.py` `test_properties_nodes_exist.py` `test_report_headers.py` `test_docs_whitespace.py` `test_handoff_links_exist.py`를 `-q -n 4` | 진행 표시 122건, 종료 코드 0 |

`pytest web`의 수집 오류는 `web/mesh/tests/test_check_flag.py`이다. 이미 불러온 `test_check_flag`의 `__file__`이 `web/chat/tests/test_check_flag.py`라서 모듈 이름이 충돌한다. 세 파일은 기준 커밋 `6e4bccb7b0ad8a8d3d319647c96d90e3ed9482e9`에 있다. 파일 이름을 바꾸지 않았다. `pytest web/mesh`는 그 파일을 단독으로 모아 34건 안에 포함해 통과했다.

같은 커밋의 `web/tests/test_host_reject_contract.py`는 `uvicorn.run`을 시험 함수로 바꾼 뒤 `deploy/builder_app.main`을 호출한다. 기준의 `main`은 `uvicorn.Server.run()`을 호출한다. 수용 명령 `pytest web -q -n 4`의 워커 PID 4120781이 `127.0.0.1:8765`에서 `Uvicorn running` 로그를 남긴 뒤 `ep_poll`에 머물렀다. 약 10분 뒤 이 세션이 띄운 PID 4120613, 4120735, 4120754, 4120781, 4120807만 종료했다. 요약 행은 출력되지 않았고, 점 진행은 90%와 그 뒤 15개까지 찍혔다. `timeout 25` 재실행은 `builder-ready mode=demo port=8765 endpoints=3` 뒤에 신호가 `builder-stop`을 냈고, 70행에서 `ValueError: not enough values to unpack (expected 1, got 0)`로 실패했다. 빌더와 이 시험은 수정 범위 밖이라 수용 명령의 종료 코드 0은 이 작업 사본에서 나오지 않는다.

`GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_JOBS=4 scripts/ci_gate.sh --only pytest`는 pytest 단계만 실행했다. 결과는 1610 passed, 1 failed, 1 skipped, 29 xfailed, 180.24s이다. 실패는 `tests/test_scenario_roots_env_independence.py::test_live_p506_scenario_roots_env_independence[M3-B]`이고, 시나리오 프로세스가 `mesh.scenarios.a2_decision`에서 `RuntimeError: private_read`로 끝났다. 같은 노드를 `-n 1`로 다시 실행하면 종료 코드 0이다. `gateway/gateway`와 시나리오 파일은 기준 커밋과 같다. 기대값과 감사 루트 핀은 바꾸지 않았다. mutants 단계는 건너뛰었다.

## 커밋

결과 보고서 커밋은 `90fbf94f6dcd875899031cd62e77600d243d1661`이다.
