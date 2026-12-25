보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/harness/static/index.html` | 주인 A·B·C 열, 단계 목록, 확인, 감사 표가 한 페이지에 있는지. 실행·처음부터가 있는지. `a`와 `form`이 없는지. |
| `web/harness/static/harness.js` | `fetch`가 계약의 여섯 경로만 쓰는지. `renderHarness`가 같은 JSON에 같은 문자열을 내는지. 확인 버튼이 `waiting_confirm`의 `confirm_by`에만 켜지는지. 토큰·키 필드와 `attach_hash` 앞 8자 뒤를 찍지 않는지. 오류 코드를 고정 문장으로만 보여 주는지. 감사 표 영역이 초점을 받고 방향키로 가로로 움직이는지. |
| `web/harness/static/harness.css` | `:focus-visible` 2px, 상태 글자, 밝은·어두운 화면 대비 4.5 이상. 비활성 실행 버튼이 `--muted`/`--inset`인지. |
| `web/harness/tests/test_ui.py` | LIVE-P576 시험 노드. |
| `web/harness/tests/__init__.py` | 빈 파일. |
| `security/properties.md` | LIVE-P576 정의와 시험 노드. |
| `handoff/q735-report.md` | 기준 SHA, 재사용 규칙, 다섯 샘플의 바이트 일치. |

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 결과는 `c9b104425034feba49280dba40ca22e459713a04`다. `git merge-base --is-ancestor f10a873 HEAD`는 참이다. 작업 브랜치는 `q735-harness-ui`이고 기준은 작업 시작 시점의 `integration/r21`이다.

속성 ID는 LIVE-P576이다.

## 재사용한 화면 규칙

`web/chat/static/a11y.css`는 버튼·입력·링크의 `:focus-visible`에 2px 실선과 2px 간격을 둔다. 하네스도 같은 두께와 간격을 쓰고 색은 광장 화면의 `--focus`다.

`web/chat/static/a11y.js`의 좁은 화면 기준은 860px다. 숨긴 서랍에는 `inert`와 `aria-hidden`을 같이 두고, Enter로 전송하고 Escape로 서랍을 닫으며, 목록을 다시 그린 뒤 이전 초점을 복구한다. 하네스 조작은 `button`과 `select`만 있다. 다시 그린 뒤 누른 버튼이 활성이면 그 버튼으로, 비활성이면 실행 또는 처음부터로 초점을 되돌린다.

`web/chat/static/app.css`의 `.sr`은 1px 클립이다. 오류는 `role="alert"`다. 비활성 글자는 광장 화면의 `--muted`와 `--inset`이다. `web/chat/static/mobile.css`의 좁은 폭은 640px이고, 주인 세 열은 860px 아래에서 한 열로 쌓는다.

`web/mesh/static/memory_map.css`의 색을 그대로 쓴다. 밝은 화면 글자 `#122239`, 흐린 글자 `#45566c`, 성공 `#126044`, 거부 `#a12435`, 대기 `#8a4600`, 초점 `#245eb1`이다. 어두운 화면 토큰도 그 파일의 값이다. 버튼 최소 높이는 48px다. 상태 이름은 색과 함께 글자로 둔다. `prefers-reduced-motion: reduce`에서는 전환을 끈다.

`web/mesh/static/index.html`은 `lang="ko"`, 뷰포트, `main`, `section`의 `aria-labelledby`, `type="button"`을 쓴다. 하네스 화면도 같은 뼈대다. 채팅 Pretendard는 채팅 정적 경로에만 있으므로 글꼴은 `system-ui`다.

화면은 응답의 `status`, `confirm_by`, `decision`, `reason`, 체인 검증 `ok`를 그대로 표시한다. 등급, 오염, 서명, 주인 확인, No Write Down을 화면에서 다시 계산하지 않는다.

## 화면

한 페이지에 네 영역이 있다.

