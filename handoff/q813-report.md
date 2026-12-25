보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/chat/static/app.css` | `#app`의 `--thread-max`는 1120px이다. `@media (max-width: 768px)` 안에서만 768px로 되돌린다. 769px 이상에서 말풍선·도구 호출·확인 대기 카드의 max-width는 100%다. 861px 이상에서 `#app .composer`는 `position: sticky`, `bottom: 0`이다. 스크롤 가림은 `#app .composer::before`의 `linear-gradient(to top, var(--bg), transparent)`이다. 빈 스레드는 `content: none`이다. 색 토큰 값은 그대로다. |
| `web/chat/static/cards.css` | 769px 이상 `.messages` 폭 `min(1120px, 100%)`과 카드 max-width 100%. 기본 `width: min(768px, 100%)`은 남긴다. |
| `web/chat/static/harness-composer.css` | `position: fixed`와 860px 이하 고정 규칙을 유지한다. 이 파일에는 `transparent`가 없다. 769px 이상 빈 상태 폭만 1120px이다. |
| `web/chat/static/harness-shell.css` | 861px 이상에서 접힌 사이드바 그리드가 56px 열을 유지한다. 접힌 사이드바 `display: none`은 제거했다. 상태줄 `position: fixed` 문자열은 유지한다. |
| `web/chat/static/index.html` | `#jump-latest` 문구 `맨 아래로`, 초기 `hidden`. `#open-sidebar`의 `aria-keyshortcuts`는 `Alt+\`. `#shortcut-help` 본문은 그대로다. |
| `web/chat/static/app.js` | `stickToBottom`은 `if (!followLatest)` 뒤에서 반환하고, 따라갈 때 `scrollTop = node.scrollHeight`를 쓴다. `window.addEventListener`는 함수일 때만 호출한다. |
| `web/chat/static/shell.js` | `localStorage` 키 `kg-sidebar` 값은 `collapsed` 또는 `open`이다. 넓은 화면에서 `#open-sidebar` 클릭과 Alt+Backslash가 접힘을 바꾼다. `http://`, `https://`, `fetch(`를 넣지 않았다. |
| `web/chat/tests/test_chat_wide_layout.py` | LIVE-P660. 같은 정적 파일을 두 번 읽어 폭·고정·키·버튼 문구가 같은지 본다. |
| `security/properties.md` | LIVE-P660 행만 추가했다. 기존 행의 문장과 시험 노드는 그대로다. |
| `handoff/ui-overhaul-spec.md` | 채팅 1120px 예외 한 줄. 768px 원문, 토큰, 배지 어휘는 그대로다. |
| `handoff/ux-refs/after/q813-chat-1440-dark.png` | 1440×900 다크. 세션 패널을 접고 스레드를 맨 위로 올린 화면. |
| `handoff/ux-refs/after/q813-chat-1440-light.png` | 1440×900 라이트. 같은 상태. |
| `handoff/ux-refs/after/q813-chat-390-dark.png` | 390×900 다크. |
| `handoff/ux-refs/after/q813-chat-390-light.png` | 390×900 라이트. |
| `handoff/ux-refs/after/q813-chat-1440-dark-hero.png` | 왼쪽 `open-webui-chat-toolcall.png`, 오른쪽 다크 캡처. |
| `handoff/ux-refs/after/q813-chat-1440-light-hero.png` | 왼쪽 `assistant-ui-chatgpt-clone-light.png`, 오른쪽 라이트 캡처. |
| `handoff/q813-report.md` | 기준 SHA, 실측, 시험 명령, 레퍼런스 비교, 변이 검사 필요 여부. |

`scripts/ui_spec_check.py`에는 768 기대값이 없다. 그 파일은 고치지 않았다. `web/harness`, `web/mesh`, `gateway/gateway`는 고치지 않았다. 배지 문구 `✓ 허용`, `⏳ 확인 대기`, `✕ 거부`, 주인 표기 `주인 A/B/C`, DOM id, `kg-theme`는 그대로다. 외부 URL, 외부 스크립트, 폼 제출은 넣지 않았다. 인증 판정과 서버 응답 규칙은 바꾸지 않았다.

공유 경로 `/workspace/kakao-gateway/handoff/ui-overhaul-spec.md`는 이 작업 사본의 git 밖이다. 작업 사본과 같은 채팅 예외 한 줄을 넣어 두 파일이 같다. 커밋에 들어가는 규격은 작업 사본의 `handoff/ui-overhaul-spec.md`이다.

## 기준

