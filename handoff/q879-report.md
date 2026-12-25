보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `handoff/ux-refs/after/q879-before-1440-dark.png` | 2904×900. 왼쪽 `open-webui-chat-toolcall.png`를 1440×900 안에 맞춘 그림, 간격 24px, 오른쪽은 1440×900 다크 실행 전 |
| `handoff/ux-refs/after/q879-before-1440-light.png` | 2904×900. 왼쪽 `assistant-ui-chatgpt-clone-light.png`, 오른쪽은 1440×900 라이트 실행 전 |
| `handoff/ux-refs/after/q879-c-wait-1440-dark.png` | 2904×900. 같은 다크 레퍼런스와 주인 C 확인 대기 |
| `handoff/ux-refs/after/q879-c-wait-1440-light.png` | 2904×900. 같은 라이트 레퍼런스와 주인 C 확인 대기 |
| `handoff/ux-refs/after/q879-before-1440x900-dark.png` | 1440×900 다크 실행 전 전체 화면 |
| `handoff/ux-refs/after/q879-before-1440x900-light.png` | 1440×900 라이트 실행 전 |
| `handoff/ux-refs/after/q879-before-1920-dark.png` | 1920×1080 다크 실행 전 |
| `handoff/ux-refs/after/q879-before-1920-light.png` | 1920×1080 라이트 실행 전 |
| `handoff/ux-refs/after/q879-before-390-dark.png` | 390×844 다크 실행 전. 상세를 화면 가운데로 옮긴 뒤 |
| `handoff/ux-refs/after/q879-before-390-light.png` | 390×844 라이트 실행 전 |
| `handoff/ux-refs/after/q879-c-wait-1440x900-dark.png` | 1440×900 다크 주인 C 확인 대기 |
| `handoff/ux-refs/after/q879-c-wait-1440x900-light.png` | 1440×900 라이트 주인 C 확인 대기 |
| `handoff/ux-refs/after/q879-c-wait-1920-dark.png` | 1920×1080 다크 주인 C 확인 대기 |
| `handoff/ux-refs/after/q879-c-wait-1920-light.png` | 1920×1080 라이트 주인 C 확인 대기 |
| `handoff/ux-refs/after/q879-c-wait-390-dark.png` | 390×844 다크 주인 C 확인 대기. 상세를 화면 가운데로 옮긴 뒤 |
| `handoff/ux-refs/after/q879-c-wait-390-light.png` | 390×844 라이트 주인 C 확인 대기 |
| `handoff/q879-report.md` | 기준 SHA, 상자, 글자, 카드 경계, 검사 결과 |

감사자가 볼 지점: 제품 코드는 그대로다. `plaza_game.css`, `plaza_game.js`, `plaza_layout.css`, `security/properties.md`, 시험 파일은 바꾸지 않았다. 새 속성 행는 정의하지 않았다. DOM id, data 속성, 판정 배지 `✓ 허용`, `⏳ 확인 대기`, `✕ 거부`, 주인 표기 주인 A/B/C, `#plaza-game`, `window.PlazaGame`은 측정 화면에서 그대로다. 말풍선 위치 계산, q865·q870 말풍선 규칙, q874 지도 비율, q875 상태 줄은 그대로다. 실행 전 상세는 `기록 없음`이다. 7단계 상세의 `실제 AI · 1회`는 그 단계 `live_ai_attempts.count` 1과 같다. 대기 문구는 `⏳ 확인 대기 주인 C`이다. M1 18단계 감사 루트와 공식 S1~S3 핀은 유지했다. `gateway/gateway`는 그대로라 변이 검사는 필요하지 않다.

## 목표

시드 42 실제 AI의 실행 전과 주인 C 확인 대기에서 광장 카드 아래 상세 줄 전문이 1440×900, 1920×1080, 390×844 다크·라이트에서 카드 안에 있는지 측정한다. 잘림이나 겹침이 있으면 상세 줄 스타일만 고친다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `d7845102060a607eadd3eacadd65936f7f1bca46`이다. 이 커밋은 `feat/r21-multihost` 팁이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. 동결일은 2026-12-09이다.

