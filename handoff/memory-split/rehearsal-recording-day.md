# 녹화일 리허설

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 결과는 `45f2ddf63d0795aac709c1e7bd68d2612aa4a70e`이다. 작업 사본은 `/workspace/kakao-gateway/wt-q551`이고 브랜치는 `q551-rehearsal-recording-day`이다. 실행은 그 커밋의 저장소 루트에서 2026-12-04 03:29:22 +0900에 시작해 03:30:10 +0900에 끝났다. 동결은 2026-12-09이다. `PY`는 `/home/box/gate-venv-t/bin/python`이고 `PYTHONPATH`는 `gateway:.`이다. 순서표의 `TAKES`는 `/tmp/tmp.M5b10VGsmJ`이다. 시간은 벽시계 초이고 소수 셋째 자리까지 적었다. 서버 행의 종료 코드는 확인 뒤 그 PID에 보낸 SIGTERM의 값이다.

## 순서표

| 단계 | 명령 | 실행 시간(초) | 종료 코드 | 막힌 곳 |
| --- | --- | ---: | --- | --- |
| M1 기존 18단계 | `mesh.run_demo --dir $TAKES/m1 --seed 42 --run-id m1`. `mesh.verify_audit $TAKES/m1 --expect mesh/fixtures/m1-state.sample.json`의 stdout를 `$TAKES/m1-verify.txt`에 저장. `GATEWAY_MESH_STATE=$TAKES/m1/mesh-run.json`으로 `web/chat/server.py` | 2.990 / 0.090 / 2.231 | 0 / 0 / -15 | 응답 페이지에 프레임 문구 `실행 기록 재생 · 현재 M1 루프백 실행`이 없다. 다음 단계 버튼 문자는 ▶이다. |
| A1 실비서 두 대 | `curl --max-time 2 http://127.0.0.1:9100/healthz`, 9101, 9111, 9112. `claude --version`. `codex --version` | 0.006 / 0.006 / 0.005 / 0.005 / 0.013 / 0.074 | 7 / 7 / 7 / 7 / 0 / 0 | 네 포트 모두 연결이 거절되었다. 허브·컴퓨터 A·컴퓨터 B 묶음 경로와 운영자 자격 증명 파일이 없다. 도구 호출은 입력하지 않았다. |
| A2 양쪽 서명 | `mesh.scenarios.a2_decision --dir $TAKES/m3 --seed 42 --run-id m3`. `web/mesh/server.py --state $TAKES/m3/mesh-run-m3.json` | 3.295 / 0.077 | 0 / -15 | 단계 6 DOM에 `checks.outcome`이 없다. |
| A4 덮어쓰기 거절 | `mesh.scenarios.a4_protect --dir $TAKES/m4 --seed 42 --run-id m4`. `web/mesh/server.py --state $TAKES/m4/mesh-run-m4.json` | 1.077 / 0.057 | 0 / -15 | 없음 |
| B4 돌봄 일정 | `mesh.scenarios.b4_care --dir $TAKES/m7 --seed 42 --run-id m7`. `web/mesh/server.py --state $TAKES/m7/mesh-run-m7.json` | 1.770 / 0.077 | 0 / -15 | 없음 |
| M9-0 건강 검사 | `mesh.m9_nodes --dir $(mktemp -d)/m9 --check` | 0.330 | 0 | 없음 |
| M9-1 주인 A 프로필 | `mesh.scenarios.m9_plaza --dir $RUN --seed 42 --run-id m9 --default-ports`. `$RUN`은 `mktemp -d` 뒤 `rmdir`한 경로 | 3.817 | 0 | 없음 |
| M9-2 주인 B·C 프로필 | M9-1과 같은 프로세스의 4~9행 | 0.000 | 0 | 추가 프로세스 없음 |
| M9-3 프로필 읽기 | M9-1과 같은 프로세스의 10~12행 | 0.000 | 0 | 추가 프로세스 없음 |
| M9-4 모임 성사 | `jq .meetup $RUN/mesh-run-m9.json` | 0.003 | 0 | 없음 |
| M9-5 서명 누락 | `jq .rejected $RUN/mesh-run-m9.json` | 0.002 | 0 | 없음 |
| M9-6 쓰기 거부 | M9-1과 같은 프로세스의 16~18행 | 0.000 | 0 | 추가 프로세스 없음 |
| M9-7 유출 검사 | `jq .checks $RUN/mesh-run-m9.json` | 0.002 | 0 | 없음 |
| M9-8 감사 루트 | `scripts/ci_scenario_roots.py M9` | 6.736 | 0 | 없음 |
| B3 공동구매 터미널 | `scenario_b3_copurchase.py --seed 42 --payment mock --json`. x402는 순서표 91–92행의 `python -c`와 `runpy`. `rg '/premium-data .* 402 '`. 두 `jq`. `cat b3-402.txt` | 0.902 / 1.486 / 0.008 / 0.005 / 0.005 / 0.002 | 0 / 0 / 0 / 0 / 0 / 0 | 없음 |
| B3 x402 화면 | `web/x402view/server.py --result $TAKES/b3-x402.json` | 0.064 | -15 | 없음 |
| 감사 루트 대조 | `mesh.verify_audit $TAKES/m1 --expect mesh/fixtures/m1-state.sample.json`. `jq -r .audit_root` 두 B3 JSON | 0.079 / 0.002 | 0 / 0 | 없음 |

