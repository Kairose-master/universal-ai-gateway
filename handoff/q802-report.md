보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `media/harness-plaza/script-v3.md` | 장면 17개의 번호·시작·길이 합 3:29.00, 버튼 순서, 화면 문구, 키 값 부재. 기존 `script.md`는 없다 |
| `gateway/tests/test_recording_script_v3.py` | LIVE-P649. 장면 연속, 시간 합, 키 형태 문자열, 인용 경로, 시드 42 감사 루트 두 회. `test_live_p649_syncplaza_publish_input`은 strict xfail |
| `security/properties.md` | LIVE-P649 행만 추가. 기존 속성 문장과 시험 노드는 유지 |
| `handoff/q802-report.md` | 기준 SHA, UI 13건 실측, 재현 명령, 결함, 변이 검사 필요 여부 |

`gateway/gateway`는 범위 밖이다. 계약 모듈의 판정 값은 바꾸지 않았다. 제품 코드 diff는 없다.

## 기준

- 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `270ba1599af4b8046b885539b4837a2168cd66c2`이다. 19단계 수치는 그 커밋에서 측정했다.
- 보고서 작성 때 같은 명령의 결과는 `0fc23f7a3ca68a53e697d6a6f4378d7b7c92e092`이다. `270ba1599af4b8046b885539b4837a2168cd66c2`의 후손이다.
- 이 브랜치의 기준은 `integration/r21` `feeb4d30993de9003de691f2b5d85c64c5fa78ba`이다. `feat/r21-multihost` `f10a873`의 후손이다.
- 동결은 2026-12-09이다.
- 속성 ID는 LIVE-P649이다. 추가 속성 ID는 (속성 ID 없음)이다.
- M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험의 기대값은 바꾸지 않았다.

## 커밋

- 초안 `679c62d5d628b00278c73e237c4ca31a599b80ad`
- 대본 `a478789e8ab074c7fba596f9990b57539918f3ac`
- 시험 `b892a8943297639ed51bc0c6cf3c2eec06c5608f`
- 속성 `d154a5ee23012da59c9baea7b52d53ef55933c10`
- 보고서 본문 `5091f3a514874d9f3b8a323ed18af07b91a46bc4`. 이 줄은 그 SHA를 적는 뒤 커밋이다.

## 시드 42 자동 실행

명령은 `/home/box/gate-venv-t/bin/python -m mesh.harness_plaza --dir 빈디렉터리 --seed 42 --auto --json`이다. 디렉터리를 바꿔 두 번 실행했다.

이 브랜치(`feeb4d3` 위)의 두 실행은 같았다. `ok` true, 단계 18, 교차 연결 16, 행 53. 노드 루트 앞부분은 `gateway sha256:5a2a58010`, `shared sha256:fa06a9254`, `private-A sha256:59f50bcb1`, `private-B sha256:dff166413`, `private-C sha256:f33bd93fc`이다.

`270ba1599af4b8046b885539b4837a2168cd66c2`에서 같은 명령을 두 번 실행한 결과도 서로 같았다. `ok` true, 단계 19, 교차 연결 17, 행 55. `gateway sha256:f96a81c38`, `shared sha256:a7541534e`. 개인 노드 세 루트는 위와 같다. 단계 19의 반환은 decision `deny`, reason `not_owner`이다. 추가 거부 행은 공용 노드 `shared` seq 8 op `shared.commit` reason `not_owner`이다. 이 브랜치의 `mesh/harness_plaza.py`에는 그 단계가 없고, 화면은 `단계 18/18`에서 실행이 꺼진다. 대본 장면 10은 두 경우를 나눠 적는다.

꽂기 해시 앞 8자는 주인 A openai `146977eb`, 주인 B anthropic `10a9e388`, 주인 C mcp `92b500b1`이다. 브라우저 점검이 다른 어댑터 셋을 써도 완료 화면의 다섯 노드 루트는 같았다.

## UI 13건

