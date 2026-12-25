보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `handoff/ux-refs/after/q880-before-confirm-1440-dark.png` | 수정 전 1440×900 다크. 시드 42, 단계 9, 확인 카드 안내 문구. |
| `handoff/ux-refs/after/q880-before-confirm-1440-light.png` | 수정 전 1440×900 라이트. 상자는 다크와 같다. |
| `handoff/ux-refs/after/q880-before-confirm-390-dark.png` | 수정 전 390×900 다크. `.workspace` 스크롤 997. |
| `handoff/ux-refs/after/q880-before-confirm-390-light.png` | 수정 전 390×900 라이트. 둘째 `대기`가 두 줄에 걸친다. |
| `handoff/ux-refs/after/q880-confirm-1440-dark.png` | 1440 비교. 왼쪽은 `omp-tui-run.png`, 간격 16px, 오른쪽은 하네스. 2896×900. |
| `handoff/ux-refs/after/q880-confirm-1440-light.png` | 1440 비교. 왼쪽은 `assistant-ui-chatgpt-clone-light.png`, 간격 16px, 오른쪽은 하네스. 2896×900. |
| `handoff/ux-refs/after/q880-confirm-390-dark.png` | 390×900 다크. 측정 화면과 같다. |
| `handoff/ux-refs/after/q880-confirm-390-light.png` | 390×900 라이트. 측정 화면과 같다. |
| `handoff/q880-report.md` | 기준 SHA, 상자, 겹침 면적, 검사, 커밋. |

감사자가 볼 지점: 시드 42에서 주인 A·B 확인 뒤 `다른 주인이 대신 확인 시도`를 누른 확인 카드의 안내 문구 글자 상자는 카드 테두리 안에 있고, 확인 단추·사유 줄과의 겹침 면적은 0이다. 배너 `scrollWidth`와 `clientWidth`는 같다. 문구는 `이 확인은 대기 중인 주인의 차례가 아니다. 대기 중인 주인의 확인 버튼을 눌러라.`이다. DOM id, data 속성, 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), `#plaza-game`, `window.PlazaGame`, q873 다음 칩, q876 한글 사유 순서는 유지했다. 제품 코드를 바꾸지 않아 새 속성 행은 없다. `harness.js`, `audit_view.css`, `plaza_game.css`, `guide.js`는 이 브랜치 diff에 없다.

## 목표

시드 42에서 주인 A·B 확인 뒤 `다른 주인이 대신 확인 시도`를 누른 확인 카드의 빨간 안내 문구가 카드 너비를 넘거나 확인 단추·사유 줄과 겹치면, 안내 문구 스타일만 고쳐 1440과 390, 다크·라이트에서 카드 안에서 줄바꿈되고 겹침 면적이 0이 되게 한다. 넘침과 겹침이 없으면 화면과 측정만 남긴다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `93e85996ed32dfcea8ba9fbb69a2e79fa0257384`이다. 이 커밋은 `feat/r21-multihost` 팁이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. 동결일은 2026-12-09이다.

로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이다. 이 커밋은 `feat/r21-multihost` 팁의 조상이다. q873 다음 칩, q876 확인 카드 사유 순서, q877 감사 표, q878 단계 목록은 그 팁에 있다. 작업 사본 `/workspace/kakao-gateway/wt-q880`의 브랜치 `q880-confirm-banner-fits-card`는 `93e85996ed32dfcea8ba9fbb69a2e79fa0257384`에서 분기했다.

속성 ID는 (속성 ID 없음)이다. 제품 코드를 바꾸지 않아 `security/properties.md`에 새 행을 넣지 않았다.

UI 작업 전에 `/home/box/.claude/skills/ui-ux-pro-max/SKILL.md`를 읽었다. 레퍼런스 `handoff/ux-refs/omp/omp-tui-run.png`, `readme-hero.png`, `readme-advisor-poster.png`, `handoff/ux-refs/chatgpt/open-webui-chat-toolcall.png`, `open-webui-right-panel.png`, `assistant-ui-chatgpt-clone-light.png`를 열었다. 기존 색 토큰과 글꼴을 유지했다. 새 16진 색과 외부 URL은 넣지 않았다.

## 측정

시드 42. 주인 A는 gemini, 주인 B는 mcp, 주인 C는 openai로 꽂았다. 주인 A 확인, 주인 B 확인 다음 공용 메모리 카드가 두 장이고 `#confirm-other`가 켜진 주인 C 확인 대기에서 `다른 주인이 대신 확인 시도`를 눌렀다. `GET /plaza/api/state`의 `seed`는 42, `next`는 9, `done`은 false, 대기 단계는 9번, `confirm_by`는 `owner-C`, 라벨은 `주인 C 서명 → 공용에 '커피 관심 있음'`이다. 상태 줄은 `재현`, `하네스`, `주인 3/3 꽂힘`, `단계 9/19`, `감사 체인 ✓ d71b1f4a`, `seed 42`, `루트 d71b1f4a7`이다. 카드 제목은 `⏳ 확인 대기`이다. 사유는 `다른 주인의 확인 차례라 거부` 다음 `not_your_confirmation`이다. 켜진 확인 단추의 접근 이름은 `주인 C 확인`이다. 주인 표기는 `주인 A`, `주인 B`, `주인 C`이고 `#plaza-game`과 `window.PlazaGame`이 있다. 설정을 접었다. 1440×900 스크롤은 0이다. 390×900은 카드가 뷰포트 위에 있어 `.workspace`를 997만큼 내렸다. 좌표는 뷰포트 기준 px이다. 겹침은 글자 줄 상자와 대상 상자의 교집합 넓이다. 다크와 라이트의 상자는 같다.

