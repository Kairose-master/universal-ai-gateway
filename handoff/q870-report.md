보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `web/harness/static/plaza_game.js` | `showBubble`의 세로 위치. 가로 클램프와 꼬리 path 식은 유지한다. |
| `web/harness/tests/test_plaza_c_wait_bubble.py` | LIVE-P716. 주인 C 확인 대기 겹침과 시드 42 감사 루트. |
| `security/properties.md` | LIVE-P716 행. 열 3개. 시험 경로 두 개. |
| `handoff/ux-refs/after/q870-c-wait-1440-dark.png` | 1440 다크 비교. 왼쪽은 `open-webui-chat-toolcall.png`. |
| `handoff/ux-refs/after/q870-c-wait-1440-light.png` | 1440 라이트 비교. 왼쪽은 `assistant-ui-chatgpt-clone-light.png`. |
| `handoff/ux-refs/after/q870-c-wait-1920-dark.png` | 1920×1080 다크 전체 화면. |
| `handoff/ux-refs/after/q870-c-wait-1920-light.png` | 1920×1080 라이트 전체 화면. |
| `handoff/q870-report.md` | 수정 전후 좌표, 겹침 면적, 시험, 커밋 SHA. |

감사자가 볼 지점: DOM id, data 속성, 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), `#plaza-game`, `window.PlazaGame`는 유지했다. q865의 `aspect-ratio: 360 / 405`와 말풍선 `rect`의 `scaleY(0.9565)`, q856 아바타 토큰, q859의 `grid-column: 2`와 `min-width: 800px`은 유지했다. 실행 전 상세 줄은 `기록 없음`이다. 실행 중 `실제 AI · N회`는 그 단계의 `live_ai_attempts.count`와 같다. M1 18단계 감사 루트와 공식 S1~S3 핀은 유지했다. `gateway/gateway`는 그대로라 변이 검사는 필요하지 않다.

## 목표

시드 42 실제 AI에서 주인 A·B 확인을 마친 뒤 주인 C 확인 대기 화면의 말풍선 `실제 AI · N회`와 `제안 일치`가 주인 A·B 이름표를 가리지 않게 한다. 말풍선과 꼬리는 세 이름표 상자와 아바타 상자 밖에 두고, 맵 viewBox `0 0 360 405`와 광장 카드 안에 남긴다. 실행 전 횟수 줄은 `기록 없음`을 유지한다. 실행 중 `실제 AI · N회`는 그 단계의 `live_ai_attempts.count`와 같게 한다. q865 지도 비율과 꼬리 분리, q856 아바타 토큰, q859 뷰포트 규칙은 유지한다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `15c4fe84ddc38c2645ccfc10fcef513d05d6ba10`이다. 이 커밋은 `feat/r21-multihost` 팁이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. q865 `9bd5ba1b`, q856 `d059c756`, q859 `8b8859ab`이 이 팁의 조상이다. 동결일은 2026-12-09이다.

로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이다. 이 커밋은 `feat/r21-multihost`의 조상이다. q865 지도 비율, q856 아바타 토큰, q859 뷰포트, `LIVE-P711`은 `feat/r21-multihost` 팁에 있다. 작업 사본 `/workspace/kakao-gateway/wt-q870`의 브랜치 `q870-plaza-bubble-clears-ab-names`는 `15c4fe84`에서 분기했다. 보고서 작성 시점의 `wt-r21`은 `471fd2178feb4b1cfab368eba7e187dd8586bc4b`이고, 이 브랜치와의 공통 조상은 `15c4fe84`이다. 속성 ID는 (속성 ID 없음)이다. 정의는 `security/properties.md`의 LIVE-P716이다.

## 수정 전 측정

시드 42 가짜 서버, 모델 `plaza-q870`, 재시도 배율 0, 실제 AI, 주인 A openai · B anthropic · C mcp다. 실행 전 `#plaza-game .pg-event`는 `기록 없음`이고 `.pg-live-proposal`은 숨겨져 있으며 문구에 `1회`가 없다.

주인 A 확인, 실행, 주인 B 확인, 실행 뒤 확인 카드의 활성 단추는 `주인 C 확인`이다. 단계 9는 `waiting_confirm`, `confirm_by`는 `owner-C`이다. 단계 7 `live_ai_attempts.count`는 1이다. 연출이 7단계에 있을 때 말풍선은 `실제 AI · 1회`, `제안 일치`이고 상세 줄은 `실제 AI · 1회 · 제안 일치`이다. 대기 줄은 `⏳ 확인 대기 주인 C`이다. `showBubble`은 주인 C 기본 좌표 (180, 360)에 대해 `translate(180.00 284.00)`을 둔다. 다크와 라이트의 상자는 같다. 1440×900 지도는 235.22×264.62이고 비율은 360:405이다. 1920×1080 지도 상자는 378×444.62이다.