- 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `dba74ed9d3d694996c343c6ce6055492e0eeba97`이다. 이 브랜치의 부모이고, 변경 전 1440 실측은 그 트리에서 했다. `feat/r21-multihost` `f10a873`의 후손이다.
- 보고서 작성 때 같은 명령의 결과는 `32b47d332e84c4bc8dfc3153c3dbdb70f6c5dd31`이다.
- 브랜치 `q813-chat-wide-thread-openwebui`. 작업 사본 `/workspace/kakao-gateway/wt-q813`. push는 하지 않았다.
- 동결은 2026-12-09이다.
- 속성 ID는 LIVE-P660이다.
- M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험의 기대값은 바꾸지 않았다.
- 변이 검사는 불필요하다. `gateway/gateway` 제품 코드를 고치지 않았다. `ci_gate.sh`의 mutants 단계, `run_mutants.py`, `ci_mutants_sharded.py`, `handoff/hr/mutlock2.sh`는 실행하지 않았다.

## 커밋

- 초안 `2b377ee975a78e7c2d97e3d0913af26d23d5b32a`
- 레이아웃 `47d119384423bc4564c0fc0ba8953de7535f81d3`
- LIVE-P660 `0fa097b1c3db13b0dcc6dac50a8e9bae05e16190`
- 가림 위치와 리사이즈 가드 `13ea896d461405ff26aaf0919b3e71ec0a4499ac`
- 보고서 본문 `b92294c9936aab75475b3bc86ad6bc80318e59f0`. 이 줄은 그 SHA를 적는 뒤 커밋이다.

## 1440 실측 (변경 전)

서버는 `web/chat`에서 `CHAT_PORT=18770`로 `server.py`이다. 주소 `http://127.0.0.1:18770/?scenario=W2`. 뷰포트 1440×900. 테마는 `localStorage` 키 `kg-theme`. 세션 패널은 펼친 상태다. dark와 light의 폭은 같았다.

| 항목 | 값 |
| --- | --- |
| 스레드 열 | 840px |
| `#messages` | 768px (client 753, 왼쪽 패딩 36px, 내용 약 681px) |
| 입력창 | 768px, `position: relative` |
| 사용자 말풍선 | 428px, max-width 78% |
| 비서 말풍선 | 681px, max-width 100% |
| 도구·확인 카드 | 637px |
| 사이드바 / 세션 패널 | 260px / 340px |
| `#jump-latest` | 없음 |

화면 제목은 `W2 · 견적 조회·보증·결제·알림`이다.

## 좁은 곳 (변경 전)

1. `cards.css`의 `.messages` 너비가 `min(768px, 100%)`이다. 1440에서 스레드 열은 840px인데 메시지 상자는 768px에서 멈춘다.
2. `app.css`의 입력창과 빈 상태 너비가 `min(100%, 768px)`이다.
3. `#messages` 좌우 패딩이 `(100% - 768px) / 2`를 기준으로 내용 폭을 다시 줄인다. 실측 내용 폭은 약 681px이다.
4. 사용자 말풍선 max-width가 78%다. 도구 호출·확인 대기 카드 실측은 637px이다.
5. `.message` max-width `min(720px, 100%)`, 스트림 메시지 `80ch`, 사용자 스트림 말풍선 `70%`가 넓은 화면에서 남아 있다.
6. 861px 이상에서 입력창은 `position: relative`다. 860px 이하만 `position: fixed`다. 입력창 위 가림 그라데이션은 없다.
7. `followLatest`는 위로 올리면 따라가지 않는다. 그 상태에서 누르는 `맨 아래로` 버튼은 마크업에 없다.
8. 사이드바 접힘은 클래스만 바꾸고 `kg-sidebar`에 저장하지 않는다. `harness-shell.css`는 861px 이상에서 접힌 사이드바를 `display: none`으로 숨긴다.

## 1440 실측 (변경 후)

같은 서버, 같은 W2, 1440×900. 캡처는 세션 패널을 접고 `#messages.scrollTop`을 0으로 둔 상태다. dark와 light의 폭은 같았다. 아래 수는 다크 측정이다.

| 항목 | 세션 패널 펼침 | 세션 패널 접힘 |
| --- | --- | --- |
| `--thread-max` | 1120px | 1120px |
| 스레드 열 | 840px | 1180px |
| `#messages` | 840px (client 825) | 1120px (client 1105) |
| 입력창 | 840px, `sticky`, bottom 876 | 1120px, `sticky`, bottom 876 |
| 사용자 말풍선 | 428px, max-width 100% | 428px, max-width 100% |
| 비서 말풍선 | 777px, max-width 100% | 1045px, max-width 100% |
| 도구 카드 `stream-tool` | 733px, max-width 100% | 1001px, max-width 100% |
| 사이드바 | 260px, 키 `open` | 260px, 키 `open` |
| `#jump-latest` | 보임, 문구 `맨 아래로` | 스크롤 0에서 보임. 클릭 후 `scrollTop` 3852, `hidden` |

사용자 말풍선 428px는 짧은 문장의 내용 폭이다. max-width 계산값은 100%다. 뷰포트 높이 900에서 상태줄 24px를 뺀 스레드 하단은 876px이고, 입력창 bottom이 876px이다. `::before`의 `backgroundImage`는 `linear-gradient(to top, rgb(13, 15, 18), rgba(0, 0, 0, 0))`이다. 라이트는 `rgb(255, 255, 255)`로 시작한다. `.thread`에 `is-empty`를 넣으면 `content`가 `none`이고, 클래스를 빼면 `""`로 돌아온다.

