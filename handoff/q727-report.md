보안 감사 대상

- `handoff/q727-report.md`에서 기준과 검증 기록을 확인한다.
- `handoff/roots-load-flake.md`에서 루트 입력과 실행 결과를 확인한다.
- `scripts/roots_load_repro.sh`에서 반복 실행, 로그 보존, 부하 PID 정리를 확인한다.
- `gateway/tests/test_scenario_roots_env_independence.py`에서 메시 런에 적용하는 실행 제한을 확인한다.
- `gateway/tests/test_roots_load_guard.py`와 `security/properties.md`에서 LIVE-P568의 실행 제한, 두 실행의 핀 대조, 시험 노드 연결을 확인한다.

작업 시작 시 `integration/r21`과 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 모두 `6e4bccb7b0ad8a8d3d319647c96d90e3ed9482e9`이다. 기준은 `f10a873`을 포함한다. 동결일은 2026-12-09다.

## 완료한 검증

| 대상 | 실제 결과 |
| --- | --- |
| 스크립트 문법과 도움말 | `bash -n`과 `--help`가 종료 0을 반환했다. 첫 전체 pytest에서 기존 도움말 시험이 새 스크립트의 종료 코드 2를 검출했다. 사용법을 출력하고 종료 0을 반환하도록 보완했다. |
| 스크립트 반복과 PID 정리 | 대체 실행기로 pytest 인자 `-n 1`과 부하 PID 4개를 확인했다. 실패 후 다음 회차가 실행됐고 스크립트는 종료 1을 반환했다. 종료 뒤 네 PID는 모두 사라졌다. |
| 문서 속성 검사 | `test_docs_property_ids_defined.py`와 `test_design_docs_property_refs.py`를 지정 Python과 `-q -n 4`로 실행해 통과했다. |
| 고정 핀 검사 | `test_live_p325_m1_twice_matches_pin`과 `test_s1_p19_q94_roots_unchanged_by_c16`을 지정 Python과 `-q -n 4`로 실행해 통과했다. |
| 전체 Gateway pytest | `GATE_JOBS=4`로 `scripts/ci_gate.sh --only pytest`를 재실행했다. 1,611개 통과, 1개 건너뜀, 29개 예상 실패였다. 로그는 `/tmp/q727-gate.QG3sShTF/pytest.log`에 있다. |

위 검증 시점의 스크립트 커밋은 `ac7b501ce0446c77de7fe5fe8799434c7676b32f`다.

## 기준 부하 측정

| 명령 | 실제 결과 |
| --- | --- |
| `scripts/roots_load_repro.sh 10 4` | 9회 통과. 9회차 M9-A가 25초 제한을 초과했다. 핀 불일치는 0건이다. 로그는 `/tmp/roots-load-repro.B0FCFuMc`에 있다. |
| `taskset -c 0,1 scripts/roots_load_repro.sh 2 4` | 2회 모두 통과했다. 로그는 `/tmp/roots-load-repro.A7KjO2qM`에 있다. |

기본 CPU 허용 범위는 0~7이다. 반복 시험과 전체 pytest가 겹친 구간에서 호스트의 1분 평균 부하 39.29를 확인했다. 기준 부하 실행은 스크립트 도움말 보완 전 시작했다. 도움말 보완은 인자 처리에 적용했다.

## 제한 변경 후 검증

| 대상 | 실제 결과 |
| --- | --- |
| M9 제한 적용 직후 시작한 부하 시험 | `scripts/roots_load_repro.sh 3 4`에서 3회 모두 64개 조합이 통과했다. 로그는 `/tmp/roots-load-repro.T22lB4V2`에 있다. 1·2회차는 M9 제한만 적용된 상태에서 시작했고 3회차는 공통 제한 적용 뒤 시작했다. |
| M9 제한만 적용한 상태의 전체 pytest | 동시에 진행한 부하 시험 아래에서 M7-D가 25초, P19 서명기 시험이 30초 제한에 걸렸다. 당시 새 시험의 임포트 오류도 검출했다. 로그는 `/tmp/q727-gate.f8lMSikM/pytest.log`에 있다. |
| M9-A 시간 초과 경계 확인 | 1개 CPU, 부하 프로세스 4개, `nice -n 5`에서 시나리오 직접 실행이 39.527초에 종료 0을 반환했고 노드별 루트가 핀과 일치했다. 같은 조건에서 수정된 pytest의 M9-A 호출은 51.26초에 통과했다. |
| 공통 제한 적용 후 부하 시험 | `scripts/roots_load_repro.sh 2 4`에서 2회 모두 64개 조합이 통과했다. 로그는 `/tmp/roots-load-repro.WCAqMp0e`에 있다. |
| 사용자 지정 명령 | 지정 가상 환경의 `python`으로 `cd gateway && python -m pytest tests/test_scenario_roots_env_independence.py -q`를 실행해 64개 조합이 통과했다. |
| LIVE-P568과 문서 검사 | `tests/test_roots_load_guard.py`, `tests/test_docs_property_ids_defined.py`, `tests/test_design_docs_property_refs.py`를 지정 Python과 `-q -n 4`로 실행해 통과했다. |
| 최종 전체 Gateway pytest | 부하 프로세스가 종료된 뒤 `scripts/ci_gate.sh --only pytest`를 실행했다. 1,612개 통과, 1개 건너뜀, 29개 예상 실패였다. 로그는 `/tmp/q727-gate.9UCAvOOV/pytest.log`에 있다. |
| 변경 범위와 고정 핀 | 기준과 커밋을 대조했다. `gateway/gateway`, `mesh`, 공식·확장 감사 루트 실행 스크립트와 확장 핀 파일의 차이는 없었다. 기존 환경 독립성 시험의 기대값과 대조식은 기준과 일치한다. |

M4-D와 M7-A의 루트 불일치는 재현되지 않아 기존 실측 원인은 유보한다. 확인한 바깥 시간 제한 초과를 해결하기 위해 메시 런의 제한을 120초로 정했다. 제품 변경이 없으므로 변이 검사 필요 여부는 해당 없음이다.

공통 제한 커밋은 `1a4ddb3`이다. 조사 결과 문서 커밋은 `3d860e989f1c5a0ed4bd7f4adf5a82930b85c0da`다.
