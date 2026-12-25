보안 감사 대상

- `deploy/day_of.py`: 환경 점검, 기동 점검, 엔드포인트 점검, 로컬 스모크를 하위 프로세스로 실행하고 이름, 종료 코드, PASS 또는 FAIL을 표로 낸다.
- `deploy/tests/test_day_of.py`: LIVE-P570. 단계 순서, 실패 뒤 계속 실행, `--skip`, `--list`, 모르는 이름의 종료 코드 2, 하위 명령 본문 부재, 같은 입력의 JSON 일치를 확인한다.
- `security/properties.md`: LIVE-P570 정의와 시험 노드 두 개.
- `handoff/builder-day-of-runner.md`: 사용법.
- `handoff/q729-report.md`: 이 기록.

감사자는 다음을 본다. 단계 순서가 `env`, `startup`, `endpoint`, `smoke`인지, 결과 행이 이름과 종료 코드와 PASS 또는 FAIL인지, 하위 명령의 표준 출력과 표준 오류가 결과에 없는지, 실패 뒤에 다음 단계를 실행하는지, 실패가 있으면 종료 코드가 1인지, `--json`에 시각이 없고 같은 입력의 두 출력이 같은지, 모르는 `--skip`이 종료 코드 2와 알려진 이름을 내는지, 토큰 값을 읽거나 출력하지 않는지, 기존 `deploy` 파일을 고치지 않았는지.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`와 `integration/r21`은 `6e4bccb7b0ad8a8d3d319647c96d90e3ed9482e9`이다. `f10a873`의 자손이다. 동결일은 2026-12-09이다. 작업 사본은 `/workspace/kakao-gateway/wt-q729`, 브랜치는 `q729-builder-day-of-runner`이다. push하지 않았다.

속성 ID는 LIVE-P570이다. 같은 시드 42로 감사 루트를 두 번 비교하는 시험은 기존 `deploy/tests/test_endpoint_check.py`의 한 건을 유지한다. 그 파일과 M1 18단계 감사 루트, 공식 S1~S3 핀은 이번 diff에 없다.

`git diff --stat 6e4bccb`의 변경 파일은 `deploy/day_of.py`, `deploy/tests/test_day_of.py`, `handoff/builder-day-of-runner.md`, `handoff/q729-report.md`, `security/properties.md`이다.

## 문서의 당일 점검 순서

`handoff/builder-deploy-checklist.md`의 실행 순서는 다음이다.

1. 사전 준비. 작업 트리, `f10a873` 선후, 입력 파일, Python 3.11, 토큰 표 키 이름, 작업 디렉터리. 배포 스크립트와 계정 연결 항목은 실행하지 않는다.
2. 환경 점검. `deploy/env_check.py`로 설정 이름과 형식을 보고, `deploy/startup_check.py`로 Python, 임포트, 데이터 디렉터리, `127.0.0.1` 바인드를 본다.
3. 기동. MCP와 데모 `deploy/run_local.sh`, `/healthz`, 토큰 표 모드 0600.
4. 엔드포인트 점검. `deploy/endpoint_check.py --base URL --surface mcp`, 같은 명령의 `--json`, 데모 표면에 같은 두 호출, S1 시드 42를 두 번 보내 감사 루트를 비교한다.
5. 스모크. `deploy/smoke_local.py`. 단계 순서는 `mcp`, `S1`, `S2`, `S3`, `interleaved`이다.
6. 되돌림. 띄운 PID만 `TERM`으로 끝낸다. 이 점검에서 `docker`는 호출하지 않는다.

`handoff/builder-ops-runbook.md`의 상태 확인은 토큰 표 생성, `startup_check.py`, `env_check.py`, MCP 기동, `/healthz`와 `endpoint_check.py --surface mcp`, 데모 기동, `endpoint_check.py --surface demo`, 같은 시드 두 번 순서이다.

`deploy/endpoint_check.py`는 `--json`으로 항목 이름과 통과·실패 집계를 내고, `--extra`로 기존 행 뒤에 오류 행 셋을 붙인다. `deploy/smoke_local.py`는 `--json`, `--list`, 반복 가능한 `--only NAME`을 받는다. 모르는 `--only`는 종료 코드 2이다. `deploy/env_check.py`와 `deploy/startup_check.py`는 `--strict`에서 토큰 표 파일의 존재와 모드를 보고, 표 내용은 출력하지 않는다.

`deploy/healthcheck.py`는 이 작업 사본에 없다. 실행기는 그 파일이 있을 때만 마지막 선택 단계로 호출하고, 파일은 고치지 않는다.

실행기 단계는 `env`, `startup`, `endpoint`, `smoke`이다. 서버를 띄우거나 내리는 일은 실행기 밖에 둔다. `startup`은 `BUILDER_PORT`에 바인드를 시도하고, `endpoint`는 `--base`로 접속한다.

## 실측

Python은 `/home/box/gate-venv-t/bin/python`이다. 토큰 표는 `deploy.local_support.write_token_table`로 `/tmp/q729-run/tokens.json`에 만들었고 모드는 `0600`이다. 값은 출력하지 않았다. 측정이 끝난 뒤 그 파일을 지웠다. 출력 누출 검색 결과는 모든 실행에서 0이다.

빌더는 `python -B -m deploy.builder_app`이다. 표면은 `mcp`, 주소는 `127.0.0.1:54673`, PID는 13317이다. 준비 줄은 `builder-ready mode=demo port=54673 endpoints=3`이다. `GET /healthz`는 200, 본문 31바이트, `{"ok":true,"mode":"demo-fixed"}`이다. 실행기의 `BUILDER_PORT`는 빈 포트 54047이다.

서버가 떠 있는 동안의 텍스트 실행은 종료 코드 0, 표준 출력 142바이트, 표준 오류 0바이트이다.

```text
name        exit_code  result
env         0          PASS
startup     0          PASS
endpoint    0          PASS
smoke       0          PASS
```

같은 입력의 `--json` 두 번은 종료 코드 0, 표준 출력 203바이트, 표준 오류 0바이트이고 두 표준 출력은 같다.

```json
{"steps":[{"name":"env","exit_code":0,"result":"PASS"},{"name":"startup","exit_code":0,"result":"PASS"},{"name":"endpoint","exit_code":0,"result":"PASS"},{"name":"smoke","exit_code":0,"result":"PASS"}]}
```

`--list`는 종료 코드 0, 표준 오류 0바이트이다.

```text
env
startup
endpoint
smoke
```

`--help`는 종료 코드 0, 표준 오류 0바이트이고 첫 줄은 `Usage: python deploy/day_of.py --base URL [--json] [--skip NAME] [--list]`이다.

`--skip no-such-step`은 종료 코드 2, 표준 출력 0바이트, 표준 오류 76바이트이다.

```text
모르는 단계: no-such-step
알려진 단계: env startup endpoint smoke
```

PID 13317에 `SIGTERM`을 보낸 뒤 대기 종료 코드는 0이고, 그 PID의 `kill -0`은 프로세스가 없음을 확인했다. 다른 PID는 종료하지 않았다.

서버를 내린 뒤 같은 `--base`의 텍스트 실행은 종료 코드 1, 표준 출력 142바이트, 표준 오류 0바이트이다. `endpoint`가 실패한 뒤 `smoke`가 실행되어 PASS이다.

```text
name        exit_code  result
env         0          PASS
startup     0          PASS
endpoint    1          FAIL
smoke       0          PASS
```

같은 입력의 `--json` 두 번은 종료 코드 1, 표준 출력 203바이트, 표준 오류 0바이트이고 두 표준 출력은 같다.

```json
{"steps":[{"name":"env","exit_code":0,"result":"PASS"},{"name":"startup","exit_code":0,"result":"PASS"},{"name":"endpoint","exit_code":1,"result":"FAIL"},{"name":"smoke","exit_code":0,"result":"PASS"}]}
```

| 상태 | 명령 | 종료 | stdout | stderr |
| --- | --- | --- | --- | --- |
| 서버 있음 | 텍스트 | 0 | 142 | 0 |
| 서버 있음 | `--json` 1차 | 0 | 203 | 0 |
| 서버 있음 | `--json` 2차 | 0 | 203 | 0 |
| 서버 있음 | `--list` | 0 | 27 | 0 |
| 서버 있음 | `--help` | 0 | 210 | 0 |
| 서버 있음 | `--skip no-such-step` | 2 | 0 | 76 |
| 서버 없음 | 텍스트 | 1 | 142 | 0 |
| 서버 없음 | `--json` 1차 | 1 | 203 | 0 |
| 서버 없음 | `--json` 2차 | 1 | 203 | 0 |

서버가 있는 `--json` 두 번의 표준 출력은 서로 같다. 서버가 없는 `--json` 두 번의 표준 출력도 서로 같다. 출력에 시각은 없다.

## 시험

`/home/box/gate-venv-t/bin/python -m pytest deploy -q -n 4 -p no:cacheprovider`는 81 passed, 38.99초, 종료 코드 0이다.

`GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`는 OVERALL PASS이다. pytest는 1611 passed, 0 failed, 1 skipped, 0 errors, 132초이다. mutants 단계는 실행하지 않았다.

변이 검사는 필요하지 않다. `gateway/gateway` 변경이 없다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다.

## 커밋

초안은 `b4d4ecbd5ff783256237b02affef079385836e98`이다. 실행기는 `a74fb868f7a59f9d01841edd16d8ad8ef32a7065`이다. 시험과 LIVE-P570은 `c2b9cb36278be2f93eef4ecec81ac8a87c294e0d`이다. 사용법은 `736c40aa67924ac2785f64b03d795c650c7105d1`이다. 이 실측 보고서의 SHA는 `cc2d765f10f343805c85c240ffe5186d3927322d`이다.
