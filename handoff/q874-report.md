보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `web/harness/static/plaza_layout.css` | `#plaza-game .pg-map`은 `flex: 0 1 auto`, `aspect-ratio: 360 / 405`, `margin-bottom: auto`. 남는 세로를 flex-grow로 받지 않는다. |
| `web/harness/tests/test_plaza_map_aspect_1920.py` | `LIVE-P720`. 1440×900·1920×1080 다크·라이트 지도 비율, 카드 안 배치, 겹침 0, 시드 42 감사 루트 두 번. |
| `security/properties.md` | `LIVE-P720` 정의와 시험 노드. |
| `handoff/ux-refs/after/q874-c-wait-1440-dark.png` | 1440×900 다크. 왼쪽은 `open-webui-chat-toolcall.png`를 높이 900으로 맞춘 그림, 간격 24px, 오른쪽은 하네스. |
| `handoff/ux-refs/after/q874-c-wait-1440-light.png` | 1440×900 라이트. 왼쪽은 `assistant-ui-chatgpt-clone-light.png`, 간격 24px, 오른쪽은 하네스. |
| `handoff/ux-refs/after/q874-c-wait-1920-dark.png` | 1920×1080 다크 전체 화면. |
| `handoff/ux-refs/after/q874-c-wait-1920-light.png` | 1920×1080 라이트 전체 화면. |
| `handoff/q874-report.md` | 측정, 시험, 커밋 SHA. |

감사자가 볼 지점: DOM id, data 속성, 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), `#plaza-game`, `window.PlazaGame`는 유지했다. `aspect-ratio: 360 / 405`, 말풍선 `rect`의 `scaleY(0.9565)`, q856 아바타 토큰, q859의 `grid-column: 2`와 `min-width: 800px`은 유지했다. `plaza_game.js`, `audit_view.js`, `guide.js`는 그대로다. 1920×1080 지도 상자는 360:405이다. 말풍선과 꼬리는 이름표·아바타와 겹치지 않는다. M1 18단계 감사 루트와 공식 S1~S3 핀은 유지했다. `gateway/gateway`는 그대로라 변이 검사는 필요하지 않다.

## 목표

시드 42 실제 AI에서 주인 A·B 확인을 마친 뒤 주인 C 확인 대기 화면의 1920×1080 다크·라이트에서 광장 지도 상자 비율을 360:405로 맞춘다. q870이 맞춘 말풍선·꼬리와 이름표·아바타의 겹침 0, viewBox `0 0 360 405`, 카드 안 배치는 유지한다. 1440×900 비율도 유지한다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `7c5047ca1ef129ad5cc3a845847f99524e29864f`이다. 이 커밋은 `feat/r21-multihost` 팁이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. 동결일은 2026-12-09이다.

로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이다. 이 커밋은 `feat/r21-multihost` 팁의 조상이다. `plaza_layout.css`, q865 지도 비율, q870 말풍선 위치, `LIVE-P711`, `LIVE-P716`은 그 팁에 있다. 작업 사본 `/workspace/kakao-gateway/wt-q874`의 브랜치 `q874-plaza-map-aspect-1920`는 `7c5047ca1ef129ad5cc3a845847f99524e29864f`에서 분기했다.

속성 ID는 (속성 ID 없음)이다. 정의는 `security/properties.md`의 `LIVE-P720`이다.

## 수정 전 측정

시드 42 가짜 실제 AI, 주인 A·B 확인 뒤 주인 C 확인 대기, 연출 7단계, 말풍선 `실제 AI · 1회` / `제안 일치`, 상세 `실제 AI · 1회 · 제안 일치`, 활성 단추 `주인 C 확인`이다. `viewBox`는 `0 0 360 405`이다. 말풍선 transform은 `translate(180.00 44.00)`이다. 다크와 라이트의 상자는 같다. 스크롤은 0이다. 360/405를 소수 넷째 자리에서 적으면 0.8889이다.

| 화면 | 지도 | 비율 | 360/405와의 차이 | 카드 |
| --- | --- | --- | --- | --- |
| 1440×900 | 1104.28,386.98–1225.72,523.61 (121.44×136.63) | 0.8888 | −0.0001 | 975,307.59–1355,631.59 (380×324) |
| 1920×1080 | 1264.28,386.98–1545.72,703.61 (281.44×316.63) | 0.8889 | 0.0000 | 1215,307.59–1595,811.59 (380×504) |

말풍선 사용자 좌표는 62,21–298,65이고 꼬리는 173,66–187,74이다. 이름표·아바타와 말풍선·꼬리의 겹침은 사용자 좌표와 화면 좌표 모두 주인 A·B·C가 0이다.

q870 측정에서 1440 지도는 235.22×264.62, 카드는 380×452였다. 1920 지도는 378×444.62, 비율 0.8502, 카드는 380×632였다. 그 커밋의 공용 메모리 행은 `auto`, `max-height: 112px`이다. 현재 팁의 행은 `240px`이다. 1920 카드 높이는 504이고 지도 칸은 316.63이다. 가로 378에서 360:405에 필요한 높이는 425.25이다. 칸이 그보다 낮아 가로는 281.44로 줄고 비율은 0.8889이다. 수정 전 `#plaza-game .pg-map`의 계산된 flex는 `1 1 0px`이다. 칸 높이가 425.25를 넘으면 이 값이 세로를 고정하고 `max-width: 100%`가 가로를 막아 비율이 360:405 아래로 내려간다.

## 수정

`plaza_layout.css`의 `#plaza-game .pg-map`을 `flex: 0 1 auto`로 두고 `margin-bottom: auto`를 더했다. `aspect-ratio: 360 / 405`는 그대로다. 말풍선 위치 계산은 그대로 두었다. 수정 후 겹침은 0이라 위치를 다시 쓰지 않았다.

