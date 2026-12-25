# 다크·라이트 화면 점검

기준은 `integration/r21`의 `dba74ed9d3d694996c343c6ce6055492e0eeba97`이다. 정적 점검은 하드코딩 색 선언 51건과 한쪽 테마의 동일 선택자에 대응 선언이 없는 변수 13건을 보고했다. Chromium은 28개 조합에서 배경 방향 불일치 4건과 텍스트 대비 미달 5건을 보고했다. x402와 상태 화면의 테마별 PNG는 두 폭 모두 바이트가 일치했다.

## 재현

```bash
PY=/home/box/gate-venv-t/bin/python
"$PY" scripts/ui_theme_check.py
"$PY" scripts/ui_theme_check.py --browser --out /tmp/q819-theme-shots
"$PY" scripts/ui_theme_check.py --browser --screens chat audit --out /tmp/q819-theme-shots
```

위반 1, 위반 없음 0, 옵션 오류 2를 반환한다. Chromium이 없으면 정적 점검 결과를 반환하고 안내를 출력한다. 브라우저 모드는 Pillow가 필요하다. 캡처는 `kg-theme`과 브라우저의 색 선호를 함께 지정한다. `data-theme`은 제품 스크립트의 적용 결과를 기록한다. 화면 준비에는 루프백의 기존 서버와 시드 42를 사용한다. 감사 표는 세 주인의 연결과 확인을 거쳐 실행이 끝난 상태다.

정적 점검은 `web/*/static`의 CSS와 HTML의 `style` 블록, `web/*/index.html`의 `style` 블록을 읽는다. 테마 팔레트의 변수 값은 선언 위치로 식별한다. 선택자와 미디어 범위별 변수 대응은 정적 검사이며 CSS 상속과 모든 페이지별 스타일시트 조합을 해석하지 않는다. 예를 들어 M1의 다크 값은 `app.css`의 `:root`에서 상속된다.

평균 밝기는 PNG 전체의 sRGB 채널을 가중 평균한 0–255 값이다. 문서 바탕의 계산 색과 평균 밝기가 함께 128 경계의 반대편에 있을 때 배경 방향 불일치로 보고한다. 글자 대비는 뷰포트의 HTML 텍스트 전경과 조상 배경색을 합성해 상대 휘도 비율로 계산한다. 배경 이미지, SVG 내부 페인트, 비활성 제어 요소의 대비는 측정 범위 밖이다. 대비 기준은 규격 §2의 4.5:1이다.

## 화면별 문제와 제안

각 행의 화면만 재현하려면 브라우저 명령에 `--screens`와 첫 열의 코드를 지정한다.

