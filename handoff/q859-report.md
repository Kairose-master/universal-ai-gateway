보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `web/harness/static/plaza_layout.css` | 800px 이상에서 광장 열을 단계 열 옆에 두고, 무대 높이와 단계 목록 스크롤로 광장 카드가 뷰포트 아래에 밀리지 않게 한다. 광장 제목은 `z-index: 10` |
| `web/harness/static/audit_view.css` | 첫 줄 `@import url("plaza_layout.css");` 만 추가 |
| `web/harness/tests/test_plaza_viewport.py` | LIVE-P705 뷰포트 시험, 시드 42 감사 루트 시험 하나 |
| `security/properties.md` | LIVE-P705 정의와 시험 노드 |
| `handoff/ux-refs/after/q859-plaza-1920-dark.png` | 1920×1080 다크, 확인 배너 열림, 스크롤 0 |
| `handoff/ux-refs/after/q859-plaza-1920-light.png` | 1920×1080 라이트 |
| `handoff/ux-refs/after/q859-plaza-1440-dark.png` | 1440×900 다크 |
| `handoff/ux-refs/after/q859-plaza-1440-light.png` | 1440×900 라이트 |
| `handoff/ux-refs/after/q859-plaza-810-dark.png` | 1440×810 다크 |
| `handoff/ux-refs/after/q859-plaza-810-light.png` | 1440×810 라이트 |
| `handoff/ux-refs/after/q859-plaza-compare-1440-dark.png` | 1440×900, 왼쪽 Open WebUI 참조, 오른쪽 광장 |
| `handoff/ux-refs/after/q859-plaza-compare-1440-light.png` | 1440×900, 왼쪽 assistant-ui 참조, 오른쪽 광장 |
| `handoff/q859-report.md` | 기준 SHA, 측정값, 실행 결과, 커밋 SHA |

유지 파일은 `web/harness/static/harness.css`, `web/harness/static/harness-tokens.css`, `web/harness/static/plaza_game.css`, `web/harness/static/reasons.js`이다. `gateway/gateway`는 범위 밖이다. 판정 배지 문구, 확인 배너 문구, 확인 단추의 카드 안 위치, DOM id, `#plaza-game`, `window.PlazaGame`은 유지한다.

감사자가 볼 지점: 배너가 확인 카드 안에 있는지. 1920×1080에서 배너가 열린 뒤 스크롤 0에 광장 카드 상단과 제목 `광장`이 뷰포트 안에 있는지. 안내 띠, 페이지 머리, 상태 줄이 그 제목을 가리지 않는지. LIVE-P705와 시험 노드가 연결되는지. 시드 42 감사 루트 시험이 한 번이고 두 실행을 비교하는지.

## 목표

확인 배너가 열려 확인 카드가 길어져도 광장 카드와 제목이 1920×1080 뷰포트 안에 남게 한다. 위 표시줄이 광장 제목을 가리지 않게 간격과 높이 상한을 둔다. q854의 한글 설명과 토큰 대비는 유지한다. q849의 배너는 확인 카드 안에 둔다.

## 기준

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `46298ac45dee0bf8142f1042964bf8bcb009b40c`이다. 이 커밋은 `feat/r21-multihost` 팁이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. q854 병합 `03eaa84cd4c5336c370e9fbdf1b3ea591ce7e1d1`은 이 팁의 조상이다. 작업은 그 병합 뒤에 시작했다.

`integration/r21` 로컬 `66c7e54a4c80e57707c178f7e061e537c75725c4`와 `origin/integration/r21` `986bdd8f37527c54197c475876c04da151aee494`에는 q854 병합이 없다. 작업 사본은 q854가 들어 있는 `feat/r21-multihost` `46298ac45dee0bf8142f1042964bf8bcb009b40c`에서 `q859-plaza-cards-visible-viewport`로 분기했다. 동결일은 2026-12-09이다.

## 레이아웃

너비 800px 이상에서 `#steps`와 `#plaza-game`을 한 무대에 나란히 둔다. 무대 높이는 `calc(100dvh - var(--status-h) - 300px)`이고 최소 420px이다. 단계 목록은 `.step-scroll` 안에서 스크롤한다. 확인 카드는 `#steps`의 마지막 칸에 남고 배너는 그 카드 안에 남는다. 공용 메모리는 광장 열 아래에서 최대 112px이다. 광장 제목은 `position: sticky`, `top: 0`, `z-index: 10`, 배경 `var(--surface)`이다. `#harness`는 남은 높이를 쓰고 아래의 확인·감사 구역은 그 안에서 스크롤한다. 800px 미만에는 이 규칙을 적용하지 않는다.

`index.html`의 스타일 주소 목록은 기존 시험이 고정한다. `plaza_game.css`의 첫 두 줄도 기존 시험이 고정한다. 가져오기는 `audit_view.css` 첫 줄에 둔다. 기준 대비 위 유지 파일 네 개의 diff는 비어 있다.

## 측정

