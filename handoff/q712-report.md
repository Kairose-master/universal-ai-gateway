보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/chat/live.py` | `render_demo_thread`가 역할 라벨, 접힌 도구 호출, 오류 코드와 한 문장 조치를 만든다. 토큰·키 필드는 출력에 넣지 않고, 8자 이상인 그 값은 본문과 인자에서 지운다. 같은 입력의 두 출력 바이트가 같다. |
| `web/chat/static/app.js` | 말풍선 라벨, `details`/`summary`의 Enter·Space 조작, `#demo-error`의 코드와 조치, 하단에서 48px 밖이면 마지막 메시지로 이동하지 않는 `stickToBottom`을 본다. |
| `web/chat/static/app.css` | 역할별 말풍선 배치, 도구 호출 요약의 초점 윤곽, 오류 영역 색을 본다. |
| `web/chat/static/index.html` | `#demo-error`가 `#chat-error` 다음에 있는지 본다. |
| `web/chat/tests/test_demo_polish.py` | LIVE-P553의 라벨, 접힘 기본값, 조치 문장, 키 값 부재, 두 번 렌더의 바이트 일치를 본다. |
| `security/properties.md` | LIVE-P553 정의와 시험 노드 연결을 본다. |
| `handoff/web-chat-polish.md` | 녹화 화면의 막대, 중계, 말풍선, 오류 영역 설명을 본다. |
| `handoff/q712-report.md` | 기준 커밋, 렌더 측정, 브라우저 확인, 시험 결과를 본다. |

`web/chat/server.py`와 `web/chat/README.md`는 다른 브리프의 범위다. 단계 막대 LIVE-P524, 중계 배너 LIVE-P527, 복구 LIVE-P533의 HTML 계약은 유지했다. 기존 시험 파일의 차이는 0줄이다.

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `f8d3655af5049aeb4bc006093928a3eabe45816e`이다.

작업 사본은 `/workspace/kakao-gateway/wt-q712`, 브랜치는 `q712-web-chat-demo-polish`이다. 시작 커밋은 `integration/r21`의 `ab565680f127416c1dbcc07b801f3e6a6fe566ae`이다. `f10a873`은 이 커밋의 조상이다. 동결일은 2026-12-09이다.

추가 속성 ID는 (속성 ID 없음)이다. 새 속성은 LIVE-P553 하나다. 같은 시드 42로 S3를 두 번 실행해 감사 루트를 비교하는 기존 시험은 `gateway/tests/test_demo_isolation.py::test_demo_run_route_has_no_auth_and_isolates_sqlite`이다. 이번 변경은 그 시험을 더하거나 기대값을 바꾸지 않는다. M1 18단계 감사 루트와 공식 S1~S3 핀 파일의 차이는 0줄이다.

`gateway/gateway` 제품 코드의 차이는 0줄이다. 변이 검사는 필요하지 않다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다.

## 변경 전 화면

채팅 본문은 `static/index.html`의 3열이다. 왼쪽은 대화 목록과 연결된 AI 비서, 가운데는 스레드, 오른쪽은 세션 패널이다. 스레드 머리에는 제목, 시드와 단계 수, 감사 루트, 메모리 지도 링크, 테마, 패널 접기가 있다. 그 아래 재생 워크플로 탭이 있다.

### 단계 막대 LIVE-P524

`/?scenario=M1`과 `/index.html?scenario=M1`은 `static/m1.html`을 쓴다. 서버의 `m1_page`가 실행 결과의 `steps`로 `<!-- steps -->`와 `<!-- cards -->`를 치환한다. 기준 픽스처 `mesh/fixtures/m1-state.sample.json`의 `run_id`는 `m1`이고 단계는 18개다. 막대는 `nav.m1-steps`이고 각 칸은 `<a href="#step-N"><strong>N</strong><span>제목</span></a>`이다. 첫 링크에 `aria-current="step"`가 붙는다. 카드는 `article#step-N`이다. 제목은 HTML 이스케이프된다. `static/m1.js`는 `hashchange`에서 현재 칸을 갱신한다. 같은 실행 결과를 두 번 읽으면 응답 HTML 바이트가 같다. 시험은 `web/chat/tests/test_step_jump.py::test_live_p524_step_bar_matches_run`이다.

### 중계 배너 LIVE-P527

`<!-- relay-errors -->`는 `live.relay_banner` 결과로 바뀐다. 실패가 없으면 `<ul id="relay-errors" aria-live="polite" hidden></ul>`이다. 실패가 있으면 `<li>노드 · 실패 종류 · 조치</li>`가 노드마다 한 줄이다. 조치는 연결 거부면 노드를 시작한 뒤 다시 확인한다, 시간 초과면 노드가 준비될 때까지 기다린 뒤 다시 확인한다, 응답 형식 오류면 노드의 응답 상태와 버전을 확인한다, 연결 오류면 노드의 네트워크 연결과 TLS 설정을 확인한다. `static/app.js`의 `renderRelayErrors`가 같은 줄을 그리고 500ms마다 `/api/live-state`를 읽는다. 시험은 `web/chat/tests/test_relay_errors.py::test_live_p527_relay_errors`이다.

### 복구 LIVE-P533

`RelayPoller.poll_once`는 직전 실패 노드 가운데 이번 폴링에 오류가 없는 이름을 `recovered`로 둔다. 그 이름의 실패 줄은 빠지고 `중계 복구 · 이름` 한 줄이 그 폴링에 남는다. 같은 복구를 다음 폴링에 다시 넣지 않는다. 시험은 `web/chat/tests/test_relay_errors.py::test_live_p533_relay_recovery_with_reproducible_responses`이다.