사이드바는 패널을 연 1440에서 측정했다.

| 조작 | 사이드바 | `#messages` | `kg-sidebar` |
| --- | --- | --- | --- |
| 펼친 상태 | 260px | 840px | `open` |
| `#open-sidebar` 클릭 | 56px | 1044px | `collapsed` |
| Alt+Backslash | 260px | 840px | `open` |
| `collapsed`를 저장하고 다시 읽기 | 56px | 1044px | `collapsed` |

버튼 문구는 접히면 `사이드바 펼치기`, 펼치면 `사이드바 접기`이다.

| 뷰포트 | `--thread-max` | `#messages` | 입력창 position | 사용자 max-width |
| --- | --- | --- | --- | --- |
| 390 | 768px | 390px | fixed | 78% |
| 768 | 768px | 768px | fixed | 78% |
| 769 | 1120px | 769px | fixed | 100% |
| 860 | 1120px | 548px | fixed, 폭 860px | 100% |
| 861 | 1120px | 549px | sticky, 폭 549px | 100% |

390과 768은 기존 반응형이다. 860px 이하의 `position: fixed`는 유지된다. 861px부터 sticky다. 768과 860 행은 앞에서 사이드바를 접어 둔 뒤라 사이드바 폭이 56px이다. 390 캡처는 키를 `open`으로 두고 다시 열었고, 사이드바는 화면 밖(`left` -286)이다.

## 레퍼런스 비교

캡처 높이는 1440×900이다. 규격 §5의 가로 1440과 390을 파일 이름에 남겼다. 나란히 비교는 `scripts/ui_compare.py`로 만들었고, 왼쪽이 레퍼런스다.

| 레퍼런스 | 같은 점 | 다른 점 |
| --- | --- | --- |
| `chatgpt/open-webui-chat-toolcall.png` | 왼쪽 세로 탐색, 가운데 스레드, 스레드 하단 입력창, 도구 이름이 스레드 안에 있다. 배경은 어둡다. | 레퍼런스 오른쪽에는 Files·Browser 패널이 있다. 우리 1440 캡처는 세션 패널을 접어 `#messages` 1120px를 보이게 했다. 우리 입력창 폭은 스레드 최대 폭이다. 우리 화면에는 `맨 아래로`, `✓ 허용`, 하단 상태줄이 있다. |
| `chatgpt/open-webui-right-panel.png` | 왼쪽 탐색을 유지한 채 본문이 넓다. | 레퍼런스 본문은 매출 대시보드이다. 우리 본문은 W2 대화와 도구 카드이다. |
| `chatgpt/assistant-ui-chatgpt-clone-light.png` | 라이트 배경, 가운데 정렬, 둥근 입력창. | 레퍼런스는 환영 문구와 빈 입력이다. 우리 라이트 캡처는 W2 대화, 260px 사이드바, 도구 카드, 상태줄이 있다. |
| `omp/omp-tui-run.png` | 어두운 바탕, 도구 출력 프레임, 하단 상태 줄. | 레퍼런스는 터미널이다. 우리 화면은 브라우저 채팅이고 도구 출력은 `gw.plan.load` 카드와 `✓ 허용` 배지다. |

## 시험

명령은 작업 사본에서 `/home/box/gate-venv-t/bin/python`으로 실행했다.

| 명령 | 결과 |
| --- | --- |
| `-m pytest web/chat gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_properties_table_format.py gateway/tests/test_properties_nodes_exist.py gateway/tests/test_properties_test_paths.py -q -n 4` | 종료 코드 0. 점 259개. |
| `-m pytest web/chat --co -q` | 139개 수집. |
| `scripts/ui_spec_check.py --screen chat` | 종료 코드 0. FAIL 행 없음. |
| `scripts/ui_xss_lint.py` | 종료 코드 0. FAIL 행 없음. 새 코드의 판정 행은 없다. |

레이아웃 직후의 같은 pytest는 6건이 실패했다. `test_live_p640_colors`는 `harness-composer.css`의 `transparent`를 색으로 집었다. `test_conversation_list.py`와 `test_live_p583_panel_markup`는 `window.addEventListener`가 없는 노드 스텁에서 `app.js`를 실행하다 멈췄다. `13ea896d461405ff26aaf0919b3e71ec0a4499ac`에서 가림을 `app.css`로 옮기고, `addEventListener`가 함수일 때만 구독하게 바꿨다. 시험의 기대 문장은 바꾸지 않았다. 그 뒤 위 표의 pytest는 종료 코드 0이다.

`web/chat/tests/test_chat_wide_layout.py::test_live_p660_wide_thread_and_docked_composer`는 그 259개에 포함된다. 같은 파일 두 번 읽기의 폭 목록이 같다.