| 대상 | 사용자 좌표 | 1440×900 화면 | 1920×1080 화면 |
| --- | --- | --- | --- |
| 말풍선 상자 | 62,261–298,305 | 1088.5,557.2–1241.5,585.8 | 1281.1,670.7–1528.9,716.9 |
| 꼬리 | 173,306–187,314 | 1160.5,586.4–1169.5,591.6 | 1397.7,718.0–1412.3,726.4 |
| 주인 A 이름표 | 36,264–108,289 | 1071.6,559.2–1118.3,575.4 | 1253.8,673.9–1329.4,700.1 |
| 주인 B 이름표 | 252,264–324,289 | 1211.7,559.2–1258.4,575.4 | 1480.6,673.9–1556.2,700.1 |
| 주인 C 이름표 | 144,372–216,397 | 1141.7,629.2–1188.3,645.4 | 1367.2,787.3–1442.8,813.5 |
| 주인 A 아바타 | 36,224–108,289 | 1071.6,533.2–1118.3,575.4 | 1253.8,631.9–1329.4,700.1 |
| 주인 B 아바타 | 252,224–324,289 | 1211.7,533.2–1258.4,575.4 | 1480.6,631.9–1556.2,700.1 |
| 주인 C 아바타 | 144,295.04–216,397 | 1141.7,579.3–1188.3,645.4 | 1367.2,707.3–1442.8,813.5 |

이름표와 말풍선 상자의 겹침 면적은 사용자 좌표에서 주인 A 1150, 주인 B 1150, 주인 C 0이다. 꼬리와 이름표의 겹침은 0이다. 말풍선과 꼬리를 합친 상자와 아바타의 겹침은 주인 A 1288.01, 주인 B 1288.01, 주인 C 1365.36이다. 1440 화면에서 이름표와 말풍선 상자의 겹침은 주인 A·B 각 483.57px²이다. 1920 화면에서는 각 1267.88px²이다.

## 수정

`plaza_game.js`의 `showBubble`은 가로를 `Math.max(122, Math.min(238, pos.x))`로 두고, 꼬리 path는 `M${pos.x - x - 7} 22h14l-7 8z`이다. 세로는 `bubbleY`가 고른다. 기본값은 기준점 y가 218 미만이면 44, 이상이면 `pos.y - 76`이다. 그 자리가 아바타나 이름표와 겹치거나 viewBox `0 0 360 405` 밖이면 y 44를 보고, 그 자리도 막히면 y 23부터 375까지 빈 칸을 찾는다. 장애물 상자는 아바타 `getBBox`와 `.pg-nameplate`를 맵 사용자 좌표로 옮긴 값이다. 말풍선 발자국은 x±118, 위 y−23, 아래 y+30이다. 주인 C 집 (180, 360)의 기본값 284는 이름표와 겹쳐 `translate(180.00 44.00)`에 둔다. 주인 A·B 집 y 252의 기본값 176은 이름표와 겹치지 않아 그대로다. `plaza_game.css`와 `plaza_layout.css`는 유지했다.

## 수정 후 좌표

같은 시드와 가짜 서버로 주인 A·B 확인을 마친 뒤 7단계를 멈췄다. 말풍선은 `실제 AI · 1회`, `제안 일치`이다. 상세 줄은 `실제 AI · 1회 · 제안 일치`이다. 대기 줄은 `⏳ 확인 대기 주인 C`이다. 단계 7 `live_ai_attempts.count`는 1이다. 단계 1부터 8의 count는 1이고, 단계 9는 `waiting_confirm`, `confirm_by`는 `owner-C`, count는 없다. 실행 전 상세 줄은 `기록 없음`이고 제안 줄은 숨겨져 있다. 변환은 `translate(180.00 44.00)`이고 꼬리 path는 `M-7 22h14l-7 8z`이다. 다크와 라이트의 상자는 같다. 이름표와 아바타의 사용자 좌표와 화면 상자는 수정 전 표와 같다.

| 대상 | 사용자 좌표 | 1440×900 화면 | 1920×1080 화면 |
| --- | --- | --- | --- |
| 말풍선 상자 | 62,21–298,65 | 1088.5,401.6–1241.5,430.1 | 1281.1,418.7–1528.9,464.9 |
| 꼬리 | 173,66–187,74 | 1160.5,430.8–1169.5,436.0 | 1397.7,466.0–1412.3,474.4 |

