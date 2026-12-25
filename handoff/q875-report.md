보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `handoff/ux-refs/after/q875-confirm-1440x900-dark.png` | 1440×900 다크. 시드 42, 주인 C 확인 대기, 확인 배너, 스크롤 0 |
| `handoff/ux-refs/after/q875-confirm-1440x900-light.png` | 1440×900 라이트. 같은 화면 |
| `handoff/ux-refs/after/q875-confirm-1440x810-dark.png` | 1440×810 다크 |
| `handoff/ux-refs/after/q875-confirm-1440x810-light.png` | 1440×810 라이트 |
| `handoff/ux-refs/after/q875-confirm-1920x1080-dark.png` | 1920×1080 다크 |
| `handoff/ux-refs/after/q875-confirm-1920x1080-light.png` | 1920×1080 라이트 |
| `handoff/ux-refs/after/q875-confirm-1440-dark.png` | 2896×900. 왼쪽 `omp-tui-run.png`, 오른쪽 1440×900 다크 |
| `handoff/ux-refs/after/q875-confirm-1440-light.png` | 2896×900. 왼쪽 `assistant-ui-chatgpt-clone-light.png`, 오른쪽 1440×900 라이트 |
| `handoff/q875-report.md` | 기준 SHA, 상자, 겹침 면적, 간격, 실행 결과 |

감사자가 볼 지점: 시드 42, 단계 9/19, 주인 C 확인 대기, 확인 배너가 열린 화면에서 `#statusbar`와 확인 단추, 확인 카드 본문, 공용 메모리 제목, 첫 카드 글자, 광장 제목의 겹침 면적이 0인지. 다크와 라이트의 상자가 같은지. 상태 줄 문구와 DOM id, 판정 배지, 주인 표기, `#plaza-game`, `window.PlazaGame`이 그대로인지. 제품 코드를 바꾸지 않았으므로 새 속성 행은 없다. `audit_view.js`, `guide.js`, q874 지도 비율 파일은 그대로다.

## 목표

1440×900과 1440×810에서 맨 아래 상태 줄이 확인 카드 단추나 공용 메모리 첫 카드 글자와 겹치는지 측정한다. 겹침이 있으면 `harness.css` 또는 상태 줄 레이아웃만 고친다. 겹침이 없으면 화면만 남긴다. q859의 광장 카드 뷰포트와 q869의 공용 메모리 첫 카드 가시성은 유지한다.

## 기준

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `f7dbb28adbf3bb66135a7f41b860ee27016850f1`이다. 이 커밋은 `feat/r21-multihost` 팁이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. 로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이고 그 팁의 조상이다. `plaza_layout.css`와 LIVE-P705, LIVE-P715는 로컬 `integration/r21`에 없다. 작업 사본 `q875-status-bar-clears-cards`는 `f7dbb28adbf3bb66135a7f41b860ee27016850f1`에서 분기했다. 동결일은 2026-12-09이다. 속성 ID는 (속성 ID 없음)이다. 제품 코드를 바꾸지 않아 새 속성 행은 정의하지 않았다.

## 측정

시드 42. 주인 A는 gemini, 주인 B는 mcp, 주인 C는 openai로 꽂고 재현을 진행했다. 주인 A 확인, 주인 B 확인 다음에 공용 메모리 카드가 두 장이고 `#confirm-other`가 켜진 주인 C 확인 대기에서 `다른 주인이 대신 확인 시도`를 눌렀다. `GET /plaza/api/state`의 `seed`는 42, `next`는 9, 대기 단계는 9번, `confirm_by`는 `owner-C`, 라벨은 `주인 C 서명 → 공용에 '커피 관심 있음'`이다. 상태 줄은 `재현`, `하네스`, `주인 3/3 꽂힘`, `단계 9/19`, `감사 체인 ✓ d71b1f4a`, `seed 42`, `루트 d71b1f4a7`이다. 배너 문구는 `이 확인은 대기 중인 주인의 차례가 아니다. 대기 중인 주인의 확인 버튼을 눌러라.`이다. 첫 카드 요약은 `보드게임 관심 있음`이다. 제목은 `하네스 공용 메모리`와 `광장`이다. 켜진 확인 단추의 접근 이름은 `주인 C 확인`이다. 설정을 접고 `.workspace`, `#harness`, `#plaza-game`, `#shared-memory`, `#steps`의 스크롤을 0으로 두었다.

