# 화면 규격 점검 기준 결과

통합 기준은 `344f705a07cebe9f242cffe7235921fc64ec7d4f`다. 세 화면의 정적 소스를 `python3 scripts/ui_spec_check.py`로 검사했다. 화면별 실행과 전체 실행의 종료 코드는 모두 1이다. `--json`으로 연이어 실행한 결과를 `cmp`로 비교해 바이트 일치를 확인했다. `--list`는 0, `--screen unknown`은 2를 반환했다.

| 화면 | PASS | WARN | FAIL |
| --- | --- | --- | --- |
| chat | 11 | 0 | 17 |
| harness | 7 | 0 | 21 |
| mesh | 7 | 0 | 21 |

대비 표의 대시는 해당 테마에 계산할 수 있는 불투명 색 토큰이 빠졌거나 대비비가 없는 항목을 나타낸다. 대비 판정에는 반올림 전 값에 4.5:1 기준을 적용한다.

## chat

| 점검 항목 | 판정 | 상세 | 대비비 |
| --- | --- | --- | --- |
| 규격 토큰 | FAIL | dark: --bg=#0f1216 (기준 #0d0f12), --surface=#181c22 (기준 #14171c), --surface-2=#20262e (기준 #1b1f26), --border=누락 (기준 #2a3039), --text=누락 (기준 #e7e9ee), --muted=#a3aeb8 (기준 #8e97a6), --accent=#9ec1ff (기준 #7aa2f7), --ok=#7dcea8 (기준 #3fb950), --wait=누락 (기준 #d6a21a), --deny=#f0a0a0 (기준 #f2564b), --info=누락 (기준 #58a6ff), --code-bg=#12161b (기준 #0a0c0f) | — |
| 규격 토큰 | FAIL | dark 공통: --radius=누락, --gap=누락, --font-ui=누락, --font-mono=누락 | — |
| 글자 대비 | FAIL | dark --text / --bg · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | dark --text / --surface · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | dark --text / --surface-2 · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | dark --text / --code-bg · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | PASS | dark --muted / --bg | 8.32:1 |
| 글자 대비 | PASS | dark --muted / --surface | 7.58:1 |
| 글자 대비 | PASS | dark --muted / --surface-2 | 6.75:1 |
| 글자 대비 | PASS | dark --muted / --code-bg | 8.05:1 |
| 규격 토큰 | FAIL | light: --bg=누락 (기준 #ffffff), --surface=누락 (기준 #f7f7f8), --surface-2=누락 (기준 #ececf0), --border=누락 (기준 #e3e3e8), --text=누락 (기준 #0d0d0f), --muted=누락 (기준 #5f6673), --accent=누락 (기준 #3b5bdb), --ok=누락 (기준 #1a7f37), --wait=누락 (기준 #9a6700), --deny=누락 (기준 #cf222e), --info=누락 (기준 #0969da), --code-bg=누락 (기준 #f3f4f6) | — |
| 규격 토큰 | FAIL | light 공통: --radius=누락, --gap=누락, --font-ui=누락, --font-mono=누락 | — |
| 글자 대비 | FAIL | light --text / --bg · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | light --text / --surface · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | light --text / --surface-2 · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | light --text / --code-bg · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | light --muted / --bg · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | light --muted / --surface · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | light --muted / --surface-2 · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | light --muted / --code-bg · 색 토큰 누락 또는 형식 불일치 | — |
| 하드코딩 색 | PASS | 토큰 밖 16진 색 없음 | — |
| 터치 최소 높이 | PASS | 최소 44px 높이 선언 있음 | — |
| 움직임 줄이기 | PASS | 움직임 설정 미디어 규칙 있음 | — |
| 외부 URL | PASS | 외부 URL 없음 | — |
| 외부 스크립트 | PASS | 외부 스크립트 없음 | — |
| 폼 제출 | PASS | 폼 제출 없음 | — |
| 테마 선로딩 | FAIL | head 첫 로딩 요소에 로컬 동기 theme.js 필요 | — |
| 주인 표기 | PASS | 주인 식별자가 남은 정적 문구 없음 | — |

## harness

| 점검 항목 | 판정 | 상세 | 대비비 |
| --- | --- | --- | --- |
| 규격 토큰 | FAIL | dark: --bg=누락 (기준 #0d0f12), --surface=누락 (기준 #14171c), --surface-2=누락 (기준 #1b1f26), --border=누락 (기준 #2a3039), --text=누락 (기준 #e7e9ee), --muted=누락 (기준 #8e97a6), --accent=누락 (기준 #7aa2f7), --ok=누락 (기준 #3fb950), --wait=누락 (기준 #d6a21a), --deny=누락 (기준 #f2564b), --info=누락 (기준 #58a6ff), --code-bg=누락 (기준 #0a0c0f) | — |
| 규격 토큰 | FAIL | dark 공통: --radius=누락, --gap=누락, --font-ui=누락, --font-mono=누락 | — |
| 글자 대비 | FAIL | dark --text / --bg · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | dark --text / --surface · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | dark --text / --surface-2 · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | dark --text / --code-bg · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | dark --muted / --bg · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | dark --muted / --surface · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | dark --muted / --surface-2 · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | dark --muted / --code-bg · 색 토큰 누락 또는 형식 불일치 | — |
| 규격 토큰 | FAIL | light: --bg=누락 (기준 #ffffff), --surface=누락 (기준 #f7f7f8), --surface-2=누락 (기준 #ececf0), --border=누락 (기준 #e3e3e8), --text=누락 (기준 #0d0d0f), --muted=누락 (기준 #5f6673), --accent=누락 (기준 #3b5bdb), --ok=누락 (기준 #1a7f37), --wait=누락 (기준 #9a6700), --deny=누락 (기준 #cf222e), --info=누락 (기준 #0969da), --code-bg=누락 (기준 #f3f4f6) | — |
| 규격 토큰 | FAIL | light 공통: --radius=누락, --gap=누락, --font-ui=누락, --font-mono=누락 | — |
| 글자 대비 | FAIL | light --text / --bg · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | light --text / --surface · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | light --text / --surface-2 · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | light --text / --code-bg · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | light --muted / --bg · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | light --muted / --surface · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | light --muted / --surface-2 · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | light --muted / --code-bg · 색 토큰 누락 또는 형식 불일치 | — |
| 하드코딩 색 | PASS | 토큰 밖 16진 색 없음 | — |
| 터치 최소 높이 | PASS | 최소 44px 높이 선언 있음 | — |
| 움직임 줄이기 | PASS | 움직임 설정 미디어 규칙 있음 | — |
| 외부 URL | PASS | 외부 URL 없음 | — |
| 외부 스크립트 | PASS | 외부 스크립트 없음 | — |
| 폼 제출 | PASS | 폼 제출 없음 | — |
| 테마 선로딩 | FAIL | head 첫 로딩 요소에 로컬 동기 theme.js 필요 | — |
| 주인 표기 | PASS | 주인 식별자가 남은 정적 문구 없음 | — |

## mesh

| 점검 항목 | 판정 | 상세 | 대비비 |
| --- | --- | --- | --- |
| 규격 토큰 | FAIL | dark: --bg=누락 (기준 #0d0f12), --surface=누락 (기준 #14171c), --surface-2=누락 (기준 #1b1f26), --border=누락 (기준 #2a3039), --text=누락 (기준 #e7e9ee), --muted=누락 (기준 #8e97a6), --accent=누락 (기준 #7aa2f7), --ok=누락 (기준 #3fb950), --wait=누락 (기준 #d6a21a), --deny=누락 (기준 #f2564b), --info=누락 (기준 #58a6ff), --code-bg=누락 (기준 #0a0c0f) | — |
| 규격 토큰 | FAIL | dark 공통: --radius=누락, --gap=누락, --font-ui=누락, --font-mono=누락 | — |
| 글자 대비 | FAIL | dark --text / --bg · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | dark --text / --surface · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | dark --text / --surface-2 · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | dark --text / --code-bg · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | dark --muted / --bg · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | dark --muted / --surface · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | dark --muted / --surface-2 · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | dark --muted / --code-bg · 색 토큰 누락 또는 형식 불일치 | — |
| 규격 토큰 | FAIL | light: --bg=누락 (기준 #ffffff), --surface=누락 (기준 #f7f7f8), --surface-2=누락 (기준 #ececf0), --border=누락 (기준 #e3e3e8), --text=누락 (기준 #0d0d0f), --muted=누락 (기준 #5f6673), --accent=누락 (기준 #3b5bdb), --ok=누락 (기준 #1a7f37), --wait=누락 (기준 #9a6700), --deny=누락 (기준 #cf222e), --info=누락 (기준 #0969da), --code-bg=누락 (기준 #f3f4f6) | — |
| 규격 토큰 | FAIL | light 공통: --radius=누락, --gap=누락, --font-ui=누락, --font-mono=누락 | — |
| 글자 대비 | FAIL | light --text / --bg · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | light --text / --surface · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | light --text / --surface-2 · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | light --text / --code-bg · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | light --muted / --bg · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | light --muted / --surface · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | light --muted / --surface-2 · 색 토큰 누락 또는 형식 불일치 | — |
| 글자 대비 | FAIL | light --muted / --code-bg · 색 토큰 누락 또는 형식 불일치 | — |
| 하드코딩 색 | PASS | 토큰 밖 16진 색 없음 | — |
| 터치 최소 높이 | PASS | 최소 44px 높이 선언 있음 | — |
| 움직임 줄이기 | PASS | 움직임 설정 미디어 규칙 있음 | — |
| 외부 URL | PASS | 외부 URL 없음 | — |
| 외부 스크립트 | PASS | 외부 스크립트 없음 | — |
| 폼 제출 | PASS | 폼 제출 없음 | — |
| 테마 선로딩 | FAIL | head 첫 로딩 요소에 로컬 동기 theme.js 필요 | — |
| 주인 표기 | PASS | 주인 식별자가 남은 정적 문구 없음 | — |
