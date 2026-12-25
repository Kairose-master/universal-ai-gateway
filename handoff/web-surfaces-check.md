# 웹 화면 세 곳의 루프백 점검 (q635)

기준 커밋: `6f5673869daf7a0b9786d98f471bdb377bcbace1` (`git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`, integration/r21과 같다). 점검일 2026-12-04. Python 3.13.5(`/home/box/gate-venv-t/bin/python`), curl 8.14.1.

## 입력과 기동

입력은 임시 디렉터리 `W=/tmp/q635.cC40`에 만들었다.

```sh
PY=/home/box/gate-venv-t/bin/python
$PY -m mesh.run_demo --dir $W/mesh --json > $W/mesh-demo.json        # $W/mesh/mesh-run.json 생성, run_id m1
$PY gateway/scripts/scenario_b3_copurchase.py --payment x402 --json > $W/b3-x402.json   # pass true, payment_amount 40126
```

| 이름 | 명령 | 주소 |
| --- | --- | --- |
| chat | `GATEWAY_MESH_STATE=$W/mesh/mesh-run.json CHAT_PORT=19066 $PY web/chat/server.py` | 127.0.0.1:19066 |
| mesh | `$PY web/mesh/server.py --port 19067 --state $W/mesh/mesh-run.json` | 127.0.0.1:19067 |
| x402view | `$PY web/x402view/server.py --port 19068 --result $W/b3-x402.json` | 127.0.0.1:19068 |
| mesh6 | `$PY web/mesh/server.py --host ::1 --port 19069 --run m3` | [::1]:19069 |
| meshlive | `MESH_BUNDLE=$W/mesh $PY web/mesh/server.py --port 19070 --state ...` (노드 정지 상태) | 127.0.0.1:19070 |
| meshlive2 | `MESH_BUNDLE=$W/mesh-live $PY web/mesh/server.py --port 19070 --state ...` | 127.0.0.1:19070 |
| chatlive | `MESH_BUNDLE=$W/mesh-live CHAT_PORT=19071 GATEWAY_MESH_STATE=... $PY web/chat/server.py` | 127.0.0.1:19071 |

`$W/mesh-live`는 `$W/mesh`를 `cp -a`로 복사한 묶음이다. run_demo는 끝날 때 노드를 내리므로, 실시간 경로의 200 응답을 보려고 `python -m mesh.node --bundle $W/mesh-live/{hub,hub,machine-A,machine-B} --role {gateway,shared,private,private}` 네 프로세스를 따로 띄웠다.

## 측정 방법

경로마다 `/tmp/q635-tools/probe.sh`로 두 번 요청했다. 첫 요청은 `curl -sS -o /dev/null -w '%{http_code}'`로 상태 코드를, 둘째 요청은 본문 첫 80바이트를 얻었다(줄바꿈은 공백으로 바꿨다). HEAD는 `curl -sS -I`라서 본문 칸에 상태 줄이 들어 있다. 요청을 두 번 보내므로 `POST /api/conversations`는 `ex-1`, `ex-2`를 만들었고 표에는 둘째 응답이 있다.

표의 README 행 번호는 기준 커밋 `6f56738`의 README 기준이다. `어긋남` 열은 README 약속과 실제 응답이 다른 경우만 적는다. README가 말하지 않는 동작은 `참고`로 적는다.

## web/chat (127.0.0.1:19066)