확인 배너를 연 뒤 설정을 접고 스크롤을 0으로 둔 값이다. 좌표는 CSS 픽셀이다. 제목의 보이는 높이는 글자 높이 28.8px와 같다. 안내 띠, 페이지 머리, 상태 줄은 제목 중간의 `elementFromPoint`에 걸리지 않는다.

| 화면 | 테마 | 광장 top | 제목 top–bottom | 광장 보이는 높이 | 배너 |
| --- | --- | --- | --- | --- | --- |
| 1920×1080 | dark | 240 | 260.6–289.4 | 643.6 | 뷰포트 안 |
| 1920×1080 | light | 240 | 253.0–281.8 | 643.6 | 뷰포트 안 |
| 1440×900 | dark | 240 | 253.0–281.8 | 463.6 | 뷰포트 안 |
| 1440×900 | light | 240 | 253.0–281.8 | 463.6 | 뷰포트 안 |
| 1440×810 | dark | 240 | 253.0–281.8 | 373.6 | 뷰포트 안 |
| 1440×810 | light | 240 | 253.0–281.8 | 373.6 | 뷰포트 안 |

배너 문구는 `이 확인은 대기 중인 주인의 차례가 아니다. 대기 중인 주인의 확인 버튼을 눌러라.`이다. 브리프의 리허설 값인 1440×810 광장 top 약 720은 이번 측정에서 240이다.

1440×900 비교 그림의 왼쪽은 다크 `handoff/ux-refs/chatgpt/open-webui-right-panel.png`, 라이트 `handoff/ux-refs/chatgpt/assistant-ui-chatgpt-clone-light.png`이다. 오른쪽은 같은 뷰포트의 광장 화면이다. 작업 전에 `omp-tui-run.png`, `readme-hero.png`, `readme-advisor-poster.png`, `open-webui-chat-toolcall.png`, `open-webui-right-panel.png`, `assistant-ui-chatgpt-clone-light.png`를 열었다. UI 작업 전에 `/home/box/.claude/skills/ui-ux-pro-max/SKILL.md`를 읽었다.

## 검사 결과

| 항목 | 결과 |
| --- | --- |
| `scripts/ui_spec_check.py` | 종료 코드 0. PASS 84, FAIL 0, WARN 0 |
| `scripts/ui_xss_lint.py` | 종료 코드 0. FAIL 0. 허용 행 15 |
| `scripts/ui_theme_check.py` 정적 | 종료 코드 1. 검출은 기존 `plaza_game.css` 3–6행의 `--pg-pet-*`, `--pg-ink` 16진 색. `plaza_layout.css` 검출 없음. 그 파일은 유지한다 |
| `web/harness/tests/test_plaza_viewport.py -q -n 2` | 2 passed, 7.03초 |
| `web/harness/tests/test_reason_korean_first.py -q -n 2` | 2 passed, 13.70초 |
| 지정 묶음 `-q -n 2` | 종료 코드 1. FAILED는 `test_live_p598_no_raw_or_signature` 하나. 진행 표시에 x가 하나 있다 |

지정 묶음은 `test_confirm_banner.py`, `test_audit_states.py`, `test_audit_view.py`, `test_ui.py`, `test_ui_overhaul.py`, `test_plaza_avatar_style.py`, `gateway/tests/test_properties_table_format.py`, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_theme_contrast_fixes.py`, `test_ui_spec_check.py`, `test_ui_xss_lint.py`이다.

`test_live_p598_no_raw_or_signature`는 `audit_view.js`와 `audit_view.css`에 `//`가 없어야 한다고 본다. 기준 커밋 `46298ac45dee0bf8142f1042964bf8bcb009b40c`의 `web/harness/static/audit_view.js` 434행에 `//` 주석이 있다. 이 작업은 그 자바스크립트와 시험 기대값을 고치지 않았다. `audit_view.css`에는 `//`가 없다.

시드 42 시험은 `scripts/ui_shots.py`의 `audit_roots`로 서로 다른 임시 디렉터리에서 두 번 실행한다. 노드별 감사 루트가 같고 노드 집합은 gateway, private-A, private-B, private-C, shared이다. M1 18단계 감사 루트와 공식 S1~S3 핀의 기대값은 바꾸지 않았다.

변이 검사는 필요하지 않다. `gateway/gateway` 제품 코드를 바꾸지 않았다. `handoff/hr/mutlock2.sh`, `scripts/ci_gate.sh`, `scripts/final4.sh`는 실행하지 않았다.

## 커밋

| 단계 | SHA |
| --- | --- |
| 보고서 초안 | `c36c9cbb0443b1defcc793658e3e84fb6769501d` |
| 레이아웃 | `2447700bcce67ce2e180276e05e6bb82f8491f6f` |
| LIVE-P705 | `c476799c1c055b4d68582812911ff3d1654328d4` |
| 스크린샷 | `70b616534019a5b997909aad6369a371a561d18f` |
| 실행 결과 | `39ef230d09b7dd42c2b3cad5863d5f734adfd6f2` |