1440×900 지도는 1047.4,387.0–1282.6,651.6 (235.22×264.62)이고 비율은 0.8889로 360:405와 같다. 카드는 975,307.6–1355,759.6 (380×452)이다. 1920×1080 지도는 1216,387.0–1594,831.6 (378×444.62)이고 비율은 0.8502이다. 카드는 1215,307.6–1595,939.6 (380×632)이다. 꼬리 위쪽은 1440에서 66.00, 말풍선 바닥은 65.00이다. 1920에서 꼬리 위쪽은 66.00, 말풍선 바닥은 65.00이다. 말풍선과 꼬리는 viewBox와 광장 카드 안에 있다. 네 화면에서 말풍선 상자, 꼬리, 합친 상자와 주인 A·B·C 이름표·아바타의 겹침 면적은 사용자 좌표와 화면 좌표 모두 0이다.

## 스크린샷

1440 비교 그림은 높이 900이다. 다크 왼쪽은 `handoff/ux-refs/chatgpt/open-webui-chat-toolcall.png`이고 파일은 3064×900이다. 라이트 왼쪽은 `handoff/ux-refs/chatgpt/assistant-ui-chatgpt-clone-light.png`이고 파일은 2904×900이다. 간격은 24px이다. 1920 파일은 1920×1080 전체 화면이다. 네 화면에서 말풍선은 게시판 위에 있고 주인 A·B·C 이름표와 떨어져 있다. 문구는 `실제 AI · 1회`, `제안 일치`이다. 확인 카드의 활성 단추는 `주인 C 확인`이다. 작업 전에 `omp-tui-run.png`, `readme-hero.png`, `readme-advisor-poster.png`, `open-webui-chat-toolcall.png`, `open-webui-right-panel.png`, `assistant-ui-chatgpt-clone-light.png`를 열었다. UI 작업 전에 `/home/box/.claude/skills/ui-ux-pro-max/SKILL.md`를 읽었다. 기존 색 토큰과 글꼴은 유지했다.

## 시험

`/home/box/gate-venv-t/bin/python -m pytest <대상> -q`로 한 번에 한 묶음씩 실행했다. 브라우저와 노드를 띄우는 시험은 `-n 1`, 문서 시험은 `-n 2`이다.

| 대상 | 결과 |
| --- | --- |
| `web/harness/tests/test_plaza_c_wait_bubble.py::test_live_p716_c_wait_clears_names` | 1 passed |
| `web/harness/tests/test_plaza_c_wait_bubble.py::test_live_p716_same_seed_audit_root` | 1 passed |
| `web/harness/tests/test_plaza_live_avatar_bubbles.py::test_live_p711_boxes` | 1 passed |
| `web/harness/tests/test_plaza_live_avatar_bubbles.py::test_live_p711_same_seed_audit_root` | 1 passed |
| `web/harness/tests/test_plaza_viewport.py` | 2 passed |
| `web/harness/tests/test_plaza_avatar_style.py` | 2 passed |
| `web/harness/tests/test_plaza_game_live_bubbles.py` | 3 passed |
| `gateway/tests/test_properties_table_format.py` `test_properties_test_paths.py` `test_properties_nodes_exist.py` `test_docs_property_ids_defined.py` `test_design_docs_property_refs.py` | 120 passed, 종료 코드 0 |
| `scripts/ui_spec_check.py --screen harness` | PASS |
| `scripts/ui_xss_lint.py` | 종료 코드 0 |

기존 시험의 기대값은 바꾸지 않았다. `gateway/gateway` 제품 코드는 그대로라 변이 검사는 필요하지 않다. `scripts/ci_gate.sh`와 `handoff/hr/mutlock2.sh`는 실행하지 않았다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `1a87a0abb51765f2494fea1200c84041eb6c5879` | 보고서 초안 |
| `26b314d138975ca4b44b5520923042cbeaf2c971` | 수정 전 측정 |
| `6a462d11a89119a84808b4fda1ed500648afd30a` | 말풍선 세로 위치 |
| `9855a2df38b268962e5a8da61b573962ab2de53f` | 스크린샷 |
| `fc613fadd40febe832d32ec80a2ece2e3e83f9e1` | LIVE-P716과 시험 |
| `1f64c53d142bf20fccee2f00b351abe4839225c9` | 좌표와 시험 결과를 적은 보고서 |

보고서 본문 커밋은 `1f64c53d142bf20fccee2f00b351abe4839225c9`이다.
