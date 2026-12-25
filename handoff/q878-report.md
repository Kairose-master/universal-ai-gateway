보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `web/harness/static/harness.css` | 단계 행을 4열 그리드로 두고 제목은 `word-break: keep-all`이다. `.step-ellipsis`는 DOM에 남고 화면에서는 1px로 잘린다. 800px 미만에서 배지는 다음 줄이다. |
| `web/harness/tests/test_step_list_title_badge.py` | `LIVE-P724`. 1440×900·390×844 다크·라이트 겹침 0, 단계 09 `있음`이 한 줄, 선택 행 대비 4.5:1 이상, 시드 42 감사 루트 두 번. |
| `security/properties.md` | `LIVE-P724` 정의와 시험 노드 두 개. |
| `handoff/ux-refs/after/q878-before-steps-1440-dark.png` | 수정 전 1440×900 다크. |
| `handoff/ux-refs/after/q878-before-steps-1440-light.png` | 수정 전 1440×900 라이트. |
| `handoff/ux-refs/after/q878-before-steps-390-dark.png` | 수정 전 390×844 다크. |
| `handoff/ux-refs/after/q878-before-steps-390-light.png` | 수정 전 390×844 라이트. `있음`이 `있`과 `음`으로 나뉜다. |
| `handoff/ux-refs/after/q878-steps-1440-dark.png` | 1440 비교. 왼쪽은 `omp-tui-run.png`, 간격 16px, 오른쪽은 하네스. 2896×900. |
| `handoff/ux-refs/after/q878-steps-1440-light.png` | 1440 비교. 왼쪽은 `assistant-ui-chatgpt-clone-light.png`, 간격 16px, 오른쪽은 하네스. 2896×900. |
| `handoff/ux-refs/after/q878-steps-390-dark.png` | 수정 후 390×844 다크. `있음'`이 한 줄이다. |
| `handoff/ux-refs/after/q878-steps-390-light.png` | 수정 후 390×844 라이트. `있음'`이 한 줄이다. |
| `handoff/q878-report.md` | 측정, 시험, 커밋 SHA. |

감사자가 볼 지점: DOM id, data 속성, 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부, ℹ 준비, ℹ 막힘, ℹ 마침), 주인 표기(주인 A/B/C), `#plaza-game`, `window.PlazaGame`은 유지했다. `harness.js`, `plaza_game.js`, `plaza_layout.css`, `guide.js`, 상태 줄은 이 브랜치 diff에 없다. 선택 행은 글자색을 상속해 라이트에서 흰 글자와 검은 배경이다. 단계 09 제목과 배지의 겹침 면적은 0이다. M1 18단계 감사 루트와 공식 S1~S3 핀의 기대값은 바꾸지 않았다. `gateway/gateway`는 그대로라 변이 검사는 필요하지 않다.

## 목표

시드 42 광장 단계 목록에서 단계 09처럼 긴 제목이 판정 배지와 겹치지 않게 한다. 1440과 390, 다크와 라이트에서 배지 문구가 그대로 읽히고, 선택된 행의 대비율이 4.5:1 이상이어야 한다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `6f0e143eb3ff98e3e5cc871fea488640924f0e4d`이다. 이 커밋은 `feat/r21-multihost` 팁이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. 보고서 작성 때 같은 명령은 `1d802d6df2ca88ea4df777e647f1cae3b9961174`이다. 작업 사본은 앞의 SHA에서 분기한 뒤 그 팁을 다시 합치지 않았다. 동결일은 2026-12-09이다.

로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이다. 이 커밋은 `feat/r21-multihost` 팁의 조상이다. 단계 목록의 한글 라벨, q873 `guide.js`, q874 `plaza_layout.css`, q875 상태 줄은 그 팁에 있다. 작업 사본 `/workspace/kakao-gateway/wt-q878`의 브랜치 `q878-step-list-title-badge-clear`는 `6f0e143eb3ff98e3e5cc871fea488640924f0e4d`에서 분기했다.

