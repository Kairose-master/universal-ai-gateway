보안 감사 대상

- `web/harness/static/harness.css`의 `.reason-ko`는 `order: -1`, 16px, 굵기 650, `color: inherit`이다. `.reason-code`는 `order: 1`, 12px, 굵기 500, `color: var(--muted)`이다. `.step-row.is-current .reason-code`는 `color: inherit`이다.
- `#audit td .reason-ko`는 `float: left`이다. `#audit.av-on`이면 기존 표는 `audit_view.css`가 숨긴다. 펼친 `#audit .av-fold[open] p`는 16px이고, 같은 칸의 `div code`는 12px `var(--muted)`이다. 펼친 요약의 코드 글자는 1px로 가린다.
- `web/harness/static/plaza_game.css`의 `.pg-reason span`은 16px, `.pg-reason code`는 12px `var(--muted)`이다.
- `web/harness/static/reasons.js`의 `TEXT`와 `STEP` 값은 그대로다. `LEAD`는 `"ko"`이다.
- `security/properties.md`의 LIVE-P700과 `web/harness/tests/test_reason_korean_first.py`의 두 시험 노드를 대조한다.
- DOM id, data 속성, 판정 배지 `✓ 허용`, `⏳ 확인 대기`, `✕ 거부`, 주인 표기, `#plaza-game`, `window.PlazaGame`은 그대로다.
- `audit_view.js`, `audit_view.css`, `harness.js`, `guide.js`, `index.html`, `harness-tokens.css`는 그대로다. `harness-tokens.css`의 `:root`는 LIVE-P585에서 채팅 셸과 같은 바이트다.

## 기준

- `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` = `5d190a7f9acc2e80f9fac4860409abcb75620370`
- 작업 사본은 `integration/r21` `66c7e54a4c80e57707c178f7e061e537c75725c4`에서 만든 브랜치 `q854-reason-code-korean-first`이다. `f10a873`은 그 조상이다.
- 동결은 2026-12-09이다.
- 속성 ID는 (속성 ID 없음)이다. 정의는 `security/properties.md`의 LIVE-P700이다.

## 변경 파일

- `web/harness/static/reasons.js`
- `web/harness/static/harness.css`
- `web/harness/static/plaza_game.css`
- `web/harness/tests/test_reason_korean_first.py`
- `security/properties.md`
- `handoff/q854-report.md`
- `handoff/ux-refs/after/q854-*.png`

## 화면

단계 줄의 DOM 순서는 코드 다음 한국어다. `harness.js`는 그대로 두고 CSS `order`로 한국어를 앞에 둔다. 측정값은 다크·라이트, 1440·390에서 같다. 한국어 16px 굵기 650, 코드 12px 굵기 500, 한국어가 코드보다 앞이다.

대비는 `scripts/ui_spec_check.py`의 `contrast_ratio`로 계산했다.

| 위치 | 글자 | 배경 | 대비 |
| --- | --- | --- | --- |
| 다크 단계 한국어 | `#e7e9ee` | `#0a0c0f` | 16.12 |
| 다크 단계 코드 | `#8e97a6` | `#0a0c0f` | 6.65 |
| 라이트 단계 한국어 | `#0d0d0f` | `#f3f4f6` | 17.64 |
| 라이트 단계 코드 | `#5f6673` | `#f3f4f6` | 5.25 |
| 다크 감사 한국어 | `#e7e9ee` | `#0d0f12` | 15.80 |
| 다크 감사 코드 | `#8e97a6` | `#0d0f12` | 6.51 |
| 라이트 감사 한국어 | `#0d0d0f` | `#ffffff` | 19.42 |
| 라이트 감사 코드 | `#5f6673` | `#ffffff` | 5.78 |
| 다크 현재 줄 | `#0d0f12` | `#e7e9ee` | 15.80 |
| 라이트 현재 줄 | `#ffffff` | `#0d0d0f` | 19.42 |

접힌 감사 사유의 요약에는 코드가 남는다. 펼치면 한국어 설명이 16px로 앞에 오고 코드는 12px로 아래에 남는다. 광장 `.pg-reason`의 같은 규칙은 `test_live_p700_reading_order`의 고정 HTML에서 통과했다.

