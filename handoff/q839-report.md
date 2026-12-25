보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/status/index.html` | 상황판 글자색이 `kg-theme` 토큰인지, 다크·라이트 대비, 본문 크기, 섹션 여백, 터치 높이 |
| `web/x402view/index.html` | 결제 화면의 같은 항목. 인쇄용 토큰 덮어쓰기. q828 390px 규칙 |
| `web/status/tests`, `web/x402view/tests` | LIVE-P686 대비 시험. 기존 기대값과 DOM id |
| `security/properties.md` | LIVE-P686 정의와 시험 노드 |
| `handoff/q839-report.md` | 측정표, 스크린샷 경로, 커밋 SHA |
| `handoff/ux-refs/after/q839-*.png` | 1440x900 비교와 390x844 다크·라이트 캡처 |

작업 시작 시 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `b0a93fd7cf59d744f796c5a062532598af0bf486`이다. `f10a87364a1d8675483d64fc48c9004e0a211f36`은 그 조상이다. 동결일은 2026-12-09이다.

## 목표

상태 화면과 결제 화면을 하네스·채팅·감사 화면과 같은 기준으로 맞춘다. 본문 15px 이상, 섹션 여백 24px 이상, 다크·라이트 글자 대비 WCAG AA 4.5:1 이상, 터치 대상 44px 이상이다. 표시 값, 판정 문구, DOM id, `#plaza-game`, `window.PlazaGame`, 주인 표기, 판정 배지 문구는 유지한다. q828의 390px 규칙은 유지한다.

## 확인할 항목

- 1440x900과 390x844에서 다크·라이트 캡처를 남긴다. 1440 비교 이미지는 레퍼런스와 나란히 둔다.
- `scripts/ui_spec_check.py`의 `contrast_ratio`로 글자색과 바탕 조합을 계산하고 4.5:1 미만을 목록으로 남긴다.
- 토큰이 아닌 16진 색과 미달 조합을 고친다.
- `scripts/ui_spec_check.py`와 `scripts/ui_xss_lint.py`가 종료 코드 0인지 확인한다.
- `web/status/tests`와 `web/x402view/tests`가 통과하는지 확인한다.
- 속성 정의 시험 `gateway/tests/test_docs_property_ids_defined.py`, `gateway/tests/test_design_docs_property_refs.py`를 대상 시험과 함께 확인한다.
- 제품 코드 `gateway/gateway`는 수정 범위 밖이다. 변이 검사는 통합 담당의 `handoff/hr/mutlock2.sh` 대상이 아니다.

## 범위 밖

M1 18단계 감사 루트와 공식 S1~S3 핀은 갱신하지 않는다. 기존 시험의 기대값은 유지하고, 화면 구조 때문에 깨지는 시험은 선택자만 고친다.

## 수정 전 측정

대비는 `scripts/ui_spec_check.py`의 `contrast_ratio`로 계산했다. Chromium 뷰포트는 1440x900과 390x844이다. 테마는 `theme.js`가 `localStorage` 키 `kg-theme`로 `data-theme`을 붙인 뒤의 계산 색이다. 배치된 글자 노드를 표본으로 삼았고, 같은 선택자·전경·바탕·글자 크기는 한 번만 센다.

| 화면 | 폭 | 테마 | 표본 | 4.5 미만 | 최소 대비 | 최소 선택자 | 문서 너비 | 44px 미만 조작 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 상황판 정상 | 1440 | 다크 | 9 | 0 | 6.097:1 | `dt` | 1440 | 없음 |
| 상황판 정상 | 1440 | 라이트 | 9 | 0 | 4.744:1 | `p.status` | 1440 | 없음 |
| 상황판 정상 | 390 | 다크 | 9 | 0 | 6.097:1 | `dt` | 390 | 없음 |
| 상황판 정상 | 390 | 라이트 | 9 | 0 | 4.744:1 | `p.status` | 390 | 없음 |
| 상황판 확인 필요 | 1440 | 다크 | 11 | 0 | 6.097:1 | `dt` | 1440 | 없음 |
| 상황판 확인 필요 | 1440 | 라이트 | 11 | 0 | 4.547:1 | `p.status` | 1440 | 없음 |
| 상황판 확인 필요 | 390 | 다크 | 11 | 0 | 6.097:1 | `dt` | 390 | 없음 |
| 상황판 확인 필요 | 390 | 라이트 | 11 | 0 | 4.547:1 | `p.status` | 390 | 없음 |
| 결제 | 1440 | 다크 | 24 | 0 | 6.097:1 | `dt` | 1440 | `transaction-1` 13x44 |
| 결제 | 1440 | 라이트 | 24 | 0 | 4.547:1 | `h2.challenge` | 1440 | `transaction-1` 13x44 |
| 결제 | 390 | 다크 | 24 | 0 | 6.097:1 | `dt` | 390 | 없음 |
| 결제 | 390 | 라이트 | 24 | 0 | 4.547:1 | `h2.challenge` | 390 | 없음 |
| 결제 녹화 | 1440 | 다크 | 27 | 0 | 6.097:1 | `dt` | 1440 | `transaction-1` 13x44 |
| 결제 녹화 | 1440 | 라이트 | 27 | 0 | 4.547:1 | `h2.challenge` | 1440 | `transaction-1` 13x44 |
| 결제 녹화 | 390 | 다크 | 27 | 0 | 6.097:1 | `dt` | 390 | 없음 |
| 결제 녹화 | 390 | 라이트 | 27 | 0 | 4.547:1 | `h2.challenge` | 390 | 없음 |

