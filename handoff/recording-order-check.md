# q640 녹화 순서표 실행 대조

저장소 루트 `/workspace/kakao-gateway/wt-q640`에서 `PYTHONPATH=gateway:.`와 `/home/box/gate-venv-t/bin/python`으로 실행했다. 기록 디렉터리는 `/tmp/q640-takes`이다. 순서표의 `mktemp -d`는 이 디렉터리 아래로 두었다. 화면 서버의 문서 기본 포트는 8766, 8767, 8768이고 코드 기본값과 같다. 이번 대조의 서버는 19066, 19067, 19068, 19069, 19070에 묶었다. 응답을 확인한 뒤 그 PID만 종료했다. x402 대본은 제외했다.

시나리오 표준 오류는 비어 있다. 종료 코드는 0이다. M1 `mesh-run.json`과 `mesh/fixtures/m1-state.sample.json`의 `cmp` 종료 코드는 0이다.

## 촬영 순서

| 행 | 명령 | 기대 | 실제 출력 | 판정 |
|---|---|---|---|---|
| M1 (11행) | `mesh.run_demo --dir $TAKES/m1 --seed 42 --run-id m1`, `mesh.verify_audit`, `CHAT_PORT=19066` 채팅 서버 | 18단계, 교차 연결 14, 시크릿 0, 회의 성사. private-A `084e23a8` 9건, gateway `38b467e1` 30건, shared `b9f0cec9` 7건, private-B `2e6bdeba` 7건 | 종료 0, 표준 출력 마지막 `ok`. checks `cross_links` 14, `secret_leaks` 0, `meeting_confirmed` true, `steps_ok` true. 노드 접두사와 건수가 기대와 같다. verify `ok` true, `links` 14, 종료 0. 19066에서 `/mesh/?step=1`과 split 8·13·16·18, `/api/mesh/state`가 HTTP 200. 상태 JSON은 18단계와 같은 네 접두사. PID 2364786 종료, wait 143, 프로세스 없음 | 일치 |
| A1 (12행) | A1 촬영 순서의 등록 미리보기와, 대본이 M1 단계로 적은 판정 | 읽기 200 `allow / ok`, 직접 쓰기 403 `deny / no_write_down`, 기밀 해제 요청 202 `pending / pending_owner_approval`, 승인 뒤 커밋 200 `allow / ok` | Claude 등록 미리보기 종료 0, Codex 등록 미리보기 종료 0. M1 2행 `private.read allow ok [200]`, 3행 `memory.write deny no_write_down [403]`, 4행 `declassify.request pending pending_owner_approval [202]`, 5행 `declassify.commit allow ok [200]`, 6·7행 200 allow, 13행 200 allow, 14행 403 `no_write_down`, 15행 202, 16·17행 200 allow | 일치 |
| A2 (13행) | `mesh.scenarios.a2_decision --dir $TAKES/m3 --seed 42 --run-id m3`, 지도 서버 `--port 19067` | 단계 6·11은 200 allow. 수락 `checks.outcome` 성사, 거절 반복 불성사, `missing_side_outcome` 불성사. 단계 4·9는 403 `no_write_down` | 표준 출력 `ok`, 종료 0. 단계 12개. 4·9 `memory.write deny no_write_down [403]`, 6·11 `declassify.commit allow ok [200]`, 12 `shared.read allow ok [200]`. outcome 성사, reject outcome 불성사, `missing_side_outcome` 불성사. 19067 `/`와 `/api/state` HTTP 200, 상태 단계 12. PID 2364995 종료, wait 143 | 일치 |
| A4 (14행) | `mesh.scenarios.a4_protect --dir $TAKES/m4 --seed 42 --run-id m4`, 지도 서버 `--port 19068` | 게시 200 `allow / ok`. 기대 version 1 일반 쓰기 403 `deny / reserved_key` | 종료 0. 1행 `declassify.commit allow ok [200]`, 2행 `memory.write deny reserved_key [403]`, 마지막 `ok`. 19068 `/`와 `/api/state` HTTP 200, 상태 단계 6. PID 2365026 종료, wait 143 | 일치 |
| B4 (15행) | `mesh.scenarios.b4_care --dir $TAKES/m7 --seed 42 --run-id m7`, 지도 서버 `--port 19069` | 단계 3은 403 `no_write_down`. 단계 6·7 문구 `수요일 방문 가능`, `수령 가능`. 단계 9 `방문 일정: 수요일` 200 allow. 단계 10은 403 `not_owner` | 표준 출력 `ok`, 종료 0. 단계 10개. 3행 403 `no_write_down`, 6·7행 200 allow, `published_texts`는 세 문구와 같다. 9행 200 allow, 10행 `private.read deny not_owner [403]`. 19069 `/`와 `/api/state` HTTP 200. PID 2365059 종료, wait 143 | 일치 |
| M9-0 (16행) | `mesh.m9_nodes --dir …/m9 --check` | `nodes`에 9100, 9101, 9111, 9112, 9113, `ok` true | `{"ok": true, "run_id": "m9", "nodes": {"gateway": 9100, "private-A": 9111, "private-B": 9112, "private-C": 9113, "shared": 9101}}`, 종료 0. 종료 뒤 다섯 포트는 닫혀 있다 | 일치 |
| M9-1 (17행) | `mesh.scenarios.m9_plaza --dir $RUN --seed 42 --run-id m9 --default-ports` | 1 `private.write allow ok [200]`, 2 `declassify.request pending pending_owner_approval [202]`, 3 `declassify.commit allow ok [200]` | 같은 세 줄, 종료 0 | 일치 |
| M9-2 (18행) | M9-1과 같은 실행 | 4~9행이 1~3행과 같은 판정 | 4·7 `private.write` 200, 5·8 `declassify.request` 202, 6·9 `declassify.commit` 200 | 일치 |
| M9-3 (19행) | M9-1과 같은 실행 | 10~12 `shared.read allow ok [200]`, `profiles_seen` true | 10·11·12행이 그 판정. `checks.profiles_seen` true | 일치 |
| M9-4 (20행) | `jq .meetup` | 13 `meetup.propose allow ok [200]`, 14 `shared.read allow ok [200]`. text `토요일 오후 3시 모임 제안`, kind `meetup`, `signed_by` owner-A·B·C | 13·14행이 그 판정. meetup text·kind·`signed_by`가 기대와 같다 | 일치 |
| M9-5 (21행) | `jq .rejected` | 15 `meetup.propose deny missing_owner_signature [403]`. approvals는 owner-A·B. `rejected_text_in_shared` 0 | 15행이 그 판정. approvals `["owner-A", "owner-B"]`, `missing_owner` owner-C, `rejected_text_in_shared` 0 | 일치 |
| M9-6 (22행) | M9-1과 같은 실행 | 16 `private.read` 200, 17 `memory.write` 403 `no_write_down`, 18 `meetup.propose` 403 `no_write_down` | 16·17·18행이 그 판정 | 일치 |
| M9-7 (23행) | `jq .checks` | `private_in_*`, `secret_leaks`, `rejected_text_in_shared`가 0. `meeting_confirmed`, `chains_ok`, `steps_ok` true. 교차 연결 16. 프로필·서명 누락·쓰기 거부 플래그 true. 마지막 행 `ok` | 해당 건수는 0, 해당 플래그는 true, `cross_links` 16. 표준 출력 마지막 `ok` | 일치 |
| M9-8 (24행) | `scripts/ci_scenario_roots.py M9` | `M9 감사 루트 일치`, 종료 0. 다섯 노드 루트는 M9 표 | 표준 출력 `M9 감사 루트 일치`, 표준 오류 비어 있음, 종료 0. 시나리오 노드 루트는 M9 표와 같다 | 일치 |
| B3 터미널 (25행) | `scenario_b3_copurchase.py` mock JSON, x402 JSON과 httpx 로그, `rg`, `jq` | 승인 전 판매 서버 호출 0, 헤더 생성 0. 승인 뒤 402·헤더 생성·검증·정산 각 1, 최종 200, `payment_response`, 분담 40126 KRW | mock 종료 0, x402 종료 0, `pass` true. partial_release와 payment_pending의 `merchant_calls` 0, `headers_built` 0. x402 `payment_required` 1, `headers_built` 1, `verify` 1, `settle` 1, `status` 200, `payment_response` true, `payment_amount` 40126. 402 로그 1줄, `rg` 종료 0 | 일치 |
| B3 x402 화면 (26행) | `web/x402view/server.py --port 19070 --result $TAKES/b3-x402.json` | B3 터미널과 같은 판정. 제목 `B3 x402 모의 결제`, 배너 `모의 결제, 테스트넷 이름만 사용`, 노트 `실행 기록 재생 · mock:test`, 헤더·키 미기록 | 터미널 판정은 위 행과 같다. HTTP 200, 1857바이트. 제목, 배너, 노트, `GET /premium-data`, `HTTP 402`, `PAYMENT-SIGNATURE`, `HTTP 200`, `미기록`, `mock:test`가 본문에 있다. 화면 금액은 `40,126`. JSON 금액은 40126. PID 2365103 종료, wait 143, 프로세스 없음 | 일치 |
| 감사 루트 대조 (27행) | `mesh.verify_audit $TAKES/m1 --expect mesh/fixtures/m1-state.sample.json`, `jq -r .audit_root` 두 B3 JSON | M1 노드 루트 4개와 교차 연결 14 일치. 두 B3 루트는 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0` | verify 종료 0, `ok` true, `links` 14, 노드 4개의 루트가 M1 표와 같다. 두 `audit_root`가 기대 해시와 같다 | 일치 |

## 기준 값

| 행 | 명령 | 기대 | 실제 출력 | 판정 |
|---|---|---|---|---|
| M1 private-A (39행) | M1 `mesh.run_demo` | 9건, `sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088` | 9건, 같은 루트 | 일치 |
| M1 gateway (40행) | M1 `mesh.run_demo` | 30건, `sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849` | 30건, 같은 루트 | 일치 |
| M1 shared (41행) | M1 `mesh.run_demo` | 7건, `sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3` | 7건, 같은 루트 | 일치 |
| M1 private-B (42행) | M1 `mesh.run_demo` | 7건, `sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa` | 7건, 같은 루트 | 일치 |
| M9 private-A (48행) | M9 시나리오 | 6건, `sha256:59f50bcb15d399e6cc650b1d3331d829f2765fdcb9648c4855638e48d1d88833` | 6건, 같은 루트 | 일치 |
| M9 gateway (49행) | M9 시나리오 | 31건, `sha256:5a2a580102bad3d2cc4ebdb3f35e719f1b7afb64485aa199e5aed923ab32ab44` | 31건, 같은 루트 | 일치 |
| M9 shared (50행) | M9 시나리오 | 8건, `sha256:fa06a92549797246d5b6304cccce80c33ab11bfd221caf86f6b0f0567ef6aa95` | 8건, 같은 루트 | 일치 |
| M9 private-B (51행) | M9 시나리오 | 4건, `sha256:dff16641323e119016dfa9e368bd36e83fd1c5665daee06dd11fde8e3eb65bdb` | 4건, 같은 루트 | 일치 |
| M9 private-C (52행) | M9 시나리오 | 4건, `sha256:f33bd93fc9a3d269a04bde379fc36c4b2fdf017d7fe64872dd97f43632ad39b9` | 4건, 같은 루트 | 일치 |
| B3 루트 (54행) | mock JSON과 x402 JSON의 `audit_root` | `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0` | 두 파일 모두 같은 루트 | 일치 |
| M3 접두사 (56행 본문) | A2 결과의 노드 루트 | gateway `d3f2c495`, private-A `11658266`, private-B `f4a036ab`, shared `dd0b5f89`, reject/gateway `aa9305a1`, reject/private-A `d951ffe0`, reject/private-B `9495e882`, reject/shared `48fe08db` | 여덟 접두사가 기대와 같다 | 일치 |
| M7 접두사 (56행 본문) | B4 결과의 노드 루트 | gateway `c6609199`, private-A `079ad407`, private-B `00000000`, shared `26ef323b` | 네 접두사가 기대와 같다 | 일치 |

## 주인 2명

명령은 `mesh.scenarios.m9_plaza --dir $RUN --seed 42 --owners 2 --default-ports`이다. 종료 코드는 0이다. 결과 파일은 `mesh-run-m9-2owner.json`이다. 단계 번호는 1~6, 10, 11, 13~18이다.

| 행 | 명령 | 기대 | 실제 출력 | 판정 |
|---|---|---|---|---|
| M9-0 2명 (138행) | 위 2명 명령의 `--default-ports` | 9100, 9101, 9111, 9112 네 노드 건강 검사 통과 | topology 포트가 그 넷이다. private-C 포트는 없다. 시나리오 종료 0 | 일치 |
| M9-1 2명 (139행) | 위 2명 명령 | 1~3단계에서 주인 A가 `plaza-board-game`에 `보드게임 관심 있음` | 1 `private.write` 200, 2 `declassify.request` 202, 3 `declassify.commit` 200 | 일치 |
| M9-2 2명 (140행) | 위 2명 명령 | 4~6단계에서 주인 B가 `plaza-hiking`에 `산책 관심 있음` | 4 `private.write` 200, 5 `declassify.request` 202, 6 `declassify.commit` 200 | 일치 |
| M9-3 2명 (141행) | 위 2명 명령 | 10~11단계 프로필 두 건, `profiles_seen` true. 7~9·12단계는 건너뜀 | 10·11 `shared.read` 200, `profiles_seen` true. 출력에 7·8·9·12행이 없다 | 일치 |
| M9-4 2명 (142행) | 위 2명 명령 | 13~14단계, text `토요일 오후 3시 모임 제안`, `signed_by` owner-A·B, `meeting_confirmed` true | 13 `meetup.propose` 200, 14 `shared.read` 200. `signed_by` `["owner-A", "owner-B"]`, `meeting_confirmed` true | 일치 |
| M9-5 2명 (143행) | 위 2명 명령 | 15단계 `missing_owner` owner-B, approvals `["owner-A"]`, 403 `missing_owner_signature`, 거절 문구의 공용 게시 0 | 15행이 그 판정. `missing_owner` owner-B, approvals `["owner-A"]`, `rejected_text_in_shared` 0 | 일치 |
| M9-6 2명 (144행) | 위 2명 명령 | 16단계 200. 17~18단계 403 `no_write_down` | 16 `private.read` 200, 17 `memory.write` 403, 18 `meetup.propose` 403 | 일치 |
| M9-7 2명 (145행) | 위 2명 명령 | 교차 연결 12, `chains_ok`와 `steps_ok` true, 개인 원문과 시크릿 0. 노드 루트는 아래 표 | `cross_links` 12, 두 플래그 true, `private_in_*`와 `secret_leaks` 0. 네 루트는 2명 표와 같다 | 일치 |
| M9-8 2명 (146행) | `scripts/ci_scenario_roots.py M9-2owner` | `M9-2owner 감사 루트 일치`, 종료 0 | 표준 출력 그 한 줄, 표준 오류 비어 있음, 종료 0 | 일치 |
| 2명 private-A (150행) | 위 2명 명령 | 6건, `sha256:98a38bf42da5409c12fd8f1aeb1ba7315c77df0a9648b7e07bd6b1d10cd1e1a5` | 6건, 같은 루트 | 일치 |
| 2명 gateway (151행) | 위 2명 명령 | 25건, `sha256:0461797c5070ba33b233b2da33348397f8bc8e66c8ae83a4af69a90cc2204362` | 25건, 같은 루트 | 일치 |
| 2명 shared (152행) | 위 2명 명령 | 6건, `sha256:a5ce3fd7d1d23c099af6ec290ec3b52f4e58a86c9454af3da191eab8212359d5` | 6건, 같은 루트 | 일치 |
| 2명 private-B (153행) | 위 2명 명령 | 4건, `sha256:fe13c2265bc5e89499939614a6f6a7f6aa86950e063a7ccbc29904764d471b19` | 4건, 같은 루트 | 일치 |

## 5분 편집안

이 표의 행은 초 배정이다. 실행 명령은 없다. 본편 65+45+35+30+30+60+35는 300이다. 부록 15+10+10+5+10+5는 55이다. 숫자 예상 초 80+55+45+35+40+65+35는 355이다. 300과 55의 합은 355이다.

| 행 | 명령 | 기대 | 실제 출력 | 판정 |
|---|---|---|---|---|
| M1 편집 (114행) | 없음 | 본편 65, 부록 15 | 합계 계산의 그 두 수 | 일치 |
| A1 편집 (115행) | 없음 | 본편 45, 부록 10 | 합계 계산의 그 두 수 | 일치 |
| A2 편집 (116행) | 없음 | 본편 35, 부록 10 | 합계 계산의 그 두 수 | 일치 |
| A4 편집 (117행) | 없음 | 본편 30, 부록 5 | 합계 계산의 그 두 수 | 일치 |
| B4 편집 (118행) | 없음 | 본편 30, 부록 10 | 합계 계산의 그 두 수 | 일치 |
| B3 편집 (119행) | 없음 | 본편 60, 부록 5 | 합계 계산의 그 두 수 | 일치 |
| 감사 편집 (120행) | 없음 | 본편 35, 부록 0 | 합계 계산의 그 두 수 | 일치 |
| M9 편집 (121행) | 없음 | 본편 0, 편집 초 기록 없음 | 순서표의 그 칸 | 일치 |

## 감사 루트 스크립트

`scripts/ci_scenario_roots.py`의 런 이름에 M1은 없다. `M1`만 넘기면 표준 오류 `모르는 런 이름: M1`, 종료 코드 2이다. 존재하는 이름은 M3, M4, M7, M8, M9, M9-2owner이다.

`scripts/ci_scenario_roots.py M3 M4 M7 M8 M9 M9-2owner`의 표준 출력은 아래다. 표준 오류는 비어 있고 종료 코드는 0이다.

```
M3 감사 루트 일치
M4 감사 루트 일치
M7 감사 루트 일치
M8 감사 루트 일치
M9 감사 루트 일치
M9-2owner 감사 루트 일치
```

M9 단독 실행의 표준 출력은 `M9 감사 루트 일치`이고 종료 코드는 0이다. M9-2owner 단독 실행의 표준 출력은 `M9-2owner 감사 루트 일치`이고 종료 코드는 0이다.
