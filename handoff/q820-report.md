보안 감사 대상

기준 시각의 `wt-r21` HEAD는 `b915b90001a1106383c1416c79c5e71e00418452`이다. 작업 브랜치 `q820-x402-status-declutter`의 기준은 `integration/r21` `dba74ed9d3d694996c343c6ce6055492e0eeba97`이다.

## 변경 파일

- `web/x402view/index.html`
- `web/x402view/server.py`
- `web/x402view/static/theme.js`
- `web/x402view/README.md`
- `web/x402view/tests/test_x402_status_layout.py`
- `web/status/index.html`
- `web/status/server.py`
- `web/status/static/theme.js`
- `web/status/README.md`
- `security/properties.md` (LIVE-P667)
- `handoff/ux-refs/after/q820-*.png`
- `handoff/q820-report.md`

## 감사자가 볼 곳

- 수정 범위는 위 파일이다. `web/harness`, `web/chat`, `web/mesh`, `gateway/gateway`는 그대로이다.
- x402 `respond`의 CSP 기본값은 `default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'`이다. `text/html`일 때만 `script-src`에 인라인 스크립트 해시와 `theme.js` 해시를 붙인다. `script-src 'self'`는 없다.
- 상황판 CSP 기본값은 `default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'`이다. `text/html`일 때만 `script-src 'sha256-{THEME_HASH}'`를 붙인다. `/api/board` JSON 응답은 이 줄을 타지 않는다.
- `/theme.js`는 각 서버의 정확한 경로이다. Host 검사는 경로 처리보다 먼저 있다. 그 밖의 경로·메서드·쿼리 거부는 기존 코드 그대로이다.
- x402 인라인 스크립트 해시는 템플릿을 `<script>`로 나눈 첫 조각이다. 앞에 있는 `<script src="/theme.js">`는 이 구분에 걸리지 않는다.
- `theme.js`는 localStorage 키 `kg-theme`로 `<html data-theme>`를 정한다. 광장 링크는 `/plaza/`, 감사 링크는 `/plaza/#audit`이다.
- 표시 값, 판정 문구, 기존 DOM id, CSV·영수증 조각, Host 거부 본문은 유지한다. 색은 규격 토큰 변수로 옮겼다. 외부 URL, 외부 스크립트, 폼 제출은 넣지 않았다.
- `gateway/gateway` 변경이 없다. 변이 검사(`handoff/hr/mutlock2.sh`)는 이번 변경에 필요 없다. 이 브리프에서 mutants 단계를 실행하지 않았다.
- UI 문제 목록 13건은 하네스·메모리 지도·채팅 항목이다. 이 브리프의 파일 범위 밖이다.
- 다른 모듈에서 고치지 않은 결함은 없다. xfail을 추가하지 않았다.

## 1440 수정 전 화면에서 빽빽한 곳

캡처는 수정 전 서버 `127.0.0.1:18780`(x402), `127.0.0.1:18781`(상황판), 뷰포트 1440x900이다. 픽스처는 녹화 기록(금액 7,654 KRW, 네트워크 `mock:test`, 거래 4건)이다.

| 화면 | 위치 | 관찰 |
| --- | --- | --- |
| x402 기본 | 요약 카드 안 `dl` | 줄 간격 1.3, 칸 간격 0.2rem. 금액·네트워크·상태 코드가 붙는다. |
| x402 기본 | 결제 흐름 `ol` | 항목 간격 0.5rem, 안쪽 여백 0.5rem 1rem, 문단 여백 0.25rem, 줄 높이 1.4. |
| x402 기본 | 거래 컨트롤 | 셀렉트 높이가 44px 미만이고 가로 간격이 0.35rem이다. |
| x402 기본 | 색 | `#101827`, `#1a263b`, `#a9f1c6` 등 고정 색. `kg-theme`가 없어 라이트 선택이 화면에 반영되지 않는다. |
| x402 `?layout=rec` | 전체 | 글자 15px, 그리드 간격 8px 20px, 목록 간격 5px, 칸 여백 5px 10px. |
| x402 `?layout=rec` | 흐름·감사 줄 | `white-space: nowrap`과 말줄임으로 문장이 잘린다. |
| x402 `?layout=rec` | 타임라인·표 | 줄 높이 1.25, 셀 여백 5px 8px, 영수증 정의 목록 간격 0.1rem. |
| 상황판 | 카드 그리드 | `gap` 1rem(16px). 섹션 기준 24px에 못 미친다. |
| 상황판 | 본문 | 줄 높이 1.5, 글꼴 `system-ui`. 색은 `#111924`, `#74d6b4` 등 고정값이다. |
| 상황판 | 테마 | `theme.js`가 없다. |

