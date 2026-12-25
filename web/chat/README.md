# 채팅 화면

재생 워크플로 W1, W2, W3와 공식 시나리오 S1, S2, S3의 대화 화면을 로컬에서 연다.

## 실행

저장소 루트에서 게이트웨이 패키지를 설치하고 서버를 켠다.

```bash
python -m pip install -e gateway
python web/chat/server.py
```

브라우저에서 http://127.0.0.1:8766 을 연다. 첫 화면은 W1이다. `?scenario=W2`처럼 질의로 바로 열 수 있다(W1~W3, S1~S3).

바인드 주소·포트는 `CHAT_HOST`·`CHAT_PORT`(기본 `127.0.0.1`·`8766`)로 바꾼다. 요청의 Host 헤더는 `CHAT_ALLOWED_HOSTS`(쉼표 구분, 포트 제외, 기본 `localhost,127.0.0.1`, 값을 주면 기본값을 대체)와 정확히 비교하고 목록 밖이면 400이다. 이 화면에는 인증이 없으므로 루프백 밖으로 열 때는 앞단 접근 제어를 따로 둔다.

녹화 전 `python web/chat/server.py --check`를 실행하면 루프백의 빈 포트(`CHAT_PORT` 지정 시 해당 포트)에서 `/`와 `/api/health`의 상태 코드와 본문 바이트 수를 출력하고, 두 응답이 모두 200이면 0, 점검이 실패하면 1로 종료한다.

## W1~W3 재생 트레이스

- 진입 경로: 대화 목록의 "재생 워크플로 W1~W3" 묶음, 대화 머리 아래 `재생` 탭(W1·W2·W3), `?scenario=` 질의, 입력창에 `W1`~`W3` 입력.
- `GET /api/sessions/W1`~`W3`는 커밋된 `demo/traces/w1~w3.json`에 `roots`를 더하고, 메시지 첫 줄의 빈 도구 값(`None`/`null`)은 표시용으로만 정리한다. 트레이스 파일과 감사 해시는 그대로다.
- 도구 값이 없고 끝 노드 `name`/`label`을 얻을 수 있으면 그 이름을 넣고, 없으면 빈 조각과 구분점을 숨긴다(`gateway · end`).
- 서버는 기동할 때 포트를 열기 전에 `demo/run_scenarios.py --json`을 한 번 실행하고, 그 결과로 W1~W3 트레이스를 확인한다. 트레이스의 `trace.result_hash`와 `run.audit_root`가 실행기 결과와 다르면 기동이 실패하고, 기동 뒤 W 화면 요청에서 다르면 500을 돌려준다.

## 감사 루트 표시

- 모든 화면의 첫 줄은 실행기 `audit_root`다(머리와 세션 패널 "감사 루트").
- W2는 둘째 줄에 결제 흐름 루트(`flow_audit_root`, 트레이스의 `run.audit_root`)를 흐린 글씨로 붙인다.
- W3는 `flow_audit_root`가 `audit_root`와 같아 한 줄만 보인다. S1~S3는 `/demo/run`과 같은 `audit_root` 한 줄이다.

채팅 서버는 `gateway.demo.session_view`로 공식 픽스처를 실행한다. 연결 토큰 표 없이 시작할 수 있다.

## 화면
`?scenario=M1`을 열면 상단 단계 막대에서 실행 결과의 단계 번호와 제목을 볼 수 있다. 번호를 선택하면 해당 카드로 이동하고 선택한 단계가 강조된다. 스크립트를 끈 상태에서도 번호와 제목을 읽고 카드로 이동할 수 있다. 기본 실행 결과는 저장소의 M1 기준 파일이며, 새 실행 결과를 보려면 서버를 켤 때 `GATEWAY_MESH_STATE`에 해당 `mesh-run.json` 경로를 지정한다.

왼쪽에는 대화 목록, 새 대화, 연결된 AI 비서가 있다. 가운데에는 메시지와 입력창이 있다. 오른쪽 패널은 접을 수 있다. 패널에는 BLP·Biba 등급, taint, 대기 중 T2 승인, 최근 감사 기록이 있다.

