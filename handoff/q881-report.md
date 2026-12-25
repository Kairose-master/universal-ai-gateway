보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `web/harness/static/plaza_layout.css` | 너비 800px 이상이고 높이 849px 이하에서 무대 둘째 행과 `#shared-memory`의 `max-height`는 96px이다. q874의 `flex: 0 1 auto`, `margin-bottom: auto`, `aspect-ratio: 360 / 405`는 유지한다. |
| `web/harness/tests/test_plaza_map_min_810.py` | `LIVE-P727`. 1440×810 지도 최소 크기, 1920×1080 비율 360:405, 확인 배너 뒤 첫 카드 가시성, 시드 42 감사 루트 한 시험. |
| `security/properties.md` | `LIVE-P727` 정의와 시험 노드. |
| `handoff/ux-refs/after/q881-c-wait-1440-dark.png` | 1440×810 다크 비교. 왼쪽은 `open-webui-chat-toolcall.png`를 높이 810으로 맞춘 그림, 간격 24px, 오른쪽은 하네스. |
| `handoff/ux-refs/after/q881-c-wait-1440-light.png` | 1440×810 라이트 비교. 왼쪽은 `assistant-ui-chatgpt-clone-light.png`를 높이 810으로 맞춘 그림, 간격 24px, 오른쪽은 하네스. |
| `handoff/ux-refs/after/q881-c-wait-1920-dark.png` | 1920×1080 다크 전체 화면. |
| `handoff/ux-refs/after/q881-c-wait-1920-light.png` | 1920×1080 라이트 전체 화면. |
| `handoff/ux-refs/after/q881-audit-1440-dark.png` | 1440×810 다크 감사 화면 비교. 왼쪽 레퍼런스와 간격은 위 다크 비교와 같다. |
| `handoff/ux-refs/after/q881-audit-1440-light.png` | 1440×810 라이트 감사 화면 비교. |
| `handoff/ux-refs/after/q881-audit-1920-dark.png` | 1920×1080 다크 감사 화면. |
| `handoff/ux-refs/after/q881-audit-1920-light.png` | 1920×1080 라이트 감사 화면. |
| `handoff/ux-refs/after/q881-before-c-wait-1440-dark.png` | 수정 전 1440×810 다크. 주인 C 확인 대기. |
| `handoff/ux-refs/after/q881-before-c-wait-1440-light.png` | 수정 전 1440×810 라이트. |
| `handoff/ux-refs/after/q881-before-c-wait-1920-dark.png` | 수정 전 1920×1080 다크. |
| `handoff/ux-refs/after/q881-before-c-wait-1920-light.png` | 수정 전 1920×1080 라이트. |
| `handoff/ux-refs/after/q881-before-audit-1440-dark.png` | 수정 전 1440×810 다크 감사 화면. |
| `handoff/ux-refs/after/q881-before-audit-1440-light.png` | 수정 전 1440×810 라이트 감사 화면. |
| `handoff/ux-refs/after/q881-before-audit-1920-dark.png` | 수정 전 1920×1080 다크 감사 화면. |
| `handoff/ux-refs/after/q881-before-audit-1920-light.png` | 수정 전 1920×1080 라이트 감사 화면. |
| `handoff/q881-report.md` | 측정, 시험, 커밋 SHA. |

감사자가 볼 지점: DOM id, data 속성, 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), `#plaza-game`, `window.PlazaGame`는 유지했다. q874의 `aspect-ratio: 360 / 405`, `flex: 0 1 auto`, `margin-bottom: auto`, 말풍선 `rect`의 `scaleY(0.9565)`, q856 아바타 토큰, q859의 `grid-column: 2`와 `min-width: 800px`은 유지했다. q878 단계 목록, q877 `audit_view.css`, q876 `harness.js`는 그대로다. 1440×810 지도는 160×180 이상이고 비율은 360:405이다. 1920×1080 지도 비율은 360:405이고, 스크롤 0과 확인 배너 뒤에서 공용 메모리 첫 카드의 위와 아래가 영역과 뷰포트 안에 있다. 말풍선과 꼬리는 이름표·아바타와 겹치지 않는다. M1 18단계 감사 루트와 공식 S1~S3 핀은 유지했다. `gateway/gateway`는 그대로라 변이 검사는 필요하지 않다.

