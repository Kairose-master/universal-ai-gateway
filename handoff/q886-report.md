보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `web/harness/static/plaza_layout.css` | 너비 800px 이상이고 높이 900px인 구간. `#guide-root` padding-top 0, `#harness` padding-top 8px, `#harness > .stage` height `calc(100dvh - var(--status-h) - 260px)`, `#plaza-game .pg-heading > div`는 한 줄 flex. 849px 구간의 행 96px와 `#shared-memory` max-height 96px, 800px 구간의 행 240px와 max-height 240px는 그대로다. |
| `web/harness/tests/test_plaza_map_min_900.py` | `LIVE-P732`. 1440×900 지도 160×180 이상, 비율 360:405, max-height 240px. 확인 배너 뒤에도 같다. 1440×810은 169.44×190.62 이상이고 max-height 96px. 1920×1080은 281.44×316.62 이상이고 max-height 240px. 시드 42 감사 루트 시험은 하나다. |
| `security/properties.md` | `LIVE-P732` 정의와 시험 노드. |
| `handoff/ux-refs/after/q886-c-wait-900-1440-dark.png` | 1440×900 다크 비교. 왼쪽은 `open-webui-chat-toolcall.png`를 1440×900으로 맞춘 화면, 간격 24px, 오른쪽은 하네스. 2904×900. |
| `handoff/ux-refs/after/q886-c-wait-900-1440-light.png` | 1440×900 라이트 비교. 왼쪽은 `assistant-ui-chatgpt-clone-light.png` 1440×900, 간격 24px, 오른쪽은 하네스. 2904×900. |
| `handoff/ux-refs/after/q886-c-wait-810-1440-dark.png` | 1440×810 다크 비교. 왼쪽은 같은 레퍼런스를 1440×810으로 맞춘 화면, 간격 24px. 2904×810. |
| `handoff/ux-refs/after/q886-c-wait-810-1440-light.png` | 1440×810 라이트 비교. 왼쪽은 `assistant-ui-chatgpt-clone-light.png`를 높이 810으로 맞춘 1296×810, 간격 24px. 2760×810. |
| `handoff/ux-refs/after/q886-c-wait-1080-1920-dark.png` | 1920×1080 다크 전체 화면. |
| `handoff/ux-refs/after/q886-c-wait-1080-1920-light.png` | 1920×1080 라이트 전체 화면. |
| `handoff/ux-refs/after/q886-before-c-wait-900-1440-dark.png` | 수정 전 1440×900 다크. 주인 C 확인 대기. |
| `handoff/ux-refs/after/q886-before-c-wait-900-1440-light.png` | 수정 전 1440×900 라이트. |
| `handoff/ux-refs/after/q886-before-c-wait-810-1440-dark.png` | 수정 전 1440×810 다크. |
| `handoff/ux-refs/after/q886-before-c-wait-810-1440-light.png` | 수정 전 1440×810 라이트. |
| `handoff/ux-refs/after/q886-before-c-wait-1080-1920-dark.png` | 수정 전 1920×1080 다크. |
| `handoff/ux-refs/after/q886-before-c-wait-1080-1920-light.png` | 수정 전 1920×1080 라이트. |
| `handoff/q886-report.md` | 측정, 시험, 커밋 SHA. |

감사자가 볼 지점: DOM id, data 속성, 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), `#plaza-game`, `window.PlazaGame`은 그대로다. 1440×900 주인 C 확인 대기에서 지도는 177.77×200.00이고 비율은 360:405이다. 확인 배너를 연 뒤에는 166.23×187.02이다. `#shared-memory` max-height는 240px이고 첫 카드 `보드게임 관심 있음`의 위·아래는 영역 안에 있다. 1440×810 지도는 180.98×203.61, 행은 96px이다. 1920×1080 지도는 292.98×329.61, 행은 240px이다. 말풍선 위치 계산, `plaza_game.css`, `audit_view.css`, 확인 단추, 공용 메모리 카드 스타일은 이 브랜치의 변경에 없다. M1 18단계 감사 루트와 공식 S1~S3 핀 파일은 그대로다. `gateway/gateway`는 그대로라 변이 검사는 필요하지 않다.

## 목표

