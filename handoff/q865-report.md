보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `web/harness/static/plaza_layout.css` | `#live-banner`는 `flex: 0 0 auto`. `.pg-detail`은 `flex: 0 0 auto`. `.pg-map`은 `aspect-ratio: 360 / 405`. `grid-column: 2`, `min-width: 800px`, 제목 sticky는 유지 |
| `web/harness/static/plaza_game.css` | 첫 두 줄은 `@import url("avatars.css");`와 `.pg-card {`. 말풍선 `rect`에 `scaleY(0.9565)` |
| `web/harness/tests/test_plaza_live_avatar_bubbles.py` | 화면 횟수와 `live_ai_attempts.count` 비교, 상자·viewBox, 시드 42 감사 루트 두 번 |
| `security/properties.md` | `LIVE-P711` 행. 열 3개. 시험 경로 두 개 |
| `handoff/ux-refs/after/q865-plaza-1440-dark.png` | 1440×900 높이. 왼쪽 `open-webui-chat-toolcall.png`, 오른쪽 광장 |
| `handoff/ux-refs/after/q865-plaza-1440-light.png` | 1440×900 높이. 왼쪽 `assistant-ui-chatgpt-clone-light.png`, 오른쪽 광장 |
| `handoff/ux-refs/after/q865-plaza-1920-dark.png` | 1920×1080 다크 전체 |
| `handoff/ux-refs/after/q865-plaza-1920-light.png` | 1920×1080 라이트 전체 |
| `handoff/q865-report.md` | 측정, 좌표, 시험, 커밋 SHA |

감사자가 볼 지점: DOM id, data 속성, 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), `#plaza-game`, `window.PlazaGame`는 바꾸지 않았다. `avatars.css`와 q859의 열 배치를 되돌리지 않았다. `media/harness-plaza/script-v4.md`와 `handoff/ht-demo-video-kit.md`는 횟수를 1회로 고정한 문장이 없어 수정하지 않았다. `gateway/gateway`는 그대로라 변이 검사는 필요하지 않다. M1 18단계 감사 루트와 공식 S1~S3 핀은 건드리지 않았다.

## 목표

시드 42 실제 AI 짧은 실행에서 광장 카드의 아바타와 말풍선이 1440×900과 1920×1080 뷰포트 안에 온전히 보이게 한다. 말풍선과 카드 아래 줄의 시도 횟수 `실제 AI · N회`는 그 실행의 횟수와 같게 한다. q856 아바타 토큰과 q859 광장 뷰포트 규칙은 유지한다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `d8b7c796691dd12cb8681077db571b0e953e63e8`이다. 이 커밋은 `feat/r21-multihost` 팁이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. q856 `d059c756`, q859 `8b8859ab`, q864 병합 `fc328a41`이 이 팁의 조상이다. 동결일은 2026-12-09이다.

로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이고 `origin/integration/r21`은 `986bdd8f37527c54197c475876c04da151aee494`이다. 둘 다 q856·q859를 포함하지 않는다. 작업 사본 `/workspace/kakao-gateway/wt-q865`의 브랜치 `q865-plaza-live-avatar-bubbles`는 `feat/r21-multihost` `d8b7c796691dd12cb8681077db571b0e953e63e8`에서 분기했다.

## 측정

읽은 파일은 `handoff/q846-report.md`, `scripts/plaza_record.py`, `web/harness/static/plaza_game.css`, `avatars.css`, `plaza_layout.css`, `plaza_game.js`이다. q846 기준 녹화는 live 1~3단계에서 지도 경계 밖으로 아바타와 말풍선이 나갔다. 그 뒤 녹화기는 프레임 경계를 검사한다. q856 아바타 토큰과 q859 뷰포트 규칙은 이 팁에 그대로 있다.

시드 42 가짜 서버, 모델 `plaza-q865`, 재시도 배율 0, 실제 AI, 주인 A openai · B anthropic · C mcp로 1단계를 열었다. 수정 전 스크롤 0의 1440×900, 1920×1080, 1440×810, 다크·라이트에서 아바타 세 개, 말풍선, `실제 AI · 1회` 줄의 `getBoundingClientRect`는 카드와 뷰포트 안에 있었다. 1단계 `live_ai_attempts.count`는 1이고 화면 문구도 `실제 AI · 1회`였다. 3단계는 대기 사건이라 제안 줄이 숨는다.

수정 전 1440×900 지도는 378×289.2였다. viewBox `0 0 360 405`의 맞춤 배율은 약 0.714이고 가로는 레터박스다. 주인 C 이름표 바닥은 사용자 좌표 397로 viewBox 405 안이다. 1440×810 지도는 378×199.2, 배율 약 0.49, 말풍선 화면 높이는 25.8px였다. 말풍선 `rect`는 `y=-23` `height=46`이라 바닥이 사용자 좌표 23이고, 꼬리 `path`는 `y=22`에서 `y=30`이다. `path`가 `rect`보다 먼저 그려져 꼬리 시작이 상자에 가린다. `.pg-card`는 `overflow: hidden`이다. `.pg-detail` 최소 높이는 94px이고 기본 flex 축소가 켜져 있다. 1440×810 상세 높이는 약 95px였다. `#live-banner`의 `flex: 1 1 100%`는 1440×900에서 `#harness` scrollHeight를 2018, clientHeight를 791로 만들었다. 스크롤 0에서 카드 바닥은 771로 뷰포트 900 안이었다.

