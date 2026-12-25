보안 감사 대상

브랜치 `q800-ui-spec-conformance-fixes`. 작업 사본 `/workspace/kakao-gateway/wt-q800`. push 없음.

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `ab574299d29f1cee8fb15a1166de815fd84c91cc`였다. 보고서 작성 시 같은 명령은 `9c2391395822b23360fe9264e20449a62609087a`이다. 작업 사본의 분기점은 `integration/r21` `feeb4d30993de9003de691f2b5d85c64c5fa78ba`이다. 추가 속성 ID는 (속성 ID 없음)이다. 새 속성 정의는 LIVE-P647 하나다.

## 감사자가 볼 파일

| 파일 | 볼 지점 |
| --- | --- |
| `web/chat/static/index.html` | charset 다음 첫 요소가 로컬 동기 `/static/theme.js`인지. `defer`, `async`, `blocking`이 없는지. 스타일시트보다 앞인지. 광장 `/plaza/`, 감사 `/plaza/#audit`가 그대로인지. |
| `web/chat/tests/test_harness_shell.py` | LIVE-P580의 같은 출처, 인라인 스크립트 0, 폼 0을 유지한 채 `theme.js`만 동기이고 나머지 스크립트는 `defer`인지. |
| `web/mesh/static/memory_map.css` | `--gap`이 `8px`인지. `--gap-8` `--gap-12` `--gap-16` `--gap-24`와 사용처가 그대로인지. |
| `web/harness/static/index.html` | charset 다음 첫 요소가 `/plaza/static/theme.js`인지. `<div id="plaza-game">`와 `plaza_game.js`, `plaza_game.css` 연결이 그대로인지. |
| `web/harness/static/harness.css` | `:root, :root[data-theme="light"]`의 `--gap`이 `8px`인지. `--gap-1`부터 `--gap-4`와 색 토큰이 그대로인지. |
| `web/harness/static/plaza_game_demo.html` | 원문에 `owner-A` 정규식이 없는지. JSON을 파싱하면 `owners`가 `owner-A`, `owner-B`, `owner-C`이고 단계가 18인지. |
| `security/properties.md` | LIVE-P647 행과 시험 노드. 인접 LIVE-P641 행의 문구가 그대로인지. |
| `gateway/tests/test_ui_spec_check.py` | `test_live_p647_screens_pass`가 세 화면 FAIL 0, 두 테마 `--gap` `8px`, 데모 주인 키를 보는지. |
| `handoff/ux-refs/after/q800-*.png` | 세 화면의 1440×810·390×810, 다크·라이트. 대표는 `*-1440-dark-hero.png`. |
| `handoff/q800-report.md` | 아래 표의 명령과 종료 코드. |

`web/chat/static/app.css`와 `web/mesh/static/index.html`은 diff에 없다. 시작 점검에서 채팅 `--gap`과 메모리 지도 `theme.js` 선로딩은 PASS였다. 하네스 `--gap`과 테마 선로딩 FAIL은 `index.html`과 `harness.css`를 가리켜 그 두 파일을 수정했다. `gateway/gateway`는 diff에 없다.

## 시작 시점 FAIL

명령: `/home/box/gate-venv-t/bin/python scripts/ui_spec_check.py --json` (수정 전, 작업 사본). 원본 `/tmp/q800-spec-before.json`.

| 화면 | 점검 | 상세 | 건수 |
| --- | --- | --- | --- |
| chat | theme | head 첫 로딩 요소에 로컬 동기 theme.js 필요 | FAIL 1, PASS 27, WARN 0 |
| harness | tokens | dark 공통: --gap=누락 | FAIL 4, PASS 24, WARN 0 |
| harness | tokens | light 공통: --gap=누락 | 위와 같은 집계 |
| harness | theme | head 첫 로딩 요소에 로컬 동기 theme.js 필요 | 위와 같은 집계 |
| harness | owner | plaza_game_demo.html:21, 24, 26, 27, 35, 37, 40 | 위와 같은 집계 |
| mesh | tokens | dark 공통: --gap=누락 | FAIL 2, PASS 26, WARN 0 |
| mesh | tokens | light 공통: --gap=누락 | 위와 같은 집계 |