1440×900에서 시드 42 주인 C 확인 대기 화면의 광장 지도가 가로 160px 이상, 세로 180px 이상, 비율 360:405가 되게 한다. 1920×1080의 240px 행과 지도 281.44×316.62, 1440×810의 지도 최소 크기는 유지한다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `d7845102060a607eadd3eacadd65936f7f1bca46`이다. 이 커밋은 `feat/r21-multihost` 팁이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. 동결일은 2026-12-09이다. 보고서 작성 때 같은 명령의 값은 `ab1beb440f62c73d4463ab5a687bff594134d3a8`이다. 작업 사본은 시작 시점 커밋에서 분기한 상태로 두었다.

로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이다. 이 커밋은 `feat/r21-multihost` 팁의 조상이다. `web/harness/static/plaza_layout.css`는 로컬 `integration/r21`에 없다. 작업 사본 `/workspace/kakao-gateway/wt-q886`의 브랜치 `q886-plaza-map-min-size-1440x900`는 `d7845102060a607eadd3eacadd65936f7f1bca46`에서 분기했다.

속성 ID는 (속성 ID 없음)이다. 정의는 `security/properties.md`의 `LIVE-P732`이다.

## 수정 전 측정

시드 42 가짜 실제 AI. 주인 A는 openai, 주인 B는 anthropic, 주인 C는 mcp. 주인 A·B 확인 뒤 주인 C 확인 대기이다. 상태 줄은 `단계 9/19`, `seed 42`, 루트 `d71b1f4a7`이다. 공용 메모리 카드는 두 장이고 첫 카드 요약은 `보드게임 관심 있음`이다. 설정을 접고 스크롤은 0이다. 다크와 라이트의 상자는 같다. `viewBox`는 `0 0 360 405`이다. 계산된 flex는 `0 1 auto`, aspect-ratio는 `360 / 405`이다. 지도는 광장 카드 안에 있다. 배지는 `✓ 허용`, `ℹ 준비`, `⏳ 확인 대기`, `ℹ 막힘`이다. 이름표는 주인 A, 주인 B, 주인 C이다. 문서 가로 넘침은 0이다. 상세 높이는 94px이다.

상자는 `left, top–right, bottom (가로×세로)`이고 단위는 px다. 360/405는 0.8889이다. 표의 비율 차이는 0.0001 미만이다.

| 화면 | 지도 | 비율 | 광장 카드 | 행 | max-height | 무대 높이 | 제목 칸 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1440×900 | 1098.50,386.98–1231.48,536.59 (132.98×149.61) | 0.8889 | 975.00,307.59–1355.00,631.59 (380×324) | 324px 240px | 240px | 576.00, 아래 883.59 | 78.39 |
| 1440×810 | 1074.50,386.98–1255.48,590.59 (180.98×203.61) | 0.8889 | 975.00,307.59–1355.00,685.59 (380×378) | 378px 96px | 96px | 486.00, 아래 793.59 | 78.39 |
| 1920×1080 | 1258.50,386.98–1551.48,716.59 (292.98×329.61) | 0.8889 | 1215.00,307.59–1595.00,811.59 (380×504) | 504px 240px | 240px | 756.00, 아래 1063.59 | 78.39 |

1440×900에서 `다른 주인이 대신 확인 시도`를 누른 뒤 지도는 1104.28,386.98–1225.72,523.61 (121.44×136.62)이고 상세는 106.98px이다. 이 값이 160×180보다 작다. 1440×810과 1920×1080은 하한 169.44×190.62, 281.44×316.62보다 크다. 900의 공용 메모리 첫 카드는 701.39–861.77이고 영역 아래는 883.59이다.

## 수정

1440×900은 높이 849px 구간 밖이라 행이 240px로 남고 지도 세로는 149.61이다. 행을 96px로 줄이면 `LIVE-P715`의 max-height 240px와 첫 카드 가시성에서 벗어난다. 높이 900px 구간에서 안내 위 여백과 본문 위 여백을 무대 높이로 옮기고, 광장 제목과 진행 글자를 한 줄로 두어 지도 칸을 늘렸다. 무대 아래 끝은 883.59로 수정 전과 같다. 849px 구간, `plaza_game.css`의 지도 비율, 말풍선 위치 계산은 그대로다.

## 수정 후 측정

조건은 수정 전과 같다. 다크와 라이트의 상자는 같다. 제목과 연출 속도의 겹침 면적은 0이다. 900에서 `#guide-root` padding-top은 0px, `#harness` padding-top은 8px이다. 810과 1920의 그 값은 24px이다.

