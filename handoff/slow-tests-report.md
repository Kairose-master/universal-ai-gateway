# q826 pytest 실행 시간

기준은 `integration/r21`의 `c9193776cdd54fa5c064ff20e6fe76982ca6dd35`다. `gateway/tests`, `web`, `mesh`, `deploy`, `sdk`를 순서대로 실행했다. 각 실행에 xdist 워커 네 개와 25분 제한을 적용했다.

```bash
mkdir -p /tmp/q826-timings
for folder in gateway/tests web mesh deploy sdk; do
  timeout --kill-after=30s 25m /home/box/gate-venv-t/bin/python -m pytest \
    "$folder" -n 4 --durations=40 -q > "/tmp/q826-timings/${folder%%/*}.log" 2>&1
done
for folder in gateway sdk; do
  sed -E "s@^([0-9.]+s[[:space:]]+[a-z]+[[:space:]]+)@\1$folder/@" \
    "/tmp/q826-timings/$folder.log" > "/tmp/q826-timings/$folder-root-relative.log"
done
/home/box/gate-venv-t/bin/python scripts/slow_tests_report.py --top 30 --min-seconds 0 \
  /tmp/q826-timings/{gateway-root-relative,web,mesh,deploy,sdk-root-relative}.log
```

gateway와 sdk 로그의 노드는 각 pytest 루트 기준이어서 시간 행에 저장소 기준 폴더 접두어를 붙였다. 도구는 `setup`, `call`, `teardown` 행을 읽고 경로의 첫 폴더별로 표를 출력한다. 최소 시간은 경계를 포함한다. 초 내림차순, 노드 오름차순, 단계 오름차순으로 정렬한다. 동일한 시간·단계·시험 노드 행은 한 번 표시한다. 인자 오류와 읽을 수 없는 입력 파일의 종료 코드는 2다.

전역 순위에는 노드별로 관측된 가장 긴 단계 하나를 넣는다. pytest의 상위 40개 단계 출력에는 나머지 단계가 빠질 수 있다. 표의 초에는 같은 워커가 맡은 다른 시험의 시간이 포함되지 않으며, 여러 워커에서 겹쳐 실행한 시간이므로 열의 합을 게이트 경과 시간으로 환산할 수 없다. 원인은 시험과 픽스처에서 관찰한 작업을 바탕으로 추정했다.

## 상위 30개 시험

첫 폴더별 실행에서 pytest가 출력한 시간을 사용했다. web은 Host 시험에서 중단하기 전 확보한 시간표다. 시간 초과가 보고된 행을 포함하며 상태와 재현 명령은 `handoff/q826-report.md`에 기록했다.

