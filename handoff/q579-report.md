보안 감사 대상

## 변경 파일

- `handoff/freeze-hotfix-procedure.md`
- `handoff/q579-report.md`

## 감사자가 봐야 할 지점

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `a4ff42c906a9e6bad19b13581df8ade57e5b05e3`이다. 그 시점의 `integration/r21`과 `feat/r21-multihost`도 이 커밋이다. 작업 사본은 `/workspace/kakao-gateway/wt-q579`이고 브랜치는 `q579-freeze-hotfix-procedure`이다. push하지 않았다.

절차서는 변경 종류 7행이다. 문서만, gateway/tests만, gateway/gateway, mesh, web, deploy, 워크플로. 각 행에 `ci_gate.sh`, `final4.sh`, mutlock2 `--shards 3`, `ci_scenario_roots.py`의 실행 여부와 P23 갱신 여부, push 전 순서가 있다.

명령 확인은 도움말과 파일 존재로 했다. 문서만 있는 가짜 변경은 만들지 않았다. `scripts/ci_gate.sh --help`와 `--list`는 종료 코드 0이다. `scripts/ci_scenario_roots.py --help`와 `scripts/ci_mutants_sharded.py --help`도 종료 코드 0이다. `scripts/final4.sh`는 `bash -n` 종료 코드 0이고 `--help` 분기가 없다. `PY` 없이 실행하면 종료 코드 2이다. `/workspace/kakao-gateway/handoff/hr/mutlock2.sh`는 실행 파일이고 인자 없이 실행하면 종료 코드 64이다. 작업 사본의 `handoff/hr/mutlock2.sh`는 없고 `git ls-files handoff/hr`는 비어 있다.

이 팁의 P23 `expected_tree`와 `git rev-parse HEAD:gateway`는 `b1c34135d2f88c1aca76efc7c0f693d96062540b`로 같다. `.github/workflows/live-p23.yml`은 고치지 않았다. M1 18단계 핀, 공식 S1~S3 q94 핀, `scripts/scenario_roots.json`, 기존 시험 기대값은 고치지 않았다.

속성 ID는 (속성 ID 없음)이다. 새 시험은 없다. `security/properties.md`는 수정 범위 밖이라 정의 행을 추가하지 않았다. 등록 시나리오의 같은 시드 두 번 실행은 기존 `scripts/ci_scenario_roots.py`이고 절차서에 그 명령을 적었다.

`/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4`는 종료 코드 0이다.

`GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_OUT=/tmp/q579-pytest scripts/ci_gate.sh --only pytest`는 종료 코드 1이다. 결과는 1501 passed, 2 failed, 1 skipped, 29 xfailed이다. 실패 항목은 `tests/test_scenario_roots.py::test_live_p204_scenario_root_pins_cover_run_list`와 `tests/test_readme_run_list.py::test_live_p462_readme_run_list`이다. 핀 키와 `RUN_NAMES`에 `M9-2owner`가 있고, LIVE-P204의 고정 집합과 README 감사 루트 대조 행에는 그 이름이 없다. q565 보고서가 같은 두 실패를 적었다. README.md, `gateway/tests/test_scenario_roots.py`, `scripts/scenario_roots.json`, `scripts/ci_scenario_roots.py`는 이 작업의 수정 범위 밖이라 그대로 두었다.

`gateway/gateway` 제품 코드 변경이 없다. 변이 검사는 필요하지 않아 `handoff/hr/mutlock2.sh`를 실행하지 않았다. `scripts/final4.sh`도 실행하지 않았다.

절차서 커밋은 `8a518c92e3e88e7a0a129246f2cf1a8fdc3016a9`이다. 이 SHA 기록은 그 다음 커밋이다.
