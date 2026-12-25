보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `web/harness/static/plaza_layout.css` | 너비 800px 이상, 높이 849px 이하. `#steps`는 첫째 행, `#shared-memory`는 `grid-column: 1 / -1`, 행은 `minmax(0, 1fr) 96px`, max-height는 96px이다. 지도 `aspect-ratio: 360 / 405`, `flex: 0 1 auto`는 그대로다. |
| `web/harness/static/harness.css` | 같은 높이 구간의 `#shared-memory`. padding과 gap, 카드 padding은 8px이다. 제목은 16px, 줄 높이 1.25이다. 첫 카드의 네 칸은 한 줄 flex다. |
| `web/harness/tests/test_shared_memory_full_card_810.py` | `LIVE-P738`. 1440×810에서 첫 카드와 네 칸의 위·아래가 영역과 뷰포트 안에 있고 지도는 160×180 이상, 360:405이다. 1440×900과 1920×1080은 max-height 240px와 첫 카드 가시성이다. 시드 42 감사 루트 시험은 하나다. |
| `security/properties.md` | `LIVE-P738` 정의와 시험 노드. |
| `handoff/ux-refs/after/q893-c-wait-810-1440-dark.png` | 1440×810 다크 비교. 왼쪽은 `open-webui-chat-toolcall.png`를 1440×810으로 맞춘 화면, 간격 24px, 오른쪽은 하네스. 2904×810. |
| `handoff/ux-refs/after/q893-c-wait-810-1440-light.png` | 1440×810 라이트 비교. 왼쪽은 `assistant-ui-chatgpt-clone-light.png`를 높이 810으로 맞춘 1296×810, 간격 24px. 2760×810. |
| `handoff/ux-refs/after/q893-c-wait-900-1440-dark.png` | 1440×900 다크 비교. 2904×900. `q893-c-wait-1440-dark.png`와 같은 파일이다. |
| `handoff/ux-refs/after/q893-c-wait-900-1440-light.png` | 1440×900 라이트 비교. 2904×900. `q893-c-wait-1440-light.png`와 같은 파일이다. |
| `handoff/ux-refs/after/q893-c-wait-1080-1920-dark.png` | 1920×1080 다크 전체 화면. |
| `handoff/ux-refs/after/q893-c-wait-1080-1920-light.png` | 1920×1080 라이트 전체 화면. |
| `handoff/ux-refs/after/q893-before-c-wait-810-1440-dark.png` | 수정 전 1440×810 다크. |
| `handoff/ux-refs/after/q893-before-c-wait-810-1440-light.png` | 수정 전 1440×810 라이트. |
| `handoff/ux-refs/after/q893-before-c-wait-900-1440-dark.png` | 수정 전 1440×900 다크. |
| `handoff/ux-refs/after/q893-before-c-wait-900-1440-light.png` | 수정 전 1440×900 라이트. |
| `handoff/ux-refs/after/q893-before-c-wait-1080-1920-dark.png` | 수정 전 1920×1080 다크. |
| `handoff/ux-refs/after/q893-before-c-wait-1080-1920-light.png` | 수정 전 1920×1080 라이트. |
| `handoff/q893-report.md` | 측정, 시험, 커밋 SHA. |

감사자가 볼 지점: DOM id, data 속성, 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), `#plaza-game`, `window.PlazaGame`은 유지했다. 1440×810에서 첫 카드의 위는 734.59, 아래는 778.19이고 `#shared-memory`와 뷰포트 안에 있다. 네 칸은 내용 요약 `보드게임 관심 있음`, 올린 주인 `주인 A`, 확인한 주인 `주인 A`, 줄 번호 `3`이다. 지도는 180.98×203.61로 160×180 이상이고 비율은 360:405이다. `#shared-memory` max-height는 96px이다. 1440×900 지도는 177.77×200.00, 행은 240px이다. 1920×1080 지도는 292.98×329.61, 행은 240px이다. 지도 규칙, `plaza_game.css`, 말풍선 위치 계산은 이 브랜치의 변경에 없다. M1 18단계 감사 루트와 공식 S1~S3 핀은 그대로다. `gateway/gateway`는 그대로라 변이 검사는 필요하지 않다.

## 목표

1440×810에서 시드 42 주인 C 확인 대기 화면의 공용 메모리 첫 카드 전체가 스크롤 0에서 `#shared-memory`와 뷰포트 안에 보이게 한다. 카드에는 내용 요약, 올린 주인, 확인한 주인, 줄 번호가 있다. 광장 지도는 가로 160px 이상, 세로 180px 이상, 비율 360:405를 유지한다. 1920×1080의 240px 행과 첫 카드 가시성, 1440×900의 q886 결과는 유지한다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `cd8449db849d34b2bd058e31a721a51a3d758d23`이다. 이 커밋은 `feat/r21-multihost` 팁이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이고 q886 병합 `e3e15dd7f24eb72cb2dbe1526282b8ca99e3a13a`의 후손이다. 동결일은 2026-12-09이다.