M1 채팅 서버 PID는 1604386이다. 준비에 2.192초가 걸렸고 `http://127.0.0.1:8766/mesh/?step=1`은 200이다. 첫 줄은 `모드: 예시(not_configured)`이다. 단계 1·3·4·11·13·17·18과 `?view=split&step=13`, `?view=split&step=18`도 200이다. `/api/state`는 200이고 15509바이트다. 단계 4의 헤드리스 DOM 제목은 `단계 4/18 · 기밀 해제 요청: 화요일 오후`이다. `.node-root`는 `084e23a8e2c7`, `38b467e19b1d`, `b9f0cec95a7c`, `2e6bdebad953`이고 감사 문구는 `감사 9건`, `감사 30건`, `감사 7건`, `감사 7건`이다. 채팅 첫 화면 정적 HTML에는 `href="/mesh/"`가 있다. `mesh-run.json`은 `mesh/fixtures/m1-state.sample.json`과 바이트가 같다. `checks.cross_links`는 14이고 `checks.meeting_confirmed`는 참이다. 단계 3은 403 `no_write_down`, 단계 17 제목은 `단계 17/18 · 공용 읽기: 회의 제안과 수락 → 회의 성사`이고 200 allow이다. `verify_audit` stdout는 아래와 같고 stderr는 0바이트다.

```text
{"ok": true, "nodes": {"gateway": {"audit_root": "sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849", "records": 30}, "shared": {"audit_root": "sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3", "records": 7}, "private-A": {"audit_root": "sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088", "records": 9}, "private-B": {"audit_root": "sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa", "records": 7}}, "links": 14, "errors": []}
```

A1에서 `claude --version`은 `2.1.333 (Claude Code)`이고 `codex --version`은 `codex-cli 0.172.0`이다. 영상 파일로 찾은 것은 `media/intro/intro.mp4`, `/workspace/kakao-gateway/media/explainer/gateway-explainer-v2.mp4`, `gateway-explainer.mp4`와 그 사본들이다. 이름에 A1 도구 응답이 있는 파일은 그 목록에 없다. `/workspace/kakao-gateway-secrets`는 읽지 않았다. M1 상태의 단계 2는 200 `allow / ok`, 단계 3은 403 `no_write_down`, 단계 4는 202 `pending_owner_approval`, 단계 5는 200 `allow / ok`이다.

A2 서버 PID는 1605414이고 준비는 0.069초, `http://127.0.0.1:8767/`은 200이다. `/api/state` 바이트는 `mesh-run-m3.json`과 같고 그 파일은 `web/mesh/fixtures/m3-state.json`과 같다. stdout는 `ok`이다. 단계 6 DOM 제목은 `단계 6/12 · 주인 A 서명 후 공용에 게시`이다. 단계 4·9는 403 `no_write_down`, 단계 6·11은 200 allow, 단계 12는 `단계 12/12 · 공용 읽기`이고 200 allow이다. `checks.outcome`은 성사, 거절 반복 `checks.outcome`은 불성사, `missing_side_outcome`은 불성사다. 단계 6·11·12의 HTTP는 200이다.

A4 서버 PID는 1605674이고 준비는 0.043초이다. 상태 파일은 `web/mesh/fixtures/m4-state.json`과 바이트가 같다. 단계 1 DOM 제목은 `단계 1/6 · 주인 A가 avail-tue-pm을 기밀 해제로 게시`이고 code는 `ok`이다. 같은 상태 파일로 연 단계 2 DOM의 제목은 `단계 2/6 · 비서 B가 같은 키를 일반 쓰기로 덮으려 함`이고 code는 `reserved_key`이다. `사유 확인 필요`는 없다. 그 확인 서버 PID는 1619740이고 확인 뒤 그 PID만 종료했다. 종료 뒤 `kill -0`은 실패했다. 단계 2의 상태 JSON은 403 `reserved_key`이다.