## 적용 내용

- 두 HTML의 인라인 스타일에 규격 다크·라이트 토큰, `--radius 12px`, `--gap 8px`, `--gap-4 24px`, `--font-ui`, `--font-mono`를 넣었다. 본문은 16px, 줄 높이는 1.6이다. 섹션 간격과 카드 안쪽 여백은 24px·16px이다. 제목은 2.25rem이다.
- 포커스 링은 2px `--accent`, 셀렉트·버튼·링크의 최소 높이는 44px, `prefers-reduced-motion`을 둔다.
- 다크 토큰은 `:root`와 `:root[data-theme="dark"]`에 함께 있다. 라이트는 `:root[data-theme="light"]`이다. 인쇄 매체는 사용자 속성으로 종이 색을 덮는다.
- x402 `?layout=rec`는 세 열 그리드 영역을 유지한다. 글자는 16px, 간격은 24px이다. 말줄임과 `nowrap`은 빠졌다.
- 상황판 카드 간격은 24px, 칸 여백은 24px, 위 테두리는 `var(--ok)`, 이슈 칸은 `var(--wait)`이다.

## 레퍼런스와 수정 후 화면

비교 이미지는 `handoff/ux-refs/after/q820-*-1440-*-hero.png`이다. 왼쪽은 메인 체크아웃의 레퍼런스, 오른쪽은 1440x900 캡처이다. 규격 §5의 캡처 높이는 810이고, 이 브리프가 적은 비교 높이는 900이다. 캡처 높이는 900으로 맞췄다.

| 항목 | 같은 점 | 다른 점 |
| --- | --- | --- |
| 다크 바탕 | OMP 실행 화면과 같이 어두운 바탕, 카드 테두리, 큰 제목을 쓴다. x402 다크 바탕은 `#0d0f12`이다. | OMP는 모노스페이스 실행 로그이다. x402는 결제 요약 카드와 흐름 목록이다. |
| 라이트 바탕 | assistant-ui 클론과 같이 흰 바탕, 옅은 회색 카드, 큰 제목, 위쪽 컨트롤을 둔다. | 클론은 채팅 예시 페이지이다. x402는 영수증이고 상황판은 지표 카드 세 장이다. 사이드바는 없다. |
| 글자 | 본문 16px, 줄 높이 1.6, 제목이 본문보다 크다. | 레퍼런스 터미널·포스터는 더 촘촘한 모노 글자이다. 우리 글꼴은 `"Pretendard", "Noto Sans KR", system-ui, sans-serif`이다. |
| 상태 색 | 정상·성공 글자는 녹색이다. 402 제목은 대기 색이다. | OMP 포스터의 주황·청록 강조와 규격 `--ok` `#3fb950`, `--wait` `#d6a21a`는 값이 다르다. 화면은 규격 값을 쓴다. |
| 여백 | 카드와 흐름 항목 사이가 24px 이상 떨어져 있다. | 상황판 1440은 카드 아래에 빈 면이 넓다. OMP 화면은 프레임 안을 채운다. |
| 녹화 배치 | 감사 단계, 결제 흐름, 거래 타임라인의 세 열을 유지한다. `+1단계`, 필터, CSV 내보내기가 보인다. | 좁은 열의 긴 문장은 다음 줄로 넘어간다. 예시로 가운데 열의 `네트워크`가 줄 끝에서 나뉜다. |

수정 후 1440 다크·라이트에서 확인한 표시 값:

- x402: 제목 `B3 x402 모의 결제`, 금액 `7,654 KRW`, 네트워크 `mock:test`, 상태 코드 402 / 미기록 / 미기록 / 200, 감사 단계 6 / 4 / 6 / 6. 흐름은 첫 요청, HTTP 402 Payment Required, 전원 서명 · 완료, 결제 헤더를 붙인 재요청 순이다.
- x402 녹화: 거래 1 · 1,000 KRW, 전체 4건 10,000 KRW, 결과 필터 `전체`, 정렬 `기록 순서`.
- 상황판: `2 / 3개`, 전체 거래 `4건`, 재요청 성공 `2건`, 결제 합계 `4,000 KRW`, 시나리오 `W2`, 자동 단계 `4개`, 보류 단계 `1개`, 상태 문구 `정상`.
- 다크 버튼 문구는 `라이트 테마`, 라이트 버튼 문구는 `다크 테마`이다.
- 390 폭에서는 카드가 세로로 쌓인다. 상황판은 테마 버튼이 다음 줄로 내려간다.

