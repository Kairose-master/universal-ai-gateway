보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `web/harness/static/plaza_game.js` | `present`의 첫 그리기. `state.done === true`이고 `seen`이 비어 있고 `freeze`가 없고 `data-plaza-demo`가 없을 때 큐를 동기 소진해 마지막 프레임을 둔다. 말풍선 위치 계산, `#plaza-game`, `window.PlazaGame = { mount, update }`는 그대로다 |
| `web/harness/tests/test_plaza_done_first_paint.py` | 완료 후 새 문서와 새로고침의 단계 문구가 19단계뿐인지, 시드 42 감사 루트가 두 실행에서 같은지. 문서 첫 줄의 속성 ID는 (속성 ID 없음) |
| `security/properties.md` | LIVE-P741 정의. 시험 경로는 위 파일의 두 함수 |
| `handoff/ux-refs/after/q896-done-refresh-1440x900-dark.png` | 1440×900 다크. 완료 후 새로고침의 정착 화면 |
| `handoff/ux-refs/after/q896-done-refresh-1440x900-light.png` | 1440×900 라이트. 완료 후 새로고침의 정착 화면 |
| `handoff/ux-refs/after/q896-done-1440-dark.png` | 2904×900. 왼쪽 `open-webui-chat-toolcall.png`를 1440×900 안에 맞춘 그림, 간격 24px, 오른쪽은 완료 후 다크 |
| `handoff/ux-refs/after/q896-done-1440-light.png` | 2904×900. 왼쪽 `assistant-ui-chatgpt-clone-light.png`, 오른쪽은 완료 후 라이트 |
| `handoff/ux-refs/after/q896-mid-refresh-1440x900-dark.png` | 1440×900 다크. 9단계 확인 대기 새로고침이 9단계에 정착한 화면 |
| `handoff/ux-refs/after/q896-mid-refresh-1440x900-light.png` | 1440×900 라이트. 같은 정착 화면 |
| `handoff/ux-refs/after/q896-mid-1440-dark.png` | 2904×900. 같은 다크 레퍼런스와 9단계 정착 화면 |
| `handoff/ux-refs/after/q896-mid-1440-light.png` | 2904×900. 같은 라이트 레퍼런스와 9단계 정착 화면 |
| `handoff/q896-report.md` | 기준 SHA, 수정 전후 시각, 검사 결과 |

감사자가 볼 지점: 끝난 실행의 첫 그리기만 마지막 프레임으로 건너뛴다. `done`이 거짓이면 기존처럼 1단계부터 연출한다. `?freeze=N`과 `data-plaza-demo`와, 같은 문서에서 `seen`이 이미 찬 진행 중 연출은 그대로다. `plaza_game.css`, `plaza_layout.css`, `harness.js`, 말풍선 좌표, DOM id, data 속성, 판정 배지 `✓ 허용`, `⏳ 확인 대기`, `✕ 거부`, 주인 표기 주인 A/B/C는 바꾸지 않았다. 기존 시험 기대값은 바꾸지 않았다. M1 18단계 감사 루트와 공식 S1~S3 핀은 유지했다. `gateway/gateway`는 그대로라 변이 검사는 필요하지 않다.

## 목표

시드 42로 19단계가 끝난 실행을 새 탭이나 새로고침으로 열면 광장 카드가 서버 상태의 마지막 단계를 연출 없이 그린다. 실행 중 연출 순서와 속도, 말풍선 규칙(q865·q870), 지도 비율, 상태 줄은 유지한다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `ab1beb440f62c73d4463ab5a687bff594134d3a8`이다. 이 커밋은 `feat/r21-multihost` 팁이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. `d7845102060a607eadd3eacadd65936f7f1bca46`도 그 조상이다. 동결일은 2026-12-09이다.

로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이다. 이 커밋은 `feat/r21-multihost` 팁의 조상이다. `plaza_layout.css`와 q865·q870 말풍선 규칙은 그 조상에 없다. 작업 사본 `/workspace/kakao-gateway/wt-q896`의 브랜치 `q896-plaza-no-replay-after-done`는 `ab1beb440f62c73d4463ab5a687bff594134d3a8`에서 분기했다.

속성 ID는 (속성 ID 없음)이다. 정의는 `security/properties.md`의 LIVE-P741이다.

## 수정 전 측정

