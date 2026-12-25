보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `scripts/freeze_check.sh` | `--json`은 기존 여섯 항목을 같은 순서로 실행한 뒤 이름, 통과 여부, PASS·FAIL·SKIP, 설명, 통과·실패·건너뜀 집계를 JSON 한 줄로 낸다. 시각과 소요 시간은 없다. 옵션을 생략하면 기존 텍스트와 종료 코드를 유지한다. FAIL이 있으면 종료 코드 1이고 SKIP은 종료 코드를 올리지 않는다. |
| `gateway/tests/test_freeze_check_json.py` | JSON 파싱, 텍스트와 같은 항목 이름 집합, 집계 합, 두 실행의 바이트 일치를 확인한다. |
| `security/properties.md` | LIVE-P547 정의와 `test_live_p547_freeze_check_json` 연결을 확인한다. |
| `handoff/q706-report.md` | 기준 커밋, 실제 `--json` 출력, 시험 결과를 기록한다. |

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `b725dbc8b5d7aa02f86767234a83cd8fbce6eef3`이다. 작업 사본은 그 시각의 `integration/r21` `7711c44c2818654315bcb226cf920002f5461f1f`에서 `q706-freeze-check-json`으로 갈라졌다. `f10a873`은 그 커밋의 조상이다. 동결일은 2026-12-09이다.

| 내용 | SHA |
| --- | --- |
| 보고서 초안 | `e7df1762bfb48788d9d89a40d7079b84bacd4369` |
| JSON 출력 | `9c144fcfb0c74316caeeb0cbaec1d4a48c58b4b0` |
| 시험 | `d83a55751ad6ebc667c25d530343b88e2a515285` |
| LIVE-P547 | `f10e8e5007a11111a5d5ccbd46c392c5a1f81313` |
| 실측 기록 | `7cb49911c0a92c4a7957a8ff3db87c94156ecd44` |

## 실제 실행

`f10e8e5007a11111a5d5ccbd46c392c5a1f81313`의 깨끗한 작업 사본에서 `bash scripts/freeze_check.sh --json`을 연속 두 번 실행했다. 측정 중 `refs/heads/integration/r21`과 `refs/heads/feat/r21-multihost`는 모두 `a4235441e8b2349514c8d5ac3fa0d2445915b4ed`를 가리켰다. 두 출력의 종료 코드는 1이고 표준 오류는 0바이트다. `cmp` 종료 코드는 0이고 각 출력은 721바이트다. 실측을 기록한 `7cb49911c0a92c4a7957a8ff3db87c94156ecd44`의 깨끗한 작업 사본에서 같은 명령을 다시 두 번 실행했다. 출력은 같은 721바이트이고 표준 오류는 0바이트였다.

```text
{"checks":[{"name":"a","pass":true,"status":"PASS","detail":"작업 트리가 깨끗하다."},{"name":"b","pass":true,"status":"PASS","detail":"두 브랜치가 같은 커밋 a4235441e8b2을 가리킨다."},{"name":"c","pass":false,"status":"FAIL","detail":"P23 expected_tree와 HEAD:gateway의 일치를 확인하지 못했다."},{"name":"d","pass":true,"status":"PASS","detail":"보안 감사 요청서의 expected와 actual이 일치한다."},{"name":"e","pass":false,"status":"FAIL","detail":"716bcf8..HEAD에 공백 오류가 있거나 범위를 읽지 못했다."},{"name":"f","pass":true,"status":"PASS","detail":"ci_gate.sh --list가 7개 단계를 출력했다."}],"summary":{"passed":4,"failed":2,"skipped":0}}
```

같은 상태에서 옵션을 생략한 출력이다. 종료 코드는 1이고 표준 오류는 0바이트다. 항목 이름은 a부터 f까지 같고, 통과 4, 실패 2, 건너뜀 0의 합은 6이다.

```text
PASS (a) 작업 트리가 깨끗하다.
PASS (b) 두 브랜치가 같은 커밋 a4235441e8b2을 가리킨다.
FAIL (c) P23 expected_tree와 HEAD:gateway의 일치를 확인하지 못했다.
PASS (d) 보안 감사 요청서의 expected와 actual이 일치한다.
FAIL (e) 716bcf8..HEAD에 공백 오류가 있거나 범위를 읽지 못했다.
PASS (f) ci_gate.sh --list가 7개 단계를 출력했다.
OVERALL: FAIL
```

항목 c는 `gateway/tests/test_freeze_check_json.py`를 넣은 뒤 `HEAD:gateway` 앞 12자가 `683de115dc69`이고 워크플로 `expected_tree` 앞 12자가 `9fb89bb2179c`라서 FAIL이다. 핀 파일은 수정 범위에 없다. 항목 e는 `handoff/builder-deploy-checklist-run.md` 63행 `     3`과 탭, 68행 `     8`과 탭이다. 이 파일의 blob은 기준 커밋 `7711c44c2818654315bcb226cf920002f5461f1f`와 같다.

스크립트를 바꾸기 전과 바꾼 뒤의 텍스트 출력을 더러운 작업 사본에서 비교했다. `cmp` 종료 코드는 0이고 두 종료 코드는 1이었다.

## 시험

| 확인 항목 | 실행 | 결과 |
| --- | --- | --- |
| 구문 | `bash -n scripts/freeze_check.sh` | 종료 코드 0 |
| 수용 시험 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_freeze_check_json.py tests/test_scripts_help.py -q -p no:cacheprovider` | 종료 코드 0 |
| 같은 두 시험의 요약 | 같은 Python으로 `--override-ini addopts= -q -p no:cacheprovider` | `2 passed in 12.86s` |
| 속성·기존 동결 시험 | 같은 Python으로 `test_freeze_check_json.py`, `test_scripts_help.py`, `test_freeze_check_script.py`, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_properties_nodes_exist.py`, `test_properties_table_format.py`, `test_properties_test_paths.py`, `test_report_headers.py`, `test_report_commit_shas.py`, `test_docs_whitespace.py`를 `--override-ini addopts= -q -n 4` | `1 failed, 130 passed in 14.08s`. 실패는 `test_live_p519_docs_whitespace`이고 위반은 위 63행과 68행뿐이다. |
| pytest 게이트 | `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_OUT=/tmp/q706-gate scripts/ci_gate.sh --only pytest` | OVERALL FAIL, 81초. `1609 passed, 1 failed, 1 skipped, 0 errors`. 실패는 같은 LIVE-P519다. 로그는 `/tmp/q706-gate/pytest.log`다. |
| 이번 범위 공백 | `git diff --check 7711c44c2818654315bcb226cf920002f5461f1f..HEAD` | 종료 코드 0 |
| 변이 검사 | 변경 경로 확인 | `gateway/gateway` 제품 코드 변경이 없어 변이 검사는 필요하지 않다. 게이트는 `--only pytest`로 변이 단계를 건너뛰었다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다. |

M1 18단계 감사 루트와 공식 S1~S3 핀 파일은 변경 목록에 없다. 기존 시험의 기대값은 유지했다.