로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이다. 이 커밋은 `feat/r21-multihost` 팁의 조상이다. `web/harness/static/plaza_layout.css`는 로컬 `integration/r21`에 없다. 작업 사본 `/workspace/kakao-gateway/wt-q893`의 브랜치 `q893-shared-memory-full-card-810`는 `cd8449db849d34b2bd058e31a721a51a3d758d23`에서 분기했다.

속성 ID는 (속성 ID 없음)이다. 정의는 `security/properties.md`의 `LIVE-P738`이다.

## 수정 전 측정

시드 42 가짜 실제 AI. 주인 A는 openai, 주인 B는 anthropic, 주인 C는 mcp. 주인 A·B 확인 뒤 주인 C 확인 대기이다. 공용 메모리 카드는 두 장이다. 첫 카드는 내용 요약 `보드게임 관심 있음`, 올린 주인 `주인 A`, 확인한 주인 `주인 A`, 줄 번호 `3`이다. 설정을 접고 스크롤은 0이다. 다크와 라이트의 상자는 같다. `viewBox`는 `0 0 360 405`이다. 계산된 flex는 `0 1 auto`, aspect-ratio는 `360 / 405`, `margin-bottom`은 `0px`이다. 지도는 광장 카드 안에 있다. 배지는 `✓ 허용`, `ℹ 준비`, `⏳ 확인 대기`, `ℹ 막힘`이다. 이름표는 주인 A, 주인 B, 주인 C이다. 말풍선은 `실제 AI · 1회`, `제안 일치`이다. 문서 가로 넘침은 0이다.

상자는 `left, top–right, bottom (가로×세로)`이고 단위는 px다. 보이는 높이는 클리핑 조상과 뷰포트에 걸친 높이이다. 360/405는 0.8889이다.

| 화면 | 지도 | 광장 카드 | 행 | 공용 메모리 | 첫 카드 | 보이는 높이 |
| --- | --- | --- | --- | --- | --- | --- |
| 1440×810 | 1074.50,386.98–1255.48,590.59 (180.98×203.61) | 975.00,307.59–1355.00,685.59 (380×378) | 378px 96px, 무대 486 | 96px, 975.00,697.59–1355.00,793.59. client 94, scroll 350 | 984.00,743.39–1331.00,887.77 (347×144.38) | 39.42 |
| 1440×900 | 1076.11,336.59–1253.88,536.59 (177.77×200.00) | 975.00,267.59–1355.00,631.59 (380×364) | 364px 240px, 무대 616 | 240px, 975.00,643.59–1355.00,883.59. client 238, scroll 406 | 992.00,701.39–1323.00,861.77 (331×160.38) | 160.38 |
| 1920×1080 | 1258.50,386.98–1551.48,716.59 (292.98×329.61) | 1215.00,307.59–1595.00,811.59 (380×504) | 504px 240px, 무대 756 | 240px, 1215.00,823.59–1595.00,1063.59. client 238, scroll 406 | 1232.00,881.39–1563.00,1041.77 (331×160.38) | 160.38 |

1440×810 제목은 706.59–735.39, 높이 28.80, 보이는 높이 28.80이다. 요약 줄은 752.39–777.98, 높이 25.59, 보이는 높이 25.59로 영역 안이다. 올린 주인 줄은 785.98–811.58이고 보이는 높이는 -3.17이다. 확인한 주인 줄은 819.58–845.17, 줄 번호 줄은 853.17–878.77이다. 두 줄은 영역과 뷰포트 밖이다. 1440×900과 1920×1080의 첫 카드 위·아래는 영역과 뷰포트 안에 있다. 1440×900 지도는 q886 수정 후 값 177.77×200.00과 같다.

## 수정

높이 849px 이하에서 `#shared-memory`를 무대 둘째 행의 두 칸에 걸치고, `#steps`는 첫째 행에 둔다. 행 높이와 max-height는 96px로 남긴다. 기존 `max-width: 640px` 때문에 계산된 공용 메모리 상자는 무대 왼쪽 640×96이다. 그 안에서 제목 줄 높이를 20px로 두고 네 칸을 한 줄 flex로 두어 첫 카드 높이를 43.59px로 줄인다. padding, gap, 카드 padding은 8px로 남긴다. 1920×1080과 1440×900은 이 구간에 들어가지 않는다. `LIVE-P731`의 96px, padding 8px, gap 8px 기대는 그대로라 그 시험의 선택자와 값은 고치지 않았다. `LIVE-P727`, `LIVE-P732`, `LIVE-P720`의 기대값도 그대로다.

## 수정 후 측정

조건은 수정 전과 같다. 다크와 라이트의 상자는 같다. 1440×900과 1920×1080의 지도, 행, 공용 메모리, 첫 카드 좌표는 수정 전과 같다.