시드 42. 주인 A·B·C 어댑터는 anthropic. 뷰포트는 1440×900. 연출 속도 선택값은 `normal`이고 화면 문구는 보통이다. `prefers-reduced-motion`은 지정하지 않았다. 서버를 19단계까지 진행한 뒤 새 문서와 새로고침을 재었다. 이어서 실행을 9단계 `waiting_confirm`, `confirm_by` owner-C까지 두고 새로고침을 재었다.

완료 서버 상태는 `done` true, `next` null, 시드 42, 단계 19, 대기 없음, 상태 수 `done` 19이다. 9단계 대기 서버 상태는 `done` false, `next` 9, 시드 42, 대기 `[[9, owner-C]]`, 상태 수 `done` 8, `waiting_confirm` 1, `blocked` 10이다.

논리 연출은 사건 20개, 틱 573개이다. 보통 틱 간격은 100ms이다.

| 단계 | 종류 | 이유 | 요약 | 주인 | 틱 시작 | 틱 끝 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | message | ok | 개인 기록으로 남겨둘게요 | owner-A | 0 | 21 |
| 2 | proposal | pending_owner_approval | 주인 확인을 기다림 | owner-A | 21 | 42 |
| 3 | publish | ok | 내 관심사를 공용에 올릴게요 | owner-A | 42 | 80 |
| 4 | message | ok | 개인 기록으로 남겨둘게요 | owner-B | 80 | 101 |
| 5 | proposal | pending_owner_approval | 주인 확인을 기다림 | owner-B | 101 | 122 |
| 6 | publish | ok | 내 관심사를 공용에 올릴게요 | owner-B | 122 | 160 |
| 7 | message | ok | 개인 기록으로 남겨둘게요 | owner-C | 160 | 181 |
| 8 | proposal | pending_owner_approval | 주인 확인을 기다림 | owner-C | 181 | 202 |
| 9 | publish | ok | 내 관심사를 공용에 올릴게요 | owner-C | 202 | 240 |
| 10 | read | ok | 공용 게시판을 살펴봐요 | owner-A | 240 | 278 |
| 11 | read | ok | 공용 게시판을 살펴봐요 | owner-B | 278 | 316 |
| 12 | read | ok | 공용 게시판을 살펴봐요 | owner-C | 316 | 354 |
| 13 | proposal | ok | 함께 만날 시간을 제안할게요 | owner-A | 354 | 392 |
| 13 | publish | ok | 모임 제안을 공용에 올릴게요 | owner-A | 392 | 430 |
| 14 | read | ok | 공용 게시판을 살펴봐요 | owner-C | 430 | 468 |
| 15 | deny | missing_owner_signature | 주인 서명이 없어 거부 | owner-A | 468 | 489 |
| 16 | read | ok | 개인 기록을 살펴봐요 | owner-A | 489 | 510 |
| 17 | deny | no_write_down | 더 낮은 등급에는 쓸 수 없어 거부 | owner-A | 510 | 531 |
| 18 | deny | no_write_down | 더 낮은 등급에는 쓸 수 없어 거부 | owner-A | 531 | 552 |
| 19 | deny | not_owner | 주인이 아니라 거부 | owner-B | 552 | 573 |

아래 시각은 `performance.now()` 기준이고 단계 문구가 그 값으로 바뀐 첫 표본이다. 2단계 배지는 `ℹ`이고 사건 문구는 `주인 확인을 기다림`이다. 9단계 확인 대기의 카드 배지는 `⏳ 확인 대기`이다. 대기 줄 `⏳ 확인 대기 주인 C`는 9단계 대기 새로고침의 1단계부터 보인다. 완료 실행의 대기 줄은 비어 있다.