S1, S2, S3는 seed 42 공식 fixture다. 새 대화의 응답에는 예시가 표시된다. 실제 비서를 켜면 새 대화에서 `openai`를 고른 응답에는 예시 표시가 붙지 않는다(아래 "실제 비서 켜기").

승인 카드는 조회 전용이다. 서명은 오너 CLI가 한다.

## 비서 목록과 전환

- `GET /api/bootstrap` 응답의 `assistants` 배열에서 비서별 `id`와 `role`을 읽는다. 기본 목록은 `openai`, `anthropic`, `mcp`이며 라이브 설정이 없으면 모두 로컬 예시 어댑터다. 라이브 설정이 있으면 `openai`의 `role`은 `실제 LLM · <모델명>`이고 나머지 둘은 계속 `로컬 예시`다. 응답의 `live`에는 `enabled`와 `model`만 들어 있다(키와 URL은 넣지 않는다).
- `POST /api/messages`에 JSON 필드 `conversation_id`, `text`, `assistant_id`를 보낸다. 왼쪽 목록에서 비서를 바꾸면 다음 메시지부터 선택한 `id`를 `assistant_id`로 보낸다. 필드를 생략하면 해당 요청은 `openai`를 사용한다.
- 성공 응답에는 `conversation_id`, `assistant_id`, `example`, `user`, `assistant`가 들어 있다. 최상위 `assistant_id`는 실제 호출한 어댑터의 ID다. `assistant.text`는 응답 문구이며, `assistant.open_scenario`에는 열 재생 워크플로 ID 또는 `null`이 들어 있다.
- 등록되지 않은 ID와 문자열 이외의 값은 HTTP 400과 `{"error":"unknown assistant"}`을 반환한다. LIVE-P87은 메시지마다 선택한 어댑터만 호출하며 잘못된 ID는 호출 전에 거부하는지 확인한다.

## 실제 비서 켜기

환경변수 세 개를 주고 서버를 켜면 `openai` 비서가 OpenAI 호환 `/chat/completions`로 답한다.

- `GATEWAY_LLM_BASE_URL`: API 주소. https이거나, http면 호스트가 `127.0.0.1`·`localhost`·`::1`이어야 한다. 사용자 정보·쿼리가 든 주소는 받지 않는다.
- `GATEWAY_LLM_MODEL`: 모델 이름.
- `GATEWAY_LLM_API_KEY_ENV`: 키가 들어 있는 환경변수의 *이름*. 기본값은 `GATEWAY_LLM_API_KEY`.
- 선택: `GATEWAY_LLM_TIMEOUT_S`(기본 60초, 상한 120초).

키는 셸에서 `export OMNIROUTE_API_KEY=...`처럼 미리 넣어 둔다. 키 값은 명령줄이나 파일에 쓰지 않는다. `GATEWAY_LLM_MODEL`에는 연결할 모델 이름을 설정한다.

```bash
GATEWAY_LLM_BASE_URL=http://127.0.0.1:20128/v1 GATEWAY_LLM_MODEL="${GATEWAY_LLM_MODEL:?모델 이름을 설정한다}" GATEWAY_LLM_API_KEY_ENV=OMNIROUTE_API_KEY python web/chat/server.py
```

시작 로그에는 `모드: 실제 LLM(<모델>)` 또는 `모드: 예시(<사유 코드>)` 한 줄과 접속 주소(`http://127.0.0.1:8766`) 한 줄이 나온다.