본문 계산 크기는 16px이다. 상황판 섹션 안쪽 여백은 24px이다. 결제 요약 간격은 24px이다. 결제 `code`의 선언 크기는 13px이다. 1440 너비의 거래 라디오는 가로 13px이다. 390px 미디어 규칙에서는 라디오가 44px이고 문서 가로 넘침은 0이다.

규격 토큰끼리의 조합 가운데 채움 바탕에 올렸을 때 4.5:1 미만인 글자색은 다음 네 쌍이다. 수정 전 화면의 글자 노드에는 이 쌍이 없다.

| 테마 | 글자 토큰 | 바탕 토큰 | 대비 |
| --- | --- | --- | --- |
| 라이트 | `--ok` `#1a7f37` | `--surface-2` `#ececf0` | 4.310:1 |
| 라이트 | `--wait` `#9a6700` | `--surface-2` `#ececf0` | 4.131:1 |
| 라이트 | `--wait` `#9a6700` | `--code-bg` `#f3f4f6` | 4.423:1 |
| 라이트 | `--info` `#0969da` | `--surface-2` `#ececf0` | 4.410:1 |

`--ok`와 `--wait` 글자는 `--surface` 위에 있다. 라이트에서 그 대비는 4.744:1과 4.547:1이다. `code`는 부모 글자색을 상속하고 바탕은 `--code-bg`이다. 정적 테마 검사에서 두 HTML의 하드코딩 색 항목은 0건이다. 16진 값은 `:root` 토큰과 인쇄용 라이트 토큰 덮어쓰기에만 있다.

수정 전 캡처는 `handoff/ux-refs/after/q839-*-before.png` 16장이다.

## 수정

상황판 `section`은 세로 플렉스이고 자식 간격은 24px이다. `h2`와 `section > p`, `section > dl`의 바깥 여백은 0이다. `.status`와 `.issue .status`의 바탕은 `var(--surface)`이다.

결제 `code`는 15px이고 색은 `var(--text)`, 바탕은 `var(--code-bg)`이다. `ol`과 `.rec ol`의 간격은 `var(--gap-4)`이다. `.transaction-choice`의 너비와 높이는 44px이다.

`:root` 팔레트 16진 값과 인쇄용 라이트 토큰 덮어쓰기는 그대로이다. 640px 미디어의 `header a` 최소 높이, `.transaction-controls select` 최소 높이, 미디어 안 `.transaction-choice` 44px는 그대로이다. DOM id, 표시 값, 판정 문구는 그대로이다.

## 수정 후 측정

같은 Chromium 배치와 `contrast_ratio`로 다시 계산했다. 글자 노드의 4.5:1 미만은 0건이다.

| 화면 | 폭 | 테마 | 표본 | 4.5 미만 | 최소 대비 | 최소 선택자 | 문서 너비 | 44px 미만 조작 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 상황판 정상 | 1440 | 다크 | 9 | 0 | 6.097:1 | `dt` | 1440 | 없음 |
| 상황판 정상 | 1440 | 라이트 | 9 | 0 | 4.744:1 | `p.status` | 1440 | 없음 |
| 상황판 정상 | 390 | 다크 | 9 | 0 | 6.097:1 | `dt` | 390 | 없음 |
| 상황판 정상 | 390 | 라이트 | 9 | 0 | 4.744:1 | `p.status` | 390 | 없음 |
| 상황판 확인 필요 | 1440 | 다크 | 11 | 0 | 6.097:1 | `dt` | 1440 | 없음 |
| 상황판 확인 필요 | 1440 | 라이트 | 11 | 0 | 4.547:1 | `p.status` | 1440 | 없음 |
| 상황판 확인 필요 | 390 | 다크 | 11 | 0 | 6.097:1 | `dt` | 390 | 없음 |
| 상황판 확인 필요 | 390 | 라이트 | 11 | 0 | 4.547:1 | `p.status` | 390 | 없음 |
| 결제 | 1440 | 다크 | 23 | 0 | 6.097:1 | `dt` | 1440 | 없음 |
| 결제 | 1440 | 라이트 | 23 | 0 | 4.547:1 | `h2.challenge` | 1440 | 없음 |
| 결제 | 390 | 다크 | 23 | 0 | 6.097:1 | `dt` | 390 | 없음 |
| 결제 | 390 | 라이트 | 23 | 0 | 4.547:1 | `h2.challenge` | 390 | 없음 |
| 결제 녹화 | 1440 | 다크 | 26 | 0 | 6.097:1 | `dt` | 1440 | 없음 |
| 결제 녹화 | 1440 | 라이트 | 26 | 0 | 4.547:1 | `h2.challenge` | 1440 | 없음 |
| 결제 녹화 | 390 | 다크 | 26 | 0 | 6.097:1 | `dt` | 390 | 없음 |
| 결제 녹화 | 390 | 라이트 | 26 | 0 | 4.547:1 | `h2.challenge` | 390 | 없음 |

