보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/chat/server.py` | `GET /transcript.md`의 본문과 `Content-Type`. 세션 GET이 현재 대화를 바꾸고, 예시 대화 생성은 비우며, 메시지 POST 성공은 `user`와 `assistant`를 붙이는지. 응답 바이트와 `check_server`는 그대로인지. |
| `web/chat/live.py` | `render_transcript`의 역할 라벨, 접힌 도구 호출, `***` 마스킹, 기록된 시각만 쓰는지. `render_demo_thread`와 `_redact`는 그대로인지. |
| `web/chat/static/index.html` | `내보내기`가 `/transcript.md`를 여는지. 도움말에 적힌 키가 동작하는 키뿐인지. |
| `web/chat/static/app.js` | `?`가 도움말을 열고 닫는지. 입력란에서는 `?`가 글자로 남는지. Esc가 도움말을 닫고 이후 서랍 처리로 넘어가지 않는지. |
| `web/chat/static/app.css` | `.shortcut-help[hidden]`이 보이지 않는지. |
| `web/chat/static/a11y.css` | `a.ghost` 포커스가 더해졌는지. 기존 `button, input, textarea` 포커스 선택자가 남았는지. |
| `web/chat/tests/test_transcript_export.py` | LIVE-P564 시험 노드. |
| `security/properties.md` | LIVE-P564 정의와 시험 경로. |
| `handoff/web-chat-transcript.md` | 경로, 마스킹, 메서드, 단축키 설명. |
| `handoff/q723-report.md` | 기준 커밋, 두 번 수신 표, 브라우저 확인, 시험 결과. |

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `6e4bccb7b0ad8a8d3d319647c96d90e3ed9482e9`이다.

작업 사본은 `/workspace/kakao-gateway/wt-q723`, 브랜치는 `q723-web-chat-transcript-export`이다. 시작 커밋은 `integration/r21`의 `6e4bccb7b0ad8a8d3d319647c96d90e3ed9482e9`이다. `f10a873`은 이 커밋의 조상이다. 동결일은 2026-12-09이다.

내보내기 속성은 LIVE-P564이다. 추가 속성 ID는 (속성 ID 없음)이다. 같은 시드 42로 S3를 두 번 실행해 감사 루트를 비교하는 기존 시험은 `gateway/tests/test_demo_isolation.py::test_demo_run_route_has_no_auth_and_isolates_sqlite`이다. 이번 변경은 그 시험을 더하거나 기대값을 바꾸지 않는다. M1 18단계 감사 루트와 공식 S1~S3 핀 파일은 수정하지 않았다.

`gateway/gateway` 제품 코드의 차이는 0줄이다. 변이 검사는 필요하지 않다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다. `web/chat`의 `--check`는 `/`와 `/api/health`만 보고, `check_server`는 바꾸지 않았다. README는 수정하지 않았다.

## 대화 데이터

공식 시나리오 S1·S2·S3의 화면은 `view.screen_for`가 만든다. 메시지 키는 `cards`, `cursor`, `example`, `id`, `role`, `text`이다. 시각 필드는 없다. 역할은 첫 메시지가 `user`이고 나머지가 `assistant`이다. 개수는 S1 9, S2 8, S3 10이다. S1 첫 본문의 첫 줄은 `시나리오 S1`이다.

재생 화면 W1·W2·W3는 `demo/traces/w1.json` 같은 커밋된 트레이스다. `demo/traces/schema.json`의 `message`가 요구하는 키도 `cards`, `cursor`, `example`, `id`, `role`, `text`이고 `role`은 `user` 또는 `assistant`이다. `tool_calls`와 시각 필드는 스키마에 없다. 도구 이름은 본문 첫 줄과 `cursor.audit[].tool`에 있다.

`POST /api/messages`의 응답은 `user`와 `assistant` 객체다. 각 객체는 `role`, `example`, `text`를 갖고 어시스턴트는 `open_scenario`를 가질 수 있다. 라이브 성공이면 `live`, `gateway`, `panel`, `lattice`가 붙는다. 폴백이면 `fallback`과 이미 지난 `gateway`가 붙을 수 있다.

`live.LiveConversation.history`는 LLM 요청용이다. 항목은 `role`과 `content`이고 시각은 없다. 화면이 그리는 예시 대화는 이 목록이 아니고, 브라우저의 `state.drafts`에 쌓인 `text` 메시지다.

시연 말풍선 입력은 `live.render_demo_thread`가 받는 목록이다. 항목은 `id`, `role`, `text`를 쓰고 `role`은 `user`, `assistant`, `agent`, `tool`이다. `assistant`와 `agent`의 라벨은 에이전트, `user`는 사용자, `tool`은 도구다. 도구 호출은 `tool_calls` 배열이다. 호출 객체는 `name` 또는 `tool`, `arguments` 또는 `args`를 쓴다. 오류는 `error` 객체다. 토큰·키로 보는 필드 이름은 `token`, `api_key`, `apikey`, `secret`, `key`, `authorization`, `password`, `access_token`, `bearer`, `private_key`이고, 말풍선 HTML이 본문에서 지우는 값은 그 필드에 있는 8자 이상 문자열이다. 내보내기 Markdown은 같은 필드 이름의 값을 `***`로 둔다.

## 현재 경로

이 절은 내보내기 경로를 넣기 전의 조사다. `web/chat/server.py`의 `Handler`가 루프백에서 연다.

| 메서드 | 경로 | 응답 |
| --- | --- | --- |
| GET | `/`, `/index.html` | 채팅 HTML. `scenario=M1`이면 단계 막대 HTML |
| GET | `/favicon.ico` | 204 |
| GET | `/static/` 아래 파일 | 정적 파일. `app.js` 끝에 비서 선택 스크립트를 붙인다 |
| GET | `/api/health` | `{"ok":true}` |
| GET | `/api/bootstrap` | 시드, 비서, 워크플로, 대화 목록, 라이브 상태, 중계 상태 |
| GET | `/api/sessions/S1` `S2` `S3` `W1` `W2` `W3` | 화면 JSON. 루트와 호출 줄 정리를 붙인다 |
| GET | 그 밖 | 404 `{"error":"not found"}` |
| POST | `/api/conversations` | 201, 메모리 안의 새 예시 대화 |
| POST | `/api/messages` | 사용자 문장과 어시스턴트 응답 JSON |
| POST | 그 밖 | 404 `{"error":"not found"}` |
| GET | `/mesh/`, `/api/state`, `/api/mesh/state`, `/api/live-state`, `/api/mesh/live-state`, `/memory_map.js`, `/memory_map.css` | 메모리 지도 |
| GET 외 | 위 지도 경로 | 405 `{"error":"method not allowed"}`, `Allow: GET`, 연결 종료 |
| GET·POST 외 | 그 밖, HEAD 포함 | 표준 라이브러리 501 HTML |

조사 시점의 서버는 보고 있는 대화 목록을 메모리에 두지 않았다. 공식 화면은 세션 GET이 매번 같은 JSON을 만들었고, 예시 대화의 말풍선은 브라우저 `state.screen.messages` 또는 `state.drafts`에만 쌓였다.

조사 시점의 키 동작은 세 곳이었다. `static/a11y.js`는 좁은 화면에서 열린 서랍을 Esc로 닫고, `#draft`에서 Shift 없는 Enter로 폼을 보낸다. Shift+Enter는 입력란의 줄바꿈으로 남긴다. `static/app.js`의 도구 호출 `summary`는 Enter와 Space로 `details.open`을 바꾼다.

