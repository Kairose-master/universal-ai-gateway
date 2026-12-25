보안 감사 대상

- `scripts/slow_tests_report.py`에서 시간 행 파싱, 동률 정렬과 옵션 오류를 확인한다.
- `gateway/tests/test_slow_tests_report.py`와 `security/properties.md`에서 LIVE-P673의 정의와 시험 노드 연결을 확인한다.
- `handoff/slow-tests-report.md`에서 실측 순위, 비용 원인과 단축 위험을 확인한다.
- `handoff/q826-report.md`에 기준, 실행 결과, 커밋 SHA를 기록한다.

작업 시작 시 `wt-r21` HEAD와 `integration/r21`은 모두 `c9193776cdd54fa5c064ff20e6fe76982ca6dd35`였다.
변이 검사는 범위에 제품 코드 변경이 없어 필요하지 않다.

## 기준 실행에서 관찰한 실패

아래 명령은 저장소 루트에서 실행한다. 명령의 `python`은 `/home/box/gate-venv-t/bin/python`이다.

- `timeout 35s python -m pytest web/tests/test_host_reject_contract.py -q -o faulthandler_timeout=12`로 대기를 재현했다. 시험은 `uvicorn.run`을 패치하지만 현재 `deploy/builder_app.py`의 `main`은 `BuilderServer.run()`을 호출한다. 스택은 `uvicorn/server.py`의 실제 이벤트 루프에 머물렀다. 전체 web 실행은 해당 워커의 완료를 기다려 7분 이상 정체한 뒤 컨트롤러에 SIGINT를 보내 시간표를 회수했다.
- 첫 gateway 실행에서 모사 서버가 기동하지 않았다. 대상은 `python -m pytest gateway/tests/test_builder_mcp_smoke.py::test_live_p620_mimic_http -q -n 4`다.
- 같은 실행에서 P19 서명 도구 자식 프로세스가 30초 제한을 넘겼다. 대상은 `python -m pytest gateway/tests/live/test_p19_isolation.py::test_p19_signer_preserves_owner_signatures -q -n 4`다.
- 같은 실행에서 M3-D의 gateway·private-A·private-B·shared 노드가 준비되지 않았다. 대상은 `python -m pytest 'gateway/tests/test_scenario_roots_env_independence.py::test_live_p506_scenario_roots_env_independence[M3-D]' -q -n 4`다. 감사 루트 비교 전에 기동 단계에서 끝났다.
- 첫 web 실행에서 x402 시나리오 자식과 광장 API 루프백 요청이 각각 60초 제한을 넘겼다. 대상은 `python -m pytest web/x402view/tests/test_view.py::test_live_p361_recording_view web/harness/tests/test_plaza_api_contract.py::test_live_p657_contract_and_reproducibility -q -n 4`다.

Host 시험은 기존 파일의 시험 본문에서 반환하지 않는 결함이다. 이 브리프의 새 시험에는 결함 단언이 없으며 기존 시험 파일은 지정 수정 범위 밖이다. Host 노드는 web 시간 수집 재실행의 명령줄에서만 제외했다.

## 폴더별 측정과 재실행

| 대상 | 종료 코드 | 결과 |
| --- | --- | --- |
| `gateway/tests` | 1 | 시간표 40행, 실패 3건 |
| `web` | 2 | SIGINT 전에 시간표 40행, setup 오류 2건 |
| `mesh` | 0 | 163 통과, 예상 실패 3건, 124.91초 |
| `deploy` | 1 | 143 통과, 실패 3건, 85.25초 |
| `sdk` | 0 | 시간표 40행 |
| `web` 재실행 | 0 | Host 시험 한 건을 명령줄에서 제외한 나머지 시험이 통과했다. |

재실행 명령은 `timeout --kill-after=30s --signal=INT 12m /home/box/gate-venv-t/bin/python -m pytest web -n 4 --durations=40 -q --deselect=web/tests/test_host_reject_contract.py::test_live_p492_host_reject_contract`다. 광장 API setup은 103.49초에서 25.98초, 검증과 재현 호출은 98.87초에서 13.11초로 줄었다. 순위에는 첫 실행의 실측 시간을 유지했다. 원본 로그와 재실행 로그는 로컬 `/tmp/q826-timings`에 있다.

