보안 감사 대상

- `web/harness/api.py`의 감사 체인 재계산, 교차 연결 판정, 핀 대조 및 GET 응답 경계
- `web/harness/tests/test_verify.py`의 실제 실행 재현성 및 감사 파일 변조 검증
- `security/properties.md`의 LIVE-P601 정의와 시험 연결
- `handoff/q753-report.md`의 실행 결과와 재현 명령

작업 시작 시 `integration/r21`과 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 모두 `b18b59a341ddbc1650a44ccb4014000dcb9b0391`이다. 이 커밋은 `f10a873`의 후속이다. 동결일은 2026-12-09다.

`API_ROUTES`는 경로별 메서드, 실행 연산, 필수 문자열 필드를 등록한다. `handle`은 메서드와 본문을 검사하고 정렬된 JSON을 반환한다. `RunStore`는 시드 42의 실행과 감사 디렉터리를 관리한다.

`mesh.harness_audit`는 공개 필드만 표시하며 3주인 감사에는 M9의 5노드 검증기를, 2주인 감사에는 `mesh.verify_audit.verify_dir`의 4노드 검증기를 쓴다. 검증기는 순번과 연결 해시로 노드의 루트를 계산하고 노드 간 참조를 확인한다.

`scripts/harness_plaza_pin_check.py`의 `run_hash`는 별도 디렉터리에서 시드 42의 자동 실행 CLI를 호출한다. CLI 결과 JSON을 UTF-8로 키 정렬 직렬화하고 SHA-256에 `sha256:`을 붙인다. `scripts/harness_plaza_pin.json`에는 3주인 해시와 2주인 null이 있다.

## 핀 대조 범위

현재 실행의 체인과 교차 연결을 검증한다. 완료된 실행이 유효하고 모드에 핀이 있으면 기존 `run_hash`의 자동 실행 해시를 저장소 핀과 대조한다. `run_hash`는 현재 `RunStore`의 결과를 인자로 받지 않는다. 코어도 이미 반환된 단계별 결과를 다시 수집하는 인터페이스를 제공하지 않는다. 따라서 `pin.matches: true`는 현재 체인 검증과 기준 자동 실행의 일치를 뜻한다. 임의로 고른 어댑터가 포함된 현재 실행 결과 전체와 핀의 일치 여부는 이 응답으로 증명할 수 없다. 현재 실행 전체를 대조하려면 핀 스크립트와 코어 결과 인터페이스의 변경이 필요하다.

## 기준에서 확인한 제약과 결함

- `owners2` 핀이 null인 상태에서 기존 CLI는 2주인 자동 실행을 지원한다. 기준 작업 사본 `wt-int21`에서 `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_harness_plaza_pin.py::test_live_p594_pin_matches_real_run -q -n 4`를 실행하면 `harness-plaza pin 불일치 owners2`로 실패한다. `/home/box/gate-venv-t/bin/python scripts/harness_plaza_pin_check.py --update`의 출력은 3주인 `sha256:5c6988cc206e3239cb7d3776cd5736d32457aef1b15bc593e9fedc63dc1dce59`, 2주인 `sha256:a6183d51297e8db8bcf50a50a3963e4eda19e16e37adf2e2844609e427895c5a`였다.
- 체크아웃의 실제 `BuilderApp` 데모 경로에 요청했을 때 실행 전 GET은 200, POST는 405였다. `git show b18b59a:deploy/Dockerfile`과 `git show b18b59a:deploy/Dockerfile.dockerignore`에서 빌더 이미지에 하네스·메시·SDK·핀 스크립트를 제공하는 경로가 빠져 있다. 이미지에서 `/plaza/*`를 쓰려면 이 패키징을 다뤄야 한다.
- `rg -n '/plaza/api/verify' web/harness/static`에서 화면의 호출 지점은 조회되지 않는다. 화면 연결은 별도 브리프 범위다.
- `gateway/gateway` 변경이 없어 변이 검사가 필요하지 않다. 전체 시험 게이트는 `scripts/ci_gate.sh --only pytest`로 호출했다.

## 커밋

| 내용 | SHA |
| --- | --- |
| 설계와 기준 | `5feb5e8d185b4566f0b43b8bcea4781b5e6b1f6d` |
| 검증 API | `6f9bc1b374ee2e227e36c6239ef840c837d318fb` |
| LIVE-P601 및 시험 | `7ce45b85a1826f5c09f5cab6f9ac87f38f6dc50f` |
| 순번 변조 시험 수정 | `3fb7ebc4c4b63fb2bb0117a90f090068c787875e` |

## 실제 RunStore 실행

모든 GET은 HTTP 200이었다. 노드 셀은 검증된 레코드 수, 루트 앞 16자, 노드 판정 순서다.