| 단계 | 배지 | 사건 | 건수 | 새 문서 ms | 새로고침 ms | 9단계 대기 ms |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | ✓ 허용 | 개인 기록으로 남겨둘게요 | 0건 | 440 | 371 | 118 |
| 2 | ℹ | 주인 확인을 기다림 | 0건 | 2540 | 2468 | 2163 |
| 3 | ✓ 허용 | 내 관심사를 공용에 올릴게요 | 0건 | 4640 | 4568 | 4263 |
| 4 | ✓ 허용 | 개인 기록으로 남겨둘게요 | 1건 | 8444 | 8372 | 8066 |
| 5 | ℹ | 주인 확인을 기다림 | 1건 | 10540 | 10468 | 10163 |
| 6 | ✓ 허용 | 내 관심사를 공용에 올릴게요 | 1건 | 12639 | 12568 | 12263 |
| 7 | ✓ 허용 | 개인 기록으로 남겨둘게요 | 2건 | 16444 | 16372 | 16066 |
| 8 | ℹ | 주인 확인을 기다림 | 2건 | 18540 | 18468 | 18163 |
| 9 | ✓ 허용 / ⏳ 확인 대기 | 내 관심사를 공용에 올릴게요 / 주인 확인을 기다림 | 2건 | 20639 | 20568 | 20263 |
| 10 | ✓ 허용 | 공용 게시판을 살펴봐요 | 3건 | 24439 | 24368 |  |
| 11 | ✓ 허용 | 공용 게시판을 살펴봐요 | 3건 | 28239 | 28168 |  |
| 12 | ✓ 허용 | 공용 게시판을 살펴봐요 | 3건 | 32039 | 31968 |  |
| 13 | ✓ 허용 | 함께 만날 시간을 제안할게요 | 3건 | 35839 | 35768 |  |
| 14 | ✓ 허용 | 공용 게시판을 살펴봐요 | 4건 | 43439 | 43368 |  |
| 15 | ✕ 거부 | 주인 서명이 없어 거부 | 4건 | 47259 | 47173 |  |
| 16 | ✓ 허용 | 개인 기록을 살펴봐요 | 4건 | 49340 | 49268 |  |
| 17 | ✕ 거부 | 더 낮은 등급에는 쓸 수 없어 거부 | 4건 | 51445 | 51372 |  |
| 18 | ✕ 거부 | 더 낮은 등급에는 쓸 수 없어 거부 | 4건 | 53546 | 53472 |  |
| 19 | ✕ 거부 | 주인이 아니라 거부 | 4건 | 55646 | 55573 |  |

9단계 열의 배지와 사건은 확인 대기 값이다. 완료 열의 9단계는 게시 값이다. 13단계 둘째 사건 `모임 제안을 공용에 올릴게요`는 새 문서 39639ms, 새로고침 39568ms에 시작하고 건수는 아직 3건이다. 그 말풍선이 숨는 시각에 건수가 4건이 된다. 새 문서는 42539ms, 새로고침은 42468ms이다.

말풍선이 숨고 화면이 그 단계에서 머무는 첫 시각은 완료 새 문서 57639ms, 완료 새로고침 57568ms, 9단계 대기 22263ms이다. 배지·사건·건수는 위 표의 마지막 행과 같다. 완료의 말풍선은 숨김이고 건수는 4건이다. 9단계 대기의 말풍선은 숨김이고 건수는 2건이며 대기 줄은 `⏳ 확인 대기 주인 C`이다.

## 수정

`present`는 끝난 실행의 첫 호출에서 큐가 비거나 가드 100000에 닿을 때까지 `frame`을 동기 호출한다. 브라우저는 그 루프가 끝난 뒤의 프레임을 그린다. 게시 비행이 끝나는 틱을 포함하므로 게시판 건수는 4건이다. 실행 중(`done` 거짓), `freeze`, `data-plaza-demo`, 이미 `seen`이 있는 진행 중 갱신은 이전 분기 그대로다.

## 수정 후 측정

같은 시드 42, anthropic, 1440×900, 속도 보통이다. 화면 파일은 `prefers-reduced-motion: reduce`이다. 틱 간격은 그대로이고 reduce는 걷기 보간과 깜빡임을 건너뛴다. 속도 기록은 선택 옵션의 보이는 문구 `보통`이다.

완료 새 문서의 기록은 104ms 빈 화면, 261ms `기록 없음`·배지 `ℹ`·말풍선 숨김·0건, 1915ms `19단계`·`✕ 거부`·`주인이 아니라 거부`·말풍선 숨김·대기 없음·4건이다. 단계 문구는 19단계뿐이다.

완료 새로고침의 기록은 41ms 빈 화면, 133ms `기록 없음`, 1720ms에 같은 19단계 정착 화면이다. 1단계와 2단계는 기록에 없다.

9단계 확인 대기 새로고침은 1단계 150ms부터 다시 연출한다. 2단계는 2187ms, 배지 `ℹ`, 사건 `주인 확인을 기다림`, 말풍선 보임, 대기 줄 `⏳ 확인 대기 주인 C`, 0건이다. 9단계 정착의 말풍선 보임은 20287ms, 숨김은 22287ms이다. 숨김 때 배지는 `⏳ 확인 대기`, 사건은 `주인 확인을 기다림`, 건수는 2건이다. 수정 전 9단계 대기와 단계 순서가 같다.

