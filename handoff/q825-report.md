보안 감사 대상

# q825 동결 점검표 UI·재녹화 도구 절 보고서

## 변경 파일

| 파일 | 변경 | 감사자가 볼 지점 |
| --- | --- | --- |
| `handoff/freeze-checklist-1209.md` | 끝에 `## (g) UI·재녹화 도구` 절 24행을 더했다. (a)~(f) 절의 삭제 줄은 0이다. | 실제 AI 행은 `env -u OMNIROUTE_API_KEY`로 키를 뺀 환경이다. 명령과 결과 열에 키 값은 없다. 접근성 종료 코드 1과 테마 종료 코드 1은 알려진 위반을 기대 결과로 적었다. 소요 시간은 2026-12-04 19:56 KST 실행이다. |
| `gateway/tests/test_freeze_checklist_ui_tools.py` | LIVE-P672 시험 3개. 수집하면 11노드다. | `_env()`가 `OMNIROUTE_API_KEY`, `GATEWAY_LLM_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`를 빼고 `--help`를 실행한다. 제품 코드 호출은 `python -m mesh.harness_plaza --dir DIR --auto --json` 하나이고, 판정 값을 다시 계산하지 않는다. |
| `security/properties.md` | `### LIVE-P672` 절. | 시험 노드 세 개를 연결했다. |
| `handoff/q825-report.md` | 이 보고서. | |

`gateway/gateway` 변경은 0줄이다. 변이 검사는 필요하지 않다. 통합 담당의 `handoff/hr/mutlock2.sh --shards 3` 대상이 아니다.

## 기준