## 스크린샷

1440 파일은 왼쪽 레퍼런스와 오른쪽 1440x900 화면이다. 390 파일은 390x900 화면이다.

| 파일 | 화면 |
| --- | --- |
| `handoff/ux-refs/after/q854-reasons-1440-dark.png` | 단계 사유, 다크, `readme-advisor-poster.png` |
| `handoff/ux-refs/after/q854-reasons-1440-light.png` | 단계 사유, 라이트, `assistant-ui-chatgpt-clone-light.png` |
| `handoff/ux-refs/after/q854-status-1440-dark.png` | 상태 배지, 다크, `omp-tui-run.png` |
| `handoff/ux-refs/after/q854-status-1440-light.png` | 상태 배지, 라이트, `open-webui-right-panel.png` |
| `handoff/ux-refs/after/q854-audit-1440-dark.png` | 펼친 감사 사유, 다크, `open-webui-chat-toolcall.png` |
| `handoff/ux-refs/after/q854-audit-1440-light.png` | 펼친 감사 사유, 라이트, `readme-hero.png` |
| `handoff/ux-refs/after/q854-reasons-390-dark.png` | 단계 사유, 다크 |
| `handoff/ux-refs/after/q854-reasons-390-light.png` | 단계 사유, 라이트 |
| `handoff/ux-refs/after/q854-status-390-dark.png` | 상태 배지, 다크 |
| `handoff/ux-refs/after/q854-status-390-light.png` | 상태 배지, 라이트 |
| `handoff/ux-refs/after/q854-audit-390-dark.png` | 펼친 감사 사유, 다크 |
| `handoff/ux-refs/after/q854-audit-390-light.png` | 펼친 감사 사유, 라이트 |

## 시험

명령은 `/workspace/kakao-gateway/wt-q854`에서 `/home/box/gate-venv-t/bin/python`으로 실행했다. pytest 병렬은 `-n 1` 또는 직렬이다. 전체 게이트와 변이 검사는 돌리지 않았다.

| 명령 | 결과 |
| --- | --- |
| `scripts/ui_spec_check.py --json` | 종료 코드 0 |
| `scripts/ui_xss_lint.py --json` | 종료 코드 0 |
| `pytest web/harness/tests/test_ui_style.py web/harness/tests/test_ui_overhaul.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_ui_spec_check.py gateway/tests/test_ui_xss_lint.py -q` | 종료 코드 0 |
| `pytest web/harness/tests/test_reason_korean_first.py -q -n 1` | 2 passed in 16.80s |
| `pytest web/harness/tests/test_harness_declutter.py web/harness/tests/test_plaza_game.py web/harness/tests/test_plaza_game_polish.py web/harness/tests/test_ui.py -q -n 1` | 17 passed, 1 xfailed in 13.71s |
| `pytest web/harness/tests/test_audit_view_declutter.py -q -n 1` | 1 passed in 7.57s |

xfail은 기존 `test_live_p650_step_19_public_actor`이다. 기대값은 바꾸지 않았다. 시드 42를 두 번 실행한 감사 루트는 서로 같고, 각 값은 `sha256:`와 16진수 9자이다. M1 18단계 감사 루트와 공식 S1~S3 핀은 바꾸지 않았다.

## 변이 검사

`gateway/gateway` 변경이 없다. 변이 검사는 불필요하다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다.

## 커밋

- `acc2bb1deb0a419f7f5cf0b54444939120da30ff` 보고서 초안
- `25de02ada592144a628a5817607672fc3441740b` 한국어 본문, 코드 보조
- `ad1f7d12a976f05944b38b0071d7c53e591524fc` LIVE-P700
- `28662f9a301d605938c95c76a9ce6cd45384ed05` 감사 루트 형식
- `896865fe09cc30ee5fc812d3c13bfb629aeafd69` 감사 표 칸의 한국어 위치
- `0611539f2609a5f3313cb2a77092914212ab7cc1` 펼친 감사 사유의 순서
- `a0369587304df5022400e9efc383eb6624e8c58b` 펼친 요약의 코드 글자

스크린샷과 보고서 본문 커밋은 `37a1a593314cd87139fed7455ce3d62098af9f12`이다.
