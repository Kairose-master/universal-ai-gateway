# 빌더 첫 24시간 운영 런북

저장소 루트에서 실행한다. 동결일은 2026-12-09이다. 속성 ID는 (속성 ID 없음). 실측은 2026-12-04T11:03:30+09:00에 시작했고 기록 디렉터리는 `/tmp/q695-run`이다. MCP는 `127.0.0.1:19081`, 데모는 `127.0.0.1:19082`, 포트 점유 재현은 `19083`, 토큰 표 경로 재현은 `19084`, Host 수정은 `19085`, `curl -I`는 `19086`이다. Python은 `/home/box/gate-venv-t/bin/python`이다. 환경은 `env -i`로 넘긴다. 토큰 표의 값과 파일 내용은 출력하지 않고 변수 이름과 경로 이름만 쓴다. 서버는 띄운 PID만 `kill -TERM`으로 끝내고 `kill -0`이 실패하는 것을 확인한다. 명령 문자열, 종료 코드, 출력은 [실행 표](builder-ops-runbook-run.md)와 같다.

## 상태 확인

토큰 표는 `deploy.local_support.write_token_table`로 만들고 `stat -c '%a %n'`로 권한만 본다. 실측 파일은 `600 /tmp/q695-run/tokens.json`이다.

```bash
/home/box/gate-venv-t/bin/python -B -c 'from pathlib import Path; from deploy.local_support import write_token_table; write_token_table(Path("/tmp/q695-run/tokens.json"))'
stat -c '%a %n' /tmp/q695-run/tokens.json
```

`deploy/startup_check.py`는 Python, 임포트, 데이터 디렉터리, `127.0.0.1` 포트 바인드를 본다. 19081이 비어 있으면 네 줄이 `OK`이고 종료 코드는 0이다.

`deploy/env_check.py`는 설정의 이름과 형식을 본다. `DEMO_MODE=1`과 `GATEWAY_CONNECTION_TOKEN`이 있으면 출력이 없고 종료 코드는 0이다. `GATEWAY_CONNECTION_TOKEN` 이름이 없으면 표준 오류에 그 이름 한 줄이 나오고 종료 코드는 1이다. 이 점검은 토큰 표 파일을 열지 않는다.

```bash
env -i PATH=/usr/bin:/bin HOME=/home/box LC_ALL=C PYTHONPATH=gateway:. DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN=/tmp/q695-run/tokens.json BUILDER_PORT=19081 GATEWAY_SQLITE_PATH=/tmp/q695-run/mcp.sqlite3 /home/box/gate-venv-t/bin/python -B deploy/startup_check.py
env -i PATH=/usr/bin:/bin HOME=/home/box LC_ALL=C DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN=/tmp/q695-run/tokens.json /home/box/gate-venv-t/bin/python -B deploy/env_check.py
```

MCP를 띄운다. 로그는 `/tmp/q695-run/mcp.log`이다.

```bash
exec env -i PATH=/usr/bin:/bin HOME=/home/box LC_ALL=C PYTHONPATH=gateway:. PYTHONDONTWRITEBYTECODE=1 DEMO_MODE=1 BUILDER_SURFACE=mcp GATEWAY_SCENARIO=S1 GATEWAY_CONNECTION_TOKEN=/tmp/q695-run/tokens.json GATEWAY_MCP_HTTP_HOST=127.0.0.1 BUILDER_PORT=19081 GATEWAY_SQLITE_PATH=/tmp/q695-run/mcp.sqlite3 GATEWAY_ALLOWED_HOSTS=127.0.0.1,localhost /home/box/gate-venv-t/bin/python -B -m deploy.builder_app > /tmp/q695-run/mcp.log 2>&1
```

`ss -ltn sport = :19081`은 `LISTEN` `127.0.0.1:19081`이다.

| 확인 | 실측 |
| --- | --- |
| `GET /healthz` | 종료 0, `http_code=200 size=31`, 본문 `{"ok":true,"mode":"demo-fixed"}` |
| `GET /health` | 종료 0, `http_code=200 size=11`, 본문 `{"ok":true}` |
| `curl -I --max-time 3` `HEAD /healthz` | 종료 0, `http_code=200 size=0`, 헤더 `HTTP/1.1 200 OK`, `content-type: application/json`, `content-length: 31` |
| `curl -X HEAD --max-time 5` | 종료 28. 표준 출력 `http_code=200 size=0`. 표준 오류 `curl: (28) Operation timed out after 5001 milliseconds with 0 out of 31 bytes received`. 헤더는 200이고 `content-length`는 31이다. 본문 파일은 생기지 않는다. |
| `endpoint_check.py --surface mcp` | 종료 0, `ok` true, 11항목. HEAD 본문 길이는 0이다. |