1. 주인 A·B·C 열. 어댑터 목록은 `anthropic`, `gemini`, `mcp`, `openai`다. 계약에 목록 경로가 없어 이 네 이름을 페이지에 고정했다. 꽂기 뒤 배지는 `attach_hash`가 소문자 16진 8자 이상일 때 앞 8자만 보인다.
2. 단계 목록. 배지 글자는 `done`, `ready`, `waiting_confirm`, `blocked`다.
3. 주인별 확인. `status`가 `waiting_confirm`이고 `confirm_by`가 그 주인인 단계가 있을 때만 그 버튼이 활성이다.
4. 감사 표. 행은 `n`, `node`, `seq`, `actor`, `op`, `decision`, `reason`, `hash8`, `peer8`다. 요약은 체인 검증 `ok`/`fail`, 교차 연결 수, 행 수, 노드별 루트 앞 16자다. 표 영역은 `tabindex="0"`이라 키보드 초점을 받는다. ArrowLeft, ArrowRight, Home, End로 표를 가로로 움직인다.

상단 `실행`은 `POST /plaza/api/advance`, `처음부터`는 `POST /plaza/api/reset`이다. 실행은 세 주인의 붙임 해시가 있고, 확인 대기가 없고, `ready` 단계가 있을 때 활성이다. 서버의 `blocked` 응답은 그대로 오류로 보여 준다.

`fetch` 대상은 아래 여섯 경로뿐이다.

| 메서드 | 경로 |
| --- | --- |
| GET | `/plaza/api/state` |
| POST | `/plaza/api/attach` |
| POST | `/plaza/api/advance` |
| POST | `/plaza/api/confirm` |
| GET | `/plaza/api/audit` |
| POST | `/plaza/api/reset` |

오류 코드는 고정된 원인 한 문장과 조치 한 문장으로 바뀐다. 응답 원문을 화면에 붙이지 않는다. 문장은 해당 영역 바로 위에 둔다. `invalid_input`은 주인 열 위, `blocked`는 단계 위, `not_your_confirmation`은 확인 위, 감사 실패는 감사 위, 상태·초기화 실패는 네 영역 위에 둔다.

그리는 함수는 `renderHarness`다. 시각과 난수를 쓰지 않는다. 표시 필드는 상태·감사 계약의 이름만 읽고, `token`, `sign_key`, `api_key`, `approval_key`, `intent_key`, `secret`, `password`는 읽지 않는다. `hash8`, `peer8`, 루트는 소문자 16진만 통과한다.

## 다섯 샘플

node v24.22.1로 `renderHarness`를 두 번 실행했다. 키 순서를 정렬해 다시 넣은 입력도 같다. 파이썬 구현과 바이트가 같다.

| 샘플 | 바이트 | 두 실행 | 파이썬 | SHA-256 |
| --- | --- | --- | --- | --- |
| 꽂기 전 | 8579 | 같음 | 같음 | `dde7415d3c99609966f78c10cf3fa320560e461fdce79e6b3e4b65884b1cd9e1` |
| 세 주인 꽂힘 | 8676 | 같음 | 같음 | `89323a199b3a4ae2d20e4c8645b3912a71cce0aacd8cc2ee55f52dd9d75f7328` |
| 3단계 확인 대기 | 8714 | 같음 | 같음 | `770f1c4226368d07afab74c72fcd65d2e552c32aaee0f43a7f2c17c625f4b27d` |
| 전체 완료 | 9236 | 같음 | 같음 | `331facad23eece324a2d77cb1027d5658029d749f76a6e0e30d25e4a5c6e1d87` |
| 거부 단계 포함 | 9439 | 같음 | 같음 | `9281a4022f3fb8e3767844ad6742b7c1e6accead06ff465697a5fe14c56298da` |