`#statusbar`의 `position`은 `static`이다. 계산된 높이는 27.2px이고 가로로 뷰포트를 채운다. 무대 높이는 1440×900에서 576px, 1440×810에서 486px, 1920×1080에서 756px이다. 다크와 라이트의 상자, 겹침 면적, 간격은 같다. 겹침 면적은 두 상자의 교집합 넓이다. 간격은 가로가 겹칠 때 상태 줄 위에서 대상 아래까지의 거리다. 가림 표본은 대상과 뷰포트가 겹치는 영역에서 5×4점을 찍어 `elementFromPoint`가 `#statusbar` 안을 가리키는 횟수다.

| 화면 | 상태 줄 top–bottom | 확인 카드 bottom | 확인 단추 bottom | 첫 카드 글자 bottom | 공용 제목 bottom | 광장 제목 top–bottom |
| --- | --- | --- | --- | --- | --- | --- |
| 1440×900 | 872.8–900 | 816 | 761.4 | 777.2 | 617 | 253–307.4 |
| 1440×810 | 782.8–810 | 726 | 671.4 | 687.2 | 527 | 253–307.4 |
| 1920×1080 | 1052.8–1080 | 996 | 941.4 | 957.2 | 797 | 253–307.4 |

| 대상 | 겹침 면적 | 간격 | 가림 표본 |
| --- | --- | --- | --- |
| 확인 단추 세 개 | 0 | 111.41 | 0/20 |
| 확인 카드 | 0 | 56.81 | 0/20 |
| 확인 카드 본문 | 0 | 171 | 0/20 |
| 배너 글자 | 0 | 222.59 | 0/20 |
| 확인 카드 제목 | 0 | 274.19 | 0/20 |
| 공용 메모리 제목 | 0 | 255.81 | 0/20 |
| 첫 카드 | 0 | 78.64 | 0/20 |
| 첫 카드 글자 | 0 | 95.64 | 0/20 |
| 광장 제목 | 0 | 1440×900은 565.42, 1440×810은 475.42, 1920×1080은 745.42 | 0/20 |

여섯 화면에서 겹침 면적은 0이다. 상태 줄은 확인 단추, 확인 카드 본문, 공용 메모리 제목, 첫 카드 글자, 광장 제목을 가리지 않는다. 가장 가까운 상자는 확인 카드 아래 테두리이며 간격은 56.81px이다. 확인 단추와의 간격은 111.41px, 첫 카드와의 간격은 78.64px, 첫 카드 글자와의 간격은 95.64px이다. 제품 코드는 바꾸지 않았다.

안내 칩 `다음`은 확인 카드 안의 사유 코드 `not_your_confirmation` 위에 있다. 그 칩은 `guide.js`가 그린다. `guide.js`, `audit_view.js`, q874 지도 비율 파일은 수정하지 않았다.

## 화면

1440 비교 그림은 2896×900이다. 가운데 간격은 16px이다. 다크 왼쪽은 `handoff/ux-refs/omp/omp-tui-run.png`를 1440×900 안에 비율을 유지해 두었고, 오른쪽은 같은 뷰포트의 확인 대기 화면이다. 라이트 왼쪽은 `handoff/ux-refs/chatgpt/assistant-ui-chatgpt-clone-light.png`이다. 작업 전에 `omp-tui-run.png`, `readme-hero.png`, `readme-advisor-poster.png`, `open-webui-chat-toolcall.png`, `open-webui-right-panel.png`, `assistant-ui-chatgpt-clone-light.png`를 열었다. UI 작업 전에 `/home/box/.claude/skills/ui-ux-pro-max/SKILL.md`를 읽었다. 적용한 규칙은 고정된 아래 막대가 내용을 가리지 않는 것, 라이트와 다크를 둘 다 보는 것, 1440과 그 아래 높이에서 간격을 재는 것이다.

## 검사 결과

| 항목 | 결과 |
| --- | --- |
| `scripts/ui_spec_check.py` | 종료 코드 0. 채팅·하네스·메시 각 28항목, 합계 PASS 84, FAIL 0 |
| `scripts/ui_xss_lint.py` | 종료 코드 0. FAIL 0. 허용 행 15 |

제품 코드와 기존 시험 기대값은 바꾸지 않았다. LIVE-P705, LIVE-P715 시험은 다시 실행하지 않았다. M1 18단계 감사 루트와 공식 S1~S3 핀의 기대값은 바꾸지 않았다. `gateway/gateway`는 범위 밖이다.

변이 검사는 필요하지 않다. `gateway/gateway` 제품 코드를 바꾸지 않았다. `handoff/hr/mutlock2.sh`, `scripts/ci_gate.sh`, `scripts/final4.sh`는 실행하지 않았다.

## 커밋

| 단계 | SHA |
| --- | --- |
| 보고서 초안 | `3c853f3c60a13be08fed698ee87487562dca1fc2` |
| 측정 화면 | `eb5fb72ce54074702716dbdb83649a45e40e0b7d` |