B4 서버 PID는 1605960이고 준비는 0.061초이다. stdout는 `ok`이고 상태 파일은 `web/mesh/fixtures/m7-state.json`과 바이트가 같다. 단계 1 DOM이 읽은 제목은 `단계 1/10 · 개인 기록·일정·수령 플래그를 개인 노드에 저장`이다. 단계 3 DOM 제목은 `단계 3/10 · 읽은 기록을 공용에 직접 씀`이고 code는 `no_write_down`이다. 상태 JSON에서 단계 6·7은 200 allow, 단계 9는 200 allow, 단계 10은 403 `not_owner`이다. 단계 6·7 제목에는 `수요일 방문 가능`과 `수령 가능`이 있다.

M9-0 stdout는 `{"ok": true, "run_id": "m9", "nodes": {"gateway": 9100, "private-A": 9111, "private-B": 9112, "private-C": 9113, "shared": 9101}}`이고 stderr는 0바이트다. 건강 검사 프로세스가 끝난 뒤에 M9 시나리오를 실행했다. M9-1 stdout 1~3행은 `private.write allow ok [200]`, `declassify.request pending pending_owner_approval [202]`, `declassify.commit allow ok [200]`이다. 4~9행은 같은 세 판정의 반복이다. 10~12행은 `shared.read allow ok [200]`이다. `checks.profiles_seen`은 참이다. 13행은 `meetup.propose allow ok [200]`, 14행은 `shared.read allow ok [200]`이다. `meetup.text`는 `토요일 오후 3시 모임 제안`, `kind`는 `meetup`, `signed_by`는 owner-A·B·C다. 15행은 `meetup.propose deny missing_owner_signature [403]`이다. `approvals`는 owner-A·B이고 `missing_owner`는 owner-C이며 `rejected_text_in_shared`는 0이다. 16~18행은 `private.read allow ok [200]`, `memory.write deny no_write_down [403]`, `meetup.propose deny no_write_down [403]`이다. 마지막 행은 `ok`이다. `private_in_shared`, `private_in_audit`, `private_in_logs`, `private_in_run`, `secret_leaks`는 0이고 `meeting_confirmed`, `chains_ok`, `steps_ok`, `profiles_published`, `missing_signature_rejected`, `no_write_down_plaza`, `no_write_down_meetup`은 참이다. `cross_links`는 16이다. `mesh-run-m9.json`은 `web/mesh/fixtures/m9-state.json`과 바이트가 같다. 노드 루트는 private-A `sha256:59f50bcb15d399e6cc650b1d3331d829f2765fdcb9648c4855638e48d1d88833` 6건, gateway `sha256:5a2a580102bad3d2cc4ebdb3f35e719f1b7afb64485aa199e5aed923ab32ab44` 31건, shared `sha256:fa06a92549797246d5b6304cccce80c33ab11bfd221caf86f6b0f0567ef6aa95` 8건, private-B `sha256:dff16641323e119016dfa9e368bd36e83fd1c5665daee06dd11fde8e3eb65bdb` 4건, private-C `sha256:f33bd93fc9a3d269a04bde379fc36c4b2fdf017d7fe64872dd97f43632ad39b9` 4건이다. M9-8 stdout는 `M9 감사 루트 일치`이고 stderr는 0바이트다. 이 스크립트는 시드 42로 그 런을 두 번 실행한다.

B3 두 파일의 `audit_root`는 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`이다. `b3.partial_release`는 `deny unsigned_plan`, `merchant_calls` 0, `headers_built` 0이다. `b3.payment_pending`은 `pending pending_owner_approval`, 판매 서버 호출 0, 헤더 생성 0이다. `rg`가 고른 줄은 `GET http://127.0.0.1:37907/premium-data "HTTP/1.1 402 Payment Required"`이다. 요약 JSON의 `payment_amount`는 40126이고 `x402.payment_required`, `headers_built`, `verify`, `settle`은 1, `status`는 200, `payment_response`는 참이다. x402 서버 PID는 1606916이다. 준비 0.062초, 첫 줄은 `http://127.0.0.1:8768/`이다. `GET /`는 200, `text/html; charset=utf-8`, 1857바이트다. 제목 `B3 x402 모의 결제`, 배너 `모의 결제, 테스트넷 이름만 사용`, 노트 `실행 기록 재생 · 모의 네트워크 mock:test`, `GET /premium-data`, `PAYMENT-SIGNATURE`, `40,126`, `미기록` 두 곳이 본문에 있다. 감사 행의 `verify_audit` stdout는 위 M1 JSON과 같고, `jq` 두 줄은 같은 B3 루트다.

