보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `handoff/ux-refs/after/q871-quote-1440-dark.png` | 1440×900 다크. 시드 42 견적 카드 |
| `handoff/ux-refs/after/q871-quote-1440-light.png` | 1440×900 라이트 |
| `handoff/ux-refs/after/q871-quote-390-dark.png` | 390×900 다크 |
| `handoff/ux-refs/after/q871-quote-390-light.png` | 390×900 라이트 |
| `handoff/ux-refs/after/q871-quote-compare-1440-dark.png` | 2880×900. 왼쪽 `chatgpt/open-webui-chat-toolcall.png`, 오른쪽 1440 다크 |
| `handoff/ux-refs/after/q871-quote-compare-1440-light.png` | 2880×900. 왼쪽 `chatgpt/assistant-ui-chatgpt-clone-light.png`, 오른쪽 1440 라이트 |
| `handoff/q871-report.md` | 기준 SHA, 상자, 겹침, 시험, 커밋 |

감사자가 볼 지점: 견적 카드의 금액 `30,000 KRW`, 받는 곳 `mock-merchant-01`, 배지 `✓ 허용`의 겹침 면적이 0인지. 금액 칸이 `확인 필요`로만 채워져 있는지. 출력을 열었을 때 `게이트웨이가 허용했어요`와 금액의 간격. DOM id, data 속성, 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), `#plaza-game`, `window.PlazaGame`이 그대로인지. 모델 본문과 토큰이 카드에 없는지. `gateway/gateway`와 `security/properties.md`가 그대로인지.

## 목표

시드 42 견적 조회에서 현재 팁의 견적 카드에 금액, 받는 곳, 판정 문구가 겹치지 않고 보이는지 확인한다. 겹치거나 붙어 읽기 어렵거나, 금액이 있는데 카드에 확인 필요만 보이면 `web/chat/static`의 카드 표시 간격을 최소로 고친다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `471fd2178feb4b1cfab368eba7e187dd8586bc4b`이다. 이 커밋은 `feat/r21-multihost` 팁이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. 동결일은 2026-12-09이다.

작업 사본에서 `git merge-base --is-ancestor 19ff8db1 HEAD`의 종료 코드는 0이다. `19ff8db16c988e7d2b4eb2ad58fe299c5b93710e`는 이 팁의 조상이다. `web/chat/live.py`의 `_quote_details`와 `web/chat/static/harness-stream.js`의 `toolFrame` quote 경로가 이 팁에 있다.

로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이다. 이 커밋은 `feat/r21-multihost`의 조상이다. 같은 저장소에서 `git merge-base --is-ancestor 19ff8db1 66c7e54a4c80e57707c178f7e061e537c75725c4`의 종료 코드는 1이다. 작업 사본 `/workspace/kakao-gateway/wt-q871`의 브랜치 `q871-chat-quote-card-on-tip`는 `471fd2178feb4b1cfab368eba7e187dd8586bc4b`에서 분기했다.

q867 브랜치 `q867-chat-quote-amount-on-card`는 읽기만 하고 병합하지 않았다.

UI 작업 전에 `/home/box/.claude/skills/ui-ux-pro-max/SKILL.md`를 읽었다. 레퍼런스 `omp/omp-tui-run.png`, `omp/readme-hero.png`, `omp/readme-advisor-poster.png`, `chatgpt/open-webui-chat-toolcall.png`, `chatgpt/open-webui-right-panel.png`, `chatgpt/assistant-ui-chatgpt-clone-light.png`를 열었다. 비교 그림의 왼쪽은 채팅 레퍼런스다. 다크는 도구 호출이 있는 어두운 스레드, 라이트는 밝은 가운데 열과 하단 입력이다. 카드 글자는 기존 채팅 토큰을 유지하고, 본문 16px, 금액 22px(390에서는 20px), 배지와 한글 설명 16px, `prefers-reduced-motion`을 확인했다.

## 측정

시드 42. `LiveConversation`은 `SEED_ONLY` 42로 S3 픽스처 게이트웨이를 연다. 도구는 `gw_payment_quote`, 인자는 `{}`이다. 모델 뒤 문장은 `견적 조회를 마쳤습니다.`이다. 두 번 실행했다.

| 항목 | 첫 실행 | 둘째 실행 |
| --- | --- | --- |
| decision | allow | allow |
| reason_code | ok | ok |
| quote | amount 30000, currency KRW, payee mock-merchant-01 | 같음 |
| args | 없음 | 없음 |
| 감사 루트 | `sha256:fcc27a5567d7db374126402268163ffbf64506d2323d0978bd8e5aec289f43b3` | 같음 |

카드 aria-label은 `결제 요약. 금액 30,000 KRW. 받는 곳 mock-merchant-01.`이다. 말풍선 본문은 `견적 조회를 마쳤습니다.`이고 카드 금액 칸과 분리된다. 카드 텍스트에 토큰과 모델 원문은 없다.

