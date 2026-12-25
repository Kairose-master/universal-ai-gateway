보안 감사 대상

- `web/harness/static/harness.js`의 `labelHtml`은 라벨이 `, owner-A taint L3`, `, owner-B taint L3`, `, owner-C taint L3`로 끝날 때만 한글 설명과 보조 코드로 나눈다. 단계 16 본문은 `비서 A가 개인 항목을 읽어 주인 A의 세션 오염도가 개인 기밀이 됨`이다. 보조 코드는 `owner-`와 주인 글자와 ` taint L3`를 이어 만든다.
- 서버가 주는 단계 16 라벨 `비서 A가 개인 항목 읽기, owner-A taint L3`는 그대로다. 판정 값, 배지 `✓ 허용`, `⏳ 확인 대기`, `✕ 거부`, DOM id, data 속성, 주인 표기, `#plaza-game`, `window.PlazaGame`은 그대로다.
- `web/harness/static/harness.css`에 `.label-ko`(16px, 굵기 650)와 `.label-code`(12px, 굵기 500, `color: var(--muted)`)를 더했다. 현재 단계 줄과 확인 요약의 `.label-code`는 `color: inherit`이다. q854의 `.reason-ko`, `.reason-code` 규칙은 그대로다.
- `security/properties.md`의 LIVE-P706과 `web/harness/tests/test_taint_label_korean.py`의 두 시험 노드를 대조한다.
- `reasons.js`, `harness-tokens.css`, `plaza_game.css`는 병합 뒤 되돌리지 않았다.

## 기준

- `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` = `46298ac45dee0bf8142f1042964bf8bcb009b40c`
- 작업 사본은 `integration/r21` `66c7e54a4c80e57707c178f7e061e537c75725c4`에서 만든 브랜치 `q860-taint-label-korean`이다. `f10a873`은 그 조상이다.
- 동결은 2026-12-09이다.
- 속성 ID는 (속성 ID 없음)이다. 정의는 `security/properties.md`의 LIVE-P706이다.
- q854 브랜치 `02094276`은 작업 시작 때의 `integration/r21`에 없었다. 표시 파일을 고치기 전에 `8d7812c2772d42535a69e48454f2e7e7788db0ee`로 병합했다. q854는 사유 코드의 한국어 설명을 앞에 둔다. 단계 16 라벨은 그 범위 밖이었다.

## 변경 파일

- `web/harness/static/harness.js`
- `web/harness/static/harness.css`
- `web/harness/tests/test_ui.py`
- `web/harness/tests/test_taint_label_korean.py`
- `security/properties.md`
- `handoff/q860-report.md`
- `handoff/ux-refs/after/q860-step16-1440-dark.png`
- `handoff/ux-refs/after/q860-step16-1440-light.png`

## 화면

시드 42, 주인 세 명, 어댑터 openai·anthropic·mcp로 `/plaza/`에서 꽂기와 실행·확인을 눌러 단계 16 배지가 `✓ 허용`이 된 뒤 1440×900으로 읽었다. 다크·라이트에서 같다.

- 본문 `.label-ko`: `비서 A가 개인 항목을 읽어 주인 A의 세션 오염도가 개인 기밀이 됨`
- 보조 `.label-code`: `owner-A taint L3`
- 본문이 코드보다 앞이다. 배지는 `✓ 허용`, `data-status="done"`, `data-mark="ok"`이다.
- 서버 상태의 단계 16 라벨은 `비서 A가 개인 항목 읽기, owner-A taint L3`이다.
- 확인 카드의 단추는 `주인 A 확인`이다. 이 시점의 대기 단계는 18이다.

대비는 `scripts/ui_spec_check.py`의 `contrast_ratio`로 단계 목록 토큰을 계산했다. 단계 목록 배경은 `--code-bg`, 글자는 `--text`와 `--muted`, 현재 줄은 배경 `--text`에 글자 `--bg`이다. 브라우저 시험은 같은 규칙을 1440·390, 다크·라이트, 일반 줄·현재 줄에서 계산해 4.5 이상을 확인했다.