속성 ID는 (속성 ID 없음)이다. 정의는 `security/properties.md`의 `LIVE-P724`이다.

UI 작업 전에 `/home/box/.claude/skills/ui-ux-pro-max/SKILL.md`를 읽었다. 레퍼런스 `handoff/ux-refs/omp/omp-tui-run.png`, `readme-hero.png`, `readme-advisor-poster.png`, `handoff/ux-refs/chatgpt/open-webui-chat-toolcall.png`, `open-webui-right-panel.png`, `assistant-ui-chatgpt-clone-light.png`를 열었다. 기존 색 토큰과 글꼴을 유지했다. 새 16진 색과 외부 URL은 넣지 않았다.

## 수정 전 측정

시드 42. 주인 A는 gemini, 주인 B는 mcp, 주인 C는 openai로 꽂았다. 단계 9가 주인 C 확인 대기일 때 멈췄다. 확인 단추는 `주인 C 확인`이다. 범례는 ✓ 허용, ℹ 준비, ⏳ 확인 대기, ℹ 막힘이다. 상태 줄은 `재현`, `하네스`, `주인 3/3 꽂힘`, `단계 9/19`, `감사 체인 ✓ d71b1f4a`, `seed 42`, `루트 d71b1f4a7`이다. 설정을 접고 `#steps`가 보이도록 스크롤했다. 1440 스크롤은 harness 150, steps 368이다. 390 스크롤은 workspace 442, steps 688이다. 좌표는 뷰포트 기준 px이다. 겹침은 상자 교집합 넓이다. 다크와 라이트의 상자는 같다. `#steps` 상자는 1440에서 330,90–963,666 (633×576), 390에서 16,8.2–374,788.4 (358×780.2)이다.

단계 09 제목은 `주인 C 서명 → 공용에 '커피 관심 있음'`이고 배지는 `⏳ 확인 대기`이다. 1440에서 제목 글자 상자는 399.8,196.6–696.8,217.6 (297.0×21.0)이다. `.step-ellipsis` 상자는 704.8,194.6–714.4,220.2 (9.6×25.6)이고 배지 왼쪽까지 8.0이다. 배지 상자는 722.4,193.4–838.4,221.4 (116.0×28.0)이다. 제목 글자와 배지의 가로 간격은 25.61이고 세로로는 같은 줄이다. 상자 겹침은 0이다. 390에서 제목 상자는 높이 51.2로 두 줄이고 배지는 그 아래 8.0에 있다. 말줄임 상자는 0이다. 상자 겹침은 0이다. `q878-before-steps-390-light.png`에서 `있음`은 `있`과 `음'`으로 나뉘고, 단계 13의 `오후`는 `오`와 `후`로 나뉜다.

선택 행 대비는 다크 15.80, 라이트 19.42이다. 라이트 선택 행 글자는 rgb(255, 255, 255), 배경은 rgb(13, 13, 15)이다. 단계 13 배지 `ℹ 막힘` 대비는 다크 7.11, 라이트 4.85이다.

## 수정

`harness.css`의 `.step-row`를 `grid-template-columns: auto auto minmax(0, 1fr) auto`, `column-gap: 12px`, `row-gap: 8px`로 두었다. `.step-label`은 `min-width: 0`, `overflow-wrap: break-word`, `word-break: keep-all`이다. 한글·영문 라벨이 같이 있는 제목은 `display: flex`이다. `.step-ellipsis`는 `position: absolute`, 1px, `clip: rect(0, 0, 0, 0)`, `color: var(--muted)`이다. 배지는 `justify-self: end`이고 사유 줄은 `grid-column: 1 / -1`이다. 첫 `.step-row`의 `font-size: 16px`와 `#steps`의 `max-width: 1040px`는 유지했다.

