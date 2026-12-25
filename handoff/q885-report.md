보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `web/harness/static/harness.css` | 너비 800px 이상이고 높이 849px 이하에서 `#shared-memory`와 `#shared-memory .memory-card`의 padding, `#shared-memory`의 gap이 8px이다. 1920×1080과 1440×900의 padding 16px, gap 12px는 그대로다. |
| `web/harness/tests/test_shared_memory_summary_810.py` | `LIVE-P731`. 1440×810에서 제목과 첫 카드 요약이 영역과 뷰포트 안에 있고 지도는 160×180 이상, 360:405이다. 1920×1080에서 행은 240px이고 첫 카드의 위·아래가 영역과 뷰포트 안에 있다. 시드 42 감사 루트 시험은 하나다. |
| `security/properties.md` | `LIVE-P731` 정의와 시험 노드. |
| `handoff/ux-refs/after/q885-c-wait-1440-dark.png` | 1440×810 다크 비교. 왼쪽은 `open-webui-chat-toolcall.png`를 높이 810으로 맞춘 1440×810, 간격 24px, 오른쪽은 하네스. 2904×810. |
| `handoff/ux-refs/after/q885-c-wait-1440-light.png` | 1440×810 라이트 비교. 왼쪽은 `assistant-ui-chatgpt-clone-light.png`를 높이 810으로 맞춘 1296×810, 간격 24px, 오른쪽은 하네스. 2760×810. |
| `handoff/ux-refs/after/q885-c-wait-1920-dark.png` | 1920×1080 다크 전체 화면. |
| `handoff/ux-refs/after/q885-c-wait-1920-light.png` | 1920×1080 라이트 전체 화면. |
| `handoff/ux-refs/after/q885-before-c-wait-1440-dark.png` | 수정 전 1440×810 다크. 주인 C 확인 대기. |
| `handoff/ux-refs/after/q885-before-c-wait-1440-light.png` | 수정 전 1440×810 라이트. |
| `handoff/ux-refs/after/q885-before-c-wait-1920-dark.png` | 수정 전 1920×1080 다크. |
| `handoff/ux-refs/after/q885-before-c-wait-1920-light.png` | 수정 전 1920×1080 라이트. |
| `handoff/q885-report.md` | 측정, 시험, 커밋 SHA. |

감사자가 볼 지점: DOM id, data 속성, 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), `#plaza-game`, `window.PlazaGame`은 유지했다. 1440×810에서 제목 `하네스 공용 메모리`와 첫 카드 요약 `보드게임 관심 있음`이 `#shared-memory`와 뷰포트 안에 있다. 지도는 180.98×203.61로 160×180 이상이고 비율은 360:405이다. 1920×1080의 max-height는 240px이고 스크롤 0에서 첫 카드의 위·아래가 영역과 뷰포트 안에 있다. `plaza_layout.css`의 행 높이 식과 지도 규칙, `plaza_game.css`, `audit_view.css`, 안내 띠, 확인 단추 스타일은 그대로다. M1 18단계 감사 루트와 공식 S1~S3 핀은 유지했다. `gateway/gateway`는 그대로라 변이 검사는 필요하지 않다.

## 목표

q881이 1440×810에서 공용 메모리 행을 96px로 둔 뒤, 시드 42 주인 C 확인 대기 화면에서 제목은 보이나 첫 카드 요약이 거의 잘린다. 지도는 가로 160px 이상, 세로 180px 이상, 비율 360:405를 유지한 채 제목과 첫 카드 요약이 영역과 뷰포트 안에서 읽히게 한다. 1920×1080의 240px 행과 첫 카드 가시성은 유지한다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `d7845102060a607eadd3eacadd65936f7f1bca46`이다. 이 커밋은 `feat/r21-multihost` 팁이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. 동결일은 2026-12-09이다.

로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이다. 이 커밋은 `feat/r21-multihost` 팁의 조상이다. `web/harness/static/plaza_layout.css`는 로컬 `integration/r21`에 없다. 작업 사본 `/workspace/kakao-gateway/wt-q885`의 브랜치 `q885-shared-memory-first-card-810`는 `d7845102060a607eadd3eacadd65936f7f1bca46`에서 분기했다.

속성 ID는 (속성 ID 없음)이다. 정의는 `security/properties.md`의 `LIVE-P731`이다.

## 수정 전 측정

