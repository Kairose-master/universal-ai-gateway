보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `web/harness/static/plaza_layout.css` | 너비 800px 이상에서 무대 둘째 행과 `#shared-memory`의 높이가 240px이다. 첫 카드의 위와 아래가 그 안에 남고, 둘째 카드는 영역 안에서 스크롤된다. q859 광장 뷰포트 규칙은 유지 |
| `web/harness/tests/test_shared_memory_card.py` | LIVE-P715 카드 가시성. 시드 42 감사 루트 시험은 하나 |
| `security/properties.md` | LIVE-P715 정의와 시험 노드 |
| `handoff/ux-refs/after/q869-memory-1920-dark.png` | 1920×1080 다크, 확인 배너, 스크롤 0 |
| `handoff/ux-refs/after/q869-memory-1920-light.png` | 1920×1080 라이트 |
| `handoff/ux-refs/after/q869-memory-1440-dark.png` | 1440×900 다크 |
| `handoff/ux-refs/after/q869-memory-1440-light.png` | 1440×900 라이트 |
| `handoff/ux-refs/after/q869-memory-390-dark.png` | 390×844 다크, 첫 카드를 뷰포트 안으로 옮긴 화면 |
| `handoff/ux-refs/after/q869-memory-390-light.png` | 390×844 라이트 |
| `handoff/ux-refs/after/q869-memory-compare-1440-dark.png` | 1440×900, 왼쪽 Open WebUI 참조, 오른쪽 공용 메모리 |
| `handoff/ux-refs/after/q869-memory-compare-1440-light.png` | 1440×900, 왼쪽 assistant-ui 참조, 오른쪽 공용 메모리 |
| `handoff/q869-report.md` | 기준 SHA, 측정값, 실행 결과, 커밋 SHA |

감사자가 볼 지점: 옆으로 둔 배치에서 `#shared-memory`의 보이는 높이가 첫 `.memory-card`의 전체 높이를 담는지. 스크롤 0에서 그 카드의 위와 아래, 제목 `하네스 공용 메모리`가 영역과 뷰포트 안에 있는지. 카드가 두 장이면 둘째 카드가 영역 아래로 이어지고 영역이 스크롤되는지. 390×844에서 카드 한 장이 잘리지 않는지. 1920×1080과 1440×900에서 광장 카드 상단과 제목 `광장`이 뷰포트에 남는지. 확인 배너가 확인 카드 안에 있는지. DOM id, 판정 문구, 주인 표기, `#plaza-game`, `window.PlazaGame`이 유지되는지. LIVE-P715와 시험 노드가 연결되는지. 시드 42 감사 루트 시험이 한 번이고 두 실행을 비교하는지.

## 목표

너비 800px 이상에서 단계와 광장을 나란히 둔 뒤 `#shared-memory`의 `max-height`가 112px라서, 높이가 160.4px인 메모리 카드가 한 장도 다 보이지 않았다. 공용 메모리 영역이 카드 한 장의 전체 높이를 담게 했다. 카드가 여러 장이면 영역 안에서 스크롤한다. 스크롤 0에서 첫 카드의 위와 아래가 영역 안에 있다. 390px 폭에서도 카드 한 장이 영역 안에 다 있다. q859의 광장 카드와 제목 광장이 뷰포트에 남는 규칙, 확인 배너 위치, DOM id, 판정 문구 `✓ 허용`, `⏳ 확인 대기`, `✕ 거부`, 주인 표기 주인 A·B·C, `#plaza-game`, `window.PlazaGame`은 유지한다.

## 기준

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `48f3a22db9308a6dbf6cadb717ef77269519c489`이다. 이 커밋은 `feat/r21-multihost` 팁이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. 로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이고 그 팁의 조상이다. `plaza_layout.css`는 로컬 `integration/r21`에 없다. 작업 사본 `q869-shared-memory-card-visible`은 `48f3a22db9308a6dbf6cadb717ef77269519c489`에서 분기했다. 동결일은 2026-12-09이다. 속성 ID는 (속성 ID 없음)이다. 정의는 `security/properties.md`의 LIVE-P715이다.