## 목표

1440×810에서 `#shared-memory`가 240px를 차지해 광장 지도가 점처럼 작아지는 상태를 고친다. 지도는 가로 160px 이상, 세로 180px 이상, 비율 360:405를 가진다. 1920×1080에서는 지도 비율 360:405와, 확인 배너를 연 뒤 스크롤 0에서 공용 메모리 첫 카드의 위·아래가 영역과 뷰포트 안에 있는 상태를 유지한다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `1d802d6df2ca88ea4df777e647f1cae3b9961174`이다. 이 커밋은 `feat/r21-multihost` 팁이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. 동결일은 2026-12-09이다.

로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이다. 이 커밋은 `feat/r21-multihost` 팁의 조상이다. `plaza_layout.css`는 로컬 `integration/r21`에 없다. 작업 사본 `/workspace/kakao-gateway/wt-q881`의 브랜치 `q881-plaza-map-min-size-1440x810`는 `1d802d6df2ca88ea4df777e647f1cae3b9961174`에서 분기했다.

속성 ID는 (속성 ID 없음)이다. 정의는 `security/properties.md`의 `LIVE-P727`이다.

## 수정 전 측정

시드 42 가짜 실제 AI. 주인 A는 openai, 주인 B는 anthropic, 주인 C는 mcp. 주인 A·B 확인 뒤 주인 C 확인 대기, 연출 7단계, 말풍선 `실제 AI · 1회` / `제안 일치`이다. 상태 줄은 `단계 9/19`, `seed 42`, 루트 `d71b1f4a7`이다. 공용 메모리 카드는 두 장이고 첫 카드 요약은 `보드게임 관심 있음`이다. 감사 화면은 `av-on`이고 감사 행은 24이다. `viewBox`는 `0 0 360 405`이다. 계산된 flex는 `0 1 auto`, aspect-ratio는 `360 / 405`이다. 설정을 접고 스크롤 0이다. 다크와 라이트의 상자는 같다. 360/405는 0.8889이다. 말풍선·꼬리와 이름표·아바타의 겹침은 0이다.

1440×810에서 무대는 486px, 행은 `234px 240px`이다. 광장 카드는 380×234이고 제목 78.39px, 상세 106.98px, 지도 46.62px이다. `#shared-memory`의 `max-height`는 `240px`, `clientHeight`는 238, `scrollHeight`는 406이다.

| 화면 | 장면 | 지도 | 비율 | 360/405와의 차이 | 카드 | 공용 메모리 | 첫 카드 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1440×810 | 주인 C 확인 대기 | 1144.28,386.98–1185.72,433.61 (41.44×46.62) | 0.8887 | −0.0001 | 975.00,307.59–1355.00,541.59 (380×234) | 240px, 975.00,553.59–1355.00,793.59 | 992.00,611.39–1323.00,771.77. 영역 안, 뷰포트 안 |
| 1440×810 | 감사로 스크롤 | 1144.28,−521.02 (41.44×46.62) | 0.8887 | −0.0001 | 같은 크기, 뷰포트 위 | 뷰포트 위 | 뷰포트 위 |
| 1920×1080 | 주인 C 확인 대기 | 1264.28,386.98–1545.72,703.61 (281.44×316.62) | 0.8889 | 0.0000 | 1215.00,307.59–1595.00,811.59 (380×504) | 240px, 1215.00,823.59–1595.00,1063.59 | 1232.00,881.39–1563.00,1041.77. 영역 안, 뷰포트 안 |
| 1920×1080 | 감사로 스크롤 | 1264.28,−791.02 (281.44×316.62) | 0.8889 | 0.0000 | 같은 크기, 뷰포트 위 | 뷰포트 위 | 뷰포트 위 |
| 1440×900 | 주인 C 확인 대기 | 1104.28,386.98–1225.72,523.61 (121.44×136.62) | 0.8888 | −0.0001 | 380×324 | 240px | 영역 안, 뷰포트 안 |