너비 799px 이하에서 열은 `auto auto minmax(0, 1fr)`이고 `align-items: start`, `row-gap: 12px`이다. 배지와 사유 줄은 `grid-column: 1 / -1`, `justify-self: start`이다. 그 구간에서 `.step-ellipsis { display: none }`은 그대로다. 선택 행의 `color: inherit` 배지 규칙은 유지했다.

## 수정 후 측정

같은 시드 42, 주인 C 확인 대기, 단계 9이다. 상태 줄, 범례, 확인 단추, 주인 표기는 수정 전과 같다. 1440 스크롤은 harness 150, steps 368이다. 390 스크롤은 workspace 442, steps 720이다. 다크와 라이트의 상자는 같다. 19개 행의 글자 줄 겹침과 상자 겹침은 모두 0이다. 1440에서 제목 상자와 배지 상자의 가로 간격 최솟값은 12.0이다. 390에서 제목 상자 아래와 배지 위 간격 최솟값은 12.0이다.

| 화면 | 단계 | 제목 글자 | 배지 | 간격 | 겹침 | 선택 행 대비 |
| --- | --- | --- | --- | --- | --- | --- |
| 1440×900 | 09 | 407.8,196.6–704.8,217.6 (297.0×21.0) | 807.0,193.4–923.0,221.4 (116.0×28.0) `⏳ 확인 대기` | 글자 오른쪽에서 배지까지 102.17, 같은 줄 | 0 | 다크 15.80, 라이트 19.42 |
| 1440×900 | 13 | 407.8,376.6–830.9,397.6 (423.0×21.0) | 861.8,373.4–923.0,401.4 (61.2×28.0) `ℹ 막힘` | 글자 오른쪽에서 배지까지 30.97, 같은 줄 | 0 | 배지 다크 7.11, 라이트 4.85 |
| 1440×900 | 16 | 407.8,508.4–817.0,552.4 (409.2×44.0) | 861.8,516.4–923.0,544.4 (61.2×28.0) `ℹ 막힘` | 글자 오른쪽에서 배지까지 44.78, 같은 줄 | 0 | 배지 다크 7.11, 라이트 4.85 |
| 390×844 | 09 | 81.8,113.5–330.1,160.1 (248.3×46.6) | 29.0,174.7–145.0,202.7 (116.0×28.0) `⏳ 확인 대기` | 제목 상자 아래 12.0 | 0 | 다크 15.80, 라이트 19.42 |
| 390×844 | 13 | 81.8,469.5–344.2,516.1 (262.4×46.6) | 29.0,530.7–90.2,558.7 (61.2×28.0) `ℹ 막힘` | 제목 상자 아래 12.0 | 0 | 배지 다크 7.11, 라이트 4.85 |
| 390×844 | 16 | 81.8,766.5–361.0,834.5 (279.2×68.0) | 29.0,846.5–90.2,874.5 (61.2×28.0) `ℹ 막힘` | 제목 상자 아래 12.0 | 0 | 배지 다크 7.11, 라이트 4.85 |

단계 09의 `있음` 두 글자는 한 줄 조각 안에 있다. 390 화면에서 둘째 줄은 `있음'`이고 배지는 그 다음 줄이다. 단계 13은 `토요일` 다음 줄에 `오후 3시 모임 제안'`이다. 배지 `scrollWidth`와 `clientWidth`의 차이는 1 이하이다. 단계 16을 단계 09에 맞춰 스크롤하면 1440에서 배지 중심의 맨 위 요소는 확인 카드 제목이고, 390에서 배지 상자는 뷰포트 아래다. 그 행의 제목과 배지 겹침은 0이다.

## 스크린샷

1440 비교 그림은 2896×900이다. 다크 왼쪽은 `handoff/ux-refs/omp/omp-tui-run.png`를 1440×900 안에 두고 여백은 rgb(13, 15, 18)이다. 라이트 왼쪽은 `handoff/ux-refs/chatgpt/assistant-ui-chatgpt-clone-light.png` 1440×900이다. 간격은 16px이고 오른쪽은 하네스 1440×900이다. 390 파일은 390×844 뷰포트이다. 네 수정 후 화면에서 단계 09 제목은 `커피 관심 있음'`까지 보이고 배지 `확인 대기`와 떨어져 있다. 선택 행은 라이트에서 검은 배경에 흰 글자이고 다크에서 밝은 배경에 어두운 글자이다.