| 분류 | 요청 | Host | 코드 | 본문 첫 80바이트 | README 약속 | 어긋남 |
| --- | --- | --- | --- | --- | --- | --- |
| 화면 | GET / | - | 200 | `<!doctype html> <html lang="ko"> <head>   <meta charset="utf-8">   <meta name="v` | 14행 `http://127.0.0.1:8766`을 연다 | 없음 |
| 화면 | GET /index.html | - | 200 | `<!doctype html> <html lang="ko"> ...` (위와 같음) | 명시 없음 | 없음 |
| 화면 | GET /?scenario=W2 | - | 200 | `<!doctype html> <html lang="ko"> ...` (위와 같음) | 14행 질의로 W2를 연다 | 없음. 질의 처리는 브라우저 스크립트 몫이라 서버 응답은 `/`와 같다 |
| 정적 | GET /static/app.css | - | 200 | `@font-face {   font-family: "Pretendard";   font-style: normal;   font-weight: 4` | 102행 `static/` 자산 | 없음 |
| 정적 | GET /static/app.js | - | 200 | `const state = {   screen: null,   conversations: [],   workflows: [],   exampleI` | 같음 | 없음 |
| 정적 | GET /static/markdown.js | - | 200 | `// 라이브 비서 응답용 작은 마크다운 렌더러. // 문자열 HTML` | 74행 `static/markdown.js` | 없음 |
| 정적 | GET /static/verdict.js | - | 200 | `// 게이트웨이 판정 카드와 조회 전용 승인 카드. // 판정 값` | 78행 판정 카드 | 없음 |
| 정적 | GET /static/fonts/OFL.txt | - | 200 | `Copyright (c) 2021, Kil Hyung-jin (https://github.com/orioncactus/pretendard), w` | 102행 글꼴 파일 | 없음 |
| 정적 | GET /favicon.ico | - | 204 | (빈 본문) | 명시 없음 | 참고 |
| JSON | GET /api/health | - | 200 | `{"ok":true}` | 명시 없음 | 참고 |
| JSON | GET /api/bootstrap | - | 200 | `{"assistants":[{"id":"openai","role":"로컬 예시"},{"id":"anthropic","role":"` | 43행 `assistants`에 `openai`·`anthropic`·`mcp`, `live`는 `enabled`·`model`만 | 없음. `live`={"enabled":false,"model":null}, 세 비서 모두 `로컬 예시` |
| JSON | GET /api/sessions/W1 | - | 200 | `{"assistants":[{"id":"orchestrator","role":"orchestrator","source":"fixtures/tup` | 21·27행 `roots` 첫 줄 `audit_root` | 없음. roots=[audit_root] |
| JSON | GET /api/sessions/W2 | - | 200 | (W1과 같은 앞부분) | 28행 둘째 줄 `flow_audit_root` | 없음. roots=[audit_root, flow_audit_root] |
| JSON | GET /api/sessions/W3 | - | 200 | (W1과 같은 앞부분) | 29행 한 줄 | 없음. roots=[audit_root] |
| JSON | GET /api/sessions/S1 | - | 200 | (W1과 같은 앞부분) | 90·92행 `panel.memory`, `end_panel.memory`, readonly true | 없음. roots 한 줄, `panel.memory.readonly`=true, `end_panel.memory` 있음 |
| JSON | GET /api/sessions/S2 | - | 200 | (같음) | 같음 | 없음(S1과 같은 확인) |
| JSON | GET /api/sessions/S3 | - | 200 | (같음) | 같음 | 없음(S1과 같은 확인) |
| JSON | POST /api/conversations | - | 201 | `{"example":true,"id":"ex-2","scenario":null,"source":"example","title":"새 대` | 명시 없음 | 참고 |
| JSON | POST /api/messages `{"conversation_id":"ex-1","text":"안녕","assistant_id":"anthropic"}` | - | 200 | `{"assistant":{"example":true,"open_scenario":null,"role":"assistant","text":"예` | 44·45행 | 없음 |
| JSON | POST /api/messages `{"conversation_id":"S1","text":"W2"}` | - | 200 | `{"assistant":{"example":true,"open_scenario":"W2","role":"assistant","text":"예` | 45행 `open_scenario`, 44행 생략 시 `openai` | 없음 |
| 거절 | POST /api/messages `assistant_id:"nope"` | - | 400 | `{"error":"unknown assistant"}` | 46행 400과 `{"error":"unknown assistant"}` | 없음 |
| 거절 | POST /api/messages `assistant_id:5` | - | 400 | `{"error":"unknown assistant"}` | 46행 문자열 이외의 값 400 | 없음 |
| 거절 | POST /api/messages `conversation_id:"zz-9"` | - | 404 | `{"error":"unknown conversation"}` | 명시 없음 | 참고 |
| 거절 | POST /api/messages 본문 `not json` | - | 400 | `{"error":"body must be JSON"}` | 명시 없음 | 참고 |
| 거절 | POST /api/sessions/S1 | - | 404 | `{"error":"not found"}` | 92행 같은 세션 경로 POST는 404 | 없음 |
| 거절 | GET /api/sessions/S9 | - | 404 | `{"error":"not found"}` | 명시 없음 | 참고 |
| 지도 | GET /mesh/ | - | 200 | `<!doctype html> <html lang="ko"> <head>   <meta charset="utf-8">   <meta name="v` | mesh README 37행 `/mesh/?live=1` | 없음 |
| 지도 | GET /mesh/?live=1 | - | 200 | (위와 같음) | 같음 | 없음 |
| 지도 | GET /mesh/index.html | - | 200 | (위와 같음) | 명시 없음 | 참고 |
| 지도 | GET /mesh/memory_map.js | - | 200 | `(function (root) {   "use strict";    const decisions = new Map([     ["allow", ` | 명시 없음 | 참고 |
| 지도 | GET /mesh/memory_map.css | - | 200 | `:root {   color-scheme: light dark;   --page: #edf1f6;   --panel: #ffffff;   --i` | 명시 없음 | 참고 |
| 지도 | GET /memory_map.js | - | 200 | (위 js와 같음) | 명시 없음 | 참고 |
| 지도 | GET /memory_map.css | - | 200 | (위 css와 같음) | 명시 없음 | 참고 |
| 지도 | GET /api/mesh/state | - | 200 | `{  "run_id": "m1",  "seed": 42,  "nodes": [   {    "id": "private-A",    "kind":` | chat README에 없음 | 어긋남(문서 누락). `GATEWAY_MESH_STATE` 파일과 바이트 동일(`cmp` 통과). README에 추가했다 |
| 지도 | GET /api/state | - | 200 | (위와 같음) | chat README에 없음 | 어긋남(문서 누락). 위와 같고 README에 추가했다 |
| 지도 | GET /api/live-state (MESH_BUNDLE 없음) | - | 404 | `{"error":"not found"}` | mesh README 19행 환경 변수가 없으면 404 | 없음 |
| 지도 | GET /api/mesh/live-state (MESH_BUNDLE 없음) | - | 404 | `{"error":"not found"}` | 같음 | 없음 |
| 거절 | GET /nope | - | 404 | `{"error":"not found"}` | 명시 없음 | 참고 |
| 거절 | GET /static/nope.js | - | 404 | `{"error":"not found"}` | 명시 없음 | 참고 |
| 거절 | GET /static/..%2fserver.py | - | 404 | `{"error":"not found"}` | 명시 없음 | 참고. 정적 루트 밖 경로 거절 |
| 거절 | GET /mesh/..%2f..%2fchat%2fserver.py | - | 404 | `{"error":"not found"}` | 명시 없음 | 참고. 지도 정적 루트 밖 경로 거절 |
| Host | GET / | localhost | 200 | `<!doctype html> ...` | 16행 기본 `localhost,127.0.0.1` | 없음 |
| Host | GET / | 127.0.0.1:19066 | 200 | `<!doctype html> ...` | 16행 포트 제외 비교 | 없음 |
| Host | GET / | evil.example | 400 | `{"error":"invalid_host"}` | 16행 목록 밖 400 | 없음 |
| Host | GET /api/health | evil.example | 400 | `{"error":"invalid_host"}` | 같음 | 없음 |
| 메서드 | POST /mesh/ | - | 405 | `{"error":"method not allowed"}` | chat README에 없음 | 어긋남(문서 누락). README에 추가했다 |
| 메서드 | POST /api/state | - | 405 | `{"error":"method not allowed"}` | chat README에 없음 | 위와 같음 |
| 메서드 | POST /nope | - | 404 | `{"error":"not found"}` | 명시 없음 | 참고. 지도 밖 경로의 POST는 do_POST가 404로 처리 |
| 메서드 | HEAD / | - | 501 | `HTTP/1.1 501 Unsupported method ('HEAD') Server: BaseHTTP/0.6 Python/3.13.5 Da` | 명시 없음 | 참고. do_HEAD가 없다. README에 적었다 |
| 메서드 | PUT / | - | 501 | `<!DOCTYPE HTML> <html lang="en">     <head>         <meta charset="utf-8">      ` | 명시 없음 | 참고. 브리프가 기대한 405와 다르다. README에 적었다 |
| 메서드 | DELETE /api/health | - | 501 | (위와 같음) | 명시 없음 | 위와 같음 |