꽂기 전은 18단계가 모두 `blocked`다. 세 주인 꽂힘은 1단계가 `ready`다. 확인 대기는 1·2단계 `done`, 3단계 `waiting_confirm`이며 `confirm_by`는 `owner-A`다. 전체 완료는 18단계 `done`이고 체인 검증은 `ok`다. 거부 단계는 1–17단계 `done`, 18단계 `waiting_confirm`(`owner-A`)이고 감사 행에 `missing_owner_signature`, `no_write_down`이 있다.

## 확인 버튼

규칙: 어떤 단계의 `status`가 `waiting_confirm`이고 `confirm_by`가 그 주인일 때만 그 주인 버튼이 활성이다. `ready` 단계에 `confirm_by`가 있어도 비활성이다.

| 상태 | 주인 A | 주인 B | 주인 C | 실행 |
| --- | --- | --- | --- | --- |
| 꽂기 전 | 비활성 | 비활성 | 비활성 | 비활성 |
| 세 주인 꽂힘 | 비활성 | 비활성 | 비활성 | 활성 |
| 3단계 대기 `owner-A` | 활성 | 비활성 | 비활성 | 비활성 |
| 6단계 대기 `owner-B` | 비활성 | 활성 | 비활성 | 비활성 |
| 9단계 대기 `owner-C` | 비활성 | 비활성 | 활성 | 비활성 |
| 전체 완료 | 비활성 | 비활성 | 비활성 | 비활성 |
| 15단계 거부 대기 `owner-A` | 활성 | 비활성 | 비활성 | 비활성 |
| 15단계 거부 대기 `owner-B` | 비활성 | 활성 | 비활성 | 비활성 |
| 18단계 대기 `owner-A` | 활성 | 비활성 | 비활성 | 비활성 |

## 검증

| 명령 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest web/harness -q -n 4` | 9 passed |
| `gateway/tests/test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_report_headers.py` | 통과 |
| `gitleaks dir` `web/harness` | leaks 0 |
| `git diff --stat c9b104425034feba49280dba40ca22e459713a04` | 허용 파일만 변경. `gateway/gateway`, M1 루트, S1–S3 핀, 기존 web 시험 기대값의 차이는 없다 |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_OUT=/tmp/q735-ci bash scripts/ci_gate.sh --only pytest` | OVERALL PASS. pytest 1624 passed, 0 failed, 1 skipped, 0 errors. mutants SKIP. EXIT 0. 190초. 로그 `/tmp/q735-ci` |
| headless Chromium, 로컬 모의 `/plaza`, 1280·390·어두운 화면 | 확인 Enter, 실행 Enter, 처음부터, 세 주인 꽂기, `blocked` 문장을 조작했다. 비활성 확인은 요청이 0건이다. 외부 주소는 0건이다. 390px에서 문서 가로 넘침은 없다. 감사 표는 End로 174px 움직인 뒤 Home으로 0이다. |

이 화면은 감사 루트를 만들지 않는다. 재현 시험은 같은 상태 JSON의 마크업 바이트 일치 한 가지다. 시드 42는 상태 필드로만 표시한다.

변이 검사는 필요하지 않다. `gateway/gateway` 변경이 없다. 변이 단계는 실행하지 않았다. 통합 담당의 `handoff/hr/mutlock2.sh --shards 3` 대상이 아니다.

## 변경 커밋

| 내용 | SHA |
| --- | --- |
| 재사용 규칙과 보고서 초안 | `d41cca79e4f92e058f1aae8f3b37d784b71e6d7a` |
| 하네스 광장 화면 | `21254a018cee9d4e2757bb316ce28ac8d7e677a6` |
| 비활성 실행 버튼 색 | `c18ed69be34ade9411bf12634cabbed49a05891c` |
| LIVE-P576과 시험 | `ed12f566c683ee4f0dae8248861e2777e8f3a582` |
| 감사 표 키보드 이동 | `d60f1322f680ea5a7a17bbcd2a0e2d74cfad1d95` |
| 화면 검증 결과 | `380378f978cba35f4601176c2772a2f9c07872d9` |