`scripts/plaza_record.py` live 1~3, 1440×960, `prefers-reduced-motion: reduce`에서 세 프레임의 `assert_frame`이 통과했다. 배너는 모델 줄이 붙어 높이 약 232px였고 광장 카드는 뷰포트 안에 남았다.

`media/harness-plaza/script-v4.md`와 `handoff/ht-demo-video-kit.md`에는 시도 횟수를 1회로 고정한 문장이 없다.

## 수정

`plaza_layout.css`에서 `#live-banner`와 `.pg-detail`을 `flex: 0 0 auto`로 두어 횟수 줄이 카드 높이 안에서 줄어들지 않게 했다. `.pg-map`은 `flex: 1 1 0`, `aspect-ratio: 360 / 405`, `max-height: 100%`, `align-self: center`이다. `plaza_game.css`의 말풍선 `rect`는 `transform-box: fill-box`, `transform-origin: top center`, `scaleY(0.9565)`이다. 사용자 좌표에서 상자 바닥은 197, 꼬리 시작은 198이다.

## 수정 후 좌표

시드 42, 가짜 서버, 실제 AI, 1단계, 스크롤 0. API `live_ai_attempts.count`는 1이다. 말풍선은 `실제 AI · 1회`, `제안 일치`. 카드 아래 줄은 `실제 AI · 1회 · 제안 일치`. 다크와 라이트의 상자 좌표는 같다.

| 뷰포트 | 카드 | 지도 | 꼬리 사용자 좌표 | 주인 C 사용자 좌표 |
| --- | --- | --- | --- | --- |
| 1440×900 | 975,307.6–1355,771.2 (380×463.6) | 1042.2,387–1287.8,663.2 (245.5×276.2) | path 65,198–79,206. rect 바닥 197 | 144,332–216,397 |
| 1920×1080 | 1215,307.6–1595,951.2 (380×643.6) | 1216,387–1594,843.2 (378×456.2) | path 65,198–79,206. rect 바닥 197 | 144,332–216,397 |

1440×900 지도 비율은 360:405와 같다. 1920×1080 지도 상자는 남은 세로가 더 길어 378×456.2이고, viewBox 내용은 그 안에 맞는다. 아바타 사용자 좌표는 A 36,187.75–108,289, B 252,224–324,289, C 144,332–216,397이다. 세 아바타, 말풍선, 횟수 줄은 카드와 뷰포트 안에 있고 viewBox `0 0 360 405` 안에 있다. 말풍선 글자 사용자 좌표는 1440에서 81.87,157.23–162.13,196.43으로 rect 안이다.

## 스크린샷

1440 비교 그림은 높이 900이다. 다크 왼쪽은 `handoff/ux-refs/chatgpt/open-webui-chat-toolcall.png`, 라이트 왼쪽은 `handoff/ux-refs/chatgpt/assistant-ui-chatgpt-clone-light.png`이다. 1920 파일은 전체 화면이다. 작업 전에 `omp-tui-run.png`, `readme-hero.png`, `readme-advisor-poster.png`, `open-webui-chat-toolcall.png`, `open-webui-right-panel.png`, `assistant-ui-chatgpt-clone-light.png`를 열었다. UI 작업 전에 `/home/box/.claude/skills/ui-ux-pro-max/SKILL.md`를 읽었다. 기존 색 토큰과 글꼴은 유지했다.

## 시험

`/home/box/gate-venv-t/bin/python -m pytest <대상> -q -n 2`로 한 번에 한 묶음씩 실행했다.

| 대상 | 결과 |
| --- | --- |
| `web/harness/tests/test_plaza_live_avatar_bubbles.py::test_live_p711_boxes` | 1 passed |
| `web/harness/tests/test_plaza_live_avatar_bubbles.py::test_live_p711_same_seed_audit_root` | 1 passed |
| `web/harness/tests/test_plaza_viewport.py` | 2 passed |
| `web/harness/tests/test_plaza_game_live_bubbles.py` | 3 passed |
| `gateway/tests/test_properties_table_format.py` `test_properties_test_paths.py` `test_properties_nodes_exist.py` `test_docs_property_ids_defined.py` `test_design_docs_property_refs.py` `web/harness/tests/test_plaza_avatar_style.py` `gateway/tests/test_plaza_record.py::test_live_p692_capture_bounds` | 종료 코드 0 |
| `scripts/ui_spec_check.py --screen harness` | PASS |
| `scripts/ui_xss_lint.py` | 종료 코드 0 |

기존 시험의 기대값은 바꾸지 않았다. `gateway/gateway` 제품 코드는 바꾸지 않아 변이 검사는 필요하지 않다. `scripts/ci_gate.sh`와 `handoff/hr/mutlock2.sh`는 실행하지 않았다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `48541665f9d573ce77c323b35fd785ad0d6a423c` | 보고서 초안 |
| `7182268ae6ce5c7fa1e3685eca95269b83d79a85` | 측정 |
| `3bd3f65d16898c3258de0ed3f698a3fd74f05371` | 지도 비율과 말풍선 꼬리 |
| `3d146412859e5a45e96cf73b9144914485164a13` | LIVE-P711과 시험 |
| `d86ba24a8ea925e0840bf8fdd8cadf41209b6436` | 스크린샷 |
| `41230f4d4ea3eb64ac629b54ce99bd460ef33688` | 좌표와 시험 결과를 적은 보고서 |
