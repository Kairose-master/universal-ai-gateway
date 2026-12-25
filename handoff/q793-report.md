보안 감사 대상

변경 파일: `web/chat/static/harness-composer.js`, `web/chat/static/harness-composer.css`, `web/chat/static/harness-shell.js`, `web/chat/static/harness-shell.css`, `web/chat/tests/test_composer_overhaul.py`, `security/properties.md`, `handoff/ux-refs/after/q793-composer-1440-dark.png`, `handoff/ux-refs/after/q793-composer-1440-light.png`, `handoff/ux-refs/after/q793-composer-390-dark.png`, `handoff/ux-refs/after/q793-composer-390-light.png`, `handoff/ux-refs/after/q793-composer-1440-dark-hero.png`, `handoff/q793-report.md`.

감사자가 볼 지점:

- 슬래시 명령의 실행 경로와 전송 경로는 그대로다. Enter는 전송, Shift+Enter는 줄바꿈, `isComposing` 또는 keyCode 229는 무시, 목록이 열려 있으면 ArrowUp·ArrowDown·Enter·Escape가 목록 동작이다. `#composer`는 DIV라 `requestSubmit`은 호출되지 않고 `sendDraft`가 전송한다. `requestSubmit` 호출 식은 1곳이다.
- 안내 문장은 기존 두 문장이다. 예시 `예시 응답입니다. 서명은 오너 CLI가 합니다.` 실제 `실제 비서 응답입니다. 서명은 오너 CLI가 합니다.`
- `실제 AI: 재현 보장 없음`은 `data-live="true"`일 때만 보인다. 모드 칩은 `모드 예시` 또는 `모드 실제`, 모델 칩은 `모델` 뒤에 값 또는 `기록 없음`이다.
- 보내기 버튼 글자는 `↑`, aria-label은 `보내기`이다. SVG 네임스페이스 주소는 넣지 않았다. 네 파일에 `http`, `fetch(`, `innerHTML`, `<form`은 없다.
- `harness-shell.css`의 `:root` 블록은 `web/harness/static/harness-tokens.css`와 같다. 다크·라이트 색은 `harness-composer.css`의 `:root[data-theme]`에만 있다. 셸에 두 번째 `:root`나 색 상수를 넣지 않았다. LIVE-P585가 이 일치를 본다.
- 상태 표시줄 마크업은 `renderHarnessStatus` 그대로다. 셸 스크립트는 `classList`와 `setAttribute`가 있을 때만 `is-terminal`과 `aria-live="polite"`를 붙인다.
- 860px 이하에서 입력창은 `position: fixed`이고 bottom은 키보드 픽셀 + `--statusbar-h`(28px) + `env(safe-area-inset-bottom)`이다. 스레드 `padding-bottom`은 입력창 높이 + 키보드 픽셀 + 8px이다. 넓은 화면에서는 인라인 값을 비운다.
- 입력 높이 상한은 기존 6줄에서 8줄로 바뀌었다. 브리프가 최대 8줄을 요구한다. 단계 이동 코드는 이 네 파일에 없다.
- M1 18단계 감사 루트, S1~S3 핀, 서버 판정, 기존 LIVE 기대 문구는 바꾸지 않았다. 새 시나리오 감사 루트 시험은 없다. 시드 42의 기존 시험이 재현 확인을 맡는다. 시험 모듈 첫 줄의 속성 ID는 (속성 ID 없음)이고 정의는 LIVE-P640이다.
- `gateway/gateway` 제품 코드는 바꾸지 않았다. 변이 검사는 필요하지 않고 실행하지 않았다. 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 돌린다.
- 사이드바 폭 토큰은 248px, 상태 표시줄 높이는 28px이다. 규격 문서는 260px과 24px이다. LIVE-P585가 광장 토큰과 셸 `:root`를 묶으므로 이 값을 유지한다.
- `theme.js`와 `kg-theme` 기록, `#plaza-game`의 `mount`/`update`, 사이드바 `광장`→`/plaza/`·`감사`→`/plaza/#audit`는 `index.html` 쪽이라 이 범위에 없다. 채팅의 `data-theme`는 기존 `app.js`가 `chat-theme`로 설정한다.

## 기준

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `0f62ad153d306029c4f8a5cb92949ba8cf0677ca`이다. 작업 사본 `/workspace/kakao-gateway/wt-q793` 브랜치 `q793-ui-chat-composer`의 시작도 같은 커밋이다. `f10a87364a1d8675483d64fc48c9004e0a211f36`의 자손이다. 동결일은 2026-12-09이다. push는 하지 않았다.