완료 화면의 지도 상자는 132.984375×149.609375이다. 가로/세로는 360:405와 0.002px 이내이다. 카드는 380×324이다. 뷰포트는 1440×900이다. 진행 문구는 `19단계`, 배지는 `✕ 거부`, 사건은 `주인이 아니라 거부`, 건수는 `4건`이다.

## 화면

1440 비교 그림은 2904×900이다. 간격은 24px이다. 다크 간격 색은 rgb(14, 17, 22), 라이트 간격 색은 rgb(247, 247, 248)이다. 다크 왼쪽은 `handoff/ux-refs/chatgpt/open-webui-chat-toolcall.png`를 1440×900 안에 비율을 유지해 두었다. 라이트 왼쪽은 `handoff/ux-refs/chatgpt/assistant-ui-chatgpt-clone-light.png`이다. 9단계 화면은 연출이 9단계에 정착한 뒤 찍었다. 그 연출의 시간 순서는 위 수정 후 측정에 있다.

작업 전에 `omp-tui-run.png`, `readme-hero.png`, `readme-advisor-poster.png`, `open-webui-chat-toolcall.png`, `open-webui-right-panel.png`, `assistant-ui-chatgpt-clone-light.png`를 열었다. UI 작업 전에 `/home/box/.claude/skills/ui-ux-pro-max/SKILL.md`를 읽었다. 적용한 규칙은 본문 대비 4.5:1, 움직임 줄이기, 가로 스크롤 없음, 다크와 라이트, 1440 폭이다. 기존 색 토큰과 글꼴은 유지했다.

## 검사 결과

| 항목 | 결과 |
| --- | --- |
| `web/harness/tests/test_plaza_done_first_paint.py::test_live_p741_done_refresh_starts_at_last_step` | 1 passed in 8.13s. `-n 2` |
| `web/harness/tests/test_plaza_done_first_paint.py::test_live_p741_same_seed_audit_root` | 1 passed in 8.30s. `-n 2`. 루트 키는 gateway, private-A, private-B, private-C, shared |
| `scripts/ui_spec_check.py` | 종료 코드 0. 출력 `SPEC:0`. 채팅·하네스·메시 각 28항목, PASS 84 |
| `scripts/ui_xss_lint.py` | 종료 코드 0. 출력 `XSS:0`. ALLOW 15, FAIL 0 |
| `gateway/tests/test_docs_property_ids_defined.py`와 `test_design_docs_property_refs.py` | 종료 코드 0. `-n 2`. 진행 점 117개 |
| `web/harness/tests/test_plaza_game.py` `test_plaza_game_polish.py` `test_plaza_game_live_bubbles.py` `test_plaza_game_two_owners.py` | 13 passed, 1 xfailed in 22.32s. `-n 2`. xfail은 기존 `test_live_p650_step_19_public_actor` |
| `web/harness/tests/test_plaza_live_avatar_bubbles.py` | 2 passed in 8.57s. `-n 1`. LIVE-P711 |
| `web/harness/tests/test_plaza_c_wait_bubble.py` | 2 passed in 18.51s. `-n 1`. LIVE-P716 |
| `gateway/tests/test_plaza_ui_e2e.py` | 종료 코드 0. `-n 1`. 진행 점 4개. LIVE-P669 |

해석기는 `/home/box/gate-venv-t/bin/python`이다. 작업 디렉터리는 `/workspace/kakao-gateway/wt-q896`이다. 기존 시험 기대값은 바꾸지 않았다. M1 18단계 감사 루트와 공식 S1~S3 핀의 기대값은 바꾸지 않았다.

변이 검사는 필요하지 않다. `gateway/gateway` 제품 코드를 바꾸지 않았다. `handoff/hr/mutlock2.sh`, `scripts/ci_gate.sh`, `scripts/final4.sh`는 실행하지 않았다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `37e651ce5c58270ea4668b055f7120c5a0992fb8` | 보고서 초안 |
| `06604af88b36e2232775b128822002c674c9f761` | 끝난 실행의 첫 그리기 |
| `82dbded3fe343ca217283dfd274046baaa088424` | LIVE-P741 정의와 시험 |
| `96e9f22ae373b27bb672743e28609b2b377f62f4` | 1440 화면 |
| `384c3372e70b154f08c8b11a469c231bbfb3f51f` | 측정과 검사 결과를 적은 보고서 |

보고서 본문 커밋은 `384c3372e70b154f08c8b11a469c231bbfb3f51f`이다.