- 실제 모드는 `새 대화`(`ex-N`)에서 `openai`를 골랐을 때만 동작한다. 머리 문구가 `실제 LLM 대화입니다. 도구 제안은 게이트웨이를 거칩니다.`로 바뀐다. S1~S3·W1~W3에서는 지금처럼 예시 응답이고, 끝에 "실제 비서는 '새 대화'에서 사용합니다." 한 줄이 붙는다.
- 대화마다 S3 계획을 적재한 게이트웨이와 메모리 안의 임시 Intent 서명 키를 하나씩 둔다. 모델에게 보이는 도구는 세 개다: `gw_payment_quote`(결제 견적, QUOTE), `gw_payment_create`(결제 생성, PAY), `gw_message_send`(메시지 발신, MSG). 전이 id는 서버의 고정 표에서 정하고, 모델이 최상위에 넣은 `approval`·`owner`·`transition_id` 같은 값은 버린다. 표에 없는 이름은 그대로 넘겨 게이트웨이가 거부한다.
- 결제와 발신은 T2 승인 대기(`pending_owner_approval`)에서 멈춘다. 채팅 경로는 승인을 호출하지 않고 오너 승인 키도 갖지 않으므로 승인 전에는 실행되지 않는다. 판정은 비서 말풍선 아래 판정 카드로, 감사 기록과 대기 중 T2 승인은 오른쪽 패널에 보인다.
- 다음 경우에는 예시 응답으로 대체하고 응답에 `example: true`, `fallback: <코드>`를 넣는다: 설정이 없음(`not_configured`), 주소가 규칙에 맞지 않음(`bad_base_url`), 연결·HTTP 실패(`llm_unavailable`), 응답 형식 이상(`bad_response`). 도구 판정 뒤에 실패하면 이미 지난 판정과 패널도 함께 돌려준다.
- 한 턴에 처리하는 도구 호출은 4개까지다. 도구 결과를 붙여 모델을 한 번 더 부르고(도구 없이), 그 응답의 도구 호출은 실행하지 않는다. 살아 있는 대화는 32개까지이며 넘으면 오래된 대화부터 지운다(다시 보내면 새 게이트웨이로 시작한다).
- 한계: 채팅 텍스트 자체는 감사 기록이 아니다. 감사에는 도구 제안과 그 판정만 남는다. 대화 상태는 서버 프로세스 메모리에만 있다.

## 응답 표시