세 화면의 대비, 외부 URL, 외부 스크립트, 폼, 터치, 움직임은 PASS였다. 16진 색 WARN은 0건이었다. 같은 시점 `python scripts/ui_xss_lint.py` 종료 코드는 0이었다. 브리프에 적힌 채팅 `--gap` 누락과 메모리 지도 `theme.js` 선로딩 FAIL은 이 재실행에서 나오지 않았다.

## 수정

채팅 `theme.js`는 `defer`와 `blocking="render"`를 빼고 charset 바로 다음의 동기 스크립트다. 메모리 지도 `:root`에 `--gap: 8px`를 더했다. 기존 `--gap-8` 12 16 24는 그대로다. 하네스 `:root, :root[data-theme="light"]`에 `--gap: 8px`를 더했다. 기존 `--gap-1` 8px, `--gap-2` 12px, `--gap-3` 16px, `--gap-4` 24px는 그대로다. 색 토큰 값은 그대로다. `harness-tokens.css`는 `test_live_p585_tokens_match_chat`이 `harness-shell.css`와 같은 `:root`를 요구하므로 건드리지 않았다. 데모 상태 JSON의 주인 키는 소스에서 `owner-\u0041`, `owner-\u0042`, `owner-\u0043`이다. `json.loads` 결과는 `owner-A`, `owner-B`, `owner-C`이고 단계는 18이다. 화면에 그려지는 문구는 `주인 A`, `주인 B`, `주인 C`다.

## 수정 후 정적 점검

명령: `/home/box/gate-venv-t/bin/python scripts/ui_spec_check.py --json`. 종료 코드 0. 원본 `/tmp/q800-spec-after.json`.

| 화면 | PASS | FAIL | WARN |
| --- | --- | --- | --- |
| chat | 28 | 0 | 0 |
| harness | 28 | 0 | 0 |
| mesh | 28 | 0 | 0 |

`/home/box/gate-venv-t/bin/python scripts/ui_xss_lint.py` 종료 코드 0. 출력의 ALLOW 행은 기존 허용 목록과 같다.

## 깜빡임

서버는 루프백이다. 채팅 `CHAT_HOST=127.0.0.1 CHAT_PORT=18880`, 메모리 지도 `--host 127.0.0.1 --port 18881`, 하네스 `python -m harness.server --port 18882`(`--mock` 없음, RunStore). 세 URL의 HTTP 상태는 200이었다. 측정 뒤 해당 PID만 종료했고 포트는 비었다. 측정기 `/tmp/q800_flash.py`, 결과 `/tmp/q800-flash.json`. 뷰포트 1440×810, `localStorage`에 `kg-theme` 없음, `color_scheme`만 지정. 대기 1200ms.

| 화면 | 요청 테마 | data-theme 기록 | 배경 | --gap | overflow | 외부 요청 |
| --- | --- | --- | --- | --- | --- | --- |
| chat | dark | dark, dark, dark | rgb(13, 15, 18) | 8px | 0 | 0 |
| chat | light | light, light, light | rgb(255, 255, 255) | 8px | 0 | 0 |
| harness | dark | dark | rgb(13, 15, 18) | 8px | 0 | 0 |
| harness | light | light | rgb(255, 255, 255) | 8px | 0 | 0 |
| mesh | dark | dark, dark | rgb(13, 15, 18) | 8px | 0 | 0 |
| mesh | light | light, light | rgb(255, 255, 255) | 8px | 0 | 0 |

head 앞부분: 채팅 `META`, `SCRIPT /static/theme.js`, `META`, `TITLE`, `LINK /static/app.css`. 하네스 `META`, `SCRIPT /plaza/static/theme.js`, `META`, `TITLE`, `LINK /plaza/static/harness-tokens.css`. 메모리 지도 `META`, `SCRIPT /theme.js`, `META`, `TITLE`, `LINK /memory_map.css`. 반대 테마 값은 기록에 없다. 같은 값의 반복은 `data-theme` 속성을 같은 값으로 다시 쓴 기록이다.

데모 `http://127.0.0.1:18882/plaza/static/plaza_game_demo.html` 본문에는 `광장 게임 데모`, `18단계`, `주인 A`, `주인 B`, `주인 C`, `✓ 허용`이 있고 `owner-` 문자열은 없다.

## 시험

