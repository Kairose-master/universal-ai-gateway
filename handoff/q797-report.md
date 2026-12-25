보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `scripts/ui_xss_lint.py` | 위험 API 검출, 주석 제외, 종료 코드와 결과 정렬 |
| `scripts/ui_xss_allow.json` | 사용 구문별 허용 사유와 삭제된 구문의 경고 |
| `handoff/ui-xss-lint-baseline.md` | 서버 자료의 DOM 도달 경로와 수정 권고 |
| `gateway/tests/test_ui_xss_lint.py` | LIVE-P644와 고정 시드 재현 시험 |
| `security/properties.md` | LIVE-P644 정의와 시험 노드 |
| `handoff/q797-report.md` | 기준 커밋과 검증 결과 |

작업 시작 시 `integration/r21`은 `0f62ad153d306029c4f8a5cb92949ba8cf0677ca`였다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `bc97fd556badad38750eee5faeecfe5bdcdafa4a`를 반환했다. 동결일은 2026-12-09다.

## 화면 현황 초안

| 화면 | 파일과 구문 | 자료의 출처와 처리 |
| --- | --- | --- |
| 채팅 | `app.js:819` `template.innerHTML` | 재생 커서의 `memory.html`을 파싱하고 화면에 붙인다. |
| 채팅 | `app.js:1066`, `conversation_list.js:40,45` `href`, `src` | 같은 출처의 고정 경로를 설정한다. |
| 채팅 | `app.js:195,202`, `harness-panel.js:118`, `harness-stream.js:89` `setTimeout` | 함수 참조 또는 화살표 함수를 전달한다. |
| 채팅 | `index.html`, `m1.html` | 스크립트와 링크 목적지는 고정 경로다. 동적 표시에는 `textContent`, 텍스트 노드, 입력값 대입을 쓴다. |
| 하네스 | `harness.js:442`, `audit_view.js:301`, `guide.js:155` `innerHTML` | 상태·감사 자료를 포함한다. 렌더러에서 이스케이프하거나 숫자·고정 열거값으로 제한한다. |
| 하네스 | `index.html` | 스크립트와 스타일 참조는 고정 경로다. |
| 메시 | `memory_map.js:252` `setAttribute(key, value)` | SVG 도형·텍스트 구성은 호출부에서 속성 키를 정한다. |
| 메시 | `replay.js:123`, `memory_map.js:647` `setTimeout` | 화살표 함수 또는 Promise의 완료 콜백을 전달한다. 화면 자료는 텍스트로 넣는다. |
| 메시 | `index.html` | 스크립트와 링크 목적지는 고정 경로다. |
| x402 | `index.html` | 서버 HTML 템플릿이 표시 자료를 채운다. 링크 목적지는 고정이고 인라인 스크립트는 기존 요소를 필터링하고 재배치한다. |
| 상태 | `index.html` | 서버 HTML 템플릿과 고정 새로고침 링크를 쓰며 스크립트가 없다. |
| 전체 | `outerHTML`, `insertAdjacentHTML`, `document.write`, 이벤트 속성 설정, 동적 URL, `eval`, `new Function`, 문자열 타이머 | 화면 소스에서 해당 직접 사용을 찾지 못했다. |

초안 검색은 지정된 다섯 경로의 JS와 HTML에서 `rg -n -i`로 위 API와 속성 이름을 대조했다. 점검기 실행 결과는 기준 문서에 기록한다.

## 검증 결과

| 실행 | 관측 결과 |
| --- | --- |
| `python3 scripts/ui_xss_lint.py`, `python3 scripts/ui_xss_lint.py --json` | JS·HTML 24개에서 FAIL 1건, ALLOW 7건, WARN 0건. 두 출력 형식의 종료 코드는 1이다. JSON 두 실행은 바이트까지 같았다. |
| `python3 scripts/ui_xss_lint.py --list`, `python3 scripts/ui_xss_lint.py --list --json` | 패턴 11개를 출력하고 0으로 종료했다. 각 명령의 반복 출력은 같았다. |
| `python3 scripts/ui_xss_lint.py --bad-option` | 종료 코드 2를 반환했다. |
| `python -m pytest gateway/tests/test_ui_xss_lint.py -q` | `/home/box/gate-venv-t/bin`을 PATH 앞에 두고 실행했다. 5개가 통과했다. |
| `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_ui_xss_lint.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_demo_bundle.py::test_m1_recording_roots_repeat -q -n 4` | 123개가 통과했다. M1 18단계 실행의 노드별 감사 루트가 기록과 일치했다. |
| `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/live/test_official_roots.py gateway/tests/test_doc_roots_are_pinned.py -q -n 4` | 4개가 통과했다. 공식 S1~S3 핀과 문서 참조가 일치했다. |
| `/home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_harness_integration.py deploy/tests/test_plaza_e2e.py web/harness/tests/test_ui.py -q -n 4` | 11개가 통과했다. 실제 `RunStore`와 `handle`, SDK 어댑터, 광장 단계기, 감사 자료, 정적 화면과 빌더 라우팅을 확인했다. 기존 LIVE-P590 시험의 시드 42 두 실행에서 API 응답과 노드별 감사 루트가 일치했다. |
| `GATE_VENV=/home/box/gate-venv-t scripts/ci_gate.sh --only pytest` | PASS. 1718개 통과, 1개 건너뜀, 실패와 오류 0개다. |
| `git diff --check 0f62ad1` | 종료 코드 0이다. |

모듈 통합 시험에서 새로 재현된 결함은 0건이다. 화면 점검의 FAIL 1건은 채팅의 서버 HTML 파싱 경로로, 위험도와 수정 제안을 [기준 문서](ui-xss-lint-baseline.md)에 기록했다. 점검 범위는 직접 구문이며 변수에 저장한 타이머 문자열과 서버 템플릿의 데이터 흐름은 수동 검토 대상이다.

제품 코드 변경이 없어 변이 검사 대상이 없다.

## 단계 커밋

| SHA | 변경 |
| --- | --- |
| `028945c58e323a921389e28b58e83e3adb0ce418` | 감사 범위와 화면 현황 초안 |
| `cda34b546ba3d660614dfb062ad24fcd8c96b2a0` | 점검기와 허용 목록 |
| `57f46b1f78e7fac8a77ae7792d9a6f96e434f025` | 통합 화면 기준 결과 |
| `10ad6545fcdbf1aae67fb66014da9699b06ea5b4` | LIVE-P644와 점검기 시험 |