## 스크린샷

| 파일 | 크기 |
| --- | --- |
| `handoff/ux-refs/after/q820-x402-1440-dark.png` | 1440x900 |
| `handoff/ux-refs/after/q820-x402-1440-light.png` | 1440x900 |
| `handoff/ux-refs/after/q820-x402-390-dark.png` | 390x900 |
| `handoff/ux-refs/after/q820-x402-390-light.png` | 390x900 |
| `handoff/ux-refs/after/q820-x402-rec-1440-dark.png` | 1440x900 |
| `handoff/ux-refs/after/q820-x402-rec-1440-light.png` | 1440x900 |
| `handoff/ux-refs/after/q820-status-1440-dark.png` | 1440x900 |
| `handoff/ux-refs/after/q820-status-1440-light.png` | 1440x900 |
| `handoff/ux-refs/after/q820-status-390-dark.png` | 390x900 |
| `handoff/ux-refs/after/q820-status-390-light.png` | 390x900 |
| `handoff/ux-refs/after/q820-x402-1440-dark-hero.png` | 1440x900, OMP 실행과 나란히 |
| `handoff/ux-refs/after/q820-x402-1440-light-hero.png` | 1440x900, assistant-ui와 나란히 |
| `handoff/ux-refs/after/q820-status-1440-dark-hero.png` | 1440x900, OMP 어드바이저 포스터와 나란히 |
| `handoff/ux-refs/after/q820-status-1440-light-hero.png` | 1440x900, assistant-ui와 나란히 |

스크린샷 커밋은 `447a603ec6e2e7a179cb2372dbb05405c9ad95e0`이다.

## 시험

| 명령 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest web/x402view/tests web/status/tests -q -n 4` | 28 passed in 25.72s, 종료 코드 0 |
| `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_properties_table_format.py gateway/tests/test_properties_test_paths.py gateway/tests/test_properties_nodes_exist.py gateway/tests/test_report_commit_shas.py -q -n 4` | 진행 100%, 점 121개, 종료 코드 0 |
| `/home/box/gate-venv-t/bin/python scripts/ui_spec_check.py` | 종료 코드 0. 대상은 chat, harness, mesh이다. |
| `/home/box/gate-venv-t/bin/python scripts/ui_xss_lint.py` | 종료 코드 0. 기존 ALLOW 행만 출력된다. FAIL은 없고 허용 목록을 추가하지 않았다. |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t scripts/ci_gate.sh --only pytest` | pytest FAIL. 1790 passed, 1 failed, 1 skipped, 0 errors. pytest 요약 줄은 `1 failed, 1790 passed, 1 skipped, 35 xfailed in 151.86s`. mutants 단계는 SKIP. |

LIVE-P667은 `web/x402view/tests/test_x402_status_layout.py`의 `test_live_p667_tokens`, `test_live_p667_dom_repeat`이다. 문서 첫 줄의 속성 ID 표기는 `(속성 ID 없음)`이다. 같은 입력의 HTML 바이트를 두 번 만들어 비교한다. 감사 루트 시나리오 시험은 추가하지 않았다. B3 x402 감사 루트는 기존 LIVE-P362가 본다.

`ci_gate.sh --only pytest`의 실패 1건은 `gateway/tests/live/test_p19_isolation.py::test_p19_signer_recovers_stale_socket_and_preserves_live_listener`이다. 재시작한 서명 프로세스가 30초 안에 끝나지 않았고, stderr는 `OSError: [Errno 98] Address already in use`이다. 같은 시험을 `-n` 없이 한 번 다시 돌리면 통과했다(종료 코드 0). 이 브랜치의 `dba74ed9d3d694996c343c6ce6055492e0eeba97` 대비 diff에 `gateway/`와 해당 시험 파일은 없다. 기대값을 바꾸지 않았다. 시스템 `python3`로 돌린 첫 실행은 `No module named pytest`로 즉시 실패했고, 위 표는 venv 파이썬으로 다시 돌린 결과이다.

## 커밋

- 초안 `82872a6334b1f20215dc7251403cccddf7556fae`
- 화면·LIVE-P667 `d06c81cb97c4abf24be6f72bee677f30dbb612c4`
- 스크린샷 `447a603ec6e2e7a179cb2372dbb05405c9ad95e0`
- 보고서 본문 `16dd015eb3e86a02b819bb1a0dad5b379f1ba3da`