| 순위 | 시험 노드 | 초 | 단계 | 원인 추정 | 병렬화 |
| ---: | --- | ---: | --- | --- | --- |
| 1 | `web/harness/tests/test_plaza_api_contract.py::test_live_p657_contract_and_reproducibility` | 103.49 | setup | 실제 RunStore로 2·3주인 흐름을 반복하고 HTTP 응답과 감사 루트를 수집한다. 이번 setup은 요청 제한 시간에 걸렸다. | 조건부. 루프백 포트·저장소 격리와 기동 용량이 필요하다. |
| 2 | `web/harness/tests/test_verify.py::test_live_p601_recompute_and_reproduce` | 98.87 | call | 두 번의 실제 광장 실행, 원본·복사본·변조본 JSONL 체인과 교차 링크 재검증이 겹친다. | 조건부. 별도 감사 디렉터리를 쓰며 한 실행의 단계는 직렬이다. |
| 3 | `gateway/tests/test_plaza_ui_e2e.py::test_live_p669_live` | 87.45 | call | 빌더와 Chromium을 시작하고 실제 AI 모드에서 루프백 모델 및 UI 진행을 기다린다. | 조건부. 화면 컨텍스트, 빌더 포트와 모델 서버를 격리한다. |
| 4 | `gateway/tests/test_scenario_roots_env_independence.py::test_live_p506_scenario_roots_env_independence[M3-B]` | 84.73 | call | 환경 조합마다 별도 Python에서 메시 노드를 기동하고 시나리오를 완료해 핀과 비교한다. | 가능. 조합은 독립이며 공유 기동 잠금에 경합이 생긴다. |
| 5 | `gateway/tests/test_scenario_roots_env_independence.py::test_live_p506_scenario_roots_env_independence[M6-C]` | 78.49 | call | 환경 조합마다 별도 Python에서 메시 노드를 기동하고 시나리오를 완료해 핀과 비교한다. | 가능. 조합은 독립이며 공유 기동 잠금에 경합이 생긴다. |
| 6 | `gateway/tests/test_plaza_live_rehearsal.py::test_live_p642_output_omits_key` | 77.90 | call | 잘린 모델 응답 시험과 키 누출 검사 출력을 얻으려고 리허설 셸을 실행하며 재현 핀 점검도 수행한다. | 조건부. 자식 서버 포트와 실제 AI 설정을 격리한다. |
| 7 | `gateway/tests/test_harness_plaza_rehearsal.py::test_live_p603_rehearsal_reproducible` | 67.45 | call | H-0~H-8 리허설 CLI의 두 실행에서 광장 단계와 감사 판정을 반복한다. | 조건부. 두 실행의 디렉터리와 서버를 분리한다. |
| 8 | `gateway/tests/test_recording_script_v3.py::test_live_p649_same_seed_same_audit_root` | 67.03 | call | 시드 42 자동 광장 CLI를 두 번 기동하고 전체 노드 감사 루트를 비교한다. | 조건부. 각 실행은 독립하나 노드 기동 잠금을 공유한다. |
| 9 | `web/x402view/tests/test_view.py::test_live_p361_recording_view` | 61.75 | setup | x402 B3 시나리오 자식에서 녹화 데이터를 만든다. 해당 setup은 자식의 60초 제한에 걸렸다. | 조건부. 자식 비용과 외부 환경 의존성을 확인한다. |
| 10 | `deploy/tests/test_day_of.py::test_live_p570_day_of_child_output` | 53.46 | call | 점유 포트와 응답 없는 루프백에서 운영 점검 CLI를 텍스트 한 번, JSON 두 번 실행한다. | 가능. 포트와 작업 디렉터리를 시험별로 확보한다. |
| 11 | `gateway/tests/test_scenario_roots_env_independence.py::test_live_p506_scenario_roots_env_independence[M8-C]` | 42.10 | call | 환경 조합마다 별도 Python에서 메시 노드를 기동하고 시나리오를 완료해 핀과 비교한다. | 가능. 조합은 독립이며 공유 기동 잠금에 경합이 생긴다. |
| 12 | `gateway/tests/test_scenario_roots_env_independence.py::test_live_p506_scenario_roots_env_independence[M8-D]` | 40.26 | call | 환경 조합마다 별도 Python에서 메시 노드를 기동하고 시나리오를 완료해 핀과 비교한다. | 가능. 조합은 독립이며 공유 기동 잠금에 경합이 생긴다. |
| 13 | `gateway/tests/test_scenario_roots_env_independence.py::test_live_p506_scenario_roots_env_independence[M9-B]` | 39.67 | call | 환경 조합마다 별도 Python에서 메시 노드를 기동하고 시나리오를 완료해 핀과 비교한다. | 가능. 조합은 독립이며 공유 기동 잠금에 경합이 생긴다. |
| 14 | `gateway/tests/live/test_live_judge_flow.py::test_live_p38_e2e_audit_roots_reproduce` | 38.23 | call | 심사 시나리오별 게이트웨이 CLI를 두 번씩 실행해 단계와 감사 루트를 비교한다. | 가능. 입력과 출력 디렉터리가 시나리오별로 독립이다. |
| 15 | `gateway/tests/test_scenario_roots_env_independence.py::test_live_p506_scenario_roots_env_independence[M7-B]` | 37.49 | call | 환경 조합마다 별도 Python에서 메시 노드를 기동하고 시나리오를 완료해 핀과 비교한다. | 가능. 조합은 독립이며 공유 기동 잠금에 경합이 생긴다. |
| 16 | `gateway/tests/test_properties_test_paths.py::test_live_p460_properties_test_paths_exist` | 36.11 | call | 큰 속성 표를 순회하며 같은 파일을 가리키는 노드마다 소스를 읽고 AST를 다시 파싱한다. | 가능. 읽기 전용 검사이며 한 프로세스 안에서도 중복을 줄일 수 있다. |
| 17 | `mesh/tests/test_scenario_port_race.py::test_live_p646_parallel_scenario_ports_and_roots` | 35.53 | call | M8 자식 두 개를 동시에 띄우고 포트 비중복, 감사 핀, 기동 잠금 해제를 확인한다. | 가능. 내부 동시 기동은 시험 목적이며 워커 중첩은 제한한다. |
| 18 | `gateway/tests/test_scenario_roots_env_independence.py::test_live_p506_scenario_roots_env_independence[M3-D]` | 35.45 | call | 환경 조합마다 별도 Python에서 메시 노드를 기동하고 시나리오를 완료해 핀과 비교한다. 이 호출은 노드 준비 단계에서 실패했다. | 가능. 조합은 독립이며 공유 기동 잠금에 경합이 생긴다. |
| 19 | `gateway/tests/live/test_p19_isolation.py::test_p19_signer_preserves_owner_signatures` | 35.43 | call | 임시 서명 서비스와 owner_approve CLI를 사용한다. 이번 호출은 CLI의 30초 제한에 걸렸다. | 조건부. UNIX 소켓·DB를 격리하고 자식 시작 부하를 제한한다. |
| 20 | `mesh/tests/test_meetup_multisign_only.py::test_live_p413_same_seed_scenario_roots_match_pins` | 34.91 | call | M1과 M3~M9를 각각 두 번 실행해 노드 기동과 감사 핀 대조를 반복한다. | 조건부. 시나리오끼리는 독립이며 각 시드 쌍의 비교를 유지한다. |
| 21 | `deploy/tests/test_builder_ready_log.py::test_live_p536_builder_ready_log[mcp-3]` | 32.70 | call | 실제 MCP 빌더 자식을 띄우고 준비 로그를 기다린다. 이 실행은 로그 제한에 걸렸다. | 조건부. 포트·상태와 기동 부하를 격리한다. |
| 22 | `deploy/tests/test_dockerfile_copy_imports.py::test_dockerfile_copy_imports` | 31.78 | call | Dockerfile 복사 목록을 임시 트리에 복제하고 격리 Python에서 빌더를 가져온다. 이번 자식은 30초 제한에 걸렸다. | 가능. 트리와 토큰 표가 독립이다. |
| 23 | `deploy/tests/test_check_strict.py::test_live_p535_check_strict[default-startup_check.py-OK python\nOK imports\nOK data_directory\nOK port\n]` | 30.80 | call | startup_check.py를 두 번 별도 Python으로 실행해 패키지·데이터 디렉터리·포트를 확인한다. | 가능. 포트와 SQLite 경로가 시험별로 독립이다. |
| 24 | `gateway/tests/test_scripts_help.py::test_live_p504_scripts_help` | 27.13 | call | 임시 작업 트리의 스크립트마다 --help 자식을 실행하고 전후 파일 목록을 비교한다. | 조건부. 공용 임시 트리의 전후 검사에는 순서 또는 격리가 필요하다. |
| 25 | `mesh/tests/test_scenario_m9_two_owners.py::test_live_p480_p481_m9_owner_roots` | 25.69 | call | M9 두 주인 두 회와 기본 세 주인 한 회를 띄우고 루트 핀과 산출 파일을 비교한다. | 조건부. 실행 디렉터리를 분리하고 기동 잠금 경합을 확인한다. |
| 26 | `mesh/tests/test_conductor.py::test_conductor_loopback_matches_run_demo` | 25.05 | call | M1 단일 실행 뒤 분리된 conductor hub와 두 역할을 기동해 루프백 단계와 결과를 비교한다. | 조건부. 자식과 포트를 격리하며 역할 순서는 유지한다. |
| 27 | `gateway/tests/test_demo_seven_scenarios.py::test_qa_6_standalone_recorded_result[S2-P15-S2]` | 24.30 | setup | standalone 픽스처가 시나리오 CLI 자식을 띄워 녹화 결과를 만든다. | 가능. 시나리오별 임시 작업 디렉터리가 있다. |
| 28 | `gateway/tests/test_scenario_roots_json.py::test_live_p542_scenario_roots_json` | 22.74 | call | 루트 CLI의 기본·JSON 모드와 JSON 반복을 실행한다. 매 호출에서 B3와 M8-kakao를 두 번씩 실행한다. | 조건부. 시나리오 기동과 파일 쓰기를 격리한다. |
| 29 | `gateway/tests/test_builder_open_guide.py::test_live_p610_guide_passes` | 21.95 | call | 빌더 오픈 가이드 점검 CLI를 기본 인자와 명시 경로로 실행해 출력 일치를 확인한다. | 가능. 독립 프로세스에서 가이드를 읽는다. |
| 30 | `gateway/tests/test_harness_browser_smoke.py::test_live_p595_browser_reproducible` | 21.02 | setup | 모듈 픽스처가 루프백 서버와 Chromium을 두 번 시작해 감사 행과 루트를 수집한다. | 조건부. 모듈 픽스처의 워커별 중복 시작과 브라우저 자원 경쟁을 확인한다. |