deploy 첫 실행의 실패 세 건은 아래 명령으로 다시 확인할 수 있다. 준비 로그를 기다리는 두 시험과 격리 import 자식이 각각의 제한을 넘겼다.

```bash
/home/box/gate-venv-t/bin/python -m pytest -q -n 4 \
  'deploy/tests/test_builder_request_log.py::test_live_p551_builder_request_log[disabled]' \
  'deploy/tests/test_builder_ready_log.py::test_live_p536_builder_ready_log[mcp-3]' \
  deploy/tests/test_dockerfile_copy_imports.py::test_dockerfile_copy_imports
```

실제 통합 재현은 기존 `mesh/tests/test_harness_integration.py::test_live_p590_harness_integration`으로 확인했다. 이 노드는 실제 SDK 연결, `RunStore`와 `handle`, 광장 19단계와 감사 자료를 사용해 시드 42의 두 응답과 전체 노드 감사 루트를 비교한다. 빌더 정적 화면과 브라우저 재현은 `gateway/tests/test_plaza_ui_e2e.py::test_live_p669_replay`의 기존 경로를 실행했다. 두 노드 모두 첫 측정 실행에서 통과했다. M1은 mesh의 LIVE-P413 핀 대조를 통과했다. 공식 S1~S3 핀과 기존 시험 기대값의 파일 차이는 없다.

## 수용 범위 커밋

- `a59dab9` 감사 보고서 초안
- `8b05b5a` 표 생성 스크립트
- `106e7cc` 새 시험과 LIVE-P673 정의
- `de4fcbd` 상위 30개 실측 표와 단축 제안이 든 문서
- `d47bb53` SDK 적합성 노드까지 포함한 출력 경로 보정
- `21cee25` pytest 시간 구간과 일반 출력의 구분 및 시험
- `150692a` 폴더별 실행과 통합 재현 기록

## 검증 결과

- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_slow_tests_report.py -q`에서 9개 시험을 통과했다.
- 같은 Python의 `-m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4`에서 117개 시험을 통과했다.
- 다섯 폴더 원본 로그를 두 번 변환해 출력 바이트가 일치했다. 문서의 시험 노드 30개, 초, 단계가 원본 로그에서 추출한 순위와 일치했다.
- 첫 `scripts/ci_gate.sh --only pytest`는 147초에 통과했다. pytest 집계는 1,837개 통과, 1개 건너뜀, 36개 예상 실패다.
- gateway의 첫 실패 세 건과 공식 S1~S3 검사를 함께 재실행해 6개가 통과했다. deploy의 첫 실패 세 건도 재실행에서 모두 통과했다. 첫 web 실행에서 제한 시간이 지난 두 시험은 Host 제외 재실행에서 통과했다. 이 결과로 최초 지연의 원인을 확정할 수 없다.
- 파서 보강 뒤 같은 게이트를 다시 실행했다. 168.39초에 1,836개 통과, 1개 실패, 1개 건너뜀, 36개 예상 실패였다. 실패한 M9 두 주인 D 조합은 `NodeStartupError`로 gateway·private-A·private-B·shared 준비 단계에서 종료했다. 감사 루트 비교 전의 실패였다.
- `cd gateway`에서 `/home/box/gate-venv-t/bin/python -m pytest -n 4 -q 'tests/test_scenario_roots_env_independence.py::test_live_p506_scenario_roots_env_independence[M9-2owner-D]'`를 단독 재실행해 통과했다. 두 게이트의 로그는 각각 `/tmp/q826-timings/gate`, `/tmp/q826-timings/gate-final`에 있다.
- 보고서 검증 기록은 `9e8ac32feab35e5787c5b46c2f71d972c4138c45`, 시험 문서 문자열 보정은 `f35fc41`에 있다.