## 수정 후 측정

같은 시드 42, 주인 C 확인 대기, 7단계 말풍선이다. 다크와 라이트의 상자는 같다. `viewBox`는 `0 0 360 405`이다. transform은 `translate(180.00 44.00)`이다. 계산된 flex는 `0 1 auto`, aspect-ratio는 `360 / 405`이다.

| 화면 | 지도 | 비율 | 360/405와의 차이 | 카드 |
| --- | --- | --- | --- | --- |
| 1440×900 | 1104.28,386.98–1225.72,523.61 (121.44×136.63) | 0.8888 | −0.0001 | 975,307.59–1355,631.59 (380×324) |
| 1920×1080 | 1264.28,386.98–1545.72,703.61 (281.44×316.63) | 0.8889 | 0.0000 | 1215,307.59–1595,811.59 (380×504) |

1440과 1920의 지도·카드 상자는 수정 전과 같다. 현재 카드에서는 지도 칸이 425.25보다 낮아 아래 여백의 사용값은 0px이다. 이름표·아바타와 말풍선·꼬리의 겹침은 사용자 좌표와 화면 좌표 모두 0이다. 말풍선과 꼬리는 viewBox와 광장 카드 안에 있다.

공용 메모리 행을 q870 측정 때와 같이 `auto`, `max-height: 112px`로 두면 1920×1080 다크 카드는 1215,307.59–1595,939.59 (380×632)이다. 지도는 1216,386.98–1594,812.23 (378×425.25)이고 비율은 0.8889, 차이는 0.0000이다. 378×405/360은 425.25이다. 아래 여백의 사용값은 19.375px이다. 겹침은 0이다. q870 보고서의 같은 카드에서 지도는 378×444.62, 비율 0.8502였다.

## 스크린샷

1440 비교 그림은 높이 900이다. 다크 파일은 3064×900이다. 왼쪽은 `handoff/ux-refs/chatgpt/open-webui-chat-toolcall.png`를 높이 900으로 맞춘 1600×900이고 간격은 24px이다. 라이트 파일은 2904×900이다. 왼쪽은 `handoff/ux-refs/chatgpt/assistant-ui-chatgpt-clone-light.png` 1440×900이고 간격은 24px이다. 1920 파일은 1920×1080 전체 화면이다. 네 화면에서 말풍선은 게시판 위에 있고 주인 A·B·C 이름표와 떨어져 있다. 문구는 `실제 AI · 1회`, `제안 일치`이다. 확인 카드의 활성 단추는 `주인 C 확인`이다. 작업 전에 `omp-tui-run.png`, `readme-hero.png`, `readme-advisor-poster.png`, `open-webui-chat-toolcall.png`, `open-webui-right-panel.png`, `assistant-ui-chatgpt-clone-light.png`를 열었다. UI 작업 전에 `/home/box/.claude/skills/ui-ux-pro-max/SKILL.md`를 읽었다. 기존 색 토큰과 글꼴은 유지했다. 글자 대비는 하네스 규격 점검에서 다크·라이트 모두 4.5:1 이상이다.

## 시험

`/home/box/gate-venv-t/bin/python -m pytest <대상> -q -p no:cacheprovider`로 한 번에 한 묶음씩 실행했다. 브라우저와 노드를 띄우는 시험은 `-n 1`, 문서 시험은 `-n 2`이다.

| 대상 | 결과 |
| --- | --- |
| `web/harness/tests/test_plaza_map_aspect_1920.py::test_live_p720_map_ratio` | 1 passed |
| `web/harness/tests/test_plaza_map_aspect_1920.py::test_live_p720_same_seed_audit_root` | 1 passed |
| `web/harness/tests/test_plaza_c_wait_bubble.py` | 2 passed |
| `web/harness/tests/test_plaza_live_avatar_bubbles.py` | 2 passed |
| `web/harness/tests/test_plaza_viewport.py` | 2 passed |
| `web/harness/tests/test_plaza_avatar_style.py` | 2 passed |
| `web/harness/tests/test_shared_memory_card.py` `web/harness/tests/test_plaza_game_live_bubbles.py` | 5 passed |
| `gateway/tests/test_properties_table_format.py` `test_properties_test_paths.py` `test_properties_nodes_exist.py` `test_docs_property_ids_defined.py` `test_design_docs_property_refs.py` | 120 passed, 종료 코드 0 |
| `scripts/ui_spec_check.py --screen harness` | PASS, 종료 코드 0 |
| `scripts/ui_xss_lint.py` | 종료 코드 0 |

기존 `LIVE-P711`, `LIVE-P716` 시험의 기대값은 바꾸지 않았다. `gateway/gateway` 제품 코드는 그대로라 변이 검사는 필요하지 않다. `scripts/ci_gate.sh`와 `handoff/hr/mutlock2.sh`는 실행하지 않았다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `45cca504fba102800f5a13707e4495e5b24fd78e` | 보고서 초안 |
| `82d9c9ff4de0dfaf9c9afd3c2373e0c4f8f54de7` | 수정 전 측정 |
| `c36df96816bd2422b5a3dafb189eeb090b20599c` | 지도 세로 flex |
| `0889c952f41a4224aa5b00f89af4a2a2a3429b3d` | 스크린샷 |
| `21bb761e18097a6c20b4c87b5d1f214cf2f9739a` | LIVE-P720과 시험 |
| `ddd6c1ce53eace2cf230cd9c63910736229ef29f` | 좌표와 시험 결과를 적은 보고서 |

보고서 본문 커밋은 `ddd6c1ce53eace2cf230cd9c63910736229ef29f`이다.