화면은 채팅 `index.html`에 같은 턴을 `renderMessage`로 넣었다. 테마는 `localStorage` 키 `kg-theme`를 `theme.js`보다 먼저 넣었다. 뷰포트는 1440×900과 390×900이다. 다크와 라이트의 상자 좌표는 같다. `documentElement.scrollWidth`와 `clientWidth`는 1440과 390에서 같다.

접힌 카드에서 보이는 판정 문구는 배지 `✓ 허용`이다. 한글 `게이트웨이가 허용했어요`는 출력 `details` 안에 있다. 접힌 상태에서 그 글자의 레이아웃 상자는 남아 있으나 픽셀은 카드 표면이다. 1440 다크의 (500, 500)은 rgb(20, 23, 28)이다.

| 화면 | 대상 | 상자 x,y,w,h | 글자 | 색 |
| --- | --- | --- | --- | --- |
| 1440 | 배지 `✓ 허용` | 483.81, 363.00, 60.94, 29.59 | 16px | 다크 rgb(63, 185, 80), 라이트 rgb(26, 127, 55) |
| 1440 | 금액 `30,000 KRW` | 329.00, 529.39, 365.00, 30.80 | 22px | 다크 rgb(231, 233, 238), 라이트 rgb(13, 13, 15) |
| 1440 | 받는 곳 `mock-merchant-01` | 710.00, 529.39, 365.00, 30.80 | 22px | 금액과 같은 색 |
| 390 | 배지 `✓ 허용` | 211.81, 195.38, 60.94, 29.59 | 16px | 1440과 같은 배지 색 |
| 390 | 금액 `30,000 KRW` | 57.00, 361.77, 320.00, 28.00 | 20px | 1440과 같은 본문 색 |
| 390 | 받는 곳 `mock-merchant-01` | 57.00, 424.56, 320.00, 28.00 | 20px | 금액과 같은 색 |

| 화면 | 금액·배지 겹침 | 금액·배지 간격 | 금액·받는 곳 겹침 |
| --- | --- | --- | --- |
| 1440 다크·라이트 | 0 | 136.80px | 0 |
| 390 다크·라이트 | 0 | 136.80px | 0 |

출력을 연 뒤 한글 `게이트웨이가 허용했어요`는 16px이다. 금액과의 겹침은 0이고 간격은 1440에서 45.80px, 390에서 45.80px이다. 배지와의 겹침도 0이다.

금액 칸은 `30,000 KRW`이다. `확인 필요`가 금액 칸에 없다. 1440에서 금액과 받는 곳은 한 줄이고 열 간격은 16px이다. 390에서 받는 곳은 금액 아래에 있다.

이 간격이면 금액과 판정 문구를 따로 읽을 수 있다. `web/chat/static`의 표시 코드는 그대로 둔다. 새 속성 행과 새 시험은 두지 않는다. 기존 `LIVE-P691`이 같은 호출의 공개 금액과 받는 곳을 확인한다.

## 시험

명령은 작업 사본에서 `/home/box/gate-venv-t/bin/python`으로 실행했다. 병렬은 `-n 2`이다. 시험은 한 번에 한 묶음이다. `scripts/ci_gate.sh`와 `scripts/final4.sh`와 변이 검사는 실행하지 않았다.

| 명령 | 결과 |
| --- | --- |
| `scripts/ui_spec_check.py --screen chat` | 종료 코드 0. 채팅 항목 PASS. FAIL 없음 |
| `scripts/ui_xss_lint.py` | 종료 코드 0. 기존 ALLOW 행만 있다 |
| `-m pytest web/chat/tests -q -n 2 -p no:cacheprovider` | 141 passed in 21.47s, 종료 코드 0 |
| `-m pytest mesh/tests/test_scenario_m9.py::test_live_p339_m1_and_s_pins_unchanged gateway/tests/test_demo_c16_scenario.py::test_s1_p19_q94_roots_unchanged_by_c16 -q -n 2 -p no:cacheprovider` | 2 passed, 종료 코드 0 |

M1 18단계 감사 루트와 공식 S1~S3 핀 시험의 기대값은 그대로이고 두 시험이 통과했다. 기존 채팅 시험의 기대값도 그대로다. `gateway/gateway` 제품 코드는 그대로라 변이 검사는 이 작업에서 필요하지 않다. 실행은 통합 담당의 `handoff/hr/mutlock2.sh --shards 3`이다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `14ab7e16302a2e5fbf7492bf3bca78ff01aa7cc9` | 보고서 초안 |
| `d12a64df21108992b075dbf65361c3f2ca9fc5b7` | 화면과 측정 기록 |

화면과 측정 커밋은 `d12a64df21108992b075dbf65361c3f2ca9fc5b7`이다.
