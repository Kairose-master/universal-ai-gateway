보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/harness/static/harness-tokens.css` | `web/chat/static/harness-shell.css`의 `:root` 토큰 블록과 바이트가 같은지. 외부 주소가 없는지. |
| `web/harness/static/harness.css` | 주인 열 프레임 카드, 단계 타임라인, 감사 해시 칩, 하단 상태 표시줄. 밝은·어두운 테마 대비. 색만으로 상태를 전하지 않는지. 본문이 뷰포트 높이에 고정되고 상태 표시줄이 그 아래에 있는지. |
| `web/harness/static/harness.js` | `renderStatusBar`가 같은 입력에 같은 문자열을 내는지. 칸의 값이 `/plaza/api/state`와 `/plaza/api/audit` 응답 필드인지. 없는 칸을 숨기는지. `sha256:` 접두 7자를 뗀 뒤 16진수 앞 8자만 보여 주는지. 확인 버튼 활성 규칙과 `POST /plaza/api/confirm` 경로가 그대로인지. 서명·토큰·키를 찍지 않는지. |
| `web/harness/static/index.html` | 토큰 스타일 연결, 카드·타임라인·상태 표시줄 뼈대. 인라인 스크립트·폼·외부 주소가 없는지. |
| `web/harness/tests/test_ui_style.py` | LIVE-P585 네 가지. 토큰 일치, 상태 표시줄 재현, 확인 규칙, 외부 주소·인라인 스크립트 0건. |
| `web/harness/tests/test_ui.py` | 파이썬 폴백 문자열을 새 마크업과 맞춘 범위. `test_live_p576_no_external_calls`의 같은 출처 주소 목록에 `harness-tokens.css`가 들어갔는지. 확인 활성 기대값, 여섯 경로, 비밀값 부재 기대값이 그대로인지. |
| `security/properties.md` | 끝에 더한 LIVE-P585 정의와 시험 노드. 기존 행은 그대로다. |
| `handoff/q741-report.md` | 기준 SHA, 현재 DOM, 실행 결과. |

기준 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD`는 작업 사본을 만든 시점의 `4078f67a1e54998236efed2115ad0d5cbf5be468`이다. 그 커밋에서 `integration/r21:web/harness/static/index.html`과 `integration/r21:web/chat/static/harness-shell.css`의 `cat-file -e`는 둘 다 성공했다. 첫 조회 시점의 `7d3293953bff22eacae3ba6ec497bd9d284fbef5`에는 두 경로가 없었고, 이어서 같은 브랜치가 `4078f67`로 이동한 뒤 두 경로가 생겼다. 작업 브랜치는 `q741-harness-ui-style`이다.

속성 ID는 LIVE-P585다. 화면 구현 커밋은 `072b8da3e038fad120e1838d97820aa92892c106`이다.

## 현재 DOM과 그리기 함수

기준 커밋의 시연 화면은 `web/harness/static/index.html` 한 페이지다. `main#harness` 안에 머리, 주인, 단계, 확인, 감사가 있다.

| 영역 | DOM | 그리기 |
| --- | --- | --- |
| 머리 | `header.page-header`, `h1`, `p.run-meta`, `#advance`, `#reset` | `renderHeader` |
| 주인 | `#owners` > `.owner-columns` > `section.owner-column` 세 개. 각각 `h3`, 어댑터 `select`, `button[data-action=attach]`, `p.attach-badge` | `renderOwners` |
| 단계 | `#steps` > `p.status-legend` > `ol.step-list` > `li`. 배지 글자는 `done`, `ready`, `waiting_confirm`, `blocked` | `renderSteps` |
| 확인 | `#confirms` > `.confirm-row` > `.confirm-item` 세 개. `button[data-action=confirm]` | `renderConfirms`. 활성은 `confirmEnabled` |
| 감사 | `#audit` > `dl.audit-summary`, `ul.node-roots` 또는 빈 문장, `.table-wrap` > `table` | `renderAudit`, `renderRow` |
| 전체 | `#harness`의 `innerHTML` | `renderHarness`가 위 함수를 이어 붙인다. `paint`가 교체한다 |

호출은 `ROUTES`의 여섯 경로뿐이다. `GET /plaza/api/state`, `POST /plaza/api/attach`, `POST /plaza/api/advance`, `POST /plaza/api/confirm`, `GET /plaza/api/audit`, `POST /plaza/api/reset`.

기준 화면에는 상태 표시줄 요소가 없다. 주인 열은 인셋 배경의 칸이고 프레임 카드 제목줄이 없다. 단계 목록은 격자 행이다. 확인이 다른 주인 차례일 때의 이유 문장은 없다.