`curl -I`로 HEAD를 확인한다. `curl -X HEAD`는 선언된 길이만큼 본문을 기다리다 시간 제한으로 끝난다. HEAD 판정은 `endpoint_check.py`의 HEAD 항목을 쓴다.

데모는 `BUILDER_SURFACE=demo`, `BUILDER_PORT=19082`, 로그 `/tmp/q695-run/demo.log`로 띄운다. `GET /healthz` 본문은 MCP와 같다. `GET /demo/health` 본문은 `{"ok":true,"demo_mode":true}`이다. `endpoint_check.py --base http://127.0.0.1:19082 --surface demo`는 종료 0, `ok` true, 11항목이다. `POST /demo/run`의 길이는 11312이다.

같은 시드 확인은 S1, seed 42를 두 번 보내는 하나이다. 두 응답은 `200 S1 True sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996`이고 마지막 줄은 `same True`이다. 이 값은 `gateway/scripts/endpoint_watch.py`의 `EXPECTED_V3` S1과 같다. 요청에는 `X-Demo-Read-Only: 1`을 붙인다.

## 로그

`grep -n builder-ready`는 출력이 없고 종료 코드가 1이다. 로그에 `builder-ready` 줄이 있으면 그 줄을 준비 완료로 읽는다. 실측 로그에는 그 줄이 없다. 준비 완료는 기동 출력이다.

```text
1:INFO:     Started server process [3548145]
2:INFO:     Waiting for application startup.
3:INFO:     Application startup complete.
4:INFO:     Uvicorn running on http://127.0.0.1:19081 (Press CTRL+C to quit)
```

PID는 `Started server process` 괄호 안의 숫자이다. 데모 실측 PID는 3548240이고 주소는 `http://127.0.0.1:19082`이다.

## 포트 사용 중

19081에 MCP가 떠 있는 동안 같은 포트로 두 번째 프로세스를 띄우면 종료 코드는 3이다. 로그는 다음이다.

```text
INFO:     Started server process [3548279]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
ERROR:    [Errno 98] error while attempting to bind on address ('127.0.0.1', 19081): [errno 98] address already in use
INFO:     Waiting for application shutdown.
INFO:     Application shutdown complete.
```

같은 포트의 `startup_check.py`는 종료 코드 1이고 마지막 줄은 `FAIL port: 127.0.0.1:19081: Address already in use`이다.

조치: 기동 로그의 PID가 유지할 빌더이면 그 프로세스를 둔다. 두 번째 프로세스는 종료 코드 3으로 이미 끝난다. 점유 프로세스를 내릴 때는 그 PID만 끝낸다. 19083의 PID 3548302에 `kill -TERM`을 보낸 뒤 `kill -0`은 종료 코드 1, `bash: line 1: kill: (3548302) - No such process`이다. 이어서 `startup_check.py`는 네 줄 `OK`, 종료 코드 0이다. 같은 포트로 다시 띄우면 `Uvicorn running on http://127.0.0.1:19083`이고 `GET /healthz`는 200 `{"ok":true,"mode":"demo-fixed"}`이다. 확인에 쓴 PID 3548382도 `kill -TERM`으로 끝냈다.

## 토큰 표 경로 오류

`GATEWAY_CONNECTION_TOKEN`에 없는 경로 `/tmp/q695-run/missing-tokens.json`을 넣으면 `env_check.py`는 출력이 없고 종료 코드가 0이다. 기동 명령의 종료 코드는 1이다. 표준 출력과 표준 오류는 비어 있고 로그는 다음이다.

```text
Traceback (most recent call last):
  File "<frozen runpy>", line 198, in _run_module_as_main
  File "<frozen runpy>", line 88, in _run_code
  File "/workspace/kakao-gateway/wt-q695/deploy/builder_app.py", line 248, in <module>
    main()
    ~~~~^^
  File "/workspace/kakao-gateway/wt-q695/deploy/builder_app.py", line 242, in main
    app = HostCheck(build_app(), hosts)
                    ~~~~~~~~~^^
  File "/workspace/kakao-gateway/wt-q695/deploy/builder_app.py", line 216, in build_app
    gateway = gateway_from_env()
  File "/workspace/kakao-gateway/wt-q695/gateway/adapters/mcp_server.py", line 154, in gateway_from_env
    return prepare_gateway(scenario or "S1")
  File "/workspace/kakao-gateway/wt-q695/gateway/adapters/mcp_server.py", line 111, in prepare_gateway
    require_startup_env()
    ~~~~~~~~~~~~~~~~~~~^^
  File "/workspace/kakao-gateway/wt-q695/gateway/gateway/demo.py", line 134, in require_startup_env
    load_connection_tokens()
    ~~~~~~~~~~~~~~~~~~~~~~^^
  File "/workspace/kakao-gateway/wt-q695/gateway/gateway/types.py", line 69, in load_connection_tokens
    tokens = _parse_connection_token_env(raw)
  File "/workspace/kakao-gateway/wt-q695/gateway/gateway/types.py", line 42, in _parse_connection_token_env
    raise RuntimeError("GATEWAY_CONNECTION_TOKEN must be a JSON object or a path to one")
RuntimeError: GATEWAY_CONNECTION_TOKEN must be a JSON object or a path to one
```