유지한 화면 계약은 단계 막대 LIVE-P524, 중계 배너 LIVE-P527, 복구 LIVE-P533, 말풍선 LIVE-P553이다.

## 구현

서버는 프로세스 메모리에 현재 메시지 목록을 둔다. `GET /api/sessions/{id}`가 화면 JSON을 만들면 그 `messages`로 목록을 바꾼다. JSON 파싱에 실패해도 원래 응답 바이트는 그대로 반환한다. `POST /api/conversations`는 목록을 비운다. `POST /api/messages`가 성공하면 응답의 `user`와 `assistant`를 목록 뒤에 붙인다. `reset_examples`도 목록을 비운다.

`GET /transcript.md`는 `text/markdown; charset=utf-8`로 현재 목록을 낸다. 제목은 `# 대화 기록`이다. 메시지가 없으면 본문은 `대화가 없습니다.`이다. `user`는 `## 사용자`, `assistant`와 `agent`와 그 밖 역할은 `## 에이전트`, `tool`은 `## 도구`이다. 본문은 `text`이고 없으면 `content`이다. 시각은 `timestamp`, `time`, `created_at`, `at` 순으로 처음 만나는 비어 있지 않은 문자열만 `시각: 값`으로 적는다. 서버 시계는 쓰지 않는다.

도구 호출은 `open` 없는 `<details class="tool-call">`이다. 요약은 `도구 호출 · 이름`이고 인자는 키 이름을 정렬한 JSON 코드 블록이다. 토큰·키 필드의 값은 `***`이다. 그 필드에 있던 8자 이상 문자열은 본문의 같은 문자열도 `***`로 바꾼다.

`POST /transcript.md`는 404 JSON `{"error":"not found"}`이다. HEAD, PUT, DELETE, OPTIONS, PATCH는 표준 라이브러리 501 HTML이다. 지도 경로의 405는 이 경로에 쓰지 않는다.