| 화면 | 재현 조건과 관측 | 수정 제안 | 1440px |
| --- | --- | --- | --- |
| 채팅 `chat` | `/?scenario=W2` 라이트. 상세 패널과 스레드의 대기 배지가 `#9a6700` / `#eee9df`에서 4.02:1이다. 정적 표에 오버레이 색 2건과 M1의 라이트 전용 선언 13쌍이 있다. | 대기 배지 바탕을 `--surface`로 바꾼 뒤 두 폭에서 재측정한다. 오버레이와 M1에 공통 토큰을 연결하고 M1도 저장된 테마를 읽게 한다. | [다크](ux-refs/after/q819-chat-1440-dark.png) · [라이트](ux-refs/after/q819-chat-1440-light.png) |
| 하네스 `harness` | `/plaza/`의 연결 전 화면은 두 테마에서 기준을 통과했다. 모바일 사이드바를 열 때 쓰는 `#sidebar-backdrop`에 `rgba(13, 15, 18, 0.45)`가 고정되어 있다. | 양쪽 테마의 오버레이를 팔레트 토큰에 연결한 뒤 열린 사이드바에서 초점과 배경을 확인한다. | [다크](ux-refs/after/q819-harness-1440-dark.png) · [라이트](ux-refs/after/q819-harness-1440-light.png) |
| 메시 지도 `mesh` | M9 `/?step=10` 라이트 1440px. 허용 배지 3개가 `#1a7f37` / `#ececf0`에서 4.31:1이다. | 허용 배지에 `--ok`를 유지하고 바탕을 `--surface`로 지정해 단계 10을 다시 측정한다. | [다크](ux-refs/after/q819-mesh-1440-dark.png) · [라이트](ux-refs/after/q819-mesh-1440-light.png) |
| 감사 `audit` | 완료 후 `/plaza/#audit` 라이트 1440px와 390px. 체인 검증 허용 배지 `.av-verdict`가 `#1a7f37` / `#ececf0`에서 4.31:1이다. | 검증 표시의 바탕을 `--surface`로 지정해 `--ok` 및 사유 배지를 다시 측정한다. | [다크](ux-refs/after/q819-audit-1440-dark.png) · [라이트](ux-refs/after/q819-audit-1440-light.png) |
| 아바타 광장 `plaza` | `/plaza/static/plaza_game_demo.html?freeze=270`. 배경과 HTML 글자는 두 테마에서 기준을 통과했다. 독립 데모는 기기 설정으로 전환하며 `data-theme`이 없다. `.pg-card`에 캐릭터 색 4건이 고정돼 있다. | 독립 데모에 공통 테마 스크립트를 연결한다. 캐릭터 색을 양쪽 팔레트에서 정의하고 SVG의 실제 배경과 채움색을 검증한다. | [다크](ux-refs/after/q819-plaza-1440-dark.png) · [라이트](ux-refs/after/q819-plaza-1440-light.png) |
| 결제 `x402` | 시드 42 B3 녹화 화면 `/`. 라이트 요청에서 1440px 평균 34.07과 바탕 `#101827`이 다크와 같다. | 공통 팔레트의 `--bg`, `--surface`, `--text`로 바탕·카드·본문을 연결하고 테마를 로컬 스크립트로 선택한다. | [다크](ux-refs/after/q819-x402-1440-dark.png) · [라이트](ux-refs/after/q819-x402-1440-light.png) |
| 상태 `status` | M2·B3·W2 자료를 보는 상황판 `/`. 라이트 요청에서 1440px 평균 31.18과 바탕 `#111924`가 다크와 같다. | 상황판 바탕·요약 카드와 상태 표시를 공통 팔레트에 연결하고 테마를 로컬 스크립트로 선택한다. | [다크](ux-refs/after/q819-status-1440-dark.png) · [라이트](ux-refs/after/q819-status-1440-light.png) |

## 레퍼런스 비교

대표 이미지는 화면마다 1440px 캡처 한 장에 `-hero`를 붙였다. 실행 화면과 아바타 광장은 OMP의 다크 화면과 비교했고, 나머지는 라이트 요청에서 얻은 대표 화면을 썼다.

| 화면 | 레퍼런스 | 공통 요소 | 캡처에서 확인한 차이 |
| --- | --- | --- | --- |
| 채팅 | ChatGPT Canvas, 개편 전 W2 | 좌측 세션 탐색, 가운데 스레드, 우측 상세 | 새 캡처에서 결제 금액과 받는 곳을 카드에서 분리해 보여준다. 라이트 대기 배지 대비가 더 필요하다. |
| 하네스 | OMP 실행 화면 | 모노스페이스 상태줄과 단계·도구 정보 | 세 주인의 어댑터 연결과 공용 메모리를 웹 카드에 나눠 표시한다. |
| 메시 지도 | 개편 전 메시 지도 5단계 | 가운데 노드 지도와 양옆 기록 | 현재 10단계 캡처에는 접을 수 있는 탐색 영역과 테마별 배경이 보인다. |
| 감사 | OMP 도구 출력 | 판정 및 실행 세부값을 고정폭 글꼴로 표현 | 노드·판정 필터와 검증 결과가 표 형태로 보인다. |
| 아바타 광장 | 개편 전 메시 지도 | 주인별 노드와 공용 영역 | 아바타와 공용 게시판을 지도 위의 장면으로 표현한다. |
| x402 | OMP 도구 출력 | 상태 코드와 순서가 드러나는 실행 기록 | 요약 카드와 거래 타임라인을 화면에 배치한다. 라이트에서도 같은 다크 팔레트가 보인다. |
| 상태 | Open WebUI 우측 패널 예시 | 다크 배경에 구획을 나눈 정보 패널 | 메시·결제·채팅의 세 요약만 한 줄에 표시한다. 라이트에서도 같은 다크 팔레트가 보인다. |