### chat 실시간 (chatlive, 127.0.0.1:19071, 노드 네 개 기동)

| 분류 | 요청 | Host | 코드 | 본문 첫 80바이트 | README 약속 | 어긋남 |
| --- | --- | --- | --- | --- | --- | --- |
| 지도 | GET /api/live-state (첫 요청) | - | 503 | `{"error":"live unavailable"}` | mesh README 37행 지도 서버와 같은 방식 | 어긋남(문서 누락). 첫 요청이 폴러를 시작하므로 첫 폴링 전에는 503이다. 두 README에 적었다 |
| 지도 | GET /api/mesh/live-state (둘째 요청) | - | 200 | `{"checks":{"chains_ok":true,"hospital_in_audit":0,"hospital_in_shared":0,"meetin` | 같음 | 없음 |
| 지도 | GET /mesh/?live=1 | - | 200 | `<!doctype html> <html lang="ko"> ...` | 37행 | 없음 |

### chat 문서 대조 (요청 외)

| 항목 | README 약속 | 실제 | 어긋남 |
| --- | --- | --- | --- |
| 실행기 시점 | 23행 "처음 W 화면을 열 때 `demo/run_scenarios.py --json`을 한 번 실행한다" | `server.py` `main()`이 기동 중 `workflow_screen()`을 W1~W3에 호출하므로 실행기는 서버가 포트를 열기 전에 한 번 돈다. 로그 첫 줄 `모드: 예시(not_configured)`보다 먼저 끝난다 | 어긋남. README를 고쳤다 |
| 시작 로그 | 63행 `모드: ...` 한 줄만 나온다 | 로그는 `모드: 예시(not_configured)` 다음에 `http://127.0.0.1:19066` 한 줄이 더 있다 | 어긋남. README를 고쳤다 |
| 지도 상태 파일 | chat README에 없음 | `GATEWAY_MESH_STATE`가 있으면 그 파일, 없으면 `web/mesh/fixtures/m2-state.json`(없으면 m1) | 문서 누락. README에 추가했다 |