메시지에 토큰 값과 표 내용은 없다. 이 뒤 `curl --max-time 2 http://127.0.0.1:19084/healthz`는 종료 코드 7, `http_code=000`, `curl: (7) Failed to connect to 127.0.0.1 port 19084 after 0 ms: Could not connect to server`이다.

조치: 준비된 표의 경로 이름으로 `GATEWAY_CONNECTION_TOKEN`을 다시 지정한다. `stat` 출력은 `600 /tmp/q695-run/tokens.json`이다. 그 경로로 19084를 다시 띄우면 `GET /healthz`는 200 `{"ok":true,"mode":"demo-fixed"}`이다. 표 내용은 출력하지 않는다. 확인 PID 3548423은 `kill -TERM`으로 끝냈다.

## 허용 Host 밖 요청

`GATEWAY_ALLOWED_HOSTS=127.0.0.1,localhost`인 19081에 `Host: builder-endpoint-check.invalid`를 보내면 curl 종료 코드는 0이고 응답은 400이다.

```text
HTTP/1.1 400 Bad Request
content-type: application/json
content-length: 24
connection: close

{"error":"invalid_host"}
```

조치: 받을 호스트 이름은 허용 목록에 그 이름과 `127.0.0.1`을 넣고 프로세스를 다시 띄운다. 19085는 `GATEWAY_ALLOWED_HOSTS=127.0.0.1,ops.example`이다. `Host: ops.example`은 200 `{"ok":true,"mode":"demo-fixed"}`이다. `Host: builder-endpoint-check.invalid`는 400 `{"error":"invalid_host"}`이다. Host 헤더를 생략한 루프백 요청은 200이다. 와일드카드로 목록을 바꾸는 값은 없다. 확인 PID 3548446은 `kill -TERM`으로 끝냈다.

## 재기동

연 MCP PID 3548145에 `kill -TERM`을 보낸다. 종료 코드는 0이다. `kill -0 3548145`는 종료 코드 1, `bash: line 1: kill: (3548145) - No such process`이다. `startup_check.py`는 네 줄 `OK`, 종료 코드 0이다. 같은 `GATEWAY_SQLITE_PATH`와 같은 변수 이름으로 다시 띄우면 PID 3548532이고 `Uvicorn running on http://127.0.0.1:19081`이다. `builder-ready` 검색은 종료 코드 1이다. `GET /healthz`는 200이다. `endpoint_check.py --surface mcp`는 종료 코드 0, `ok` true이다.

## 되돌림

열어 둔 코드는 `git rev-parse HEAD`로 적는다. 실측 출력은 `ede8b4df771ddd34241cb50f5e253eb359091d79`이다.

```bash
git rev-parse HEAD:deploy/builder_app.py 2fc72c85cc2cbc436a8fd7877a129c41ecf1c38e:deploy/builder_app.py
```

두 줄은 같다. 출력은 `f5dbda5a2de764c469972726c358af2dfd368f48`이다.

현재 PID를 `kill -TERM`으로 끝내고 `kill -0` 실패를 확인한다. 토큰 표 경로가 위 RuntimeError이면 기록해 둔 `GATEWAY_CONNECTION_TOKEN`, `GATEWAY_ALLOWED_HOSTS`, `BUILDER_PORT`, `BUILDER_SURFACE`, `GATEWAY_SQLITE_PATH` 이름으로 다시 띄운다. 실측의 되돌림 기동은 PID 3548579, `GET /healthz` 200, `endpoint_check.py` 종료 코드 0이다. 확인 뒤 그 PID를 끝냈다.

`command -v docker`는 종료 코드 1이다. 이미지 태그를 바꾸는 명령은 실행하지 않았다.

## 비밀 값

로그, 응답, 실행 표를 토큰 표의 값으로 검색하면 출력은 `leaked_names none`이고 종료 코드는 0이다. 검색은 이름만 출력한다.