## 실제 실행 출력

### 정적 CSS

| 판정 | 위치 | 규칙 | 상세 |
| --- | --- | --- | --- |
| 하드코딩 색 | web/chat/static/app.css:570 | .shortcut-help | background: rgb(16 20 26 / 40%) |
| 하드코딩 색 | web/chat/static/app.css:727 | @media (max-width: 860px) / .backdrop | background: rgb(16 20 26 / 40%) |
| 변수 누락 | web/chat/static/m1.css:87 | .m1-demo | --bg (dark 누락) |
| 하드코딩 색 | web/chat/static/m1.css:87 | @media (prefers-color-scheme: light) / .m1-demo | --bg: #ffffff |
| 변수 누락 | web/chat/static/m1.css:88 | .m1-demo | --surface (dark 누락) |
| 하드코딩 색 | web/chat/static/m1.css:88 | @media (prefers-color-scheme: light) / .m1-demo | --surface: #f7f7f8 |
| 변수 누락 | web/chat/static/m1.css:89 | .m1-demo | --surface-2 (dark 누락) |
| 하드코딩 색 | web/chat/static/m1.css:89 | @media (prefers-color-scheme: light) / .m1-demo | --surface-2: #ececf0 |
| 변수 누락 | web/chat/static/m1.css:90 | .m1-demo | --border (dark 누락) |
| 하드코딩 색 | web/chat/static/m1.css:90 | @media (prefers-color-scheme: light) / .m1-demo | --border: #e3e3e8 |
| 변수 누락 | web/chat/static/m1.css:91 | .m1-demo | --text (dark 누락) |
| 하드코딩 색 | web/chat/static/m1.css:91 | @media (prefers-color-scheme: light) / .m1-demo | --text: #0d0d0f |
| 변수 누락 | web/chat/static/m1.css:92 | .m1-demo | --muted (dark 누락) |
| 하드코딩 색 | web/chat/static/m1.css:92 | @media (prefers-color-scheme: light) / .m1-demo | --muted: #5f6673 |
| 변수 누락 | web/chat/static/m1.css:93 | .m1-demo | --accent (dark 누락) |
| 하드코딩 색 | web/chat/static/m1.css:93 | @media (prefers-color-scheme: light) / .m1-demo | --accent: #3b5bdb |
| 변수 누락 | web/chat/static/m1.css:94 | .m1-demo | --ok (dark 누락) |
| 하드코딩 색 | web/chat/static/m1.css:94 | @media (prefers-color-scheme: light) / .m1-demo | --ok: #1a7f37 |
| 변수 누락 | web/chat/static/m1.css:95 | .m1-demo | --wait (dark 누락) |
| 하드코딩 색 | web/chat/static/m1.css:95 | @media (prefers-color-scheme: light) / .m1-demo | --wait: #9a6700 |
| 변수 누락 | web/chat/static/m1.css:96 | .m1-demo | --deny (dark 누락) |
| 하드코딩 색 | web/chat/static/m1.css:96 | @media (prefers-color-scheme: light) / .m1-demo | --deny: #cf222e |
| 변수 누락 | web/chat/static/m1.css:97 | .m1-demo | --info (dark 누락) |
| 하드코딩 색 | web/chat/static/m1.css:97 | @media (prefers-color-scheme: light) / .m1-demo | --info: #0969da |
| 변수 누락 | web/chat/static/m1.css:98 | .m1-demo | --code-bg (dark 누락) |
| 하드코딩 색 | web/chat/static/m1.css:98 | @media (prefers-color-scheme: light) / .m1-demo | --code-bg: #f3f4f6 |
| 변수 누락 | web/chat/static/m1.css:99 | .m1-demo | --accent-ink (dark 누락) |
| 하드코딩 색 | web/chat/static/m1.css:99 | @media (prefers-color-scheme: light) / .m1-demo | --accent-ink: #ffffff |
| 하드코딩 색 | web/harness/static/harness.css:142 | #sidebar-backdrop | background: rgba(13, 15, 18, 0.45) |
| 하드코딩 색 | web/harness/static/plaza_game.css:2 | .pg-card | --pg-pet-a: #d7a96d |
| 하드코딩 색 | web/harness/static/plaza_game.css:3 | .pg-card | --pg-pet-b: #79ba9c |
| 하드코딩 색 | web/harness/static/plaza_game.css:4 | .pg-card | --pg-pet-c: #c6a4d9 |
| 하드코딩 색 | web/harness/static/plaza_game.css:5 | .pg-card | --pg-ink: #242028 |
| 하드코딩 색 | web/status/index.html:7 | :root | background: #111924 |
| 하드코딩 색 | web/status/index.html:7 | :root | color: #edf3fa |
| 하드코딩 색 | web/status/index.html:11 | header a | border: 1px solid #607489 |
| 하드코딩 색 | web/status/index.html:11 | header a | color: #c8e5ff |
| 하드코딩 색 | web/status/index.html:12 | a:focus-visible | outline: 3px solid #93d8ff |
| 하드코딩 색 | web/status/index.html:14 | section | background: #192534 |
| 하드코딩 색 | web/status/index.html:14 | section | border-top: 4px solid #74d6b4 |
| 하드코딩 색 | web/status/index.html:14 | section | border: 1px solid #3b5166 |
| 하드코딩 색 | web/status/index.html:15 | section.issue | border-top-color: #ffbb81 |
| 하드코딩 색 | web/status/index.html:18 | .status | color: #9de6cd |
| 하드코딩 색 | web/status/index.html:19 | .issue .status | color: #ffca9f |
| 하드코딩 색 | web/status/index.html:20 | dt | color: #c1d0df |
| 하드코딩 색 | web/x402view/index.html:8 | body | background: #101827 |
| 하드코딩 색 | web/x402view/index.html:8 | body | color: #eef3ff |
| 하드코딩 색 | web/x402view/index.html:20 | .summary a | border: 1px solid #52647f |
| 하드코딩 색 | web/x402view/index.html:22 | .summary a | background: #1a263b |
| 하드코딩 색 | web/x402view/index.html:26 | .summary a:hover, .summary a:focus-visible | outline: 2px solid #a9f1c6 |
| 하드코딩 색 | web/x402view/index.html:34 | .summary dt | color: #c6d3e9 |
| 하드코딩 색 | web/x402view/index.html:42 | li:target | outline: 2px solid #a9f1c6 |
| 하드코딩 색 | web/x402view/index.html:44 | li | background: #1a263b |
| 하드코딩 색 | web/x402view/index.html:46 | .challenge | color: #ffd58c |
| 하드코딩 색 | web/x402view/index.html:47 | .success | color: #a9f1c6 |
| 하드코딩 색 | web/x402view/index.html:48 | .note | color: #c6d3e9 |
| 하드코딩 색 | web/x402view/index.html:85 | .rec .audit .omitted | color: #c6d3e9 |
| 하드코딩 색 | web/x402view/index.html:89 | .rec th, .rec td | border-bottom: 1px solid #52647f |
| 하드코딩 색 | web/x402view/index.html:102 | .export-link | color: #a9f1c6 |
| 하드코딩 색 | web/x402view/index.html:119 | .transaction | border: 1px solid #52647f |
| 하드코딩 색 | web/x402view/index.html:122 | .transaction-choice | accent-color: #a9f1c6 |
| 하드코딩 색 | web/x402view/index.html:124 | .transaction-choice:checked + label | color: #a9f1c6 |
| 하드코딩 색 | web/x402view/index.html:130 | .transactions .transaction-timeline | border-left: 2px solid #52647f |
| 하드코딩 색 | web/x402view/index.html:140 | .transaction-timeline span | color: #c6d3e9 |

