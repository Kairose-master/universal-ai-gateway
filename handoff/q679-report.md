보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/chat/live.py` | 뷰어 인증과 실행 CA를 사용한다. 오류에는 고정 노드 이름, 종류, 표시 이름, 조치만 담는다. 여러 오류는 노드 순서대로 게시한다. |
| `web/chat/server.py` | 실시간 상태와 부트스트랩에 `relay_errors`를 싣고, 채팅 HTML에서 같은 목록을 서버 렌더링한다. |
| `web/chat/static/index.html`, `web/chat/static/app.js`, `web/chat/static/app.css` | 서버는 배너 문구를 이스케이프하고 브라우저는 텍스트 노드로 줄을 갱신한다. 목록이 비면 배너를 숨긴다. |
| `web/chat/tests/test_relay_errors.py`, `security/properties.md` | LIVE-P527 시험은 실제 소켓의 세 실패와 정상 상태에서 API 및 HTML 본문 바이트의 반복 일치를 확인한다. |
| `web/chat/README.md` | 배너의 표시 조건과 API 필드를 설명한다. |

## 기준과 커밋

- 작업 시작 시 `integration/r21`과 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 모두 `9ada1fbe6b3ee2ffc88e41b441050faebecf528f`다. `f10a873`이 조상임을 확인했다.
- 변경과 시험의 최종 커밋은 `4e736996672427c9e8acb7e43f41da71e52efae0`다. 앞선 구현 커밋은 `24888c97400f01acbbaddc565d2dc60e3f79099a`이며 LIVE-P527 정의와 시험은 `eca9ec52a83688e248642c52163b0344c910f67f`에 들어 있다. 브랜치는 `q679-chat-relay-failure-banner`다.

- 실제 응답을 기록한 보고서 커밋은 `30817ec87495b0ddd899daae4400debd7357fcbb`다.

## 실제 HTTP 응답

`127.0.0.1`에서 채팅 서버는 19679, 게이트웨이는 19680, 공용 노드는 19681 포트를 사용했다. 신규 임시 묶음의 실제 게이트웨이와 공용 노드로 정상 응답을 확인한 뒤 게이트웨이만 종료했다. 지연과 배열 응답은 같은 포트에 임시 소켓을 열어 만들었다. 표의 바이트 열은 실시간 상태와 HTML을 각각 두 번 요청해 본문을 비교한 결과다. 모든 행에서 채팅 HTML은 HTTP 200이었다.

| 상태 | `/api/live-state` | `/api/bootstrap` | 두 API의 `relay_errors` | 서버 HTML 배너 | 반복 바이트 |
| --- | --- | --- | --- | --- | --- |
| 정상 | 200 | 200 | `[]` | `<ul id="relay-errors" aria-live="polite" hidden></ul>` | 일치 |
| 게이트웨이 종료 | 503 | 200 | `[{"action":"노드를 시작한 뒤 다시 확인한다.","kind":"connection-refused","label":"연결 거부","node":"gateway"}]` | `<li>gateway · 연결 거부 · 노드를 시작한 뒤 다시 확인한다.</li>` | 일치 |
| 게이트웨이 응답 지연 | 503 | 200 | `[{"action":"노드가 준비될 때까지 기다린 뒤 다시 확인한다.","kind":"timeout","label":"시간 초과","node":"gateway"}]` | `<li>gateway · 시간 초과 · 노드가 준비될 때까지 기다린 뒤 다시 확인한다.</li>` | 일치 |
| 게이트웨이 JSON 배열 응답 | 503 | 200 | `[{"action":"노드의 응답 상태와 버전을 확인한다.","kind":"bad-response","label":"응답 형식 오류","node":"gateway"}]` | `<li>gateway · 응답 형식 오류 · 노드의 응답 상태와 버전을 확인한다.</li>` | 일치 |
| 게이트웨이 재기동 | 200 | 200 | `[]` | `<ul id="relay-errors" aria-live="polite" hidden></ul>` | 일치 |

기동한 게이트웨이 PID 3185829와 3187250, 공용 노드 PID 3185830, 채팅 서버 PID 3185831만 종료했다. 노드는 종료 코드 0, 채팅은 SIGTERM으로 종료됐다.

## 시험

- `/home/box/gate-venv-t/bin/python -m pytest web -q -n 4`에서 138개 시험이 통과했다.
- `gateway/tests/test_docs_property_ids_defined.py`와 `gateway/tests/test_design_docs_property_refs.py`를 지정해 실행했으며 통과했다.
- `mesh/tests/test_scenario_m9.py::test_live_p339_m1_and_s_pins_unchanged`가 통과했다. M1 18단계, 공식 S1~S3 핀, 기존 시험 기대값에 대한 변경은 없다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`에서 1609개가 통과하고 1개가 건너뛰어졌다.
- 변이 검사 대상인 `gateway/gateway` 변경이 없어 변이 검사가 필요하지 않다.
