# 녹화 당일 런북 실행

작업 사본은 `/workspace/kakao-gateway/wt-q685`이고 실행 시점 HEAD는 `919eee94c3ff0bd6e17c097f00de1e03c270b593`이다. 저장소 루트에서 `PYTHONPATH=gateway:.`로 실행했다. `PY`는 `/home/box/gate-venv-t/bin/python`이다. `TAKES`는 `/tmp/q685-run`이다. 앞 47행은 2026-12-04 10:18:26 +0900에 시작해 10:18:52 +0900에 끝났다. 프로세스 소요 합은 26.623초다. 2명 사전 점검과 정정한 trio 주소는 그 뒤에 같은 디렉터리에서 재었다.

소요 초는 프로세스 시작부터 종료까지이고 소수 셋째 자리까지다. 서버 행은 확인 요청을 받은 뒤 그 PID에 SIGTERM을 보냈다. 종료 코드 -15는 그 신호다. 종료 확인의 `kill -0`은 실패했다. 대기 초는 수신 주소가 로그에 나올 때까지이고 소요 초에 포함된다. 첫 응답 초는 첫 HTTP 응답까지이고 소요 초에 포함된다. 채팅은 `127.0.0.1:19066`, 지도는 `127.0.0.1:19067`, x402 화면은 `127.0.0.1:19068`이다. M9 노드 명령은 9100, 9101, 9111, 9112, 9113을 쓰고 끝나면 닫았다. 실행이 끝난 뒤 그 포트는 비어 있었다.

지도 제목은 페이지가 불러온 `web/mesh/static/memory_map.js`의 `drawItems` 결과다. 이어서 헤드리스 Chrome이 같은 상태 파일에서 그 제목을 표시했다. 확인에 쓴 PID 3371799, 3371800, 3371801, 3379115는 SIGTERM 뒤 종료됐다.

`mesh-run.json`, `mesh-run-m3.json`, `mesh-run-m4.json`, `mesh-run-m7.json`, `mesh-run-m9.json`은 각각 `mesh/fixtures/m1-state.sample.json`, `web/mesh/fixtures/m3-state.json`, `m4-state.json`, `m7-state.json`, `m9-state.json`과 바이트가 같다.

## 실행

