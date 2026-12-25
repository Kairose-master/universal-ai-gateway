보안 감사 대상

- `web/status/server.py`, `web/status/index.html`에서 루프백 바인딩, Host 검사, 상태 파일 검증과 칸별 오류 표시를 확인한다.
- `web/status/tests/test_board.py`, `security/properties.md`에서 LIVE-P567 시험 연결과 동일 입력의 응답 재현성을 확인한다.
- `web/status/README.md`에서 상태 파일 입력과 점검 사용법을 확인한다.
- `handoff/q726-report.md`에 기준과 검증 결과를 기록한다.

## 기준

- 작업 시작 시 `integration/r21`과 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 모두 `6e4bccb7b0ad8a8d3d319647c96d90e3ed9482e9`다.
- `f10a873`이 기준 커밋의 조상임을 확인했다. 동결은 2026-12-09다.

## 기존 서버 계약과 표시 항목

세 서버는 공통 Host 검사기를 쓴다. 기본값은 `localhost,127.0.0.1`이며 이름의 대소문자를 구분하지 않고 포트 접미사는 문법만 검사한다. Host가 없거나 중복되거나 형식 또는 목록을 벗어나면 라우팅 전에 400을 반환한다.

| 서버 | 입력과 경로 | 상황판 표시 |
| --- | --- | --- |
| `web/mesh` | 루프백에서 정적 지도와 `/api/state`의 파일, `/api/live-state`의 수집 JSON을 제공한다. `MESH_MAP_ALLOWED_HOSTS`로 목록을 지정한다. | `nodes[].id` 중 `stale_nodes[].node`에 없는 항목 수와 전체 수를 표시한다. 정적 파일에서 오래된 노드 목록이 생략되면 기록된 노드 수를 사용한다. |
| `web/x402view` | IPv4 루프백에서 B3 실행 JSON을 시작 시 읽어 일반 및 녹화 HTML을 제공한다. `X402VIEW_ALLOWED_HOSTS`로 목록을 지정한다. | `x402.transactions`의 거래 수와 재요청 2xx 건수 및 단위별 금액을 표시한다. 목록 생략 시 `x402.status`와 `payment_amount`로 단일 거래를 요약한다. |
| `web/chat` | 기본 IPv4 루프백에서 정적 화면과 `/api/sessions/<시나리오>`의 공식 실행 뷰 또는 W1~W3 재생 트레이스를 제공한다. `CHAT_ALLOWED_HOSTS`로 목록을 지정한다. | 세션의 `scenario`, `run.steps_auto`, `run.steps_held`로 시나리오와 자동·보류 단계 수를 표시한다. |

## 실제 HTTP 재현성

정상 입력은 지도 `m2-state.json`, 시드 42로 생성한 B3 x402 CLI 결과, 채팅 `demo/traces/w2.json`이다. 누락은 생성하지 않은 임시 경로로, 형식 오류는 거래 원소가 `{"amount":false}`인 x402 JSON으로 재현했다. 각 행마다 운영 CLI를 포트 0으로 띄워 `/api/board`에 GET을 두 번 보내고 응답 본문을 직접 비교했다. 각 행이 끝나면 그 행에서 시작한 자식 PID만 종료하고 회수했다.

| 입력 | HTTP 1차 / 2차 | 본문 바이트 1차 / 2차 | 응답 본문 SHA-256 | 바이트 일치 | 확인 필요 칸 |
| --- | --- | --- | --- | --- | --- |
| 세 파일 정상 | 200 / 200 | 176 / 176 | `ec32d67f4b6f022a644bf2c5b38fc2a6efb328706127446312c7c3e39f54e4b5` | 일치 | 없음 |
| 지도 파일 없음 | 200 / 200 | 271 / 271 | `e442b456ca043ae7ff1a7e3cf72231541e26ce31832023db6174961f7fd6a7ab` | 일치 | mesh |
| x402 형식 오류 | 200 / 200 | 279 / 279 | `0cd185eee5971c068cab34e77d3ada4680c7fc23d98e0d1be3ed54d12b9bdf7a` | 일치 | x402 |
| 모두 없음 | 200 / 200 | 414 / 414 | `489019ddca5f08a911209f636b15636bc0666d258c43a9cded556f8b71dcb2ef` | 일치 | chat, mesh, x402 |

정상 입력의 `--check`는 `GET / 200 2082`와 `GET /api/board 200 176`을 출력하고 0으로 종료했다.

## 검증과 변경 범위

- 거래 중첩 형식 검사를 보강한 뒤 네 행을 다시 실행해 표의 본문 바이트 수, SHA-256과 오류 칸이 모두 일치함을 확인했다.
- Chrome의 1280×720 창에서 메시·x402·채팅 칸 세 개가 같은 줄에 배치됨을 확인했다.
- `python -m pytest web -q -n 4`는 164개 통과, 기존 시험 1개 실패, 수집 오류 1개였다. 기준 커밋에 이미 있는 `web/chat/tests/test_check_flag.py`와 `web/mesh/tests/test_check_flag.py`가 기본 import 모드에서 충돌한다. `web/tests/test_host_reject_contract.py::test_live_p492_host_reject_contract`는 `uvicorn.run`을 대역으로 바꾸지만 `deploy/builder_app.py`는 `BuilderServer.run()`을 호출한다. 시험이 실제로 연 8765 서버를 해당 시험에서 시작한 PID에 신호를 보내 종료하자, 대역의 `responses`가 비어 있어 실패했다. 수용 기준의 전체 웹 명령은 이 두 문제로 미충족이다.
- 경로를 나누어 `web/chat/tests web/x402view/tests web/status/tests`에서 133개, `web/mesh/tests`에서 32개가 통과했다. 새 상황판 시험 7개는 이 결과에 포함된다. 문서 속성 ID 시험 두 파일은 117개가 통과했다.
- 기준과의 diff에서 기존 웹 서버와 시험, M1 18단계 감사 루트, 공식 S1~S3 핀과 메시 규칙 파일의 변경이 없음을 확인했다. B3 x402의 동일 시드 감사 루트는 기존 `test_live_p362_recording_audit_root`가 확인한다.
- `scripts/ci_gate.sh --only pytest`는 1611개 통과, 1개 건너뜀, 실패와 오류 0개로 통과했다.
- 제품 코드 `gateway/gateway`의 변경이 없어 변이 검사는 필요 없다.

## 커밋

| 변경 | SHA |
| --- | --- |
| 보고서 초안 | `ea1d80931dd8153d278d29e9e1ab32044a25a577` |
| 기존 서버 계약 조사 | `1377c68dfa96625d93243795801409224c3de95b` |
| 서버와 화면 | `d9284e43b005b64f54d679bbc7fd28100ffb37c0` |
| 자체 점검 | `f942da63ea886b9b93a49dd729902cb21585f174` |
| 실제 HTTP 측정 | `7012cd7719bbe33f290f42f377e074660d51a29e` |
| LIVE-P567과 시험 | `3abe64e911eb4f49cfef0c8e2a4ab6451f275d49` |
| 사용법 | `d8dfa5c6d1a2516cb37149fbac7670fa5bb5f8af` |
| 거래 필드 검증 보강 | `34e18bd3fea8058ec70c8f55284298b4689404b8` |
| 웹 및 화면 검증 보고 | `0f878a039f235470b011fc3393f4b4939797a41e` |