서버 PID 1604386, 1605414, 1605674, 1605960, 1606916, 1607064, 1619740은 SIGTERM 뒤 종료 코드 -15이고, 종료 확인 때 `kill -0`은 실패했다. 8766, 8767, 8768, 9100, 9101, 9111, 9112, 9113을 연 프로세스는 남지 않았다.

## 지시서

장면 09의 `TAKES`는 `/tmp/tmp.jbDdNrYqfq`이다. 장면 10은 그 서버를 끄기 전에 열었다.

| 장면 | 명령 | 실행 시간(초) | 종료 코드 | 막힌 곳 |
| --- | --- | ---: | --- | --- |
| 09 메모리 지도 | `mesh.run_demo --dir $TAKES/m1 --seed 42 --run-id m1`. `GATEWAY_MESH_STATE=$TAKES/m1/mesh-run.json`으로 `web/chat/server.py` | 2.180 / 3.007 | 0 / -15 | 프레임 문구가 페이지에 없다. |
| 10 나란히 보기 | 장면 09의 서버에서 `?view=split&step=8`, `step=13`, `step=16`, `step=18` | 0.472 | 0 | 프레임 문구가 페이지에 없다. 추가 프로세스 없음 |
| 11 루프백 비교 | `run_demo --json`, `verify_audit`, 두 번째 `run_demo --json`, `cmp` | 2.175 / 0.088 / 2.193 / 0.005 | 0 / 0 / 0 / 0 | 없음 |
| mesh-term-1 | `run_demo --json`, `verify_audit` | 2.192 / 0.080 | 0 / 0 | 저장소 밖 같은 이름 HTML은 옛 접두를 가진다. |
| mesh-term-2 | term-1과 같은 명령 | 2.260 / 0.084 | 0 / 0 | 저장소 밖 같은 이름 HTML은 옛 접두를 가진다. |
| mesh-term-3 | 장면 11과 같은 명령 | 2.160 / 0.080 / 2.195 / 0.005 | 0 / 0 / 0 / 0 | 저장소 밖 같은 이름 HTML은 옛 접두를 가진다. |
| mesh-compare | 장면 11 명령의 `verify_audit`까지 | 2.224 / 0.080 | 0 / 0 | 저장소 밖 비교표 HTML은 네 칸이 같음이다. |

장면 09 서버 PID는 1607064이다. 준비 2.007초, 첫 줄은 `모드: 예시(not_configured)`이다. 단계 1·4·11·18은 200이다. 상태 파일은 픽스처와 바이트가 같다. 단계 1 DOM 제목은 `단계 1/18 · 개인 일정 2건 저장`이다. 카드 접두와 감사 건수는 M1 단계 4와 같다. 단계 4 제목은 `단계 4/18 · 기밀 해제 요청: 화요일 오후`, 단계 11 제목은 `단계 11/18 · 공용 노드에 직접 커밋`이고 판정은 403 `not_gateway`이다. 장면 10의 네 주소는 200이다. 단계 8 DOM 제목은 `단계 8/18 · 비서 B가 개인 A 읽기 시도`이고 code는 `not_owner`이다. 단계 13 제목은 `단계 13/18 · 개인 일정 읽기, owner-B taint L3`, 단계 16 제목은 `단계 16/18 · 주인 B 승인 → 공용에 '화요일 오후 3시 수락'`, 단계 18 제목은 `단계 18/18 · 비서 A가 개인 B 읽기 시도`이다. 나란히 보기 DOM에 `컴퓨터 A 시점`과 `컴퓨터 B 시점`이 있다. 카드 접두는 장면 09와 같다.

장면 11과 mesh-term-3의 `cmp` stdout는 `same`이다. 다섯 번의 `verify_audit` stdout는 위 M1 JSON과 같다. 저장소 `media/explainer/scenes-v2/mesh-term-1.html`과 `mesh-term-2.html`의 바이트는 같다. 막대 문구는 `터미널 · integration/r21 (716bcf8) · 박스 루프백 재실행`이고 본문 명령은 `python -m mesh.run_demo`이다. 본문의 전체 루트는 위 JSON과 같다. `mesh-term-3.html`에는 그 루트와 `same`이 있다. `mesh-compare.html`의 태그는 `M1 실행 기록`이고 셀은 private-A `sha256:084e23a8…eff088` 같음, gateway `sha256:38b467e1…24d849` 다름, shared `sha256:b9f0cec9…c5bdd3` 다름, private-B `sha256:2e6bdeba…209ffa` 다름이다. 하단 문구는 두 실행의 `mesh-run.json` 일치, 단계 판정 18/18, 교차 연결 14개, 감사 검증 오류 0건이다. 이번 실행은 PNG를 쓰지 않았다.