로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이다. 이 커밋은 `feat/r21-multihost` 팁의 조상이다. `plaza_layout.css`는 로컬 `integration/r21`에 없다. 작업 사본 `/workspace/kakao-gateway/wt-q879`의 브랜치 `q879-plaza-detail-line-readable`는 `d7845102060a607eadd3eacadd65936f7f1bca46`에서 분기했다.

속성 ID는 (속성 ID 없음)이다. 제품 코드를 바꾸지 않아 새 속성 행 행은 없다.

## 측정

시드 42 가짜 실제 AI. 주인 A는 openai, 주인 B는 anthropic, 주인 C는 mcp. 연출 속도는 빠름이고 `prefers-reduced-motion`은 reduce이다. 측정 상자는 스크롤 0이다. 390 화면 파일만 `.pg-detail`을 뷰포트 가운데로 옮긴 뒤 찍었다. 다크와 라이트의 카드, 상세, 지도, 글자 상자는 같다.

실행 전 `GET` 상태는 아직 진행 전이다. 상세 글자는 `기록 없음`이다. `.pg-live-proposal`과 `.pg-waiting`은 hidden이다. 범례는 `✓ 허용`, `ℹ 준비`, `⏳ 확인 대기`, `ℹ 막힘`이다. 이름표는 주인 A, 주인 B, 주인 C이다. `#plaza-game`과 `window.PlazaGame.mount`, `window.PlazaGame.update`가 있다.

주인 A·B 확인 뒤 `next`는 9, `assistant_mode`는 live, 단계 9는 `waiting_confirm`, `confirm_by`는 `owner-C`이다. 연출은 7단계이고 말풍선은 `실제 AI · 1회`, `제안 일치`이다. 단계 7 `live_ai_attempts.count`는 1이다. 단계 1부터 8까지의 count도 1이다. 상세 글자는 `✓ 허용`, `개인 기록으로 남겨둘게요`, `실제 AI · 1회 · 제안 일치`, `⏳ 확인 대기 주인 C`이다.

글자 상자는 `Range`의 클라이언트 사각형이다. 카드 안은 글자 사각형이 카드 경계에서 0.6px 안에 있는 상태다. 가로 넘침은 `scrollWidth`와 `clientWidth`의 차이다. 줄 겹침은 배지와 사건 줄을 한 상태 줄로 두고, 그 밖의 상세 줄 글자 사각형 교집합이다. 문서 `scrollWidth`와 `clientWidth`는 1440, 1920, 390에서 같다.

| 화면 | 카드 | 상세 | 사건 글자 | 제안 글자 | 대기 글자 |
| --- | --- | --- | --- | --- | --- |
| 1440×900 실행 전 | 975,307.59–1355,631.59 (380×324) | 976,536.59–1354,630.59 (378×94) | `기록 없음` 1022.14,553.59–1081.47,572.59 (59.33×19) | hidden | hidden |
| 1920×1080 실행 전 | 1215,307.59–1595,811.59 (380×504) | 1216,716.59–1594,810.59 (378×94) | `기록 없음` 1262.14,733.59–1321.47,752.59 (59.33×19) | hidden | hidden |
| 390×844 실행 전 | 16,2039.77–374,2606.27 (358×566.5) | 17,2511.27–373,2605.27 (356×94) | `기록 없음` 63.14,2528.27–122.47,2547.27 (59.33×19) | hidden | hidden |
| 1440×900 주인 C 대기 | 975,307.59–1355,631.59 (380×324) | 976,523.61–1354,630.59 (378×106.98) | `개인 기록으로 남겨둘게요` 1063.13,540.61–1223.27,559.61 (160.14×19) | `실제 AI · 1회 · 제안 일치` 992,569.2–1161.53,586.2 (169.53×17) | `⏳ 확인 대기 주인 C` 992,596–1122.09,615 (130.09×19) |
| 1920×1080 주인 C 대기 | 1215,307.59–1595,811.59 (380×504) | 1216,703.61–1594,810.59 (378×106.98) | 1303.13,720.61–1463.27,739.61 (160.14×19) | 1232,749.2–1401.53,766.2 (169.53×17) | 1232,776–1362.09,795 (130.09×19) |
| 390×844 주인 C 대기 | 16,2868.86–374,3458.73 (358×589.88) | 17,3350.75–373,3457.73 (356×106.98) | 104.13,3367.75–264.27,3386.75 (160.14×19) | 33,3396.34–202.53,3413.34 (169.53×17) | 33,3423.14–163.09,3442.14 (130.09×19) |