확인 시각은 2026-12-04이다. 하네스 화면은 임시 루프백 포트의 `python -m web.harness.server`에서 열었고 그 서버 PID만 종료했다. 메모리 지도는 `python -m web.mesh.server --state`로 열고 그 PID만 종료했다. 채팅 카드는 `web/chat/static/verdict.js`의 `renderApprovalView`를 로컬 페이지에 붙여 찍었다.

| 번호 | 판정 | 실측 |
| --- | --- | --- |
| 1 | 해결 | 1440×810에서 18줄 중 16줄. 목록 최대 높이 502.2px, 내용 높이 592px, 보이는 높이 500px. 390×810에서 10줄, 내용 높이 1045px. 현재 줄에 `scrollIntoView`가 있다 |
| 2 | 해결 | 완료 화면에서 단계 15·17·18은 `data-status` done, `data-mark` deny, 글자 `✕ 거부`. 단계 2는 `ℹ 마침` |
| 3 | 해결 | 단계 15에 `missing_owner_signature`와 `주인 서명이 없어 거부`. 단계 17·18에 `no_write_down`과 `더 낮은 등급에는 쓸 수 없어 거부`. 다른 주인 카드는 `not_your_confirmation`과 `다른 주인의 확인 차례라 거부` |
| 4 | 해결 | 완료 화면 공용 메모리 네 장. `보드게임 관심 있음`, `산책 관심 있음`, `커피 관심 있음`, `토요일 오후 3시 모임 제안`. 라벨은 내용 요약, 올린 주인, 확인한 주인, 줄 번호 |
| 5 | 해결 | 첫 화면 노드 루트와 공용 메모리는 `기록 없음`. 본문에 `000000000`은 없다 |
| 6 | 일부 남음 | 확인 안내는 `주인 A 차례`. 단계 16 라벨은 서버 문구 `owner-A taint L3`. 채팅 카드는 `owner-A 확인 필요` |
| 7 | 해결 | 첫 안내 `주인 A 열에서 어댑터를 고르고 꽂기를 누른다.` 완료 안내 `모든 단계가 끝났으므로 감사 영역에서 체인 검증과 decision·reason 칸을 확인한다.` |
| 8 | 일부 남음 | 머리글에 전체 순번, 단계, 노드 내 순번이 있다. `reasons.js`의 STEP로 시드 42 감사 53행을 세면 단계 번호가 붙는 행은 5개(13, 15, 16, 17, 18)이고 48행은 `기록 없음`이다. 정렬은 노드 안 순번, 노드 이름, 체인 번호이다 |
| 9 | 해결 | M9 18단계 trio HTML에 `주인 A 승인`, `주인 B 승인`, `주인 C 승인`이 있고 `owner-C 승인`과 `000000000000`은 0건이다 |
| 10 | 해결 | M4 4단계 HTML에 `주인이 아니라 거부`가 있고 `주인 본인 비서만`은 0건이다 |
| 11 | 해결 | M4 4단계 HTML에 `화요일 오후 가능` 1건. 5단계 HTML에서 그 문구는 0건이다 |
| 12 | 남음 | 카드 HTML의 보이는 면은 `⏳ 확인 대기`와 `owner-A 확인 필요`. `30,000` 1건, `mock-merchant-01` 3건은 `상세` 안이다. `approval-fact big`은 0건이다. `verdict.js`의 `approvalFacts`는 amount·payee에 `big: true`를 두지만 `appendDetails`는 `big`을 쓰지 않고 접힌 상세에 넣는다 |
| 13 | 일부 남음 | `web/chat`에서 `CHAT_HOST=127.0.0.1` `CHAT_PORT=52297`로 `server.py`를 띄웠다. 기동 로그는 `모드: 예시(not_configured)`. `GET /api/live-state` 두 번 모두 HTTP 404, 본문 `{"error":"not found"}`. `app.js`의 `refreshRelayErrors`는 404면 배너를 비우고 500ms 뒤에 다시 호출한다. `shell.js`는 `#harness-tab-plaza`를 숨기고 `/plaza/` 링크를 둔다. 그 서버 작업만 종료했고 포트 52297은 비었다 |