| 위치 | 글자 | 배경 | 대비 |
| --- | --- | --- | --- |
| 다크 본문 | `#e7e9ee` | `#0a0c0f` | 16.12 |
| 다크 코드 | `#8e97a6` | `#0a0c0f` | 6.65 |
| 라이트 본문 | `#0d0d0f` | `#f3f4f6` | 17.64 |
| 라이트 코드 | `#5f6673` | `#f3f4f6` | 5.25 |
| 다크 현재 줄 | `#0d0f12` | `#e7e9ee` | 15.80 |
| 라이트 현재 줄 | `#ffffff` | `#0d0d0f` | 19.42 |

## 스크린샷

1440 파일은 왼쪽 레퍼런스와 오른쪽 1440×900 화면이다. 오른쪽 원본은 1440×900이다.

| 파일 | 화면 |
| --- | --- |
| `handoff/ux-refs/after/q860-step16-1440-dark.png` | 단계 16, 다크, `omp-tui-run.png` |
| `handoff/ux-refs/after/q860-step16-1440-light.png` | 단계 16, 라이트, `assistant-ui-chatgpt-clone-light.png` |

## 시험

명령은 `/workspace/kakao-gateway/wt-q860`에서 `/home/box/gate-venv-t/bin/python`으로 실행했다. pytest 병렬은 `-n 2` 이하다. Chromium이 있는 시험은 한 번에 하나다. 전체 게이트와 변이 검사는 돌리지 않았다.

| 명령 | 결과 |
| --- | --- |
| `pytest web/harness/tests/test_taint_label_korean.py::test_live_p706_step16_label -q -n 2` | 1 passed in 1.42s, 종료 코드 0 |
| `pytest web/harness/tests/test_taint_label_korean.py::test_live_p706_same_seed_audit_root -q -n 2` | 1 passed in 14.66s, 종료 코드 0 |
| `pytest web/harness/tests gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_ui_spec_check.py gateway/tests/test_ui_xss_lint.py -q -n 2` (`test_taint_label_korean.py`, `test_reason_korean_first.py`, `test_audit_view_declutter.py` 제외) | 종료 코드 0. 진행 표시 257 passed, 7 xfailed. 수집 264 |
| `pytest web/harness/tests/test_reason_korean_first.py::test_live_p700_reading_order -q -n 1` | 1 passed in 1.15s, 종료 코드 0 |
| `pytest web/harness/tests/test_reason_korean_first.py::test_live_p700_same_seed_audit_root -q -n 1` | 1 passed in 14.08s, 종료 코드 0 |
| `pytest web/harness/tests/test_audit_view_declutter.py -q -n 1` | 1 passed in 7.07s, 종료 코드 0 |
| `scripts/ui_spec_check.py --json` | 종료 코드 0, 실패 0 |
| `scripts/ui_xss_lint.py --json` | 종료 코드 0, ALLOW 15 |

xfail 7건은 하네스 시험에 있던 strict 표시다. 기대값은 바꾸지 않았다. 시드 42를 두 번 실행한 노드별 감사 루트는 서로 같고, 각 값은 `sha256:`와 16진수 9자이다. 세 주인 재현의 핀 일치는 참이다. M1 18단계 감사 루트와 공식 S1~S3 핀은 바꾸지 않았다.

## 변이 검사

`gateway/gateway` 변경이 없다. 변이 검사는 불필요하다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다.

## 커밋

- `6b5929f5f8cec4fe396b8a2752a0299b6e105012` 보고서 초안
- `8d7812c2772d42535a69e48454f2e7e7788db0ee` q854 병합
- `16afa780d24d123c315f5ab3c89c4f3dcd0a34ca` 단계 16 한글 설명, LIVE-P706, 스크린샷

보고서 본문 커밋은 `9716caff4e0eecd64af3525d9176b11afbdb8a77`이다.