| 커밋 | 내용 |
| --- | --- |
| `ac29202c29ab25a8617c90a7377ea66144f138d6` | 동작 초안 |
| `c774d0b3732468aefaba6ca34e63bdf8933aa93d` | 입력창·셸 모양 |
| `7c51875ef7f64a659506eddda39c56ddbdf6b652` | LIVE-P640 시험과 셸 색 상수 제거 |
| `e915384939d3a1d2fe7d102364658288c8190ad7` | 좁은 화면 여백, 스크린샷 |
| `a414b8fd39e795f62b3e771c99c81cae4f2e7921` | 보고서 본문 |

이 SHA를 표에 적은 커밋이 브랜치 끝이다.

## 유지한 동작

`composerKeyAction`은 Enter를 전송, Shift+Enter를 줄바꿈으로 둔다. 조합 중 Enter와 keyCode 229는 무시한다. 명령 목록이 열려 있으면 ArrowDown은 `palette-next`, ArrowUp은 `palette-prev`, Enter는 `palette-run`, Escape는 `close-palette`이다. 목록이 닫혀 있으면 화살표는 `none`이다.

`/`로 시작하면 `/시나리오`, `/비서`, `/광장`, `/감사`, `/내보내기`가 뜬다. 광장·감사·내보내기는 같은 이름 탭이나 내보내기 컨트롤이 있을 때만 활성이다. 비활성 설명은 `사용할 수 없음`이다. `/시나리오`와 `/비서`는 하위 목록을 연다. 시나리오는 `openScenario`, 비서는 라디오 `change`, 광장·감사는 탭 클릭, 내보내기는 기존 컨트롤 클릭이다. 선택 뒤 입력은 비운다. 빈 입력은 `sendEnabled`가 거짓이다.

상태 표시줄은 비서, 예시/실제, 시나리오, 허용·대기·거부 개수, 감사 체인 앞 8자, 오염 최고, seed를 잇고 null 칸은 생략한다.

단계 스크롤은 `app.js`, M1 단계 표시는 `m1.js`가 맡는다.

## 바꾼 모양

규격 §2 값을 `harness-composer.css`에 그대로 두었다. 다크 `--bg #0d0f12` `--surface #14171c` `--surface-2 #1b1f26` `--border #2a3039` `--text #e7e9ee` `--muted #8e97a6` `--accent #7aa2f7` `--ok #3fb950` `--wait #d6a21a` `--deny #f2564b` `--info #58a6ff` `--code-bg #0a0c0f`. 라이트 `--bg #ffffff` `--surface #f7f7f8` `--surface-2 #ececf0` `--border #e3e3e8` `--text #0d0d0f` `--muted #5f6673` `--accent #3b5bdb` `--ok #1a7f37` `--wait #9a6700` `--deny #cf222e` `--info #0969da` `--code-bg #f3f4f6`. 공통 `--radius 12px`, `--gap 8px`, `--font-ui "Pretendard", "Noto Sans KR", system-ui, sans-serif`, `--font-mono ui-monospace, "JetBrains Mono", "D2Coding", Menlo, monospace`. 입력 모서리는 `calc(var(--radius) * 2)`라 24px, 칸 최소 높이는 52px, 보내기 버튼은 44px 원형, 글자 색은 `--bg`, 배경은 `--accent`이다. 명령 목록은 13px 모노스페이스이고 선택 줄은 배경 `--text`, 글자 `--bg`이다.

대비(WCAG 상대 휘도, 본 세션에서 계산): 다크 본문 15.80, 다크 흐림 6.51, 다크 보내기 7.62, 라이트 본문 19.42, 라이트 흐림 5.78, 라이트 보내기 5.67. 모두 4.5 이상이다. 포커스 링은 2px `--accent`이다. `prefers-reduced-motion`이면 전환 시간을 0으로 둔다.

390px 측정(Playwright, `http://127.0.0.1:18793/?scenario=W2`, `domcontentloaded` 후 800ms, 페이지 오류 0): 다크 예시에서 입력창 높이 161px, 스레드 여백 169px, 메시지 영역 아래와 입력창 위 간격 8px, 겹침 0, `position: fixed`, `bottom` 28px, `data-live` false, 안내 `display: none`. 라이트 실제에서 높이 190px, 여백 198px, 간격 8px, 겹침 0, 안내 표시, 칩 `모드 실제`와 `모델 기록 없음`. 메시지를 끝까지 스크롤하면 `scrollTop` 3296이 최대 스크롤과 같고 마지막 카드 아래 575px가 메시지 영역 아래 584px 안에 들어온다. 1440px에서는 `position: relative`, 스레드 인라인 여백 0, 메시지 아래와 입력창 위가 맞닿는다. 히어로에서 목록 글꼴은 `ui-monospace, "JetBrains Mono", D2Coding, Menlo, monospace`, 선택 줄 배경 `rgb(231, 233, 238)`, 글자 `rgb(13, 15, 18)`이다. 스크린샷을 찍은 뒤 서버 PID 1647139를 종료했다.