## web/mesh (127.0.0.1:19067, `--state $W/mesh/mesh-run.json`)

| 분류 | 요청 | Host | 코드 | 본문 첫 80바이트 | README 약속 | 어긋남 |
| --- | --- | --- | --- | --- | --- | --- |
| 화면 | GET / | - | 200 | `<!doctype html> <html lang="ko"> <head>   <meta charset="utf-8">   <meta name="v` | 3행 | 없음 |
| 화면 | GET /index.html | - | 200 | (위와 같음) | 명시 없음 | 참고 |
| 화면 | GET /?step=5 | - | 200 | (위와 같음) | 12행 | 없음. 질의는 화면 스크립트가 해석한다 |
| 화면 | GET /?view=split&step=5 | - | 200 | (위와 같음) | 12행 | 없음 |
| 화면 | GET /?live=1 | - | 200 | (위와 같음) | 25행 | 없음 |
| 정적 | GET /memory_map.css | - | 200 | `:root {   color-scheme: light dark;   --page: #edf1f6;   --panel: #ffffff;   --i` | 12행 정적 화면 | 없음 |
| 정적 | GET /memory_map.js | - | 200 | `(function (root) {   "use strict";    const decisions = new Map([     ["allow", ` | 같음 | 없음 |
| JSON | GET /api/state | - | 200 | `{  "run_id": "m1",  "seed": 42,  "nodes": [   {    "id": "private-A",    "kind":` | 12행 `GET /api/state`, 7·50행 `--state` | 없음. `--state` 파일과 바이트 동일(`cmp` 통과) |
| JSON | HEAD / | - | 200 | `HTTP/1.0 200 OK Server: BaseHTTP/0.6 Python/3.13.5 Date: Thu, 03 Dec 2026 22:0` | 명시 없음 | 참고 |
| JSON | HEAD /api/state | - | 200 | (위와 같음) | 명시 없음 | 참고 |
| JSON | GET /api/live-state (MESH_BUNDLE 없음) | - | 404 | `{"error":"not found"}` | 19행 환경 변수가 없으면 404 | 없음 |
| 거절 | GET /nope | - | 404 | `<!DOCTYPE HTML> <html lang="en">     <head>         <meta charset="utf-8">      ` | 명시 없음 | 참고. 표준 라이브러리 HTML 오류 본문 |
| 거절 | GET /static/memory_map.js | - | 404 | (위와 같음) | 명시 없음 | 참고. 정적 파일은 `/` 바로 아래에만 있다 |
| 거절 | GET /..%2fserver.py | - | 404 | (위와 같음) | 명시 없음 | 참고 |
| 거절 | GET /favicon.ico | - | 404 | (위와 같음) | 명시 없음 | 참고 |
| Host | GET / | localhost | 200 | `<!doctype html> ...` | 14행 기본 `localhost,127.0.0.1` | 없음 |
| Host | GET / | evil.example | 400 | `{"error":"invalid_host"}` | 14행 | 없음 |
| Host | GET /api/state | evil.example | 400 | `{"error":"invalid_host"}` | 14행 | 없음 |
| 메서드 | POST / | - | 501 | `<!DOCTYPE HTML> <html lang="en">     <head>         <meta charset="utf-8">      ` | 명시 없음 | 참고. 브리프가 기대한 405와 다르다. do_GET·do_HEAD만 있다. README에 적었다 |
| 메서드 | POST /api/state | - | 501 | (위와 같음) | 명시 없음 | 위와 같음 |
| 메서드 | PUT /api/state | - | 501 | (위와 같음) | 명시 없음 | 위와 같음 |