### 변경 전 말풍선과 오류

라벨은 사용자와 게이트웨이 두 가지였다. 도구 호출을 접는 `details`는 없었다. `stickToBottom`은 메시지 영역의 `scrollTop`을 항상 `scrollHeight`로 두었다. `#chat-error`는 `메시지 (코드)` 형식이고, 코드와 한 문장 조치를 나누는 영역은 없었다.

## 적용한 화면

`user`는 사용자, `assistant`와 `agent`는 에이전트, `tool`은 도구다. 도구 호출은 `<details class="tool-call">`이고 처음에는 `open`이 없다. 요약은 `도구 호출 · 이름`이다. Tab으로 초점을 받고 Enter와 Space로 펼치고 접는다. 인자 JSON은 키 이름을 정렬하고 토큰·키·비밀번호 필드를 뺀다.

메시지 영역이 하단에서 48px 안에 있으면 긴 응답 뒤에 마지막 메시지로 이동한다. 그 밖이면 읽기 위치를 유지한다. 다시 하단으로 오면 다음 응답부터 이동한다.

`#demo-error`는 오류 코드와 한 문장 조치를 한 줄씩 보여 준다. `timeout`은 잠시 뒤 같은 요청을 다시 보낸다. `connection-refused`는 연결 대상을 확인한 뒤 다시 시도한다. `bad-response`는 응답 형식을 확인한 뒤 다시 시도한다. `unavailable`는 잠시 뒤 다시 시도한다. 그 밖은 `unknown`과 오류 코드를 확인한 뒤 다시 시도한다. 조치는 코드에 대응하는 고정 문장이다. 화면 설명은 `handoff/web-chat-polish.md`에 있다.

## 렌더 두 번

`live.render_demo_thread`에 같은 목록을 연속 두 번 넣었다. 키 값은 `sk-q712-demo-key-value`이다. 네 입력 모두 두 출력 바이트가 같고 키 값은 없었다.

| 입력 | 바이트 | SHA-256 | 두 번 일치 |
| --- | --- | --- | --- |
| 메시지 0개 | 107 | `c0f487216274627ef1685adffd53400fafc5eb830974327971f4386e87737a08` | 일치 |
| 메시지 1개 | 214 | `ba8e23a00ef988caa0bcb07385899487dad8f5764a75ffd1254b7af8995976fc` | 일치 |
| 도구 호출 포함 5개 | 1193 | `9fe9f09d93631b9c9ec6dd94d8e3508c236e1308824cae297a0ccfd2329e061e` | 일치 |
| 오류 포함 3개 | 649 | `1daa7a37f607951f988d2d2a9bfec23cb329ef8ae0d02ce4e4e7eaa27c62298c` | 일치 |

5개 입력의 라벨은 사용자, 에이전트, 도구, 사용자, 에이전트이고 접힌 도구 호출은 3개다. 견적 인자 JSON은 `{"amount":30000,"merchant":"mock-merchant-01"}`이다. 3개 입력의 오류 줄은 `timeout`과 잠시 뒤 같은 요청을 다시 보낸다, `bad-response`와 응답 형식을 확인한 뒤 다시 시도한다.

## 브라우저

헤드리스 Chrome 1280×720에서 `http://127.0.0.1:18766/?scenario=S1`을 열었다. 말풍선 라벨 9개는 사용자 1개와 에이전트 8개였다.

이어서 키 값이 든 에이전트 말풍선을 그렸다. 도구 호출은 접혀 있었다. Enter 이후 `details.open`은 true, Space 이후 false였다. 요약은 `도구 호출 · gw.quote`, 인자 텍스트는 `{"amount":30000}`였다. 오류 영역 텍스트는 `timeout 잠시 뒤 같은 요청을 다시 보낸다.`였다. 문서 전체 텍스트에 키 값은 없었다.

메시지 영역을 위로 둔 뒤 `stickToBottom`을 호출하면 `scrollTop`은 0이었다. 하단으로 옮긴 뒤 호출하면 하단과의 차이는 0이었다.

확인에 쓴 채팅 서버와 Chrome은 확인 스크립트가 종료했다. 종료 후 18766과 9222는 수신 중이 아니었다. `pkill`은 쓰지 않았다.

## 시험

| 실행 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest web/chat -q -n 4` | 108개 통과, 종료 코드 0 |
| `GATE_VENV=/home/box/gate-venv-t scripts/ci_gate.sh --only pytest` | `OVERALL: PASS`. pytest는 1610개 통과, 0개 실패, 1개 건너뜀, 0개 오류. 변이 단계는 생략 |

## 커밋

| 내용 | SHA |
| --- | --- |
| 변경 전 화면 기록 | `6cd62938f6e3514a228a71a1098e844e4d93af3d` |
| 말풍선, 접힘, 오류 영역, 하단 고정 | `1997053519904e2f9af3d85ff2c0ecb70116d142` |
| LIVE-P553 시험과 속성 정의 | `d27740ef3b44c1036e7ad7c55449546dc0a611f1` |
| 녹화 화면 설명 | `2f1396deec88357da4eea7cf2dcca310c98432a8` |
| 빈 화면 함수가 있을 때만 스크롤 고정을 감쌈 | `3c6ac57ab8a16fc44fca7961f67f5e822e5d2420` |
| 렌더 측정과 시험 결과 | `4ab415ec8ada5a7d1ab9ce988cfd2d3a15a61d74` |