여섯 화면에서 보이는 글자는 카드 안이고 상세 안이다. 각 줄의 `scrollWidth`와 `clientWidth`는 같다. 줄 겹침 면적은 0이다. 1440 주인 C 대기에서 상태 줄 아래와 제안 줄 위 간격은 4px이고, 제안 줄 아래와 대기 줄 위 간격도 4px이다. 배지와 사건 글자는 한 줄이고 요소 간격은 8px이다. 1920과 390의 상세 높이는 실행 전 94px, 주인 C 대기 106.98px로 1440과 같다. 글자 크기는 사건과 대기가 16px, 줄 높이 25.6px이고 제안이 13px, 줄 높이 20.8px이다. 세 폭에서 같다.

글자 대비는 사건 다크 14.79, 라이트 18.14, 제안 다크 6.1, 라이트 5.4, 대기 다크 7.73, 라이트 4.55이다. 표면은 카드 `--surface`이다.

390 스크롤 0에서 실행 전 카드 위는 2039.77, 주인 C 대기 카드 위는 2868.86이다. 뷰포트 높이는 844이다. 상세를 가운데로 옮기면 `.workspace` 스크롤은 실행 전 2163, 주인 C 대기 3009이다. 그때 실행 전 상세는 뷰포트 348.27–442.27, 주인 C 대기 상세는 341.75–448.73에 있다. 화면 파일에 `기록 없음`과 `실제 AI · 1회 · 제안 일치`, `⏳ 확인 대기 주인 C` 전문이 카드 안에 보인다.

제품 코드는 바꾸지 않았다.

## 화면

1440 비교 그림은 2904×900이다. 간격은 24px이다. 다크 왼쪽은 `handoff/ux-refs/chatgpt/open-webui-chat-toolcall.png`를 1440×900 안에 비율을 유지해 두었다. 라이트 왼쪽은 `handoff/ux-refs/chatgpt/assistant-ui-chatgpt-clone-light.png`이다. 작업 전에 `omp-tui-run.png`, `readme-hero.png`, `readme-advisor-poster.png`, `open-webui-chat-toolcall.png`, `open-webui-right-panel.png`, `assistant-ui-chatgpt-clone-light.png`를 열었다. UI 작업 전에 `/home/box/.claude/skills/ui-ux-pro-max/SKILL.md`를 읽었다. 적용한 규칙은 본문 대비 4.5:1, 줄 높이, 가로 스크롤 없음, 다크와 라이트, 1440과 390을 같이 보는 것이다. 기존 색 토큰과 글꼴은 유지했다.

## 검사 결과

| 항목 | 결과 |
| --- | --- |
| `scripts/ui_spec_check.py` | 종료 코드 0. 채팅·하네스·메시 각 28항목, 합계 PASS 84, FAIL 0 |
| `scripts/ui_xss_lint.py` | 종료 코드 0. FAIL 0. 허용 행 15 |

제품 코드와 기존 시험 기대값은 바꾸지 않았다. `LIVE-P711`, `LIVE-P716`, `LIVE-P720` 시험은 다시 실행하지 않았다. M1 18단계 감사 루트와 공식 S1~S3 핀의 기대값은 바꾸지 않았다. `gateway/gateway`는 범위 밖이다.

변이 검사는 필요하지 않다. `gateway/gateway` 제품 코드를 바꾸지 않았다. `handoff/hr/mutlock2.sh`, `scripts/ci_gate.sh`, `scripts/final4.sh`는 실행하지 않았다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `d5d01509148f3778f00aa6c17656e141305a5a6d` | 보고서 초안 |
| `5c5c16e0ffba55d28b36e660e4ff2e82759bbf06` | 측정 화면 |
| `c98b31ac997fb6558fde6e0b1194f7c280df04c0` | 측정 결과를 적은 보고서 |

보고서 본문 커밋은 `c98b31ac997fb6558fde6e0b1194f7c280df04c0`이다.