### Chromium

| 화면 | 폭 | 요청 | data-theme | 평균 밝기 | 배경 | 최소 대비 · 선택자 · 전경/배경 | 대비 미달/표본 | 판정 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| chat | 1440 | dark | dark | 26.44 | #0d0f12 | 6.10:1 a#panel-plaza-link #8e97a6/#14171c | 0/111 | 통과 |
| chat | 1440 | light | light | 241.70 | #ffffff | 4.02:1 span.harness-panel-chip.harness-panel-pending #9a6700/#eee9df | 2/111 | 대비 미달 |
| chat | 390 | dark | dark | 25.35 | #0d0f12 | 6.10:1 button.message-session #8e97a6/#14171c | 0/34 | 통과 |
| chat | 390 | light | light | 242.13 | #ffffff | 4.02:1 span.stream-decision.tone-pending #9a6700/#eee9df | 1/34 | 대비 미달 |
| harness | 1440 | dark | dark | 26.15 | #0d0f12 | 6.10:1 p.empty #8e97a6/#14171c | 0/55 | 통과 |
| harness | 1440 | light | light | 244.39 | #ffffff | 4.55:1 span.badge #9a6700/#f7f7f8 | 0/55 | 통과 |
| harness | 390 | dark | dark | 32.17 | #0d0f12 | 6.10:1 span.statusbar-separator #8e97a6/#14171c | 0/29 | 통과 |
| harness | 390 | light | light | 240.58 | #ffffff | 5.29:1 span.statusbar-mark #3b5bdb/#f7f7f8 | 0/29 | 통과 |
| mesh | 1440 | dark | dark | 24.91 | #0d0f12 | 6.10:1 span #8e97a6/#14171c | 0/63 | 통과 |
| mesh | 1440 | light | light | 240.54 | #ffffff | 4.31:1 span.badge.ok #1a7f37/#ececf0 | 3/63 | 대비 미달 |
| mesh | 390 | dark | dark | 25.02 | #0d0f12 | 6.10:1 span.count #8e97a6/#14171c | 0/22 | 통과 |
| mesh | 390 | light | light | 240.80 | #ffffff | 4.72:1 span.badge #0969da/#f3f4f6 | 0/22 | 통과 |
| audit | 1440 | dark | dark | 23.32 | #0d0f12 | 5.61:1 p.av-hint #8e97a6/#1b1f26 | 0/125 | 통과 |
| audit | 1440 | light | light | 246.00 | #ffffff | 4.31:1 span.av-verdict #1a7f37/#ececf0 | 1/125 | 대비 미달 |
| audit | 390 | dark | dark | 24.66 | #0d0f12 | 6.10:1 span.statusbar-separator #8e97a6/#14171c | 0/47 | 통과 |
| audit | 390 | light | light | 244.68 | #ffffff | 4.31:1 span.av-verdict #1a7f37/#ececf0 | 1/47 | 대비 미달 |
| plaza | 1440 | dark | — | 19.82 | #0d0f12 | 6.10:1 span.pg-progress #8e97a6/#14171c | 0/7 | 통과 |
| plaza | 1440 | light | — | 248.14 | #ffffff | 4.74:1 span.pg-badge #1a7f37/#f7f7f8 | 0/7 | 통과 |
| plaza | 390 | dark | — | 23.97 | #0d0f12 | 6.10:1 span.pg-progress #8e97a6/#14171c | 0/7 | 통과 |
| plaza | 390 | light | — | 241.74 | #ffffff | 4.74:1 span.pg-badge #1a7f37/#f7f7f8 | 0/7 | 통과 |
| x402 | 1440 | dark | — | 34.07 | #101827 | 10.04:1 dt #c6d3e9/#1a263b | 0/63 | 통과 |
| x402 | 1440 | light | — | 34.07 | #101827 | 10.04:1 dt #c6d3e9/#1a263b | 0/63 | 반대 테마 배경 |
| x402 | 390 | dark | — | 40.59 | #101827 | 10.04:1 dt #c6d3e9/#1a263b | 0/41 | 통과 |
| x402 | 390 | light | — | 40.59 | #101827 | 10.04:1 dt #c6d3e9/#1a263b | 0/41 | 반대 테마 배경 |
| status | 1440 | dark | — | 31.18 | #111924 | 9.85:1 dt #c1d0df/#192534 | 0/22 | 통과 |
| status | 1440 | light | — | 31.18 | #111924 | 9.85:1 dt #c1d0df/#192534 | 0/22 | 반대 테마 배경 |
| status | 390 | dark | — | 40.04 | #111924 | 9.85:1 dt #c1d0df/#192534 | 0/16 | 통과 |
| status | 390 | light | — | 40.04 | #111924 | 9.85:1 dt #c1d0df/#192534 | 0/16 | 반대 테마 배경 |