| 화면 | 지도 | 행 | 공용 메모리 | 제목 | 첫 카드 | 네 칸 |
| --- | --- | --- | --- | --- | --- | --- |
| 1440×810 | 180.98×203.61, 비율 0.8889 | 378px 96px, max-height 96px, padding 8, gap 8 | 330.00,697.59–970.00,793.59 (640×96). client 94, scrollHeight 139, scroll 0 | 339.00,706.59–946.00,726.59 (607×20). 16px, 줄 높이 20. 보이는 높이 20 | 339.00,734.59–946.00,778.19 (607×43.59). padding 8, 줄 높이 25.6. 보이는 높이 43.59. 영역 안, 뷰포트 안 | 모두 743.59–769.19, 높이 25.59, 보이는 높이 25.59. 영역 안, 뷰포트 안 |
| 1440×900 | 177.77×200.00, 비율 0.8888 | 364px 240px, max-height 240px | 380×240 | 28.80 | 160.38, 보이는 높이 160.38. 영역 안, 뷰포트 안 | 세로로 쌓인 네 칸. 카드 안 |
| 1920×1080 | 292.98×329.61, 비율 0.8889 | 504px 240px, max-height 240px | 380×240 | 28.80 | 160.38, 보이는 높이 160.38. 영역 안, 뷰포트 안 | 세로로 쌓인 네 칸. 카드 안 |

1440×810 네 칸의 가로는 내용 요약 348.00–533.98, 올린 주인 549.98–659.31, 확인한 주인 675.31–798.47, 줄 번호 814.47–877.84이다. 카드 아래 778.19는 공용 메모리 아래 793.59와 뷰포트 810 안이다. 지도 flex는 `0 1 auto`, aspect-ratio는 `360 / 405`이다. 문서 가로 넘침은 0이다.

## 스크린샷

1440 비교 그림은 레퍼런스가 왼쪽, 하네스가 오른쪽이다. 810 다크는 2904×810, 810 라이트는 2760×810, 900 다크·라이트는 2904×900이다. 900 비교는 `q893-c-wait-1440-dark.png`, `q893-c-wait-1440-light.png`에도 같은 바이트로 남겼다. 1920 파일은 1920×1080 전체 화면이다. 작업 전에 `omp-tui-run.png`, `readme-hero.png`, `readme-advisor-poster.png`, `open-webui-chat-toolcall.png`, `open-webui-right-panel.png`, `assistant-ui-chatgpt-clone-light.png`를 열었다. UI 작업 전에 `/home/box/.claude/skills/ui-ux-pro-max/SKILL.md`를 읽었다. 기존 색 토큰과 글꼴은 유지했다. 1440×810 제목은 16px, 카드 본문은 16px, 줄 높이는 25.6px이다. 글자 대비는 하네스 규격 점검에서 다크·라이트 모두 4.5:1 이상이다.

## 시험

`/home/box/gate-venv-t/bin/python -m pytest <대상> -q -p no:cacheprovider`로 브라우저 시험은 파일마다, 문서 시험은 `-n 2`로 한 번에 한 묶음씩 실행했다. 종료 코드는 모두 0이다.

| 대상 | 결과 |
| --- | --- |
| `web/harness/tests/test_shared_memory_full_card_810.py` | 2 passed, 11.06s |
| `web/harness/tests/test_shared_memory_summary_810.py` | 2 passed, 9.58s |
| `web/harness/tests/test_plaza_map_min_810.py` | 2 passed, 9.32s |
| `web/harness/tests/test_plaza_map_aspect_1920.py` | 2 passed, 17.65s |
| `web/harness/tests/test_plaza_map_min_900.py` | 2 passed, 9.50s |
| `web/harness/tests/test_plaza_viewport.py` `web/harness/tests/test_shared_memory_card.py` | 4 passed, 16.89s |
| `gateway/tests/test_properties_table_format.py` `test_properties_test_paths.py` `test_properties_nodes_exist.py` `test_docs_property_ids_defined.py` `test_design_docs_property_refs.py` `test_report_headers.py` | 122 passed, 종료 코드 0 |
| `scripts/ui_spec_check.py --screen harness` | PASS, 종료 코드 0 |
| `scripts/ui_xss_lint.py` | 종료 코드 0 |

기존 `LIVE-P727`, `LIVE-P731`, `LIVE-P720`, `LIVE-P732`, `LIVE-P715` 시험의 기대값은 바꾸지 않았다. `gateway/gateway` 제품 코드는 그대로라 변이 검사는 필요하지 않다. `scripts/ci_gate.sh`와 `handoff/hr/mutlock2.sh`는 실행하지 않았다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `dce9df5c3b03a44093416f6b464d691aed7561c3` | 보고서 초안 |
| `951f44dbe0c561a564cd8d1a0768e7702161a711` | 수정 전 측정과 화면 |
| `0f905a5bc6b34331cc305430dcd6c31aa36176b2` | 짧은 높이의 한 줄 카드 |
| `8b68868585cb43ba96c9e607cd0351a4d83d3378` | 수정 후 화면 |
| `bac5e3e08d61d7492c371495e2b16355eb0ea5b8` | LIVE-P738과 시험 |
| `19884b1ec7f0d3de67b3245f6ecb54008d7e350f` | 측정과 시험 결과를 적은 보고서 |

보고서 본문 커밋은 `19884b1ec7f0d3de67b3245f6ecb54008d7e350f`이다.
