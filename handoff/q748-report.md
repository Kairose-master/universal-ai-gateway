보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `deploy/run_local.sh` | 인자 파싱이 임시 디렉터리보다 앞이다. `plaza`는 `BUILDER_SURFACE=demo`와 `--port` 또는 빈 127.0.0.1 포트를 쓰고, `builder-ready` 줄 다음에 `http://127.0.0.1:PORT/plaza/` 한 줄을 낸다. 토큰 값은 출력하지 않는다. 인자 없는 경로는 `python -B -m deploy.builder_app`과 자식 종료 코드, INT 130, TERM 143을 유지한다. 모르는 인자는 사용법과 종료 코드 2다. EXIT 트랩은 자기 자식 PID만 TERM으로 끝낸다. |
| `deploy/tests/test_run_local_plaza.py` | LIVE-P596. 사용법, 종료 코드 2, 주소 줄, 토큰 값 부재, 기본 모드의 기동 명령. 실제 빌더 기동은 한 건 |
| `deploy/BUILDER.md` | 광장 모드 설명 한 줄. 기존 행은 그대로 |
| `security/properties.md` | 파일 끝의 LIVE-P596 정의와 시험 노드 세 개 |

작업 시작에 실행한 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `efac53059130956b8f5253edd890f5f2b7066e6f`이다. 작업 사본 `q748-run-local-plaza-mode`의 부모는 그 시점의 `integration/r21`인 `ff2b3fafebaa36f69dcce364a0bf34dc7b4b2480`이다. `f10a873`은 이 부모의 조상이다. 동결은 2026-12-09다. 커밋은 이 브랜치에만 있다.

구현 커밋은 `c040eeb60e1acd22225357c26c7a311ba910b4c7`이다. LIVE-P596 시험과 속성 정의는 `5005b8425019c64afcfe0d78af5d34310f925a5d`이다. `deploy/BUILDER.md` 한 줄은 `a6ffcdc907e89341da6b94232e2e52179a304408`이다. 보고서 초안은 `cbff8592b7641d71de3c4fd3c99025cfa983b2d4`이다. 검증 결과를 담은 보고서 커밋은 `04d5735414c160cdd320708a36703fa68491a689`이다.

## 변경 전 모드와 인자

`deploy/run_local.sh`는 위치 인자를 읽지 않았다. `PYTHON`의 기본 실행 파일은 `python`이다. 스크립트는 저장소 루트로 이동한 뒤 임시 디렉터리를 만들고 `deploy.local_support.write_token_table`로 `tokens.json`을 쓴다. 환경은 `GATEWAY_CONNECTION_TOKEN`, `GATEWAY_SQLITE_PATH`, `GATEWAY_MCP_HTTP_HOST=127.0.0.1`, `DEMO_MODE=1`, `GATEWAY_SCENARIO`(없으면 `S1`), `BUILDER_SURFACE`(없으면 `mcp`)이다. `GATEWAY_OWNER_PUBKEYS`와 `GATEWAY_EXTERNAL_TOOLS`는 해제한다. `BUILDER_PORT`는 스크립트가 정하지 않고 `deploy.builder_app`의 기본값 8765 또는 호출 환경의 값을 쓴다. 자식은 `python -B -m deploy.builder_app`이다. INT는 130, TERM은 143, 자식이 스스로 끝나면 그 종료 코드이다.

`deploy/local_support.py`의 `write_token_table`은 `O_CREAT|O_EXCL`과 모드 0600으로 `owner-A`, `owner-B`, `owner-C`, `orchestrator`의 `token_urlsafe(32)` 표를 쓴다.

`deploy/BUILDER.md`의 로컬 실행 설명은 환경 변수 표에 있다. `BUILDER_SURFACE` 기본값은 `mcp`이고 `BUILDER_PORT` 기본값은 `8765`이다. `PYTHON` 행은 로컬 실행 스크립트의 실행 파일을 `python`으로 적는다. 변경 전 파일에는 광장 모드 문장이 없다. `docs/builder.md`의 로컬 실행 절은 `PYTHON=python ./deploy/run_local.sh`와 `BUILDER_SURFACE=demo BUILDER_PORT=8766`을 적는다. 그 파일은 고치지 않았다.

`deploy/tests`에는 변경 전 `run_local.sh`를 실행하는 시험이 없다. 준비 줄 형식은 `deploy/tests/test_builder_ready_log.py`가 빌더 프로세스로 확인한다. 데모 표면의 `/plaza/*` 위임은 `deploy/tests/test_builder_plaza.py`가 확인한다.