## UI 문제 목록

`media/harness-plaza/script.md`의 1~11은 광장과 메모리 지도다. 12는 결제 카드의 금액 배치이고 판정 카드 파일에 있다. 13은 `/api/live-state` 폴링과 광장 탭 링크이고 `app.js`와 `index.html`에 있다. 이 브리프의 수정 범위는 입력창과 하네스 셸이다. 1~13은 그대로 남아 있다.

## 레퍼런스 비교

| 기준 | 같은 점 | 다른 점 |
| --- | --- | --- |
| `ux-refs/omp/omp-tui-slash.png` | `/`를 치면 명령 목록이 입력 위에 모노스페이스로 뜨고 위아래·Enter로 고른다. 상태 표시줄이 모노스페이스이다. | OMP 선택 줄은 청록 글자이다. 이번 선택 줄은 다크에서 배경 `#e7e9ee`, 글자 `#0d0f12`이다. 명령은 `/시나리오 /비서 /광장 /감사 /내보내기`이다. |
| `ux-refs/chatgpt/assistant-ui-chatgpt-clone-light.png` | 입력 칸 모서리 24px, 최소 높이 52px, 보내기 자리가 44px 원형이다. | 레퍼런스는 빈 화면 가운데의 좁은 알약과 플러스·음성 버튼이다. 이번 입력창은 대화 하단 전체 폭이고 버튼 글자는 `↑`이다. 아래에 모드·모델 칩과 `data-live` 안내가 있다. |
| `ux-refs/current/chat-W2-1440.png` | W2 결제 카드, 판정 문구, 대화 목록, 세션 패널이 같다. | 개편 전은 사각 입력과 `보내기` 버튼이다. 이번 화면은 둥근 입력, 원형 `↑`, 하단 모노 상태 표시줄, 규격 토큰이다. |

## 스크린샷

서버는 작업 사본에서 `CHAT_PORT=18793`으로 띄웠다. 뷰포트는 1440x810과 390x810, 배율 1, `localStorage`의 `chat-theme`와 `kg-theme`를 맞춘 뒤 `documentElement.dataset.theme`을 확인했다. 라이트 두 장과 히어로는 `liveSelected`를 참으로 두고 `harnessComposer.syncNotice()`를 호출했다. 히어로는 `#draft`에 `/`를 넣었다.

| 파일 | 폭 | 테마 | 측정 |
| --- | --- | --- | --- |
| `handoff/ux-refs/after/q793-composer-1440-dark.png` | 1440x810 | dark | 칸 52px, 모서리 24px, 버튼 44px 원형, `data-live` false, 안내 숨김, 칩 `모드 예시` |
| `handoff/ux-refs/after/q793-composer-1440-light.png` | 1440x810 | light | 같은 치수, `data-live` true, 안내 표시, 칩 `모드 실제` |
| `handoff/ux-refs/after/q793-composer-390-dark.png` | 390x810 | dark | `position: fixed`, bottom 28px, 여백 169px, 겹침 0 |
| `handoff/ux-refs/after/q793-composer-390-light.png` | 390x810 | light | `position: fixed`, bottom 28px, 여백 198px, 겹침 0, 안내 표시 |
| `handoff/ux-refs/after/q793-composer-1440-dark-hero.png` | 1440x810 | dark | 명령 목록 열림, 선택 줄 반전, `data-live` true |

## 시험

| 명령 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest web/chat -q -n 4` | 132 passed in 9.99s, 종료 코드 0 |
| 같은 파이썬으로 `gateway/tests/test_properties_table_format.py`, `test_properties_test_paths.py`, `test_properties_nodes_exist.py`, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_report_commit_shas.py`, `web/harness/tests/test_ui_style.py::test_live_p585_tokens_match_chat` (`-p no:xdist`) | 수집 122건(LIVE-P585 1, design refs 23, docs ids 94, 표·경로·노드·보고서 SHA 각 1). 진행 표시 122개가 통과 점이고 종료 코드 0. pytest가 요약 한 줄을 출력하지 않았다. |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t bash scripts/ci_gate.sh --only pytest` | 2026-12-04T16:45:34+09:00 시작, 2026-12-04T16:47:29+09:00 PASS, 115초, 종료 코드 0. 게이트 표는 1713 passed, 0 failed, 1 skipped, 0 errors. pytest 로그는 1713 passed, 1 skipped, 34 xfailed in 114.28s. 로그 디렉터리는 `/tmp/tmp.8jdUGLdJ1F`. |

변이 단계(`run_mutants.py`, `ci_mutants_sharded.py`, `ci_gate.sh`의 mutants)는 실행하지 않았다. `gateway/gateway`가 바뀌지 않아 필요하지 않다.