### mesh `--host ::1 --run m3` ([::1]:19069)

| 분류 | 요청 | Host | 코드 | 본문 첫 80바이트 | README 약속 | 어긋남 |
| --- | --- | --- | --- | --- | --- | --- |
| 화면 | GET / | (curl 기본 `[::1]:19069`) | 200 | `<!doctype html> <html lang="ko"> ...` | 15행 `[::1]` 추가 | 없음 |
| JSON | GET /api/state | (같음) | 200 | `{  "run_id": "m3",  "seed": 42,  "nodes": [   {    "id": "private-A",    "kind":` | 10행 `--run m3` | 없음. `fixtures/m3-state.json`과 바이트 동일 |
| Host | GET / | [::1]:19069 | 200 | `<!doctype html> ...` | 15행 | 없음 |
| Host | GET / | localhost | 200 | `<!doctype html> ...` | 14행 기본 목록 유지 | 없음 |
| Host | GET / | evil.example | 400 | `{"error":"invalid_host"}` | 14행 | 없음 |

### mesh 실시간 (127.0.0.1:19070)

| 분류 | 요청 | 조건 | 코드 | 본문 첫 80바이트 | README 약속 | 어긋남 |
| --- | --- | --- | --- | --- | --- | --- |
| JSON | GET /api/live-state ×3 | `MESH_BUNDLE=$W/mesh`, 노드 정지 | 503 | `{"error":"live unavailable"}` | README에 없음 | 어긋남(문서 누락). 로그 `live poll failed: ConnectionRefusedError`. README에 적었다 |
| JSON | GET /api/live-state (첫 요청) | `MESH_BUNDLE=$W/mesh-live`, 노드 기동 | 503 | `{"error":"live unavailable"}` | README에 없음 | 위와 같음. 첫 요청이 폴러를 시작한다 |
| JSON | GET /api/live-state (1.5초 뒤) | 같음 | 200 | `{"checks":{"chains_ok":true,"hospital_in_audit":0,"hospital_in_shared":0,"meetin` | 19행 같은 상태 JSON | 없음. 최상위 키 checks·nodes·run_id·seed·shared_entries·steps·taint, steps 33개 |
| 비밀 | 같은 응답 | 묶음 JSON의 token·key·secret 이름 필드 값 58개와 대조 | - | 일치 3건은 모두 공용 항목 키 `meeting...`(16자) | 27행 토큰·서명 키·개인 본문 제외 | 없음. 토큰·키 값은 응답에 없다 |