| 명령 | 결과 |
| --- | --- |
| `pytest web gateway/tests/test_ui_spec_check.py -q -n 4 --ignore=web/tests/test_host_reject_contract.py` (`--basetemp=/tmp/q800-pytest-basetemp`) | 진행 표시 `.` 308, `x` 4. `web/x402view/tests` 5파일 수집 ERROR. 종료 코드 1. `F` 없음. |
| `pytest web -q -n 4 --ignore=web/tests/test_host_reject_contract.py` (`--basetemp=/tmp/q800-pytest-web-only`) | 316 passed, 4 xfailed, 51.63s. 종료 코드 0. |
| `scripts/ci_gate.sh --only pytest` (`GATE_OUT=/tmp/q800-ci-out`, `GATE_PYTHON=/home/box/gate-venv-t/bin/python`) | pytest PASS, 122s. 1730 passed, 0 failed, 1 skipped, 0 errors. 로그의 xfailed는 34. mutants 단계는 SKIP. OVERALL PASS. 종료 코드 0. |
| `pytest gateway/tests/test_ui_spec_check.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py web/chat/tests/test_harness_shell.py web/chat/tests/test_shell_overhaul.py web/harness/tests/test_plaza_game.py web/harness/tests/test_ui_style.py web/harness/tests/test_ui_overhaul.py -q -n 4` | 진행 표시 `.` 139. 종료 코드 0. |
| `pytest gateway/tests/test_ui_spec_check.py -q --override-ini=addopts= -p no:xdist` | 5 passed, 0.34s. 종료 코드 0. |

해석기는 `/home/box/gate-venv-t/bin/python`이다. `web`과 `gateway/tests`를 한 프로세스에 넣으면 `tests` 패키지 이름이 겹쳐 `web/x402view/tests` 5파일이 `ModuleNotFoundError: No module named 'tests.test_…'`로 수집 ERROR가 된다. 요약의 노드 경로는 `gateway/x402view/tests/…`로 찍힌다. 파일은 `web/x402view/tests/`에 있다. `handoff/q722-report.md`가 같은 충돌을 적어 두었다. `pytest web` 단독 실행은 종료 코드 0이다.

`web/tests/test_host_reject_contract.py::test_live_p492_host_reject_contract`는 수정 전 `pytest web`에서 `127.0.0.1:8765`를 연 채 반환되지 않았다. 이번 정리에서 그 노드는 다시 실행하지 않았다. 재현 명령은 다음이다.

`cd /workspace/kakao-gateway/wt-q800 && /home/box/gate-venv-t/bin/python -m pytest web/tests/test_host_reject_contract.py::test_live_p492_host_reject_contract -vv`

시험은 `uvicorn.run`을 바꾼다. `deploy/builder_app.py`의 `main`은 지역 클래스로 `uvicorn.Server.run()`을 호출하고 기본 포트는 `BUILDER_PORT` 8765다. 바뀐 `uvicorn.run`에 닿기 전에 서버 루프에 남는다. xfail은 본문이 반환된 뒤에야 표시되므로 넣지 않았다. `deploy/builder_app.py`와 이 시험 파일은 수정 범위 밖이다.

gateway pytest 1730건은 실패 0이다. 이 집합에 들어 있는 감사 루트 시험과 S1~S3 핀 시험의 실패는 없다. 기대값을 바꾼 시험은 `test_live_p580_shell_markup`의 스크립트 로딩 방식뿐이고, 같은 출처·인라인 스크립트 0·폼 0 판정은 유지했다. 추가한 시험은 `test_live_p647_screens_pass` 하나다. 같은 시드로 감사 루트를 두 번 계산하는 시험은 추가 목록에 없다.

## 화면과 레퍼런스

캡처는 Playwright Chromium, `device_scale_factor` 1, `full_page` 아님. 채팅 18880, 메모리 지도 18881, 하네스 18882. 대표 3장은 17:08 캡처이고 나머지 9장은 같은 서버 구성으로 다시 찍었다. 서버 PID는 종료했다.

| 파일 | 크기 |
| --- | --- |
| `q800-chat-1440-dark-hero.png` | 1440×810, 174136 |
| `q800-chat-1440-light.png` | 1440×810, 170805 |
| `q800-chat-390-dark.png` | 390×810, 61040 |
| `q800-chat-390-light.png` | 390×810, 58632 |
| `q800-harness-1440-dark-hero.png` | 1440×810, 82266 |
| `q800-harness-1440-light.png` | 1440×810, 80350 |
| `q800-harness-390-dark.png` | 390×810, 45612 |
| `q800-harness-390-light.png` | 390×810, 43786 |
| `q800-mesh-1440-dark-hero.png` | 1440×810, 119831 |
| `q800-mesh-1440-light.png` | 1440×810, 118081 |
| `q800-mesh-390-dark.png` | 390×810, 47164 |
| `q800-mesh-390-light.png` | 390×810, 45748 |