본문 계산 크기는 16px이다. 상황판 섹션 간격과 안쪽 여백은 24px이다. 결제 흐름 간격은 24px이다. 코드 칩 계산 크기는 15px이다. 거래 라디오를 포함한 조작 요소의 44px 미만은 0건이다. 문서 너비는 뷰포트와 같다.

위 네 토큰 쌍은 글자 노드에 없다. LIVE-P686은 같은 규칙에서 `--ok`, `--wait`, `--info`와 `--surface-2`, `--code-bg`가 같이 선언되면 실패한다. `code`의 색은 `var(--text)`이다.

## 캡처

1440x900 나란히 비교는 왼쪽이 레퍼런스이고 오른쪽이 화면이다. 바탕은 `#0d0f12`이고 라벨은 `#e7e9ee`이다.

| 파일 | 왼쪽 | 오른쪽 |
| --- | --- | --- |
| `handoff/ux-refs/after/q839-status-1440-dark.png` | `omp/readme-advisor-poster.png` | 상황판 다크 |
| `handoff/ux-refs/after/q839-status-1440-light.png` | `chatgpt/assistant-ui-chatgpt-clone-light.png` | 상황판 라이트 |
| `handoff/ux-refs/after/q839-x402-1440-dark.png` | `omp/omp-tui-run.png` | 결제 다크 |
| `handoff/ux-refs/after/q839-x402-1440-light.png` | `chatgpt/assistant-ui-chatgpt-clone-light.png` | 결제 라이트 |

원본 뷰포트는 합성 파일과 이름이 다르다. `q839-status-screen-1440-dark.png`, `q839-status-screen-1440-light.png`, `q839-x402-screen-1440-dark.png`, `q839-x402-screen-1440-light.png`는 1440x900이다. `q839-status-issue-1440-dark.png`, `q839-status-issue-1440-light.png`, `q839-x402-rec-1440-dark.png`, `q839-x402-rec-1440-light.png`도 1440x900이다. `q839-status-390-dark.png`, `q839-status-390-light.png`, `q839-status-issue-390-dark.png`, `q839-status-issue-390-light.png`, `q839-x402-390-dark.png`, `q839-x402-390-light.png`, `q839-x402-rec-390-dark.png`, `q839-x402-rec-390-light.png`는 390x844이다.

## 시험

| 명령 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest web/status/tests web/x402view/tests -q -n 2` | 30 passed in 9.57s, 종료 코드 0 |
| `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_properties_table_format.py gateway/tests/test_properties_nodes_exist.py gateway/tests/test_properties_test_paths.py -q -n 2` | 점 120개, 종료 코드 0 |
| `/home/box/gate-venv-t/bin/python scripts/ui_spec_check.py` | 종료 코드 0. 대상은 chat, harness, mesh이다. |
| `/home/box/gate-venv-t/bin/python scripts/ui_xss_lint.py` | 종료 코드 0. FAIL 행은 0건이다. |

LIVE-P686은 `web/status/tests/test_contrast.py::test_live_p686_status_pairs`와 `web/x402view/tests/test_contrast.py::test_live_p686_x402_pairs`이다. 문서 첫 줄의 속성 ID 표기는 `(속성 ID 없음)`이다. 정의는 `security/properties.md`의 LIVE-P686 행이다.

같은 입력의 HTML 바이트를 두 번 비교하는 시험은 기존 LIVE-P667 `web/x402view/tests/test_x402_status_layout.py::test_live_p667_dom_repeat`이다. 감사 루트 시나리오 시험은 추가하지 않았다. B3 x402 감사 루트는 기존 속성이 본다.

`66c7e54a4c80e57707c178f7e061e537c75725c4` 대비 `gateway/` 제품 코드 diff는 없다. 변이 검사 대상이 아니다. 실행은 통합 담당의 `handoff/hr/mutlock2.sh --shards 3` 범위이고, 이 작업에서는 돌리지 않았다. `scripts/ci_gate.sh`와 `scripts/final4.sh`도 돌리지 않았다. M1 18단계 감사 루트와 공식 S1~S3 핀 파일은 그대로이고 기대값은 그대로이다.

## 커밋

- 초안 `4a8501709c131c3d11495b86bca75c726fe63e08`
- 수정 전 캡처 `8726c19a7518e94b9358a9f946bfa033dba48e08`
- 화면 `b53361642afbe037603be9b8f43cad2409875cc4`
- LIVE-P686 `f3d897b911569438d77195118cc7cb88bc05310d`
- 수정 후 캡처 `d4b1c475247051579d8786d95a79907ea2807586`
- 보고서 본문 `0efae05453b4308034a5b6f6b41c521c28ee32fe`