1440×810 말풍선 상자는 26.0×4.85, 꼬리는 1.5×0.9이다. 아바타 높이는 7.39와 11.6, 이름표 높이는 2.75이다. 1920×1080 말풍선 높이는 34.18, 아바타 높이는 50.50이다. 감사를 화면 위로 올리면 하네스 스크롤은 1440×810에서 908, 1920×1080에서 1178이고 광장 카드는 뷰포트 위에 있다. 지도 상자 크기는 스크롤 0과 같다.

## 수정

`plaza_layout.css`에 `@media (min-width: 800px) and (max-height: 849px)`를 더했다. 이 구간에서 `#harness > .stage`의 행은 `minmax(0, 1fr) 96px`이고 `#shared-memory`의 `max-height`는 `96px`이다. 무대 높이 식, q874 지도 규칙, 1920×1080과 1440×900에 적용되는 `minmax(0, 1fr) 240px`와 `max-height: 240px`는 파일에 남긴다. 1440×810 무대는 486px이고 광장 행은 378px이다. 제목과 상세가 차지하는 높이가 그대로라 지도가 그 차이만큼 커진다.

## 수정 후 측정

같은 시드 42, 주인 C 확인 대기, 7단계 말풍선이다. 다크와 라이트의 상자는 같다. `viewBox`는 `0 0 360 405`이다. 계산된 flex는 `0 1 auto`, aspect-ratio는 `360 / 405`, `margin-bottom`은 `0px`이다. 겹침은 0이다.

| 화면 | 장면 | 지도 | 비율 | 360/405와의 차이 | 카드 | 공용 메모리 | 첫 카드 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1440×810 | 주인 C 확인 대기 | 1080.28,386.98–1249.72,577.61 (169.44×190.62) | 0.8889 | 0.0000 | 975.00,307.59–1355.00,685.59 (380×378) | 96px, 975.00,697.59–1355.00,793.59 | 755.39–915.77, 높이 160.38, 보이는 높이 27.42. 제목 714.59–743.39는 영역과 뷰포트 안 |
| 1440×810 | 감사로 스크롤 | 1080.28,−521.02 (169.44×190.62) | 0.8889 | 0.0000 | 같은 크기, 뷰포트 위 | 뷰포트 위 | 뷰포트 위 |
| 1920×1080 | 주인 C 확인 대기 | 1264.28,386.98–1545.72,703.61 (281.44×316.62) | 0.8889 | 0.0000 | 1215.00,307.59–1595.00,811.59 (380×504) | 240px, 1215.00,823.59–1595.00,1063.59 | 1232.00,881.39–1563.00,1041.77. 영역 안, 뷰포트 안 |
| 1920×1080 | 감사로 스크롤 | 1264.28,−791.02 (281.44×316.62) | 0.8889 | 0.0000 | 같은 크기, 뷰포트 위 | 뷰포트 위 | 뷰포트 위 |
| 1440×900 | 주인 C 확인 대기 | 1104.28,386.98–1225.72,523.61 (121.44×136.62) | 0.8888 | −0.0001 | 380×324 | 240px | 영역 안, 뷰포트 안 |

1440×810 말풍선 상자는 109.91×20.49, 꼬리는 6.52×3.73이다. 아바타 높이는 30.27과 47.59, 이름표 높이는 11.64, 몸통 높이는 13.04이다. 지도는 카드 안에 있다. 1920×1080 말풍선 높이는 34.18, 아바타 높이는 50.50이다. 1920×1080과 1440×900의 지도·카드·메모리 상자는 수정 전과 같다. `max-height`는 1440×810에서 `96px`, 1920×1080과 1440×900에서 `240px`이다.

1920×1080에서 `다른 주인이 대신 확인 시도`를 누른 뒤 배너 문구는 `이 확인은 대기 중인 주인의 차례가 아니다. 대기 중인 주인의 확인 버튼을 눌러라.`이다. 스크롤 0에서 다크·라이트 모두 첫 카드와 제목의 위·아래가 `#shared-memory`와 뷰포트 안에 있고 지도 비율과 360/405의 차이는 0.01 미만이다. 이 확인은 `test_live_p727_map_min_size`가 했다.