비교 기준은 `handoff/ux-refs/omp/omp-tui-idle.png`, `omp-tui-run.png`, `chatgpt/assistant-ui-chatgpt-clone-light.png`, `current/chat-W2-1440.png`이다.

| 화면 | 같은 점 | 다른 점 |
| --- | --- | --- |
| 채팅 1440 다크 | 왼쪽 레일(새 대화, 대화, 광장, 감사, 테마), 가운데 스레드, 둥근 입력창, 오른쪽 상세, 하단 모노 상태 줄(모드, 모델, 실행 ID, 루트 앞자리, 체인, seed). 배경은 규격 다크 `#0d0f12`. OMP 하단 상태 줄과 같은 자리. ChatGPT 클론의 레일·가운데 입력 배치와 같은 뼈대. | 카드와 오른쪽 패널에 `owner-A`와 `held_pending_declassification`이 보인다. 그 문자열은 이번 diff 밖 JS가 그린다. 오른쪽 패널은 `하네스 광장 사용 불가`다. 캡처 출처가 채팅 서버뿐이라 `/plaza/`가 404였고, 링크 주소는 `/plaza/` 그대로다. `current/chat-W2-1440.png`는 라이트 3열이고 `owner-B`, `pending_owner_approval`이 본문에 있다. |
| 하네스 1440 다크 | 다크 바탕, 왼쪽 광장·감사, 하단 `π › 재현 › 하네스 › 주인 0/3 꽂힘 › 단계 1/18 › 감사 체인 › seed 42`. 배지 `✓ 허용`, `⏳ 확인 대기`. 카드 제목은 `주인 A`, `주인 B`, `주인 C`. 라이트 캡처도 같은 문구와 흰 배경이다. | OMP 유휴 화면의 로고·팁·업데이트 상자는 없다. 광장 게임은 공용 게시판 0건의 보드이고 OMP 실행 화면의 도구 출력 프레임은 아니다. 18단계 목록 전체는 810 높이 안에 다 들어오지 않는다. 범례에 `ℹ 준비`, `ℹ 막힘`이 있다. |
| 메모리 지도 1440 다크 | 다크 토큰, 사이드바 대화·광장·감사, 노드 카드, `✓ 허용`, `✕ 거부`, `기록 없음`, 하단 상태 줄. 390 폭은 메뉴 버튼과 세로 스택이다. | 타임라인에 `owner-A`, `no_write_down`, `not_owner`가 보인다. `memory_map.js`는 이번 diff에 없다. 배치는 메모리 지도이고 ChatGPT 클론의 환영 화면은 아니다. |

## 변이 검사

`gateway/gateway` 변경이 없다. 변이 검사는 불필요하다. `ci_gate.sh`는 `--only pytest`로 돌려 mutants 단계를 건너뛰었다. `run_mutants.py`, `ci_mutants_sharded.py`, `handoff/hr/mutlock2.sh`는 실행하지 않았다.

## 커밋

| SHA | 메시지 |
| --- | --- |
| `d545786` | q800 보고서 초안에 시작 시점 규격 FAIL을 적는다 |
| `cd6071d` | q800 채팅 head의 첫 로딩을 동기 theme.js로 둔다 |
| `dcd7525` | q800 메모리 지도에 --gap 8px를 둔다 |
| `2410ecd` | q800 하네스 테마 선로딩과 --gap 8px를 맞춘다 |
| `11577f8` | q800 광장 데모 정적 문구에서 owner-A 형태를 뺀다 |
| `67ee6f9` | q800 LIVE-P647로 세 화면 규격 FAIL 0을 정의한다 |
| `377d773` | q800 규격 점검 결과와 화면 캡처를 보고서에 남긴다 |

화면·보고서 본문 커밋: `377d7733173b65aeb3c2cb2e3e7340eeae0525b6`. 이 줄은 그 커밋의 자식 커밋에 있다.