배너 계산 스타일은 `white-space: normal`, `word-break: normal`, `overflow-wrap: normal`이다. 1440에서 글자는 한 줄이다. 390에서 글자는 두 줄이고, 둘째 `대기`의 글자 범위가 두 줄에 걸린다. 두 조각은 배너 안과 카드 테두리 안에 있다. 배너 `scrollWidth`와 `clientWidth`의 차이는 0이다. 카드 테두리 밖으로 나간 글자 면적은 0이다.

| 화면 | 카드 테두리 | 안내 글자 | 확인 단추 | 사유 줄 | 글자-단추 간격 | 단추-사유 간격 | 겹침 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1440×900 | 330, 559.63–963, 816 (633×256.38) | 366, 631.22–863.30, 650.22. 한 줄 | 주인 A 350, 717.41–453.67, 761.41. 주인 B 461.67, 717.41–564.92, 761.41. 주인 C 572.92, 717.41–677.36, 761.41. 다른 주인 685.36, 717.41–883.53, 761.41 | 350, 773.41–946, 799. 한글 350, 774.41–530.69, 798.41. 코드 538.69, 778.41–689.89, 796.41 | 배너 아래에서 단추까지 49.59 | 12 | 0 |
| 390×900 | 16, 59.58–374, 412.95 (358×353.38) | 첫째 줄 52, 131.17–331.56, 150.17. 둘째 줄 52, 156.77–269.73, 175.77 | 주인 A 36, 242.95–139.67, 286.95. 주인 B 147.67, 242.95–250.92, 286.95. 주인 C 36, 294.95–140.44, 338.95. 다른 주인 148.44, 294.95–346.61, 338.95 | 36, 350.95–357, 395.95. 한글이 위, 코드가 아래 | 배너 아래에서 단추까지 49.59 | 12 | 0 |

1440 배너 상자는 350, 614.22–946, 667.81 (596×53.59)이고 `scrollWidth` `clientWidth`는 592이다. 390 배너 상자는 36, 114.17–357, 193.36 (321×79.19)이고 `scrollWidth` `clientWidth`는 317이다. 네 화면에서 안내 글자와 단추 네 개, 안내 글자와 사유 줄, 배너 상자와 단추, 배너 상자와 사유 줄의 겹침 면적은 0이다.

`.confirm-actions`의 1440 `scrollWidth`는 1083이고 `clientWidth`는 596이다. 보이는 단추 상자는 카드 안(오른쪽 끝 883.53, 카드 오른쪽 963)에 있다. 이 값은 주인 C 확인 단추의 `다음` 칩 `left: 811.078px`이다. 칩은 `guide.js`가 둔다. `guide.js`와 q873 칩 규칙은 수정하지 않았다. 390에서 `.confirm-actions`의 `scrollWidth`와 `clientWidth`는 321이다.

## 수정

안내 글자가 카드 테두리 안에 있고 단추·사유 줄과 겹치지 않는다. 배너 글자가 잘리지 않는다. `harness.css`를 포함한 제품 코드는 바꾸지 않았다. 새 속성 행은 정의하지 않았다.

## 화면

1440 비교 그림은 2896×900이다. 다크 왼쪽은 `handoff/ux-refs/omp/omp-tui-run.png`를 1440×900 안에 비율을 유지해 두고 여백은 rgb(13, 15, 18)이다. 라이트 왼쪽은 `handoff/ux-refs/chatgpt/assistant-ui-chatgpt-clone-light.png` 1440×900이다. 간격은 16px이고 오른쪽은 하네스 1440×900이다. 390 파일은 390×900 뷰포트이다. 390 라이트에서 안내 문구는 빨간 테두리 안에서 두 줄이고, 첫째 줄 끝이 `대`, 둘째 줄 시작이 `기`이다. 단추 `주인 C 확인`과 `다른 주인이 대신 확인 시도`는 그 아래 줄에 있고 사유는 단추 아래다.

## 검사

| 대상 | 결과 |
| --- | --- |
| `scripts/ui_spec_check.py` | 종료 코드 0. 채팅·하네스·메시 각 28항목, PASS. 하드코딩 색 없음. dark `--text`/`--bg` 15.80:1, light `--text`/`--bg` 19.42:1 |
| `scripts/ui_xss_lint.py` | 종료 코드 0. FAIL 0. 허용 행 15 |

제품 코드와 기존 시험 기대값은 바꾸지 않았다. 하네스 시험은 다시 실행하지 않았다. M1 18단계 감사 루트와 공식 S1~S3 핀의 기대값은 바꾸지 않았다. `gateway/gateway`는 범위 밖이다.

변이 검사는 필요하지 않다. `gateway/gateway` 제품 코드를 바꾸지 않았다. `handoff/hr/mutlock2.sh`, `run_mutants.py`, `ci_mutants_sharded.py`, `scripts/ci_gate.sh`, `scripts/final4.sh`는 실행하지 않았다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `dab3ac2d594fbdeb3d4e62d6a3c4a99d10e527e3` | 보고서 초안 |
| `dda5da0c0fa83a923bfd984160a8854ae3faacf3` | 1440·390 측정 화면과 1440 비교 그림 |

push 하지 않았다. 측정 서버는 스크립트가 종료되며 자기 프로세스 그룹을 거뒀다.

## 보고서 커밋

결과 본문 커밋은 `8776cf0092302c1b19beffc8c4e502d9aff084b1`이다.