## 시험

`/home/box/gate-venv-t/bin/python -m pytest <대상> -q -p no:cacheprovider`로 한 번에 한 묶음씩 실행했다. 문서 시험은 `-n 2`이고 브라우저를 띄우는 시험은 xdist 없이 실행했다.

| 대상 | 결과 |
| --- | --- |
| `web/harness/tests/test_step_list_title_badge.py` | 2 passed, 8.96s |
| `gateway/tests/test_properties_table_format.py` `test_properties_test_paths.py` `test_properties_nodes_exist.py` `test_docs_property_ids_defined.py` `test_design_docs_property_refs.py` | 120 passed, 종료 코드 0 |
| `web/harness/tests/test_harness_declutter.py` `test_ui.py` `test_ui_overhaul.py` `test_audit_states.py` | 18 passed, 7.28s |
| `web/harness/tests/test_taint_label_korean.py` `test_reason_korean_first.py` | 4 passed, 28.87s |
| `web/harness/tests/test_step_258_badges.py` | 3 passed |
| `web/harness/tests/test_step_badge_restart.py` | 2 passed, 2 failed, 합산 43.36s |
| `scripts/ui_spec_check.py --screen harness` | PASS, 종료 코드 0. 하드코딩 색 없음. dark `--text`/`--bg` 15.80:1, light `--text`/`--bg` 19.42:1 |
| `scripts/ui_xss_lint.py` | 종료 코드 0. FAIL 0 |

`test_live_p724_same_seed_audit_root`는 시드 42 재현을 두 번 실행해 노드 집합 gateway, private-A, private-B, private-C, shared의 감사 루트가 같다. 시나리오 시험은 이 하나다.

`test_live_p693_reload_badges`는 `painted[number]["mark"]`가 `wait`이고 기대가 `info`라 실패한다. `test_live_p693_browser_reload`는 완료 실행 배지 글자에 `ℹ 마침`이 없어 실패한다. 두 단언은 `harness.js`가 만든 문구와 `data-mark`를 본다. `harness.js`는 `6f0e143eb3ff98e3e5cc871fea488640924f0e4d`와 같다. 기대값은 바꾸지 않았다.

M1 18단계 감사 루트와 공식 S1~S3 핀 모듈은 이 diff에 없다. 기대값은 바꾸지 않았다. `gateway/gateway` 제품 코드 변경이 없다. `run_mutants.py`, `ci_mutants_sharded.py`, `scripts/ci_gate.sh`, `scripts/final4.sh`는 실행하지 않았다. 변이 검사는 필요하지 않으며 통합 담당의 `handoff/hr/mutlock2.sh --shards 3` 대상이 아니다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `e3e993c0638f6208c55cfd7aeea48f5ed25aafae` | 보고서 초안 |
| `47b769309a4e5297db6639d97c036c9bd559316f` | 수정 전 1440·390 화면 |
| `3979b863ea3b7e538f3ccd342ad68a712221071e` | 단계 목록 그리드와 배지 줄 |
| `ed40b0aca97e8d2bd87c20ff191e9489ab4b70cc` | 제목 어절 줄바꿈 |
| `6c6c24d4d5414d601fc256aca19952be48b9223f` | 수정 후 화면, `LIVE-P724`, 시험 |

push 하지 않았다. 측정과 시험의 서버는 스크립트가 종료되며 자기 프로세스 그룹을 거뒀다. 다른 부모의 `mesh.node`는 남겼다.

## 보고서 커밋

결과 본문 커밋은 `1c2308e8b2690a0e61aa7fcde020567a6ea4cfa3`이다.