시드 42 가짜 실제 AI. 주인 A는 openai, 주인 B는 anthropic, 주인 C는 mcp. 주인 A·B 확인 뒤 주인 C 확인 대기이다. 상태 줄은 `단계 9/19`, `seed 42`, 루트 `d71b1f4a7`이다. 공용 메모리 카드는 두 장이고 첫 카드 요약은 `보드게임 관심 있음`이다. 설정을 접고 스크롤은 0이다. 다크와 라이트의 상자는 같다. `viewBox`는 `0 0 360 405`이다. 계산된 flex는 `0 1 auto`, aspect-ratio는 `360 / 405`, `margin-bottom`은 `0px`이다. 지도는 광장 카드 안에 있다. 배지는 `✓ 허용`, `ℹ 준비`, `⏳ 확인 대기`, `ℹ 막힘`이다. 이름표는 주인 A, 주인 B, 주인 C이다. 문서 가로 넘침은 0이다.

상자는 `left, top–right, bottom (가로×세로)`이고 단위는 px다. 보이는 높이는 클리핑 조상과 뷰포트에 걸친 높이이다. 360/405는 0.8889이다.

| 화면 | 지도 | 비율 | 360/405와의 차이 | 광장 카드 | 공용 메모리 | 제목 | 첫 카드 | 요약 글자 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1440×810 | 1074.50,386.98–1255.48,590.59 (180.98×203.61) | 0.8889 | 0.0000 | 975.00,307.59–1355.00,685.59 (380×378) | 96px, 975.00,697.59–1355.00,793.59. client 94, scroll 406 | 717.59–738.59, 높이 21, 보이는 높이 21. 영역 안, 뷰포트 안 | 755.39–915.77, 높이 160.38, 보이는 높이 27.42 | 775.39–794.39, 높이 19, 보이는 높이 7.42. 영역 밖 |
| 1920×1080 | 1258.50,386.98–1551.48,716.59 (292.98×329.61) | 0.8889 | 0.0000 | 1215.00,307.59–1595.00,811.59 (380×504) | 240px, 1215.00,823.59–1595.00,1063.59. client 238, scroll 406 | 843.59–864.59, 높이 21, 보이는 높이 21. 영역 안, 뷰포트 안 | 881.39–1041.77, 높이 160.38, 보이는 높이 160.38. 영역 안, 뷰포트 안 | 901.39–920.39, 높이 19, 보이는 높이 19. 영역 안, 뷰포트 안 |

1440×810 무대는 486px이고 행은 `378px 96px`이다. `#shared-memory`의 padding은 16px, gap은 12px, 카드 padding은 16px이다. 제목 글자 크기는 18px, 줄 높이는 28.8px이다. 요약 글자의 아래는 영역과 뷰포트 밖에 있다. 1920×1080 무대는 756px이고 행은 `504px 240px`이다.

## 수정

`harness.css`에 `@media (min-width: 800px) and (max-height: 849px)`를 더했다. 이 구간에서 `#shared-memory`의 padding과 gap, `#shared-memory .memory-card`의 padding은 `var(--gap)`인 8px이다. `plaza_layout.css`의 96px 행, 240px 행, 지도 `aspect-ratio: 360 / 405`, `flex: 0 1 auto`는 파일에 남긴다. 1920×1080과 1440×900은 이 구간에 들어가지 않아 padding 16px, gap 12px, max-height 240px가 유지된다.

## 수정 후 측정

같은 시드 42, 같은 주인 배치, 주인 C 확인 대기이다. 다크와 라이트의 상자는 같다. 지도 상자, 비율, flex, aspect-ratio, 무대 행은 수정 전과 같다.

| 화면 | 지도 | 공용 메모리 | 제목 | 첫 카드 | 요약 글자 | 요약 줄 |
| --- | --- | --- | --- | --- | --- | --- |
| 1440×810 | 180.98×203.61, 비율 0.8889, 차이 0.0000 | 96px, padding 8px, gap 8px, 카드 padding 8px. client 94, scroll 350 | 709.59–730.59, 높이 21, 보이는 높이 21. 영역 안, 뷰포트 안 | 743.39–887.77, 높이 144.38, 보이는 높이 39.42 | 755.39–774.39, 높이 19, 보이는 높이 19. 영역 안, 뷰포트 안 | 752.39–777.98, 높이 25.59, 보이는 높이 25.59. 영역 안, 뷰포트 안 |
| 1920×1080 | 292.98×329.61, 비율 0.8889, 차이 0.0000 | 240px, padding 16px, gap 12px, 카드 padding 16px. client 238, scroll 406 | 843.59–864.59, 높이 21, 보이는 높이 21. 영역 안, 뷰포트 안 | 881.39–1041.77, 높이 160.38, 보이는 높이 160.38. 영역 안, 뷰포트 안 | 901.39–920.39, 높이 19, 보이는 높이 19. 영역 안, 뷰포트 안 | 영역 안, 뷰포트 안 |