## 수정 전 측정

시드 42. 주인 셋을 꽂고 실행한 뒤 주인 A 확인, 실행, 주인 B 확인, 실행 다음에 `다른 주인이 대신 확인 시도`로 배너를 열었다. 상태 줄은 `단계 9/19`, `seed 42`이다. 공용 메모리 카드는 두 장이다. 첫 카드 요약은 `보드게임 관심 있음`, 줄 번호 3이다. 둘째 카드 요약은 `산책 관심 있음`, 줄 번호 6이다. 설정을 접고 `.workspace`, `#harness`, `#plaza-game`, `#shared-memory`의 스크롤을 0으로 두었다. 다크와 라이트의 상자 값은 같다. 배너 문구는 `이 확인은 대기 중인 주인의 차례가 아니다. 대기 중인 주인의 확인 버튼을 눌러라.`이다.

`plaza_layout.css`의 `#shared-memory { max-height: 112px }`가 1920과 1440에 적용됐다. 계산된 `max-height`는 `112px`, `overflow-y`는 `auto`, 테두리 상자 높이는 112px, `clientHeight`는 110px, `scrollHeight`는 406px이다. 첫 카드 높이는 160.4px이다. 카드 위는 영역 안에 있고 카드 아래는 영역 밖에 있다. 영역 안에 들어오는 카드 높이는 54.2px이다.

| 화면 | 영역 top–bottom | 영역 높이 | 카드 높이 | 카드 top–bottom | 카드와 영역 | 제목 광장 top–bottom | 광장 top |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1920×1080 | 884–996 | 112 | 160.4 | 941.8–1102.2 | 아래가 잘림 | 253.0–281.8 | 240 |
| 1440×900 | 704–816 | 112 | 160.4 | 761.8–922.2 | 아래가 잘림 | 253.0–281.8 | 240 |
| 390×844 | 1402.6–2078.9 | 676.3 | 294.8 | 1460.4–1755.1 | 담김 | 2115.9–2144.7 | 2102.9 |

390에서는 `max-height`가 `none`이고 `overflow-y`가 `visible`이다. 카드 위와 아래는 `#shared-memory` 안에 있다. 스크롤 0에서 카드와 광장은 뷰포트 844px 아래에 있다. 1920과 1440에서 제목 광장은 뷰포트 안에 있다.

## 레이아웃

너비 800px 이상에서 `#harness > .stage`의 행은 `minmax(0, 1fr) 240px`이다. `#shared-memory`는 둘째 행을 채우고 `max-height: 240px`, `overflow: auto`이다. 제목과 카드 한 장이 차지하는 높이는 약 218px라서 240px 안에 들어간다. 카드가 두 장이면 `scrollHeight`가 `clientHeight`보다 크고 스크롤 0에서 둘째 카드의 아래는 영역 밖에 있다. 800px 미만에는 이 높이 상한을 두지 않는다. 광장 제목의 `position: sticky`, `top: 0`, `z-index: 10`은 그대로다.

## 수정 후 측정

같은 시드 42, 같은 단계 9 배너, 스크롤 0이다. 다크와 라이트의 상자 값은 같다. `clientHeight`는 238px, `scrollHeight`는 406px이다.

| 화면 | 영역 top–bottom | 영역 높이 | 카드 top–bottom | 카드 높이 | 제목 top–bottom | 광장 높이 | 제목 광장 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1920×1080 | 756–996 | 240 | 813.8–974.2 | 160.4 | 773.0–801.8 | 504 | 253.0–281.8 |
| 1440×900 | 576–816 | 240 | 633.8–794.2 | 160.4 | 593.0–621.8 | 324 | 253.0–281.8 |
| 1440×810 | 486–726 | 240 | 543.8–704.2 | 160.4 | 503.0–531.8 | 234 | 253.0–281.8 |
| 800×900 | 572–812 | 240 | 629.8–790.2 | 160.4 | 589.0–617.8 | 324 | 249.0–277.8 |