## web/x402view (127.0.0.1:19068)

| 분류 | 요청 | Host | 코드 | 본문 첫 80바이트 | README 약속 | 어긋남 |
| --- | --- | --- | --- | --- | --- | --- |
| 화면 | GET / | - | 200 | `<!doctype html> <html lang="ko"> <meta charset="utf-8"> <meta name="viewport" co` | 11행 `http://127.0.0.1:8768/` | 없음. 본문에 `40,126 KRW`, `완료`(전원 서명), `성공` 2회(verify·settle), `미기록` 2회(헤더·키) |
| 화면 | GET /index.html | - | 200 | (위와 같음) | 명시 없음 | 참고 |
| 화면 | HEAD / | - | 200 | `HTTP/1.0 200 OK Server: BaseHTTP/0.6 Python/3.13.5 Date: Thu, 03 Dec 2026 22:0` | 명시 없음 | 참고 |
| 거절 | GET /?x=1 | - | 404 | `Request rejected` | 명시 없음 | 참고. 경로 비교에 질의 문자열이 포함된다. README에 적었다 |
| 거절 | GET /nope | - | 404 | `Request rejected` | 명시 없음 | 참고 |
| 거절 | GET /favicon.ico | - | 404 | `Request rejected` | 명시 없음 | 참고 |
| Host | GET / | localhost | 200 | `<!doctype html> ...` | 12행 기본 목록 | 없음 |
| Host | GET / | 127.0.0.1:19068 | 200 | `<!doctype html> ...` | 12행 | 없음 |
| Host | GET / | evil.example | 400 | `{"error":"invalid_host"}` | 12행, 21행 LIVE-P450·P451 | 없음 |
| 메서드 | POST / | - | 501 | `Request rejected` | 명시 없음 | 참고. 브리프가 기대한 405와 다르다. README에 적었다 |
| 메서드 | PUT / | - | 501 | `Request rejected` | 명시 없음 | 위와 같음 |
| 메서드 | DELETE / | - | 501 | `Request rejected` | 명시 없음 | 위와 같음 |

## 거절 코드 요약

| 서버 | 목록 밖 Host | 없는 경로 | 잘못된 메서드 |
| --- | --- | --- | --- |
| chat | 400 `{"error":"invalid_host"}` | 404 `{"error":"not found"}` | 지도 경로 405 `{"error":"method not allowed"}`, 그 밖 POST 404, HEAD·PUT·DELETE 501 |
| mesh | 400 `{"error":"invalid_host"}` | 404 HTML | 501 HTML (GET·HEAD 외 전부) |
| x402view | 400 `{"error":"invalid_host"}` | 404 `Request rejected` | 501 `Request rejected` (GET·HEAD 외 전부) |

405는 chat의 지도 경로에서만 나온다. mesh와 x402view는 잘못된 메서드에 501을 준다. 서버 코드를 고치지 않는 범위라 README에는 실제 응답 코드를 적었다.

## 종료와 포트 확인

띄운 PID만 `kill PID`로 내렸다. 각 PID의 자식 프로세스는 `ps --ppid`로 확인했을 때 없었다.

```
chat=2176436 mesh=2176437 x402=2176438 mesh6=2176439 meshlive=2179863(교체 시 먼저 kill)
node-hub-gateway=2181560 node-hub-shared=2181561 node-machine-A-private=2181562 node-machine-B-private=2181563
meshlive2=2181980 chatlive=2181981
gone 2176436
gone 2176437
gone 2176438
gone 2176439
gone 2179863
gone 2181560
gone 2181561
gone 2181562
gone 2181563
gone 2181980
gone 2181981
$ ss -ltn | grep -E ":(1906[6-9]|1907[01])\b"
(출력 없음, exit 1)
curl 127.0.0.1:19066 -> 000
curl 127.0.0.1:19067 -> 000
curl 127.0.0.1:19068 -> 000
curl 127.0.0.1:19070 -> 000
curl 127.0.0.1:19071 -> 000
curl [::1]:19069 -> 000
node port 46045 closed
node port 47051 closed
node port 50149 closed
node port 38463 closed
```

`000`은 curl이 연결을 맺지 못했다는 뜻이다.