1440×810에서 요약 글자 `보드게임 관심 있음`과 그 줄의 위·아래가 `#shared-memory`의 안쪽 테두리와 뷰포트 안에 있다. 지도 가로는 160px 이상, 세로는 180px 이상이다. 1920×1080의 첫 카드 위·아래는 수정 전과 같은 좌표로 영역과 뷰포트 안에 있다.

## 스크린샷

1440 비교 그림의 높이는 810이다. 다크 파일은 2904×810이다. 왼쪽은 `handoff/ux-refs/chatgpt/open-webui-chat-toolcall.png`를 높이 810으로 맞춘 1440×810이고 간격은 24px이다. 라이트 파일은 2760×810이다. 왼쪽은 `assistant-ui-chatgpt-clone-light.png`를 높이 810으로 맞춘 1296×810이고 간격은 24px이다. 1920 파일은 1920×1080 뷰포트이다. 작업 전에 `omp-tui-run.png`, `readme-hero.png`, `readme-advisor-poster.png`, `open-webui-chat-toolcall.png`, `open-webui-right-panel.png`, `assistant-ui-chatgpt-clone-light.png`를 열었다. UI 작업 전에 `/home/box/.claude/skills/ui-ux-pro-max/SKILL.md`를 읽었다. 기존 색 토큰과 글꼴은 유지했다. 글자 크기는 제목 18px, 요약 16px이다. 글자 대비는 하네스 규격 점검에서 다크·라이트 모두 4.5:1 이상이다.

## 시험

`/home/box/gate-venv-t/bin/python -m pytest <대상> -q -p no:cacheprovider`로 한 번에 한 묶음씩 실행했다. 문서 시험만 `-n 2`이다. 브라우저 시험은 병렬 옵션 없이 파일마다 실행했다.

| 대상 | 결과 |
| --- | --- |
| `web/harness/tests/test_shared_memory_summary_810.py::test_live_p731_summary_visible` | 1 passed |
| `web/harness/tests/test_shared_memory_summary_810.py::test_live_p731_same_seed_audit_root` | 1 passed |
| `web/harness/tests/test_plaza_map_min_810.py` | 2 passed |
| `web/harness/tests/test_plaza_map_aspect_1920.py` | 2 passed |
| `web/harness/tests/test_shared_memory_card.py` | 2 passed |
| `web/harness/tests/test_plaza_viewport.py` | 2 passed |
| `gateway/tests/test_properties_table_format.py` `test_properties_test_paths.py` `test_properties_nodes_exist.py` `test_docs_property_ids_defined.py` `test_design_docs_property_refs.py` | 120 passed, 종료 코드 0 |
| `scripts/ui_spec_check.py --screen harness` | PASS, 종료 코드 0 |
| `scripts/ui_xss_lint.py` | 종료 코드 0 |

기존 `LIVE-P727`, `LIVE-P720`, `LIVE-P715` 시험의 기대값은 바꾸지 않았다. `gateway/gateway` 제품 코드는 그대로라 변이 검사는 필요하지 않다. `scripts/ci_gate.sh`와 `handoff/hr/mutlock2.sh`는 실행하지 않았다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `4ecf921e5f6474eafe2822ca81805f16b9faed06` | 보고서 초안 |
| `11b3b9a23dfe449d682db2795ecf7bb7a476c8bb` | 수정 전 측정 |
| `8c3ad54f2fe1cdb0aa22c6e389124d2ae495bcdb` | 짧은 높이의 공용 메모리 카드 간격 8px |
| `430347756e6353842400d4ae13abb3570fefa870` | 스크린샷 |
| `1afbf834d85675e00acd65e3603d542f94a997ab` | LIVE-P731과 시험 |
| `468e4698c1b7bb9a04392bf9639a5ec1f465bb6c` | 글자 상자의 좌우를 영역 판정에 포함 |
| `eda043ad010f603898be5b00fb69f7927a2adcab` | 측정과 시험 결과를 적은 보고서 |

보고서 본문 커밋은 `eda043ad010f603898be5b00fb69f7927a2adcab`이다.