- `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `6087928fabdaa2310eb5e28f18f1e5e2c08e635e`이다. 브랜치는 `feat/r21-multihost`이다.
- 작업 사본 `/workspace/kakao-gateway/wt-q825`의 기준은 작업 시작 때 `integration/r21`의 `c9193776cdd54fa5c064ff20e6fe76982ca6dd35`이다. 브랜치는 `q825-freeze-checklist-ui-tools`이다. push하지 않았다.
- `f10a873`은 위 두 커밋의 조상이다.
- 설계 메모 `handoff/harness-plaza-plan.md`를 읽었다. 계약 모듈은 모의 없이 `mesh.harness_plaza` CLI로 시험했다.
- 기존 동결 시험 `gateway/tests/test_freeze_checklist_1209_commands.py`(LIVE-P499), `test_freeze_dates_weekdays.py`(LIVE-P508), `test_freeze_checklist_steps.py`(LIVE-P473)를 읽었다.
- `--help` 종료 코드 0인 스크립트: `scripts/rerecord_state.py`, `scripts/plaza_live_full_smoke.py`, `scripts/plaza_live_ai_smoke.sh`, `scripts/ui_spec_check.py`, `scripts/ui_xss_lint.py`, `scripts/ui_a11y_check.py`, `scripts/ui_theme_check.py`, `scripts/ui_compare.py`, `scripts/ui_shots.py`, `scripts/rerecord_scan.py`. `scripts/plaza_record.py`는 이 트리에 없다.

## 점검표 실행

24행을 2026-12-04 19:56 KST에 저장소 루트에서 실행했다. 재녹화 상태 고정은 같은 명령을 두 번 실행해 출력이 같았다.

- 종료 코드 0: UI 개편 25건, UI 비교 `경로 확인 10쌍, 예정 0쌍`, 스크린샷 기동, 아바타 광장 10 passed와 1 xfailed, 빌더 광장 Chromium 종단 3 passed와 1 xfailed, 재녹화 단계 목록 20줄, 재녹화 상태 고정 세 행, 재녹화 도구 시험 5건, 실제 AI 스모크 래퍼 `실제 AI 스모크 건너뜀`, 실제 AI 스모크 시험 6건, 화면 규격 PASS 84행, 문자열 삽입 ALLOW, 접근성 하네스와 메시 지도, UI 점검 도구 시험 21건, LIVE-P672 11건.
- 종료 코드 3: 키 없는 `scripts/plaza_live_full_smoke.py`. 표준 오류는 `실제 AI 환경 설정을 사용할 수 없다.`
- 종료 코드 2: 주인 2명 `--step 7`. 표준 오류는 `옵션이 올바르지 않다.`
- 종료 코드 1: 접근성 전체와 Chromium(FAIL 2건), 테마 정적(하드코딩 색 51행, 변수 누락 13행)과 Chromium(x402와 status의 라이트 행 `반대 테마 배경`).
- 재녹화 값: 주인 3명 3단계 `루트 916972288`, 주인 2명 3단계 `루트 aec9e2e61`, 19단계 JSON `audit_rows` 53, `root9` `5a2a58010`, `screen_step` 19, `waiting_confirm` false.

## 발견 사항

1. `scripts/ui_a11y_check.py`의 숨김 조작 요소. `web/chat/static/index.html:78`의 `<button id="jump-latest" hidden>맨 아래로</button>`가 `이름 누락` FAIL이다. `Element.text()`(`scripts/ui_a11y_check.py:40`)는 요소 자신에 `hidden`이 있으면 빈 문자열을 내고, `element_checks`(138~142행)는 숨김 여부를 보지 않고 이름을 요구한다. 버튼 글자는 `맨 아래로`다. 이 파일은 수정 범위 밖이다.
   재현: `/home/box/gate-venv-t/bin/python scripts/ui_a11y_check.py --screen chat; echo $?` → FAIL 2행, 종료 코드 1.
2. 채팅 첫 제목 `h2`(`web/chat/static/index.html:33`). 같은 재현 명령에서 `첫 제목 → h2`가 나온다.
3. `scripts/ui_theme_check.py` 정적 점검 종료 코드 1. 하드코딩 색 51행, 변수 누락 13행. 파일은 `web/chat/static/app.css`, `web/chat/static/m1.css`, `web/harness/static/harness.css`, `web/harness/static/plaza_game.css`, `web/status/index.html`, `web/x402view/index.html`이다.
   재현: `/home/box/gate-venv-t/bin/python scripts/ui_theme_check.py; echo $?`
4. 기존 `xfail(strict=True)` 두 건이 점검표 기대 결과에 있다. `web/harness/tests/test_plaza_game_polish.py::test_live_p650_step_19_public_actor`, `gateway/tests/test_plaza_ui_e2e.py::test_live_p669_live`.
5. 박스 부하. `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`는 2026-12-04 19:59~20:02 KST에 OVERALL FAIL이다. 단계 값은 `1838 passed, 1 failed, 1 skipped, 0 errors`이고 pytest 요약은 `1 failed, 1838 passed, 1 skipped, 36 xfailed in 213.98s`이다. 실패 노드는 `gateway/tests/test_plaza_ui_e2e.py::test_live_p669_missing_key`이다. Chromium `Runtime.evaluate`가 45초 안에 응답하지 않았다. 같은 파일의 점검표 행은 19:56 실행에서 종료 코드 0, 3 passed, 1 xfailed, 12.1초였다. 부하 평균 62에서 그 노드만 다시 실행하면 루프백 서버가 45초 안에 준비 문구를 내지 못해 `루프백 서버 기동 실패`로 끝났다. LIVE-P672는 그 게이트의 FAILED 목록에 없다. 직전 전용 실행은 11건 통과, 9.1초였다. 부하 평균 135에서 같은 파일을 다시 실행하면 `scripts/plaza_live_full_smoke.py --help`와 `mesh.harness_plaza` 자식이 종료 코드 -9와 시간 초과로 실패했다. 이번 시험 파일에 xfail 표시는 없다. 부하 평균 160 이상에서는 전체 게이트를 다시 돌리지 않았다.

## 속성 ID

- LIVE-P672를 `security/properties.md`에 정의하고 시험 노드 세 개를 연결했다.
- docs 점검표 1번 명령의 중복은 0건이고 종료 코드는 0이다. `LIVE-P` 건너뜀 구간에 `(670, 671)`이 있다. 번호는 브리프가 지정했다.
- `gateway/tests/test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_properties_nodes_exist.py`, `test_properties_table_format.py`, `test_properties_test_paths.py`, `test_freeze_checklist_1209_commands.py`, `test_freeze_dates_weekdays.py`, `test_freeze_checklist_steps.py`, `test_report_headers.py`, `test_docs_whitespace.py`를 한 번에 실행해 종료 코드 0이다.

## 검증

- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_freeze_checklist_ui_tools.py -q -n 4`: 2026-12-04 19:58 KST, 11건 통과, 종료 코드 0, 9.1초.
- `git diff --name-only integration/r21 -- gateway/gateway` 출력은 0줄이다.
- M1 18단계 감사 루트, S1~S3 핀, 기존 시험 기대값, `mesh/tests/test_rules_registry.py`의 변경은 없다. 규칙 파일과 공용 키를 더하지 않았다.

## 커밋

- `0fb88b5493ac6b2424751567d2dfbe1e2f6f0af3` 보고서 초안
- `43475eac353a97679cf268d734bb41c27a7e7227` 동결 점검표 UI·재녹화 도구 절
- `e78bf9ae7e28115bc142259b7ce8b31d004dec15` LIVE-P672 시험과 속성 정의
- `55e5576735700e0daf4531b1a61dfa99f3e3ea8e` 점검표 소요 시간
- `9c58830e5be80f6b6b5a361cb6289563c5e825e9` 이 보고서 본문
