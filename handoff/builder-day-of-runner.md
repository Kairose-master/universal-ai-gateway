# 빌더 배포 당일 점검 실행기

동결일은 2026-12-09이다. 저장소 루트에서 실행한다. 속성 ID는 LIVE-P570이다.

## 사용법

```text
Usage: python deploy/day_of.py --base URL [--json] [--skip NAME] [--list]
```

`--base`는 이미 떠 있는 빌더의 주소다. 실행기는 이 문자열을 `deploy/endpoint_check.py`에 그대로 넘긴다.

`--json`은 표와 같은 단계 기록을 JSON 한 줄로 낸다. 시각은 넣지 않는다. 같은 입력의 두 실행은 표준 출력 바이트가 같다.

`--list`는 단계 이름을 실행 순서대로 한 줄씩 내고 종료 코드 0이다. 점검은 실행하지 않는다.

`--skip NAME`은 그 단계를 건너뛴다. 여러 번 쓸 수 있다. 모르는 이름은 표준 오류에 그 이름과 알려진 이름을 내고 종료 코드 2이다. 점검은 실행하지 않는다.

`--help`는 `Usage`로 시작하는 사용법을 내고 종료 코드 0이다.

`--base` 없이 점검을 실행하면 종료 코드 2이다.

한 단계가 실패해도 남은 단계를 실행한다. 실행한 단계 중 실패가 있으면 종료 코드 1이다. 실패가 없으면 종료 코드 0이다.

## 단계

| 이름 | 하위 명령 |
| --- | --- |
| `env` | `python -B deploy/env_check.py --strict` |
| `startup` | `python -B deploy/startup_check.py --strict` |
| `endpoint` | `python -B deploy/endpoint_check.py --base URL --surface mcp --json --extra` |
| `smoke` | `python -B deploy/smoke_local.py --json` |

`deploy/healthcheck.py`가 있으면 마지막에 `healthcheck` 단계를 더한다. 이 파일은 선택 단계이며 없으면 알려진 이름에 넣지 않는다. 실행기는 그 파일을 고치지 않는다.

결과의 각 행은 이름, 종료 코드, PASS 또는 FAIL이다. 하위 명령의 표준 출력과 표준 오류는 넣지 않는다.

토큰 값은 읽지 않고 출력하지 않는다. `GATEWAY_CONNECTION_TOKEN`은 호출 환경 그대로 하위 프로세스에 전달된다.

## 포트

`startup`은 환경 변수 `BUILDER_PORT`에 바인드를 시도한다. 변수가 없으면 8765를 쓴다. `--base`의 포트에 빌더가 떠 있으면 `BUILDER_PORT`는 다른 빈 포트로 둔다. 같으면 `startup`이 주소 사용 중으로 실패한다.

`smoke`는 빈 루프백 포트를 스스로 고르고 빌더를 띄운 뒤 그 프로세스를 종료한다. `BUILDER_PORT`를 읽지 않는다. `--json`만 넘기므로 `mcp`, `S1`, `S2`, `S3`, `interleaved`를 모두 실행한다.

## 호출 환경

환경 점검과 기동 점검이 통과하려면 `DEMO_MODE=1`과 모드 0600인 토큰 표 경로가 `GATEWAY_CONNECTION_TOKEN`에 있어야 한다. 토큰 표 내용은 출력하지 않는다. `GATEWAY_SQLITE_PATH`의 상위 디렉터리는 쓸 수 있어야 한다.

## 문서의 점검 순서

실행기 네 단계는 [빌더 배포 체크리스트](builder-deploy-checklist.md)의 환경 점검, 기동 조건, 엔드포인트 점검, 스모크 순서와 같다. 체크리스트의 서버 기동, 같은 시드 확인, 되돌림은 실행기 밖에 있다. 운영 절차는 [빌더 첫 24시간 운영 런북](builder-ops-runbook.md)에 있다. 엔드포인트 행의 의미는 [엔드포인트 점검 절차](../docs/builder-endpoint-runbook.md)에 있다.

## 하위 명령의 옵션

`deploy/endpoint_check.py`는 `--json`으로 집계를 내고 `--extra`로 오류 행 셋을 뒤에 붙인다. 실행기의 엔드포인트 단계는 표면 `mcp`를 지정한다. `deploy/smoke_local.py`의 `--list`와 `--only NAME`은 그 명령의 단계 선택이다. 실행기는 스모크에 `--json`만 넘긴다. `deploy/env_check.py`와 `deploy/startup_check.py`의 `--strict`는 토큰 표 파일의 존재와 소유자 외 읽기·쓰기 권한을 본다.