적용 뒤 `renderHarness`는 `renderStatusBar`를 이어서 붙인다. `paint`는 `#statusbar`를 `document.body`의 마지막 칸으로 옮긴다. 정적 HTML의 푸터는 `main` 안에 있고 `tabindex`가 없다. 그린 뒤의 푸터에만 `tabindex="0"`이 붙는다. 주인 제목줄은 주인 이름, 꽂힌 어댑터 칩, `attach_hash` 앞 8자, 확인 칩(`⏳ 확인 대기`, `✓ 확인 완료`, `· 미진행`)이다. 단계 `ol`은 세로 타임라인이고 순번은 단계의 `n`이다. 배지 글자는 `done`, `ready`, `waiting_confirm`, `blocked`다. 감사 표 위에는 체인 검증 한 줄과 해시 칩이 있다. 다른 주인 차례의 확인 칸은 `p.confirm-reason`에 `owner-A 차례예요` 같은 문장을 버튼 위에 둔다. 활성 규칙은 `confirmEnabled` 그대로다.

## 계획과 레퍼런스

계획서 §2를 따랐다. 상태는 글자와 기호를 같이 쓴다. 순번은 단계의 `n`만 쓴다. 진입 애니메이션은 넣지 않는다. 본문 글꼴은 하네스 정적 디렉터리에 Pretendard 파일이 없어 `system-ui`를 유지하고, 해시와 상태 표시줄은 `ui-monospace`다. 색은 기존 하네스 토큰을 유지하고 셸 토큰은 `harness-tokens.css`로 가져온다. `harness-shell.css`의 `:root`는 레이아웃 토큰 한 블록이다. 값은 이스케이프한 뒤 문자열로 그린다. 기존 `renderHarness`가 마크업 문자열을 내고 LIVE-P576이 그 바이트를 비교한다.

§4의 하단 상태 표시줄 형식을 이 화면에 맞춘다. 문자는 `π › 하네스 › 주인 n/3 꽂힘 › 단계 k/N › 감사 체인 ✓ <해시 앞 8자> › seed 42`다. `summary.ok`가 false이면 기호 자리에 `fail`을 쓴다. 응답에 없는 칸은 빠진다.

§5에서 이 브리프의 소유는 `web/harness/static/harness-tokens.css`, `harness.css`, `index.html`이다. 브리프 본문이 `harness.js`의 상태 표시줄 함수, `web/harness/tests/test_ui_style.py`, `security/properties.md` 추가를 수용 기준에 포함하므로 그 파일도 고친다. `gateway/gateway`는 고치지 않는다.

레퍼런스를 열었다. `ux-refs/omp/readme-irc-poster.png`는 제목줄이 있는 프레임과 하단 `π ›` 상태 표시줄이다. `ux-refs/omp/readme-advisor-poster.png`는 같은 하단 모노스페이스 상태 표시줄이다. `ux-refs/chatgpt/open-webui-right-panel.png`는 카드가 가로로 놓이고 숫자와 설명이 글자로 있는 패널이다. UI UX Pro Max 디자인 시스템은 외부 글꼴과 가로 스크롤 여정을 제안했다. 외부 주소 금지와 계획서 §2 때문에 그 글꼴과 여정 패턴은 쓰지 않고, 대비·초점·키보드·줄어든 움직임 항목을 따른다. 확인 상태 기호는 브리프가 정한 `⏳`, `✓`, `·`을 쓴다.

## 선택자

`test_live_p576_no_external_calls`의 주소 목록이 스타일시트 추가로 깨졌다. 기대 목록을 `/plaza/static/harness-tokens.css`, `/plaza/static/harness.css`, `/plaza/static/harness.js`로 맞췄다. 같은 출처 경로이고 외부 주소 검사는 그대로다.

LIVE-P576은 `renderHarness` 바이트를 `test_ui.py`의 파이썬 폴백과 비교한다. 폴백에 상태 표시줄, 카드 제목, 확인 이유, 해시 칩, `sha256:` 접두 처리를 같은 순서로 넣었다. 확인 버튼의 속성 순서는 `aria-label`, `data-enabled`, 필요하면 `disabled`다. 확인 활성 케이스, 여섯 경로, 비밀값 부재, 대비 쌍, 오류 문장 기대값은 그대로다.

## 화면 캡처

서버는 작업 사본에서 `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. /home/box/gate-venv-t/bin/python -m web.harness.server --port 0`로 띄웠다. 수신 주소는 `127.0.0.1:43889`이다. 밝은 테마는 `shot-url.sh`로 1440×900과 390×844를 찍었다. 어두운 테마는 같은 headless shell에 `prefers-color-scheme: dark`를 주고 찍었다. 캡처가 끝난 뒤 PID 397503만 종료했다. 포트 43889는 비었다.