| 단계 | gateway | private-A | private-B | private-C | shared | links | ok | pin.matches |
| --- | --- | --- | --- | --- | --- | ---: | --- | --- |
| 3주인 실행 전 | 0 / `sha256:000000000` / true | 0 / `sha256:000000000` / true | 0 / `sha256:000000000` / true | 0 / `sha256:000000000` / true | 0 / `sha256:000000000` / true | 0 | true | null |
| 3주인 첫 확인 대기 | 2 / `sha256:916972288` / true | 2 / `sha256:f590782e3` / true | 0 / `sha256:000000000` / true | 0 / `sha256:000000000` / true | 0 / `sha256:000000000` / true | 0 | true | null |
| 3주인 완료 | 31 / `sha256:5a2a58010` / true | 6 / `sha256:59f50bcb1` / true | 4 / `sha256:dff166413` / true | 4 / `sha256:f33bd93fc` / true | 8 / `sha256:fa06a9254` / true | 16 | true | true |
| 3주인 감사 복사본 변조 | 0 / `""` / false | 6 / `sha256:59f50bcb1` / true | 4 / `sha256:dff166413` / true | 4 / `sha256:f33bd93fc` / true | 8 / `sha256:fa06a9254` / true | 0 | false | null |
| 2주인 실행 전 | 0 / `sha256:000000000` / true | 0 / `sha256:000000000` / true | 0 / `sha256:000000000` / true | 해당 없음 | 0 / `sha256:000000000` / true | 0 | true | null |
| 2주인 첫 확인 대기 | 2 / `sha256:aec9e2e61` / true | 2 / `sha256:d50118331` / true | 0 / `sha256:000000000` / true | 해당 없음 | 0 / `sha256:000000000` / true | 0 | true | null |
| 2주인 완료 | 25 / `sha256:0461797c5` / true | 6 / `sha256:98a38bf42` / true | 4 / `sha256:fe13c2265` / true | 해당 없음 | 6 / `sha256:a5ce3fd7d` / true | 12 | true | null |

시드 42와 어댑터 순서 openai·anthropic·mcp로 3주인 실행을 두 번 진행했다. 실행 전, 첫 확인 대기, 완료 응답의 JSON 바이트가 모두 같았다. 완료된 첫 실행의 감사 JSONL만 새 저장소로 복사해 체인 결과가 같은지 확인한 뒤 gateway 파일의 첫 줄 `fields.seq`를 1 늘렸다. 전체와 gateway 노드 판정이 false로 바뀌었다. 복사본의 실행 상태는 시작 전이라 핀 판정은 null이었다.

`/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_verify.py -o addopts='' -q -rP`로 표의 값을 재현할 수 있다.

## 시험 결과

- 가상 환경의 `python -m pytest web/harness -q -rP`는 38건 통과, 기존 strict xfail 1건이었다. 기존 xfail은 `web/harness/tests/test_reset_owners.py::test_live_p593_two_owner_ui_advance`이며 화면이 실행 버튼에 세 주인 연결을 요구한다.
- `/home/box/gate-venv-t/bin/python -m pytest web/harness gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4`는 종료 코드 0이었다.
- `/home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m9.py::test_live_p339_m1_and_s_pins_unchanged -q -n 4`는 1건 통과했다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`는 1635건 통과, 4건 실패, 1건 건너뜀, xfail 30건으로 종료했다. 실행 로그는 `/tmp/tmp.LwEHhos43p/pytest.log`다.

| 전체 게이트 실패 노드 | 기준 및 재실행 결과 |
| --- | --- |
| `gateway/tests/test_harness_plaza_pin.py::test_live_p594_pin_matches_real_run` | 기준에서도 2주인 실행 해시와 null 핀의 차이로 실패했다. |
| `gateway/tests/test_harness_plaza_pin.py::test_live_p594_changed_pin_exits_one` | 기준에서도 변조한 3주인 핀과 null인 2주인 핀을 모두 불일치로 보고해 기존 단일 모드 기대값과 달랐다. |
| `gateway/tests/test_harness_browser_smoke.py::test_live_p595_browser_chain_verdict` | 기준에서도 strict XPASS였다. 기존 xfail 사유는 4노드 검증기의 private-C 교차 연결 누락이다. 기준의 `mesh.harness_audit`는 private-C 디렉터리가 있는 실행에서 5노드 검증기를 쓴다. |
| `gateway/tests/test_rec_day_check.py::test_live_p554_json_items` | 전체 실행에서는 점검 5개 중 1개가 실패했다. 기준과 q753 작업 사본에서 해당 노드를 다시 실행했을 때 모두 통과했다. 전체 실행의 로그에는 실패한 점검 항목명이 남지 않았다. |

표의 각 시험은 해당 작업 사본에서 `DEMO_MODE=1 /home/box/gate-venv-t/bin/python -m pytest <시험 노드> -q -n 4`로 재실행할 수 있다. 기존 시험의 기대값과 xfail은 유지했다.

응답 표와 수용 시험 결과를 처음 기록한 커밋은 `7047e0c`이다. 시험의 속성 표시 형식은 `cc3130c`에서 적용했다.