## 스크린샷

1440 비교 그림의 높이는 810이다. 다크 파일은 2904×810이다. 왼쪽은 `handoff/ux-refs/chatgpt/open-webui-chat-toolcall.png`를 높이 810으로 맞춘 1440×810이고 간격은 24px이다. 라이트 파일은 2760×810이다. 왼쪽은 `assistant-ui-chatgpt-clone-light.png`를 높이 810으로 맞춘 1296×810이고 간격은 24px이다. 1920 파일은 1920×1080 전체 화면이다. 주인 C 확인 대기 화면에서 말풍선은 게시판 위에 있고 문구는 `실제 AI · 1회`, `제안 일치`이다. 아바타 이름표는 주인 A·B·C이다. 1920 공용 메모리에는 첫 카드 `보드게임 관심 있음`의 위와 아래가 보인다. 감사 화면은 `#audit`를 뷰포트 위로 올린 상태이다. 작업 전에 `omp-tui-run.png`, `readme-hero.png`, `readme-advisor-poster.png`, `open-webui-chat-toolcall.png`, `open-webui-right-panel.png`, `assistant-ui-chatgpt-clone-light.png`를 열었다. UI 작업 전에 `/home/box/.claude/skills/ui-ux-pro-max/SKILL.md`를 읽었다. 기존 색 토큰과 글꼴은 유지했다. 글자 대비는 하네스 규격 점검에서 다크·라이트 모두 4.5:1 이상이다.

## 시험

`/home/box/gate-venv-t/bin/python -m pytest <대상> -q -p no:cacheprovider`로 한 번에 한 묶음씩 실행했다. 문서 시험만 `-n 2`이다. 브라우저 시험은 병렬 옵션 없이 파일마다 실행했다.

| 대상 | 결과 |
| --- | --- |
| `web/harness/tests/test_plaza_map_min_810.py::test_live_p727_map_min_size` | 1 passed |
| `web/harness/tests/test_plaza_map_min_810.py::test_live_p727_same_seed_audit_root` | 1 passed |
| `web/harness/tests/test_plaza_map_aspect_1920.py` | 2 passed |
| `web/harness/tests/test_plaza_c_wait_bubble.py` | 2 passed |
| `web/harness/tests/test_shared_memory_card.py` | 2 passed |
| `web/harness/tests/test_plaza_viewport.py` | 2 passed |
| `web/harness/tests/test_plaza_live_avatar_bubbles.py` | 2 passed |
| `gateway/tests/test_properties_table_format.py` `test_properties_test_paths.py` `test_properties_nodes_exist.py` `test_docs_property_ids_defined.py` `test_design_docs_property_refs.py` | 120 passed, 종료 코드 0 |
| `scripts/ui_spec_check.py --screen harness` | PASS, 종료 코드 0 |
| `scripts/ui_xss_lint.py` | 종료 코드 0 |

기존 `LIVE-P715`, `LIVE-P716`, `LIVE-P720` 시험의 기대값은 바꾸지 않았다. `LIVE-P705`, `LIVE-P711`도 통과했다. `gateway/gateway` 제품 코드는 그대로라 변이 검사는 필요하지 않다. `scripts/ci_gate.sh`와 `handoff/hr/mutlock2.sh`는 실행하지 않았다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `5b0f3acacb9b96dfb4491102eb2c2afc15cf824c` | 보고서 초안 |
| `59f16579dcf85e3aece8098c9a3be8eac4f15c55` | 수정 전 측정 |
| `10b64a713672676801335868229c5386f1e4d9dd` | 짧은 높이의 공용 메모리 행 96px |
| `a52e7a9e32ef3c32dd2fb4d84ff1a00b1c458dd6` | 스크린샷 |
| `dd15e84fd392d509f9aa8d8b895bdaead9be1d21` | LIVE-P727과 시험 |
| `8710ef3ce1b2da6ee480ab3a57392555b3cce880` | 측정과 시험 결과를 적은 보고서 |

보고서 본문 커밋은 `8710ef3ce1b2da6ee480ab3a57392555b3cce880`이다.