저장소 밖 `/workspace/kakao-gateway/media/explainer/scenes-v2/`의 같은 이름 HTML 다섯 개와 PNG 다섯 개는 저장소 파일과 바이트가 다르다. 밖 HTML에는 gateway `91cb169e`, shared `8ac8b937`, private-B `0c749ace`가 있고, 밖 비교표는 같음만 있다.

## 순서표와 지시서가 어긋난 곳

순서표 11행의 나란히 보기 주소는 `?view=split&step=13`과 `?view=split&step=18`이다. 지시서 14행의 주소는 `step=8`, `step=13`, `step=16`, `step=18`이다. 지시서 14행은 q522가 적은 주소가 단계 13과 단계 18이라고 적는다.

순서표 11행은 장면 10의 02:51을 단계 18에, 02:59를 단계 13에 적는다. 지시서 14행이 여는 순서는 단계 8, 13, 16, 18이다. 장면 10의 구간 02:49.67–03:06.58과 16.91초는 두 문서가 같다.

순서표 66–68행은 `run_demo`, `$TAKES/m1-verify.txt`로 보내는 `verify_audit`, 채팅 서버를 차례로 실행한다. 지시서 31–37행의 09 명령에는 `verify_audit`가 없다. `run_demo`는 35행이고 서버는 36행이다. 그 두 줄의 인자와 `GATEWAY_MESH_STATE`, `web/chat/server.py`는 순서표 66행, 68행과 같다.

순서표 66행의 `run_demo`에는 `--json`이 없다. 지시서 45행, 48행, 58행은 `--dir`에 새 임시 디렉터리를 주고 `--json > /dev/null`을 붙인다.

순서표 104–105행은 이미 만든 `$TAKES/m1`을 픽스처와 대조하고 `jq -r .audit_root`로 `$TAKES/b3-mock.json`과 `$TAKES/b3-x402.json`을 출력한다. 지시서 45–49행은 `$D`와 `$D2`에서 `run_demo`를 두 번 하고 `cmp`로 `same`을 출력한다. 지시서 23행은 q522 감사 행이 B3 루트 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`도 출력한다고 적는다. 지시서 45–49행에는 그 `jq`가 없다. 루트 문자열은 순서표 27행, 54행과 지시서 23행이 같다.

순서표 27행의 기대 판정은 노드 루트 4개, 교차 연결 14건, 두 B3 루트의 일치다. 지시서 15행과 19행의 비교표 셀은 private-A 같음, gateway·shared·private-B 다름이다. 순서표 27행의 재녹화 칸은 옛 비교표가 네 노드를 모두 VM과 같다고 표시한다고 적는다.

순서표 11행의 PNG 이름은 `scenes-v2/mesh-term-1.png`, `mesh-term-2.png`, `mesh-term-3.png`이다. 순서표 27행은 `scenes-v2/mesh-compare.png`를 더한다. 지시서 5행은 기존 PNG를 `/workspace/kakao-gateway/media/explainer/scenes-v2/`에 둔다. 지시서 16–19행의 화면 파일은 `media/explainer/scenes-v2/mesh-term-1.html`, `mesh-term-2.html`, `mesh-term-3.html`, `mesh-compare.html`이다. 지시서 16행과 21행은 `mesh-term-0.png`를 2.0초 부품으로 적고, 순서표 11행과 27행에는 그 이름이 없다. 순서표 11행에는 `mesh-term-2.png`가 있고, 지시서 17행은 그 HTML이 조립 목록에 없다고 적는다.

지시서 39행은 HTML 프롬프트의 실행 파일 이름이 `python`이라고 적는다. 순서표 64행과 지시서 33행, 43행, 56행의 `PY`는 `/home/box/gate-venv-t/bin/python`이다.

지시서 29행은 장면 10이 장면 09 서버의 상태 파일을 쓴다고 한다. 순서표 11행도 같은 상태 파일로 나란히 보기를 연다. 지시서 64행은 장면 10 서버 PID를 1461870으로 적고, 68행은 새 임시 디렉터리에서 09 명령을 다시 실행하고 서버를 다시 띄웠다고 적는다.

M1 노드 루트와 레코드 9 / 30 / 7 / 7, B3 루트, 장면 09·10·11의 시각 02:15.18–02:49.67, 02:49.67–03:06.58, 03:06.58–03:24.79는 두 문서가 같다. 이번 실행의 루트도 그 값과 같다.