아래 표는 변경 전 스크립트를 `PYTHON=/home/box/gate-venv-t/bin/python`, `PYTHONPATH=gateway:.`, `PYTHONUNBUFFERED=1`로 저장소 루트에서 실행한 결과다. 토큰 값은 적지 않는다. 각 행의 셸 PID만 끝냈다. `bash -n deploy/run_local.sh`의 종료 코드는 0이었다.

| 호출 | 추가 환경 | PID | 표준 출력 | HTTP | 종료 | 토큰 표 |
| --- | --- | --- | --- | --- | --- | --- |
| 인자 없음 | `BUILDER_PORT=49877` | 345736 | `builder-ready mode=demo port=49877 endpoints=3`, `builder-stop` | `GET /healthz` 200 `{"ok":true,"mode":"demo-fixed"}` | TERM 143 | 0600, 배우 4명, 값·경로 출력 0건. 표면 `mcp`, 시나리오 `S1` |
| 인자 없음 | `BUILDER_SURFACE=demo`, `BUILDER_PORT=33469` | 345905 | `builder-ready mode=demo port=33469 endpoints=5`, `builder-stop` | 같은 healthz 200 | TERM 143 | 0600, 값·경로 출력 0건. 표면 `demo`, 시나리오 `S1` |
| 인자 없음 | `GATEWAY_SCENARIO=S2`, `BUILDER_PORT=51149` | 346047 | `builder-ready mode=demo port=51149 endpoints=3`, `builder-stop` | 같은 healthz 200 | TERM 143 | 0600, 값·경로 출력 0건. 표면 `mcp`, 시나리오 `S2` |
| `nosuch` | `BUILDER_PORT=36517` | 346227 | 포트 36517, endpoints=3, `builder-stop` | 같은 healthz 200 | TERM 143 | 0600. 위치 인자를 무시하고 MCP가 기동했다 |
| `--help` | `BUILDER_PORT=57705` | 346578 | 포트 57705, endpoints=3, `builder-stop` | 같은 healthz 200 | TERM 143 | 0600. 도움말 없이 MCP가 기동했다 |
| `plaza` | `BUILDER_PORT=55209` | 347209 | 포트 55209, endpoints=3, `builder-stop` | 같은 healthz 200 | TERM 143 | 0600. `plaza`는 모드가 아니어서 MCP가 기동했다 |
| 인자 없음 | `BUILDER_PORT=36057` | 370795 | 포트 36057, endpoints=3, `builder-stop` | 요청 전 INT | INT 130 | 자식 회수 후 임시 디렉터리 삭제 |
| 인자 없음 | `PYTHON=/nonexistent/python` | 기동 전 종료 | 표준 출력 0바이트 | 없음 | 127. 표준 오류 `deploy/run_local.sh: line 26: /nonexistent/python: No such file or directory` | 토큰 표를 쓰기 전에 종료 |

준비된 실행의 표준 오류는 uvicorn 정보 8줄이다.

## 구현

`plaza`와 `--port PORT`만 받는다. `-h`와 `--help`만 있으면 `usage: deploy/run_local.sh [plaza] [--port PORT]`와 종료 코드 0이다. 그 밖의 인자와 1 미만, 65535 초과, 앞에 0이 붙은 포트는 같은 사용법과 종료 코드 2이다. 이 분기는 임시 디렉터리와 빌더보다 앞에서 끝난다.

`plaza`는 `BUILDER_SURFACE=demo`를 덮어쓴다. `--port`가 있으면 그 값을 `BUILDER_PORT`로 두고, 없으면 127.0.0.1의 빈 포트를 고른다. 토큰 표는 기존 `write_token_table` 호출이다. 표준 출력 파이프에서 `builder-ready` 줄을 통과시킨 다음 그 줄의 포트로 `http://127.0.0.1:PORT/plaza/`를 한 줄 낸다. 인자 없는 경로는 자식의 표준 출력을 그대로 이어 받는다. `gateway/gateway`, `deploy/builder_app.py`, `web/harness`는 읽기만 했다.

## 변경 후 실행

같은 인터프리터와 `PYTHONPATH`로 다시 띄웠다. 표의 PID만 TERM 또는 INT로 끝냈다. 종료 뒤 `/proc`에 그 PID는 없다.