## 아바타 광장 결함

완료 화면의 공용 메모리는 네 장이고 `.pg-count`는 `0건`, 연출 문구는 `기록 없음`이다. 이름표는 주인 A, 주인 B, 주인 C이다. 확인 대기 화면의 상태 줄에는 `⏳ 확인 대기`와 `주인 A`가 있다.

원인: `web/harness/static/harness.js`의 `syncPlaza`가 `game.update(state)`만 호출한다. `GET /plaza/api/state`의 단계는 `n`, `label`, `kind`, `status`, `confirm_by`만 가진다. `plaza_game_logic.js`의 `eventsFromState`는 그 입력에서 게시 연출을 만들지 않는다. 같은 함수에 `{state, steps, audit}`를 주면 `declassify.commit` allow에서 게시 연출이 1건 나온다. q790은 `update({state, steps, audit})`를 적는다.

재현: 이 브랜치에서 `python -m web.harness.server --port 빈포트`를 띄우고 주인 셋을 꽂은 뒤 실행과 확인으로 `단계 18/18`까지 간다. 공용 메모리 네 장과 `.pg-count`의 `0건`을 같이 본다. 그 서버 PID만 종료한다.

이 파일은 고치지 않았다. 시험 `test_live_p649_syncplaza_publish_input`은 `pytest.mark.xfail(strict=True, raises=AssertionError)`이다. 사유는 위 호출이 실행 상태만 넘긴다는 문장이다. 호출이 `{state, steps, audit}` 형태로 바뀌면 이 xfail은 XPASS가 되므로 표시를 걷어 낸다.

## 시험

`/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_recording_script_v3.py -q -n 4 -rx`의 종료 코드는 0이다. 진행 표시는 `...x.`이고 XFAIL은 `test_live_p649_syncplaza_publish_input` 한 건이다.

같은 인터프리터로 `gateway/tests/test_recording_script_v3.py`, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_properties_nodes_exist.py`, `test_properties_table_format.py`, `test_properties_test_paths.py`를 `-q -n 4 -rx`로 같이 실행한 종료 코드도 0이다.

## 전체 시험

`GATE_VENV=/home/box/gate-venv-t GATE_JOBS=4 bash scripts/ci_gate.sh --only pytest`

첫 실행은 `GATE_OUT=/tmp/q802-ci-gate`에서 FAIL이다. 요약은 1731 passed, 2 failed, 1 skipped, 0 errors, 334.52초이다. pytest 로그의 xfailed는 35건이다. 실패 둘은 `tests/test_scenario_roots_env_independence.py::test_live_p506_scenario_roots_env_independence`의 `B3-x402-sepolia-A`와 `B3-x402-sepolia-B`이다. 둘 다 `scripts.scenario_b3_copurchase --seed 42 --payment x402 --x402-version 2 --x402-network eip155:84532 --json`이 25초 제한에서 `TimeoutExpired`이고 자식 종료 코드는 -9이다. 감사 루트 불일치는 로그에 없다.

같은 노드를 직렬로 다시 실행했다. `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_scenario_roots_env_independence.py -q -k B3-x402-sepolia -p no:xdist`의 종료 코드는 0이고 진행 표시는 `....`이다.

두 번째 전체 실행은 `GATE_OUT=/tmp/q802-ci-gate-2`에서 PASS이다. pytest 로그는 1733 passed, 1 skipped, 35 xfailed, 143.02초이다. 게이트 요약은 1733 passed, 0 failed, 1 skipped, 0 errors이다. 기대값 파일과 핀은 바꾸지 않았다.

## 변이

`gateway/gateway` 변경이 없다. 변이 검사는 필요하지 않다. `ci_gate.sh`의 mutants 단계, `run_mutants.py`, `ci_mutants_sharded.py`는 실행하지 않았다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다.