표의 합은 1418.96초다. sdk의 최장 노드는 `sdk/tests/test_plaza_attach_example.py::test_live_p611_every_adapter_repeats`로 6.37초였다.

## 단축 제안

| 우선순위 | 적용 후보 | 위험과 확인 기준 |
| --- | --- | --- |
| 1 | 메시·광장 실행에 노드별 프로세스 시작, 바인드, 준비 확인, 요청 처리, 종료 시간과 기동 잠금 대기 시간을 남긴다. 준비가 확인되면 다음 단계로 넘어가고 워커 수 2·4·6에서 게이트 경과 시간과 실패율을 비교한다. | 잠금 범위를 줄이면 포트 경합이 재발할 수 있다. LIVE-P646의 동시 기동, 포트 비중복, 워커 종료 뒤 잠금 해제를 유지한다. 4개 워커가 동시에 만드는 자식 수와 준비 확인 실패 수를 함께 기록한다. |
| 2 | 감사 경로에서 체인·교차 링크 검증마다 읽은 JSONL 바이트 수와 해시 연산 시간을 잰다. 실행이 끝난 읽기 전용 묶음에서만 동일한 입력의 파싱 결과를 재사용하는 방안을 시험한다. 재현 검사는 새 디렉터리 두 곳에서 수행한다. | 입력 변경을 놓치면 변조 감지가 사라진다. 상태 전이 전후, 변조본, 서명 검증, 서명 누락·No Write Down·소유자 거부를 각각 원래 판정과 대조한다. M1 18단계와 공식 S1~S3 핀을 유지한다. |
| 3 | Chromium 시작, 브라우저 탐색, DOM 준비, 실제 AI 루프백 응답, 서버 종료를 개별로 계측한다. 브라우저 프로세스를 워커 단위로 재사용하는 실험은 시험마다 새 브라우저 컨텍스트와 서버 상태를 생성한다. 모듈 범위 픽스처는 xdist 분배 방식별 시작 횟수를 비교한다. | 로컬 저장소·쿠키·이전 실행 상태가 다음 시험에 유입될 수 있다. 키 없음, 실제 AI 초기화, 재현 모드, 전체 감사 루트 대조에 각각 동일한 기대값을 적용한다. 워커 배치가 한 워커에 무거운 시험을 몰아주는지도 확인한다. |
| 4 | 문서 점검은 같은 파일의 AST를 한 시험 호출 안에서 재사용한다. CLI `--help`는 파일 작성 검사에 필요한 전후 파일 목록을 효율적으로 수집하고, 독립 작업 트리를 만들 수 있는 경우에만 명령을 제한적으로 병렬 실행한다. | 명령 사이 상태를 공유하면 생성 파일과 부작용을 놓친다. CLI마다 실제 프로세스의 종료 코드, stdout과 파일 생성 여부를 확인하고 각 검사의 작업 디렉터리를 격리한다. |
| 5 | 여러 독립 시나리오를 한 노드에서 반복하는 검사는 시나리오 단위 수집 또는 격리된 실행 스케줄을 비교한다. 느린 노드와 일반 노드를 균등 배치하고 두 실행의 루트 비교는 각 시나리오 안에서 유지한다. | 락 경합과 브라우저 메모리가 늘면 전체 시간이 증가할 수 있다. 동일한 기준에서 워커별 완료 시간, 총 게이트 경과 시간, 실패·스킵·예상 실패 집계를 비교하고 핀과 환경 조합을 유지한다. |