화면의 스레드 막대에 `<a class="ghost" id="export-transcript" href="/transcript.md">내보내기</a>`가 있다. `?`는 입력란, 입력 칸, 선택 목록 밖에서 단축키 도움말을 열고 닫는다. Esc는 도움말을 닫는다. 도움말의 키는 `?`, Esc, 좁은 화면의 Esc, 입력란 Enter, Shift+Enter, 도구 호출 요약의 Enter와 Space이다.

## 두 번 수신

루프백 서버에 같은 목록을 넣고 `GET /transcript.md`를 연속 두 번 받았다. 키 값은 `sk-q723-demo-key-value`이다. 네 입력 모두 상태 200이고 두 본문 바이트가 같다. 키 값 바이트는 네 본문에 없다.

| 입력 | 바이트 | SHA-256 | 두 번 일치 | 마스킹 |
| --- | --- | --- | --- | --- |
| 메시지 0개 | 41 | `d79cc2bb946d4475b0e6e591c78659b13de94882a1a9cc35e9665b57ac1b925e` | 일치 | 키 값이 없어 `***`도 없다 |
| 메시지 1개 `안녕` | 38 | `d7db60c1ee6dc35b2c4b19ae696a605d8f172ff8fa99a23d784472c08dd2df3c` | 일치 | 키 값이 없어 `***`도 없다 |
| 도구 호출 포함 5개 | 646 | `95381adb981691af6d9757cfd2c484ed112d77b64cd35ca5da779b8695b6820d` | 일치 | `***`가 있다 |
| 키 값이 섞인 3개 | 296 | `9db7cd76c75003af2900d22aaf1d57f00c37bdb5e30c475c44d9ab8a9b250a05` | 일치 | `***`가 있다 |

0개 본문은 `# 대화 기록`과 `대화가 없습니다.`이다. 5개의 제목은 사용자, 에이전트, 도구, 사용자, 에이전트이고 접힌 도구 호출은 3개다. 견적 인자 JSON은 `{"amount":30000,"merchant":"mock-merchant-01","token":"***"}`이다. 3개의 사용자 문장은 `결제 키는 *** 이다.`이고 결제 인자 JSON은 `{"amount":30000,"api_key":"***","token":"***"}`이다. 오류 조치 문장 `복사해`는 본문에 없다.

같은 프로세스에서 `timestamp`가 `2020-01-02T03:04:05Z`이고 `time`이 `1999-01-01T00:00:00Z`인 메시지 하나를 `render_transcript`에 넣으면 시각 줄은 `시각: 2020-01-02T03:04:05Z`이고 `1999`는 없다.

## 브라우저

헤드리스 Chrome 156.0.8078.47, 1280×720에서 `http://127.0.0.1:18791/?scenario=S1`을 열었다. 페이지 오류는 없었다. 내보내기는 `A` 요소이고 글자는 `내보내기`, `href`는 `/transcript.md`이다. 도움말은 처음에 숨겨져 있다. `?` 뒤에 보이고, Esc 뒤에 다시 숨는다. `#draft`에 포커스를 두고 `?`를 치면 입력값은 `?`이고 도움말은 숨은 채로 남는다. 말풍선은 9개이고 첫 라벨은 사용자, 이어서 에이전트다. `/transcript.md` 본문에는 `사용자`와 `시나리오 S1`이 있고 `2026-12-04`는 없다. 390×844에서도 `?`가 도움말을 열고 Esc가 닫는다.

확인에 쓴 채팅 서버는 띄운 작업만 종료했다. 종료 후 18791은 수신 중이 아니었다. `pkill`은 쓰지 않았다.

## 시험

| 실행 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest web/chat -q -n 4` | 112개 통과, 26.24초, 종료 코드 0 |
| `GATE_VENV=/home/box/gate-venv-t scripts/ci_gate.sh --only pytest` | `OVERALL: PASS`. pytest는 1611개 통과, 0개 실패, 1개 건너뜀, 0개 오류. 2026-12-04T12:38:16+09:00에 시작해 12:42:34+09:00에 끝났다. 258초. 변이 단계는 생략 |

시험 노드는 `web/chat/tests/test_transcript_export.py::test_live_p564_transcript_export`이다. 속성 정의는 `security/properties.md`의 LIVE-P564이다. 사용 설명은 `handoff/web-chat-transcript.md`에 있다.

## 커밋

| 내용 | SHA |
| --- | --- |
| 대화 데이터 형식과 현재 경로 | `4ca297308d26e6986b25d253168ded392f1272ff` |
| 현재 대화 Markdown과 단축키 도움말 | `afec3d90bf21b60f84e98abe6fc493451e5063fd` |
| LIVE-P564 시험, 속성 정의, 화면 설명 | `33328f0c3b5a89665bcece7cc1a66c5a5a7a5e0d` |

이 보고서 커밋 SHA는 아래 줄에 적는다.

측정과 시험 결과 커밋은 `3b3cd1f18c303e42a9986e0b1c0fdba8a39eed07`이다.