실제 비서 응답(`assistant.live: true`)만 `static/markdown.js`로 그린다. 지원하는 문법은 문단, `-`/`*` 목록, `1.` 번호 목록, ``` 코드 블록, `**굵게**`, `*기울임*`, `` `코드` ``이다. 링크·이미지·헤딩·표·HTML은 지원하지 않고 입력한 글자 그대로 보인다(LIVE-P103). 예시·공식·재생 메시지는 지금처럼 일반 텍스트다.

## 판정 표시

라이브 비서 말풍선 아래에는 게이트웨이 판정마다 카드가 붙는다. 초록 ✓ "허용", 주황 ⏳ "승인 대기", 빨강 ✕ "거부"이고, 그 밖의 값은 회색 ? "판정 확인 필요"로 둔다. 카드의 판정과 색은 응답의 `gateway` 행(`decision`)에서만 정하고 모델 본문은 읽지 않는다(LIVE-P104). 본문과 카드가 어긋나면 카드가 게이트웨이 결과다.

승인 대기 카드는 게이트웨이가 받은 인자(금액·수신처)와 위험 등급·등급 레이블을 보여 주는 조회 전용 카드다. 버튼·입력·링크가 없고, 서명은 오너 CLI가 한다. 오른쪽 패널의 대기 승인도 같은 카드로 그리며, marking·taint·감사 건수가 바뀐 칸에는 `이전 → 다음` 칩이 남는다.

## 응답 조각

`stream.response_chunks`는 완성된 호출 줄을 기본 32자씩 잘라 순서대로 문자열 조각을 내보낸다. 빈 문자열은 조각 0개로 표현한다. `display.join_call_line`으로 수신 순서대로 구분자 없이 붙이면 원래 호출 줄과 UTF-8 바이트가 같다. 호출자가 넘긴 L3 원문이 조각 경계에 걸쳐 있어도 첫 조각을 내보내기 전에 전체 문자열을 검사해 거부한다(LIVE-P87).

현재 `POST /api/messages`의 HTTP 응답은 단일 JSON 본문이며, 완성된 응답 문구는 `assistant.text`에 담긴다.

## 메모리 패널

공식 시나리오의 런 종료 메모리는 `GET /api/sessions/S1`, `GET /api/sessions/S2`, `GET /api/sessions/S3`에서 조회한다. 응답의 `panel.memory`, `end_panel.memory`, 각 메시지의 `cursor.memory`에 같은 표시 데이터가 들어 있다.

LIVE-P90은 읽기 전용 속성을 확인한다. 패널의 `readonly` 값은 `true`이며, `entries`는 L1_TEAM 공용 청크의 ID(`key`)와 상태(`value`)만 키 순서대로 표시한다. `html`은 표시 값을 이스케이프하며 청크 본문과 L3_PRIVATE 항목은 패널에서 제외한다. 같은 세션 경로에 POST하면 404를 반환하며, 메시지 전송으로 공식 런 메모리를 수정할 수 없다.

## 지도 경로와 거절 응답

채팅 서버는 메모리 지도도 함께 준다.

- `GET /mesh/`(`/mesh/index.html`, `/mesh/memory_map.js`, `/mesh/memory_map.css`)는 `web/mesh/static`의 파일이다. `/memory_map.js`·`/memory_map.css`도 같은 파일을 준다.
- `GET /api/state`와 `GET /api/mesh/state`는 `GATEWAY_MESH_STATE`가 가리키는 상태 JSON 파일을 그대로 준다. 값이 없으면 `web/mesh/fixtures/m2-state.json`을, 그 파일이 없으면 `m1-state.json`을 준다.
- `GET /api/live-state`와 `GET /api/mesh/live-state`는 `web/mesh/README.md`의 실시간 경로와 같다. `MESH_BUNDLE`이 없으면 404, 필수 상태를 읽지 못하면 503이며 `error` 값은 `live unavailable`이다.
- 위 지도 경로에 GET 이외의 메서드를 보내면 405 `{"error":"method not allowed"}`와 `Allow: GET`을 돌려주고 연결을 닫는다.
- 그 밖의 없는 경로는 GET·POST 모두 404 `{"error":"not found"}`이다. GET·POST 이외의 메서드(HEAD 포함)는 표준 라이브러리의 501 HTML 응답이다.

## 시각 해시

저장소 루트에서 실행한다.

```bash
python web/chat/scripts/visual_hash.py
```

`static/` 아래 CSS, JavaScript, HTML, 글꼴 파일의 SHA-256을 계산해 상대 경로순으로 정렬한 JSON을 표준 출력에 쓴다. B30은 같은 입력에서 출력이 재현되고, 자산 하나를 수정했을 때 해당 경로의 해시만 바뀌는지 확인한다.

기준 JSON은 검토 작업에서 지정한 경로에 보관한다. 자산 변경 후 후보 파일을 만들고 기존 기준과 비교한다. 다음 예시의 `reference`는 검토에 쓰는 기준 파일 경로로 지정한다.

```bash
reference=./chat-visual-hash.baseline.json
candidate=$(mktemp)
python web/chat/scripts/visual_hash.py > "$candidate" && diff -u "$reference" "$candidate"
```

해시를 생성한 뒤 차이가 의도한 자산 변경과 일치하는지 확인하고, 기준을 갱신할 때 `cp "$candidate" "$reference"`를 실행한다. 최초 기준은 검토한 후보를 같은 명령으로 저장한다. 작업을 마치면 `rm -- "$candidate"`로 임시 파일을 지운다.

## 테스트

```bash
python -m pytest web/chat/tests -q
```

`MESH_BUNDLE`의 중계 호출이 실패하면 채팅 화면은 노드 이름, 실패 종류, 조치를 한 줄씩 표시한다. 배너는 서버 HTML에 포함되고 스크립트가 켜져 있으면 실시간 상태에 따라 갱신된다. 복구한 노드는 해당 폴링의 실시간 상태와 `/api/bootstrap`의 `recovered`에 이름으로 들어간다. 배너는 복구한 노드의 실패 줄을 지우고 복구 노드 이름을 한 줄에 표시한다. 다음 폴링에서 복구 표시를 지우고, 두 목록이 모두 비면 배너를 숨긴다. 오류 항목에는 토큰 값과 파일 경로를 넣지 않는다.