| 호출 | PID | 표준 출력 | HTTP | 종료 | 토큰 |
| --- | --- | --- | --- | --- | --- |
| 인자 없음, `BUILDER_PORT=53323` | 400292 | `builder-ready mode=demo port=53323 endpoints=3`, `builder-stop` | `GET /healthz` 200 `{"ok":true,"mode":"demo-fixed"}` | TERM 143 | 0600, 값·경로 출력 0건, 표면 `mcp`, 시나리오 `S1` |
| 인자 없음, `BUILDER_SURFACE=demo`, `BUILDER_PORT=41331` | 401737 | `builder-ready mode=demo port=41331 endpoints=5`, `builder-stop` | 같은 healthz 200 | TERM 143 | 0600, 값·경로 출력 0건, 표면 `demo` |
| `plaza --port 45399`. 환경은 `BUILDER_SURFACE=mcp`, `BUILDER_PORT=1` | 404260 | `builder-ready mode=demo port=45399 endpoints=5`, `http://127.0.0.1:45399/plaza/`, `builder-stop` | healthz 200. `GET /plaza/api/state` 200, 2343바이트 | TERM 143 | 0600, 값·경로 출력 0건. 자식 환경은 표면 `demo`, 포트 `45399` |
| `--port 45399 plaza`. 같은 환경 | 404332 | 위 세 줄과 바이트가 같다 | 같은 healthz. state 본문 바이트가 같다 | TERM 143 | 0600, 값·경로 출력 0건 |
| `plaza`. 포트 인자 없음 | 404379 | `builder-ready mode=demo port=53425 endpoints=5`, `http://127.0.0.1:53425/plaza/`, `builder-stop` | healthz 200. state 본문 해시가 위와 같다 | INT 130 | 0600, 값·경로 출력 0건. 자식 포트 `53425` |

같은 `--port 45399`의 표준 출력 세 줄은 두 실행이 같다. 표준 오류 8줄은 프로세스 번호 `404271`과 `404337`만 다르고, 그 번호를 같은 자리로 바꾸면 같다. 주소 줄은 두 출력에 모두 `http://127.0.0.1:45399/plaza/`이다.

`GET /plaza/api/state`는 세 프로세스에서 같은 본문이다. 길이는 2343바이트이고 SHA-256은 `cb6f4bc64c2706cc6f6c5c43db2228ba61a6825fc8e03b31f8faea9e4d8c2a6d`이다. 한 프로세스에서 두 번 읽은 본문도 같다. 최상위 필드는 `seed` 42, `done` false, `next` 1, `run_id` `m9`, `owners` owner-A·owner-B·owner-C, `attached` 빈 객체, `steps` 18개이고 상태 값은 모두 `blocked`이다. 계약 모듈의 응답을 그대로 받았다. 결함으로 고칠 항목은 없다.

사용법 확인은 서버를 띄우지 않았다. `nosuch`, `plaza extra`, `plaza plaza`, `--port 9`, `plaza --port`, `plaza --port 0`, `plaza --port 65536`, `plaza --port 08`, `plaza --port abc`, `--help plaza`, `plaza --help`, `-h extra`는 종료 코드 2와 표준 출력 `usage: deploy/run_local.sh [plaza] [--port PORT]` 한 줄, 표준 오류 0바이트이다. `nosuch`를 두 번 실행한 표준 출력 바이트는 같다. `-h`와 `--help`는 같은 한 줄과 종료 코드 0이다.

## 시험

`PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest deploy -q -n 4`는 109개 통과, 25.46초, 종료 코드 0이다. 기존 deploy 시험의 기대값은 바꾸지 않았다.

`gateway/tests/test_docs_property_ids_defined.py`와 `gateway/tests/test_design_docs_property_refs.py`는 `-q -n 4`에서 117개 통과, 종료 코드 0이다.

`GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`는 PASS이다. pytest는 1629 passed, 1 skipped, 29 xfailed, 실패 0, 오류 0이다. 변이·roots·gitleaks·p23·rerecord·diffcheck 단계는 `--only pytest`로 건너뛰었다.

LIVE-P596 시험의 실제 빌더 기동은 `test_live_p596_plaza_address_and_tokens` 한 건이다. 기본 모드 시험은 토큰 표만 실제 `write_token_table`로 쓰고, 빌더 모듈 자리에서 인자 `-B -m deploy.builder_app`과 환경, 종료 코드 41의 전달, 표준 출력 0바이트를 확인한다. 기본 모드의 준비 줄과 종료 코드 143은 위 표의 PID 400292, 401737에서 확인했다.

`gateway/gateway` 제품 코드는 바꾸지 않았다. 변이 검사는 필요 없다. 이 브리프는 `run_mutants.py`, `ci_mutants_sharded.py`, `handoff/hr/mutlock2.sh`를 실행하지 않았다. 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 실행한다.

M1 18단계 감사 루트와 공식 S1~S3 핀은 변경 파일에 없다. `git diff --check`는 통과했다.