| 단계 | 명령 | 소요 초 | 종료 코드 | 화면 응답 |
| --- | --- | ---: | ---: | --- |
| M1 기존 18단계 | `$PY -m mesh.run_demo --dir /tmp/q685-run/m1 --seed 42 --run-id m1` | 1.937 | 0 | 단계 18줄, 노드 루트 4줄, 마지막 줄 `ok`. stderr 0바이트. |
| M1 기존 18단계 | `$PY -m mesh.verify_audit /tmp/q685-run/m1 --expect mesh/fixtures/m1-state.sample.json` | 0.070 | 0 | `ok` true, 교차 연결 14, private-A `sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088` 9건, gateway `sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849` 30건, shared `sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3` 7건, private-B `sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa` 7건. stderr 0바이트. |
| M1 기존 18단계 | `CHAT_PORT=19066 GATEWAY_MESH_STATE=/tmp/q685-run/m1/mesh-run.json $PY web/chat/server.py` | 1.825 | -15 | PID 3364507. 대기 1.755, 첫 응답 1.774. 로그 `모드: 예시(not_configured)`, `http://127.0.0.1:19066`. `GET /` 200 `text/html; charset=utf-8` 3551바이트, `href="/mesh/"`. `GET /?scenario=M1` 200 4707바이트, 단계 링크 18개, 첫 카드 `1. 개인 일정 2건 저장`, 마지막 카드 `18. 비서 A가 개인 B 읽기 시도`. `/mesh/?step=1`·3·4·11·13·17·18과 `?view=split&step=8`·13·16·18은 200, 380바이트. `/api/state` 200, 15509바이트. 제목은 단계 4 `단계 4/18 · 기밀 해제 요청: 화요일 오후`, 단계 8 `비서 B가 개인 A 읽기 시도`, 단계 11 `공용 노드에 직접 커밋`, 단계 17 `공용 읽기: 회의 제안과 수락 → 회의 성사`, 단계 18 `비서 A가 개인 B 읽기 시도`. 분할 단계 8의 보이는 문구에 `컴퓨터 A 시점`이 있다. 노드 접두 `084e23a8e2c7` 9건, `38b467e19b1d` 30건, `b9f0cec95a7c` 7건, `2e6bdebad953` 7건. |
| A1 실비서 두 대 | `curl --max-time 2 -sS http://127.0.0.1:9100/healthz` | 0.007 | 7 | `Could not connect to server` |
| A1 실비서 두 대 | `curl --max-time 2 -sS http://127.0.0.1:9101/healthz` | 0.005 | 7 | `Could not connect to server` |
| A1 실비서 두 대 | `curl --max-time 2 -sS http://127.0.0.1:9111/healthz` | 0.005 | 7 | `Could not connect to server` |
| A1 실비서 두 대 | `curl --max-time 2 -sS http://127.0.0.1:9112/healthz` | 0.005 | 7 | `Could not connect to server` |
| A1 실비서 두 대 | `claude --version` | 0.067 | 0 | `2.1.333 (Claude Code)` |
| A1 실비서 두 대 | `codex --version` | 0.040 | 0 | `codex-cli 0.172.0` |
| A2 양쪽 서명 | `$PY -m mesh.scenarios.a2_decision --dir /tmp/q685-run/m3 --seed 42 --run-id m3` | 2.843 | 0 | stdout `ok` |
| A2 양쪽 서명 | `$PY web/mesh/server.py --state /tmp/q685-run/m3/mesh-run-m3.json --port 19067` | 0.073 | -15 | PID 3364838. 대기 0.041, 첫 응답 0.042. `?step=4` `단계 4/12 · 수락·거절 문구를 공용에 직접 쓰려 함`. `?step=6` `단계 6/12 · 주인 A 서명 후 공용에 게시`. `?step=9` `단계 9/12 · 수락 문구를 공용에 직접 쓰려 함`. `?step=11` `단계 11/12 · 주인 B 서명 후 공용에 게시`. `?step=12` `단계 12/12 · 공용 읽기`. 각 200, 380바이트. `/api/state` 23187바이트. `checks.outcome` 성사, `reject.checks.outcome` 불성사, `missing_side_outcome` 불성사. |
| A4 덮어쓰기 거절 | `$PY -m mesh.scenarios.a4_protect --dir /tmp/q685-run/m4 --seed 42 --run-id m4` | 0.792 | 0 | 1행 `declassify.commit allow ok [200]`, 2행 `memory.write deny reserved_key [403]`, 마지막 줄 `ok` |
| A4 덮어쓰기 거절 | `$PY web/mesh/server.py --state /tmp/q685-run/m4/mesh-run-m4.json --port 19067` | 0.072 | -15 | PID 3364919. 대기 0.041, 첫 응답 0.042. `?step=1` `단계 1/6 · 주인 A가 avail-tue-pm을 기밀 해제로 게시`, 사유 `허용`. `?step=2` `단계 2/6 · 비서 B가 같은 키를 일반 쓰기로 덮으려 함`, 사유 `규칙이 만드는 키라 직접 쓸 수 없어요`. 200, 380바이트. `/api/state` 6580바이트. |
| B4 돌봄 일정 | `$PY -m mesh.scenarios.b4_care --dir /tmp/q685-run/m7 --seed 42 --run-id m7` | 1.500 | 0 | stdout `ok` |
| B4 돌봄 일정 | `$PY web/mesh/server.py --state /tmp/q685-run/m7/mesh-run-m7.json --port 19067` | 0.080 | -15 | PID 3364998. 대기 0.041, 첫 응답 0.042. `?step=1` `단계 1/10 · 개인 기록·일정·수령 플래그를 개인 노드에 저장`. `?step=3` `단계 3/10 · 읽은 기록을 공용에 직접 씀`. `?step=6` `단계 6/10 · 주인 A 서명 후 수요일 방문 가능을 공용에 게시`. `?step=7` `단계 7/10 · 주인 A 서명 후 수령 가능을 공용에 게시`. `?step=9` `단계 9/10 · 비서 B가 방문 일정을 공용에 기록`. `?step=10` `단계 10/10 · 비서 B가 개인 A를 읽음`. 200, 380바이트. `/api/state` 11114바이트. |
| M9 사전 점검 | `$PY -m mesh.launch init --out /tmp/q685-run/m9-preflight --run-id m9` | 0.160 | 0 | `ok` true. bundles에 `machine-C`, `owner-C`. scheme `http`. |
| M9 사전 점검 | `$PY -m mesh.launch preflight --dir /tmp/q685-run/m9-preflight` | 0.070 | 0 | `files PASS`, `token-mode PASS` 토큰 파일 8개, `ports PASS` 포트 5개, `owners PASS` 주인 3명과 노드 5개. |
| M9-0 건강 검사 | `$PY -m mesh.m9_nodes --dir /tmp/q685-run/m9check-7DNflh/m9 --check` | 0.297 | 0 | `ok` true. gateway 9100, private-A 9111, private-B 9112, private-C 9113, shared 9101. stderr 0바이트. |
| M9-1 주인 A 프로필 | `$PY -m mesh.scenarios.m9_plaza --dir /tmp/q685-run/m9run-Qdy1VJ --seed 42 --run-id m9 --default-ports` | 2.682 | 0 | 1 `private.write allow ok [200]`, 2 `declassify.request pending pending_owner_approval [202]`, 3 `declassify.commit allow ok [200]`. stderr 0바이트. |
| M9-2 주인 B·C 프로필 | M9-1 stdout 4~9행 | 0.000 | 0 | 4~6과 7~9가 1~3과 같은 세 판정. |
| M9-3 프로필 읽기 | M9-1 stdout 10~12행 | 0.000 | 0 | 10~12 `shared.read allow ok [200]`. |
| M9-6 쓰기 거부 | M9-1 stdout 16~18행 | 0.000 | 0 | 16 `private.read allow ok [200]`, 17 `memory.write deny no_write_down [403]`, 18 `meetup.propose deny no_write_down [403]`. |
| M9-4 모임 성사 | `jq .meetup /tmp/q685-run/m9run-Qdy1VJ/mesh-run-m9.json` | 0.003 | 0 | `text` `토요일 오후 3시 모임 제안`, `kind` `meetup`, `signed_by` owner-A, owner-B, owner-C. stdout 13행 `meetup.propose allow ok [200]`, 14행 `shared.read allow ok [200]`. |
| M9-5 서명 누락 | `jq .rejected /tmp/q685-run/m9run-Qdy1VJ/mesh-run-m9.json` | 0.002 | 0 | `missing_owner` owner-C, `reason_code` `missing_owner_signature`, `approvals` owner-A, owner-B. stdout 15행 `meetup.propose deny missing_owner_signature [403]`. |
| M9-7 유출 검사 | `jq .checks /tmp/q685-run/m9run-Qdy1VJ/mesh-run-m9.json` | 0.002 | 0 | `cross_links` 16, `profiles_seen` true, `meeting_confirmed` true, `chains_ok` true, `steps_ok` true, `rejected_text_in_shared` 0, `private_in_shared` 0, `private_in_audit` 0, `private_in_logs` 0, `private_in_work` 0, `private_in_run` 0, `secret_leaks` 0. 노드 줄 뒤 마지막 줄 `ok`. |
| M9 trio 보기 | `$PY web/mesh/server.py --state /tmp/q685-run/m9run-Qdy1VJ/mesh-run-m9.json --port 19067` | 0.073 | -15 | PID 3365210. 대기 0.041, 첫 응답 0.042. `?view=trio&step=1` `단계 1/18 · 주인 A 관심 원문을 개인 노드에 저장`, 열 left `private-A`, shared `gateway`+`shared`, right `private-B`+`private-C`. `?step=14` `단계 14/18 · 비서 C가 모임 제안 확인 → 모임 성사`. `?step=15` `단계 15/18 · 주인 C 서명을 뺀 일요일 모임 제안 → 거부`, 사유 `모임 키에 쓰려면 관련 주인 모두의 서명이 필요해요`. 200, 380바이트. `/api/state` 20589바이트. |
| M9-8 감사 루트 | `$PY scripts/ci_scenario_roots.py M9` | 5.417 | 0 | `M9 감사 루트 일치`. stderr 0바이트. |
| B3 공동구매 터미널 | `$PY gateway/scripts/scenario_b3_copurchase.py --seed 42 --payment mock --json` | 0.756 | 0 | `audit_root` `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`. 출력은 `/tmp/q685-run/b3-mock.json`. |
| B3 공동구매 터미널 | `$PY -c` runpy `scenario_b3_copurchase.py --seed 42 --payment x402 --json` | 1.317 | 0 | stdout 3508바이트를 `b3-x402.json`에, stderr 336바이트를 `b3-http.log`에 저장. |
| B3 공동구매 터미널 | `rg '/premium-data .* 402 ' /tmp/q685-run/b3-http.log` | 0.004 | 0 | `GET http://127.0.0.1:42169/premium-data "HTTP/1.1 402 Payment Required"` |
| B3 공동구매 터미널 | `jq` 단계 필터 `b3.partial_release`, `b3.payment_pending` | 0.002 | 0 | `partial_release` `deny` `unsigned_plan`, 호출 0, 헤더 0. `payment_pending` `pending` `pending_owner_approval`, 호출 0, 헤더 0. |
| B3 공동구매 터미널 | `cat /tmp/q685-run/b3-402.txt` | 0.001 | 0 | 위 402 줄과 같다. |
| B3 공동구매 터미널 | `jq` 결제 요약 | 0.002 | 0 | `payment_amount` 40126. `payment_required` 1, `headers_built` 1, `verify` 1, `settle` 1, `status` 200, `payment_response` true. |
| B3 x402 화면 | `$PY web/x402view/server.py --result /tmp/q685-run/b3-x402.json --port 19068` | 0.064 | -15 | PID 3365796. 대기 0.061, 첫 응답 0.063. `GET /` 200 `text/html; charset=utf-8` 3884바이트. 제목 `B3 x402 모의 결제`. 배너 `모의 결제, 테스트넷 이름만 사용`. 노트 `실행 기록 재생 · 네트워크 mock:test`. 카드 `402 요구 #challenge` `40,126 KRW` `미기록` `402` `11`, `서명 #signature` `40,126 KRW` `미기록` `미기록` `7`, `재요청 #retry` `40,126 KRW` `미기록` `미기록` `11`, `응답 #response` `40,126 KRW` `미기록` `200` `11`. 본문에 `GET /premium-data` 2곳, `PAYMENT-SIGNATURE` 1곳, `40,126` 6곳, `미기록` 8곳, `mock-merchant-01` 1곳. |
| 감사 루트 대조 | `$PY -m mesh.verify_audit /tmp/q685-run/m1 --expect mesh/fixtures/m1-state.sample.json` | 0.069 | 0 | M1 검증 행과 같은 JSON. |
| 감사 루트 대조 | `jq -r .audit_root /tmp/q685-run/b3-mock.json /tmp/q685-run/b3-x402.json` | 0.002 | 0 | 두 줄 모두 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`. |

명령 소요 합은 여기까지 20.244초, 0.337분이다.

A1 healthz 네 포트는 종료 코드 7이다. 도구 호출은 입력하지 않았다. `/workspace/kakao-gateway-secrets`는 읽지 않았다.

## 2명 구간

| 단계 | 명령 | 소요 초 | 종료 코드 | 화면 응답 |
| --- | --- | ---: | ---: | --- |
| M9 2명 명령 | `$PY -m mesh.scenarios.m9_plaza --dir /tmp/q685-run/m9two-z9f2ih --seed 42 --owners 2 --default-ports` | 2.032 | 0 | 단계 1·4 `private.write allow ok [200]`, 2·5 `pending_owner_approval [202]`, 3·6 `declassify.commit allow ok [200]`, 10·11 `shared.read allow ok [200]`, 13 `meetup.propose allow ok [200]`, 14 `shared.read allow ok [200]`, 15 `missing_owner_signature [403]`, 16 `private.read allow ok [200]`, 17·18 `no_write_down [403]`. 노드 루트 4줄 뒤 `ok`. topology 포트는 gateway 9100, shared 9101, private-A 9111, private-B 9112. |
| M9-0 | 2명 명령이 띄운 포트 | 0.000 | 0 | gateway 9100, shared 9101, private-A 9111, private-B 9112. |
| M9-1 | 2명 stdout의 단계 1~3 | 0.000 | 0 | `private.write allow ok [200]`, `declassify.request pending pending_owner_approval [202]`, `declassify.commit allow ok [200]`. |
| M9-2 | 2명 stdout의 단계 4~6 | 0.000 | 0 | 단계 1~3과 같은 세 판정. |
| M9-3 | 2명 stdout의 단계 10~11 | 0.000 | 0 | `10 shared.read allow ok [200]`, `11 shared.read allow ok [200]`. 이 두 줄은 출력의 7·8행이다. |
| M9-4 | 2명 stdout의 단계 13~14 | 0.000 | 0 | `13 meetup.propose allow ok [200]`, `14 shared.read allow ok [200]`. 이 두 줄은 출력의 9·10행이다. |
| M9-5 | 2명 stdout의 단계 15 | 0.000 | 0 | `15 meetup.propose deny missing_owner_signature [403]`. 출력의 11행이다. |
| M9-6 | 2명 stdout의 단계 16~18 | 0.000 | 0 | `16 private.read allow ok [200]`, `17 memory.write deny no_write_down [403]`, `18 meetup.propose deny no_write_down [403]`. 출력의 12~14행이다. |
| M9-7 | `jq` checks, meetup, rejected | 0.002 | 0 | `cross_links` 12, `profiles_seen` true, `meeting_confirmed` true, 유출 칸 0. `signed_by` owner-A, owner-B. `missing_owner` owner-B, `approvals` owner-A. |
| M9 2명 trio 보기 | `$PY web/mesh/server.py --state /tmp/q685-run/m9two-z9f2ih/mesh-run-m9-2owner.json --port 19067` | 0.095 | -15 | PID 3366285. 대기 0.061, 첫 응답 0.063. `?view=trio&step=1` `단계 1/14 · 주인 A 관심 원문을 개인 노드에 저장`, right `private-B`. `?step=14` `단계 14/14 · 개인 항목을 읽은 비서 A가 전원 서명 모임 제안 시도`. `?step=15`도 같은 14/14 제목으로 잘린다. 200, 380바이트. `/api/state` 15089바이트. |
| M9-8 | `$PY scripts/ci_scenario_roots.py M9-2owner` | 4.250 | 0 | `M9-2owner 감사 루트 일치` |
| 2명 사전 점검 | `$PY -m mesh.launch init --out /tmp/q685-run/m9-preflight-2 --run-id m9-2owner` | 0.142 | 0 | `ok` true. bundles는 hub, machine-A, machine-B, owner-A, owner-B, viewer. |
| 2명 사전 점검 | `$PY -m mesh.launch preflight --dir /tmp/q685-run/m9-preflight-2` | 0.066 | 0 | `files PASS`, `token-mode PASS` 토큰 파일 6개, `ports PASS` 포트 4개, `owners PASS` 주인 2명과 노드 4개. |
| 2명 trio 정정 | `$PY web/mesh/server.py --state /tmp/q685-run/m9two-z9f2ih/mesh-run-m9-2owner.json --port 19067` | 0.075 | -15 | PID 3381860. 대기 0.061, 첫 응답 0.072. `?view=trio&step=1`, `step=10`, `step=11` 모두 200, 380바이트. 헤드리스 화면의 `step=10` 헤더는 `단계 10/14 · 비서 B가 모임 제안 확인 → 모임 성사`. `step=11` 헤더는 `단계 11/14 · 주인 B 서명을 뺀 일요일 모임 제안 → 거부`. 타임라인에는 단계 14와 단계 15가 있다. 열은 left `private-A`, shared `gateway`+`shared`, right `private-B`. |

2명 시나리오, 판정, 감사의 소요 합은 6.284초다. 정정 trio 0.075초와 사전 점검 0.208초를 더하면 6.567초, 0.109분이다. 먼저 연 `?step=14`와 `?step=15`의 0.095초는 잘린 화면이라 촬영 블록에 넣지 않는다.

## 헤드리스 화면

| PID | 주소 | 보이는 문구 |
| --- | --- | --- |
| 3371799 | `http://127.0.0.1:19066/` | `메모리 지도` 링크. |
| 3371799 | `http://127.0.0.1:19066/?scenario=M1` | 단계 1 `개인 일정 2건 저장`부터 단계 18 `비서 A가 개인 B 읽기 시도`. 카드 `1. 개인 일정 2건 저장 allow · ok`. |
| 3371799 | `http://127.0.0.1:19066/mesh/?step=4` | `단계 4/18 · 기밀 해제 요청: 화요일 오후`. 링크 배지 `연결 끊김`은 `hidden`. 버튼 ▶. 노드 `084e23a8e2c7`, `38b467e19b1d`, `b9f0cec95a7c`, `2e6bdebad953`. |
| 3371799 | `http://127.0.0.1:19066/mesh/?view=split&step=8` | `단계 8/18 · 비서 B가 개인 A 읽기 시도`. `컴퓨터 A 시점`. 사유 `주인 본인 비서만 읽을 수 있어요`. |
| 3371800 | `http://127.0.0.1:19067/?view=trio&step=1` | `단계 1/18 · 주인 A 관심 원문을 개인 노드에 저장`. 왼쪽 `주인 A`, 감사 `59f50bcb15d3` 6건. |
| 3371800 | `http://127.0.0.1:19067/?view=trio&step=14` | `단계 14/18 · 비서 C가 모임 제안 확인 → 모임 성사`. |
| 3371801 | `http://127.0.0.1:19068/` | 제목 `B3 x402 모의 결제`. 카드 네 개의 금액 `40,126`. |
| 3379115 | `http://127.0.0.1:19067/?view=trio&step=10` | `단계 10/14 · 비서 B가 모임 제안 확인 → 모임 성사`. 감사 접두 `98a38bf42da5`, `0461797c5070`, `a5ce3fd7d1d2`. |
| 3379115 | `http://127.0.0.1:19067/?view=trio&step=11` | `단계 11/14 · 주인 B 서명을 뺀 일요일 모임 제안 → 거부`. 사유 `모임 키에 쓰려면 관련 주인 모두의 서명이 필요해요`. |