실행은 seed 42, run_id m9, 단계 18이다. 꽂기는 owner-A openai `146977eb`, owner-B anthropic `10a9e388`, owner-C mcp `92b500b1`이다. 셀렉트의 기본 표시는 anthropic이고, 제목줄의 어댑터 이름은 꽂기 응답의 `adapter`다. 첫 실행은 단계 3에서 owner-A `waiting_confirm`에 멈춘다. 이어서 확인과 실행을 반복하면 `done`이 true가 되고 `next`는 null이다. 그때 감사 `summary.ok`는 false이고 정렬상 첫 노드 `gateway` 값은 `sha256:5a2a58010`이다. 표시줄은 그 문자열에서 접두를 떼고 `5a2a5801`을 보여 준다.

| 상태 | 1440 | 390 | 상태 표시줄 |
| --- | --- | --- | --- |
| 꽂기 전 | `q741-before-1440.png` | `q741-before-390.png` | `π › 하네스 › 주인 0/3 꽂힘 › 단계 1/18 › 감사 체인 ✓ 00000000 › seed 42` |
| 3주인 꽂힘 | `q741-attached-1440.png` | `q741-attached-390.png` | `π › 하네스 › 주인 3/3 꽂힘 › 단계 1/18 › 감사 체인 ✓ 00000000 › seed 42` |
| 확인 대기 | `q741-waiting-1440.png` | `q741-waiting-390.png` | `π › 하네스 › 주인 3/3 꽂힘 › 단계 3/18 › 감사 체인 ✓ 91697228 › seed 42` |
| 전체 완료 | `q741-complete-1440.png` | `q741-complete-390.png` | `π › 하네스 › 주인 3/3 꽂힘 › 단계 18/18 › 감사 체인 fail 5a2a5801 › seed 42` |

확인 대기 화면에서 주인 A 칩은 `⏳ 확인 대기`이고 주인 B·C 칩은 `· 미진행`이다. 주인 B·C 확인 칸에 `owner-A 차례예요`가 보인다. 실행 버튼은 비활성이다. 완료 화면의 확인 칩은 `✓ 확인 완료` 세 개이고 실행 버튼은 비활성이다. 어두운 테마는 `q741-waiting-dark-1440.png`, `q741-waiting-dark-390.png`, `q741-complete-dark-1440.png`, `q741-complete-dark-390.png`에 있다. 두 어두운 상태에서 확인 칩, 이유 문장, 상태 표시줄은 밝은 테마와 같은 글자였다.

어두운 확인 대기와 완료에서 `documentElement.scrollWidth`와 `clientWidth`가 같다. 1440에서는 둘 다 1440이고 `#harness`는 1105와 1105다. 390에서는 문서와 `#harness`가 모두 390이다. 390 폭의 상태 표시줄은 한 줄이라 표시줄 안에서 가로로 움직이고, 페이지 너비는 뷰포트와 같다.

`ux-refs/current`에 하네스 광장 캡처는 없다. 그 디렉터리의 파일은 `chat-M1-1440.png`, `chat-W1-1440.png`, `chat-W2-1440.png`, `chat-W2-390.png`, `plaza-mesh-split-step5-1440.png`이다. 이 브리프의 캡처는 6항의 네 상태다. 채팅 화면 파일은 고치지 않았다.

## 시험

| 검증 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest web/harness web/chat -q -n 4` | 147건 통과. 최종 트리에서 다시 실행했다 |
| `web/harness/tests/test_ui.py`와 `test_ui_style.py` | 13건 통과. LIVE-P576, LIVE-P585 |
| `scripts/ci_gate.sh --only pytest` | 1628건 통과, 실패 0, 건너뜀 1, 오류 0. 221초. 변이·roots·gitleaks·p23·rerecord·diffcheck는 SKIP. OVERALL PASS. 로그 `/tmp/q741-ci` |
| `git diff --check` | 공백 오류 0건. 구현 커밋 직전 |

변이 검사는 실행하지 않았다. `gateway/gateway` 변경이 없어 이 브리프 범위에서는 변이 검사가 필요하지 않다. 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 실행한다.

## 커밋

구현 커밋은 `072b8da3e038fad120e1838d97820aa92892c106`이다. 검증 결과를 기록한 보고서 커밋은 `d87cafc15891d5dcbb4451ffd2254bd40567e660`이다. 브랜치는 `q741-harness-ui-style`이다. 푸시와 배포는 하지 않았다.