1920, 1440, 800에서 첫 카드의 위와 아래, 제목 `하네스 공용 메모리`는 영역과 뷰포트 안에 있다. 광장 top은 1920과 1440에서 240이고 제목 `광장`은 뷰포트 안에 있다. 안내 띠, 페이지 머리, 상태 줄은 그 제목에 걸리지 않는다. 배너는 확인 카드 안에 있다.

390×844 스크롤 0의 영역은 1402.6–2078.9, 높이 676.3이다. 카드는 1460.4–1755.1, 높이 294.8이고 영역 안에 있다. 뷰포트 아래다. 첫 카드로 스크롤한 뒤 제목은 207.6–236.4, 카드는 248.4–543.1이고 둘 다 뷰포트 안에 있다. 그 화면의 제목 `광장`은 903.9–932.7이라 뷰포트 844px 아래에 있다. q859의 광장 규칙은 너비 800px 이상에 둔다. 390 스크린샷은 이 스크롤 위치다.

1440×900 비교 그림의 왼쪽은 다크 `handoff/ux-refs/chatgpt/open-webui-right-panel.png`, 라이트 `handoff/ux-refs/chatgpt/assistant-ui-chatgpt-clone-light.png`이다. 오른쪽은 같은 뷰포트의 공용 메모리 화면이다. 그림 크기는 2896×900이다. 작업 전에 `omp-tui-run.png`, `readme-hero.png`, `readme-advisor-poster.png`, `open-webui-chat-toolcall.png`, `open-webui-right-panel.png`, `assistant-ui-chatgpt-clone-light.png`를 열었다. UI 작업 전에 `/home/box/.claude/skills/ui-ux-pro-max/SKILL.md`를 읽었다. 적용한 규칙은 넘침으로 카드 내용을 자르지 않는 것, 여러 장이면 영역 안에서 스크롤하는 것, 라이트와 다크를 둘 다 보는 것, 390·1440·1920 폭이다.

## 검사 결과

| 항목 | 결과 |
| --- | --- |
| `scripts/ui_spec_check.py` | 종료 코드 0. 채팅·하네스·메시 각 28항목, 합계 PASS 84, FAIL 0, WARN 0 |
| `scripts/ui_xss_lint.py` | 종료 코드 0. FAIL 0. 허용 행 15 |
| `web/harness/tests/test_shared_memory_card.py::test_live_p715_memory_card_visible` | 1 passed, 3.42초 |
| `web/harness/tests/test_shared_memory_card.py::test_live_p715_same_seed_audit_root` | 1 passed, 6.30초 |
| `web/harness/tests/test_plaza_viewport.py` | 2 passed, 7.92초 |
| 속성 표·문서 ID 묶음 `-q -n 2` | 종료 코드 0. 120건. `test_docs_property_ids_defined.py` 94, `test_design_docs_property_refs.py` 23, 표 형식·노드·경로 각 1 |

시드 42 시험은 `scripts/ui_shots.py`의 `audit_roots`로 서로 다른 임시 디렉터리에서 두 번 실행한다. 노드별 감사 루트가 같고 노드 집합은 gateway, private-A, private-B, private-C, shared이다. M1 18단계 감사 루트와 공식 S1~S3 핀의 기대값은 바꾸지 않았다. `gateway/gateway`는 범위 밖이다.

변이 검사는 필요하지 않다. `gateway/gateway` 제품 코드를 바꾸지 않았다. `handoff/hr/mutlock2.sh`, `scripts/ci_gate.sh`, `scripts/final4.sh`는 실행하지 않았다.

## 커밋

| 단계 | SHA |
| --- | --- |
| 보고서 초안 | `ba66c2bb5db0c4288ec93291245b40a9400f32e1` |
| 수정 전 측정 | `ea3f3dff9e14a757aa18700dcd1a0539ec083146` |
| 레이아웃 | `b458fbc4ff757218192c1c4488b67a8cb5e0b5f8` |
| LIVE-P715 | `01578bead7db675e7435608d7e1b60de32a126a7` |
| 스크린샷 | `f95736485dab578716afabe1a8c0a8f373a84579` |
| 실행 결과 | `6874b790fa096cb309f99f6c9bd8a3af91e33877` |