| 화면 | 지도 | 비율 | 광장 카드 | 행 | max-height | 무대 높이 | 제목 칸 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1440×900 | 1076.11,336.59–1253.88,536.59 (177.77×200.00) | 0.8889 | 975.00,267.59–1355.00,631.59 (380×364) | 364px 240px | 240px | 616.00, 아래 883.59 | 68.00 |
| 1440×810 | 1074.50,386.98–1255.48,590.59 (180.98×203.61) | 0.8889 | 975.00,307.59–1355.00,685.59 (380×378) | 378px 96px | 96px | 486.00, 아래 793.59 | 78.39 |
| 1920×1080 | 1258.50,386.98–1551.48,716.59 (292.98×329.61) | 0.8889 | 1215.00,307.59–1595.00,811.59 (380×504) | 504px 240px | 240px | 756.00, 아래 1063.59 | 78.39 |

1440×900 확인 배너 뒤 지도는 1081.88,336.59–1248.11,523.61 (166.23×187.02)이고 상세는 106.98px, max-height는 240px이다. 첫 카드는 701.39–861.77로 수정 전과 같고 영역 안에 있다. 810과 1920의 지도·행·max-height는 수정 전과 같다.

## 스크린샷

1440 비교 그림은 레퍼런스가 왼쪽, 하네스가 오른쪽이다. 900 다크·라이트는 2904×900이다. 810 다크는 2904×810, 810 라이트는 2760×810이다. 1920 파일은 1920×1080 전체 화면이다. 수정 전 여섯 장은 뷰포트 그대로다. 주인 C 확인 대기에서 말풍선 문구는 `실제 AI · 1회`, `제안 일치`이다. 이름표는 주인 A·B·C이다. 공용 메모리 첫 카드 요약은 `보드게임 관심 있음`이다. 작업 전에 `omp-tui-run.png`, `readme-hero.png`, `readme-advisor-poster.png`, `open-webui-chat-toolcall.png`, `open-webui-right-panel.png`, `assistant-ui-chatgpt-clone-light.png`를 열었다. UI 작업 전에 `/home/box/.claude/skills/ui-ux-pro-max/SKILL.md`를 읽었다. 기존 색 토큰과 글꼴은 그대로다. 글자 대비는 하네스 규격 점검에서 다크·라이트 모두 4.5:1 이상이다.

## 시험

`/home/box/gate-venv-t/bin/python -m pytest <대상> -q`로 한 번에 한 묶음씩 실행했다. 브라우저 시험은 `-n 0`이다. 문서 시험만 `-n 2`이다.

| 대상 | 결과 |
| --- | --- |
| `web/harness/tests/test_plaza_map_min_900.py::test_live_p732_map_min_size` | 1 passed |
| `web/harness/tests/test_plaza_map_min_900.py::test_live_p732_same_seed_audit_root` | 1 passed |
| `web/harness/tests/test_plaza_map_min_810.py` | 2 passed |
| `web/harness/tests/test_plaza_map_aspect_1920.py` | 2 passed |
| `web/harness/tests/test_shared_memory_card.py` | 2 passed |
| `web/harness/tests/test_plaza_viewport.py` | 2 passed |
| `gateway/tests/test_properties_table_format.py` `test_properties_test_paths.py` `test_properties_nodes_exist.py` `test_docs_property_ids_defined.py` `test_design_docs_property_refs.py` | 120 passed, 종료 코드 0 |
| `scripts/ui_spec_check.py --screen harness` | PASS, 종료 코드 0 |
| `scripts/ui_xss_lint.py` | 종료 코드 0 |

기존 `LIVE-P727`, `LIVE-P720`, `LIVE-P715`, `LIVE-P705` 시험의 기대값은 바꾸지 않았다. `gateway/gateway` 제품 코드는 그대로라 변이 검사는 필요하지 않다. `scripts/ci_gate.sh`와 `handoff/hr/mutlock2.sh`는 실행하지 않았다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `919d2f28c717ed1bb8a9f425a38a1d151eb99c40` | 보고서 초안 |
| `88b0c39edd9909fa6b2ea239e168eab1c9bba4c7` | 높이 900px에서 위 여백을 무대로 옮김 |
| `5a09f8a6aed9ec8ceb31e66ef8d83bb02dd695a5` | 수정 전후 화면 |
| `65660a26994a310e6ac3c6918ec17a31193529d6` | LIVE-P732와 시험 |
| `0678e22afc8579d535d0ee09f1364467a74f7ea3` | 측정과 시험 결과를 적은 보고서 |

보고서 본문 커밋은 `0678e22afc8579d535d0ee09f1364467a74f7ea3`이다.
