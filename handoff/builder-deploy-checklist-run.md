# 빌더 배포 체크리스트 실행 기록

실행 시각은 `2026-12-04T11:05:54+09:00`부터 `2026-12-04T11:06:03+09:00`까지이다. 6.1의 재바인드와 2.7은 그 직후에 같은 작업 디렉터리에서 실행했다. 디렉터리는 `/tmp/q693-run`이다. Python은 `/home/box/gate-venv-t/bin/python`이다. 주소는 `127.0.0.1`이다.

종료한 PID는 3556043, 3556087, 3556098, 3556191, 3556201이다. `smoke_local.py`가 스스로 종료한 PID는 3556302, 3556360이다. 실행이 끝난 뒤 `deploy.builder_app` 프로세스는 없다.

1.7과 1.8은 실행하지 않았다. `deploy/deploy.sh`는 `nl -ba`로 줄만 읽었다. 토큰 값은 출력하지 않았다. 3.1과 3.4의 표준 출력과 표준 오류는 한 로그로 합쳐 받았다.

## 실측

| 항목 | 종료 코드 | 판정 | 표준 출력 | 표준 오류 |
| --- | --- | --- | --- | --- |
| 1.1 | 0 | 일치 | `3d36fcf24a7994ae99a3f8a8aabfa4fb442724c6` | (비어 있음) |
| 1.1 분기점 | 0 | 일치 | `a3620f2b4853bf1e0577512307dc5e5597335ebc` | (비어 있음) |
| 1.2 | 0 | 일치 | (비어 있음) | (비어 있음) |
| 1.3 | 0 | 일치 | `files-ok` | (비어 있음) |
| 1.4 | 0 | 일치 | `python-not-on-PATH`<br>`3.13.5` | (비어 있음) |
| 1.5 | 0 | 일치 | `owner-A,owner-B,owner-C,orchestrator` | (비어 있음) |
| 1.6 | 0 | 일치 | `dir-ok` | (비어 있음) |
| 1.7 | 미실행 | 줄 설명과 파일이 같다 | 아래 1.7 블록 | (비어 있음) |
| 1.8 | 미실행 | `deploy.sh` 1–13행에 계정 연결 명령이 없다 | (없음) | (없음) |
| 2.1 | 0 | 일치 | (비어 있음) | (비어 있음) |
| 2.2 | 1 | 일치 | (비어 있음) | `DEMO_MODE`<br>`GATEWAY_CONNECTION_TOKEN` |
| 2.3 | 1 | 일치 | (비어 있음) | `BUILDER_PORT` |
| 2.4 | 0 | 일치 | `OK python`<br>`OK imports`<br>`OK data_directory`<br>`OK port` | (비어 있음) |
| 2.5 | 1 | 일치 | `OK python`<br>`OK imports`<br>`OK data_directory`<br>`FAIL port: BUILDER_PORT must be an integer between 1 and 65535` | (비어 있음) |
| 2.6 | 1 | 일치 | `OK python`<br>`OK imports`<br>`OK data_directory`<br>`FAIL port: 127.0.0.1:19013: Address already in use` | (비어 있음) |
| 2.7 | 1 | 일치 | (비어 있음) | `BUILDER_PORT must be an integer between 1 and 65535` |
| 3.1 | 대기 | 일치 | 아래 3.1 블록. 셸 PID 3556087, 자식 PID 3556098 | 같은 블록 |
| 3.2 | 0 | 일치 | `status=200`<br>`{"ok":true,"mode":"demo-fixed"}` | (비어 있음) |
| 3.3 | 0 | 일치 | `600` | (비어 있음) |
| 3.4 | 대기 | 일치 | 아래 3.4 블록. 셸 PID 3556191, 자식 PID 3556201 | 같은 블록 |
| 3.5 | 0 | 일치 | `status=200`<br>`{"ok":true,"mode":"demo-fixed"}` | (비어 있음) |
| 3.6 | 0 | 일치 | `600` | (비어 있음) |
| 4.1 | 0 | 일치 | 아래 4.1 블록 | (비어 있음) |
| 4.2 | 0 | 일치 | 아래 4.2 블록 | (비어 있음) |
| 4.3 | 0 | 일치 | 아래 4.3 블록 | (비어 있음) |
| 4.4 | 0 | 일치 | 아래 4.4 블록 | (비어 있음) |
| 4.5 | 0 | 일치 | 아래 4.5 블록 | (비어 있음) |
| 5 | 0 | 일치 | 아래 5 블록 | (비어 있음) |
| 6.1 종료 | 143, 143 | 일치 | 아래 6.1 블록 | `kill_mcp=0`<br>`kill_demo=0` |
| 6.1 직후 바인드 | 0 | 일치 | `port=19021 bind=fail Address already in use`<br>`port=19022 bind=fail Address already in use`<br>`port=19011 bind=ok`<br>`port=19013 bind=ok` | (비어 있음) |
| 6.1 이후 19021 | 0 | 일치 | `OK python`<br>`OK imports`<br>`OK data_directory`<br>`OK port` | (비어 있음) |
| 6.1 이후 19022 | 0 | 일치 | `OK python`<br>`OK imports`<br>`OK data_directory`<br>`OK port` | (비어 있음) |
| 6.1 이후 일반 바인드 | 0 | 일치 | `plain port=19021 ok`<br>`plain port=19022 ok` | (비어 있음) |
| 6.2 | 미실행 | 11–13행은 푸시 문자열만 출력한다 | (없음) | (없음) |

1.1의 SHA는 체크리스트를 커밋한 뒤의 HEAD이다. `git merge-base HEAD a3620f2b4853bf1e0577512307dc5e5597335ebc`의 출력은 그 분기점과 같고 종료 코드는 0이다.

2.6의 점유 PID는 3556043이다. 점검 뒤 그 PID만 `TERM`으로 종료했다.

3.3과 3.6의 환경에서 `GATEWAY_CONNECTION_TOKEN`은 경로만 남겼다. MCP 경로는 `/tmp/q693-run/tmp/tmp.oajXEP3myY/gateway.sqlite3`의 같은 디렉터리에 있는 토큰 표이다. 데모 경로는 `/tmp/q693-run/tmp/tmp.iHiYPkfO3R` 아래이다. 권한은 둘 다 `600`이다. `BUILDER_PORT`는 19021과 19022이고 `GATEWAY_MCP_HTTP_HOST`는 `127.0.0.1`이다.

5의 수신 포트는 스크립트가 `127.0.0.1`의 빈 포트로 고른 46185(MCP)와 51957(데모)이다. `BUILDER_PORT`를 이 스크립트에 넘기지 않는다. 19000번대는 2.4, 2.6, 3.1, 3.4, 4, 6.1에서 사용했다.

## 1.7 줄 열람

`deploy/deploy.sh`는 호출하지 않았다.

```text
     1	#!/usr/bin/env bash
     2	set -euo pipefail
     3
     4	if [[ $# -ne 1 || ! $1 =~ ^[a-z0-9][a-z0-9.:-]*(/[a-z0-9][a-z0-9._-]*)*$ ]]; then
     5	    echo 'DRY RUN: usage: deploy/deploy.sh REGISTRY[/NAMESPACE]'
     6	    exit 2
     7	fi
     8
     9	image=kakao-gateway-builder:local
    10	remote_image="$1/$image"
    11	echo "DRY RUN: docker build -f deploy/Dockerfile -t $image ."
    12	echo "DRY RUN: docker tag $image $remote_image"
    13	echo "DRY RUN: docker push $remote_image"
```

## 3.1 MCP 로그

```text
INFO:     Started server process [3556098]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:19021 (Press CTRL+C to quit)
INFO:     127.0.0.1:43452 - "GET /healthz HTTP/1.1" 200 OK
INFO:     127.0.0.1:43456 - "GET /healthz HTTP/1.1" 200 OK
INFO:     127.0.0.1:43456 - "HEAD /healthz HTTP/1.1" 200 OK
INFO:     127.0.0.1:43456 - "GET /health HTTP/1.1" 200 OK
INFO:     127.0.0.1:43456 - "POST /mcp HTTP/1.1" 401 Unauthorized
INFO:     127.0.0.1:43456 - "POST /demo/run HTTP/1.1" 404 Not Found
INFO:     127.0.0.1:43456 - "GET /demo/state HTTP/1.1" 404 Not Found
INFO:     127.0.0.1:43456 - "GET /demo/health HTTP/1.1" 404 Not Found
INFO:     127.0.0.1:43456 - "GET /demo/approval HTTP/1.1" 404 Not Found
INFO:     127.0.0.1:43456 - "GET /admin HTTP/1.1" 404 Not Found
INFO:     127.0.0.1:43456 - "GET /docs HTTP/1.1" 404 Not Found
INFO:     127.0.0.1:43456 - "GET /healthz HTTP/1.1" 400 Bad Request
INFO:     127.0.0.1:43460 - "GET /healthz HTTP/1.1" 200 OK
INFO:     127.0.0.1:43460 - "HEAD /healthz HTTP/1.1" 200 OK
INFO:     127.0.0.1:43460 - "GET /health HTTP/1.1" 200 OK
INFO:     127.0.0.1:43460 - "POST /mcp HTTP/1.1" 401 Unauthorized
INFO:     127.0.0.1:43460 - "POST /demo/run HTTP/1.1" 404 Not Found
INFO:     127.0.0.1:43460 - "GET /demo/state HTTP/1.1" 404 Not Found
INFO:     127.0.0.1:43460 - "GET /demo/health HTTP/1.1" 404 Not Found
INFO:     127.0.0.1:43460 - "GET /demo/approval HTTP/1.1" 404 Not Found
INFO:     127.0.0.1:43460 - "GET /admin HTTP/1.1" 404 Not Found
INFO:     127.0.0.1:43460 - "GET /docs HTTP/1.1" 404 Not Found
INFO:     127.0.0.1:43460 - "GET /healthz HTTP/1.1" 400 Bad Request
INFO:     Shutting down
INFO:     Waiting for application shutdown.
INFO:     Application shutdown complete.
INFO:     Finished server process [3556098]
```

## 3.4 데모 로그

```text
INFO:     Started server process [3556201]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:19022 (Press CTRL+C to quit)
INFO:     127.0.0.1:38902 - "GET /healthz HTTP/1.1" 200 OK
INFO:     127.0.0.1:38904 - "GET /healthz HTTP/1.1" 200 OK
INFO:     127.0.0.1:38904 - "HEAD /healthz HTTP/1.1" 200 OK
INFO:     127.0.0.1:38904 - "POST /demo/run HTTP/1.1" 200 OK
INFO:     127.0.0.1:38904 - "GET /demo/state HTTP/1.1" 200 OK
INFO:     127.0.0.1:38904 - "GET /demo/health HTTP/1.1" 200 OK
INFO:     127.0.0.1:38904 - "GET /demo/approval HTTP/1.1" 200 OK
INFO:     127.0.0.1:38904 - "GET /health HTTP/1.1" 404 Not Found
INFO:     127.0.0.1:38904 - "POST /mcp HTTP/1.1" 404 Not Found
INFO:     127.0.0.1:38904 - "GET /admin HTTP/1.1" 404 Not Found
INFO:     127.0.0.1:38904 - "GET /docs HTTP/1.1" 404 Not Found
INFO:     127.0.0.1:38904 - "GET /healthz HTTP/1.1" 400 Bad Request
INFO:     127.0.0.1:38916 - "GET /healthz HTTP/1.1" 200 OK
INFO:     127.0.0.1:38916 - "HEAD /healthz HTTP/1.1" 200 OK
INFO:     127.0.0.1:38916 - "POST /demo/run HTTP/1.1" 200 OK
INFO:     127.0.0.1:38916 - "GET /demo/state HTTP/1.1" 200 OK
INFO:     127.0.0.1:38916 - "GET /demo/health HTTP/1.1" 200 OK
INFO:     127.0.0.1:38916 - "GET /demo/approval HTTP/1.1" 200 OK
INFO:     127.0.0.1:38916 - "GET /health HTTP/1.1" 404 Not Found
INFO:     127.0.0.1:38916 - "POST /mcp HTTP/1.1" 404 Not Found
INFO:     127.0.0.1:38916 - "GET /admin HTTP/1.1" 404 Not Found
INFO:     127.0.0.1:38916 - "GET /docs HTTP/1.1" 404 Not Found
INFO:     127.0.0.1:38916 - "GET /healthz HTTP/1.1" 400 Bad Request
INFO:     127.0.0.1:38918 - "POST /demo/run HTTP/1.1" 200 OK
INFO:     127.0.0.1:38918 - "POST /demo/run HTTP/1.1" 200 OK
INFO:     Shutting down
INFO:     Waiting for application shutdown.
INFO:     Application shutdown complete.
INFO:     Finished server process [3556201]
```

## 4.1 MCP

```text
{"ok":true,"surface":"mcp","checks":[{"method":"GET","path":"/healthz","expected_status":200,"status":200,"length":31,"ok":true},{"method":"HEAD","path":"/healthz","expected_status":200,"status":200,"length":0,"ok":true},{"method":"GET","path":"/health","expected_status":200,"status":200,"length":11,"ok":true},{"method":"POST","path":"/mcp","expected_status":401,"status":401,"length":85,"ok":true},{"method":"POST","path":"/demo/run","expected_status":404,"status":404,"length":21,"ok":true},{"method":"GET","path":"/demo/state","expected_status":404,"status":404,"length":21,"ok":true},{"method":"GET","path":"/demo/health","expected_status":404,"status":404,"length":21,"ok":true},{"method":"GET","path":"/demo/approval","expected_status":404,"status":404,"length":21,"ok":true},{"method":"GET","path":"/admin","expected_status":404,"status":404,"length":21,"ok":true},{"method":"GET","path":"/docs","expected_status":404,"status":404,"length":21,"ok":true},{"method":"GET","path":"/healthz","expected_status":400,"status":400,"length":24,"ok":true}]}
```

200이 3건, 401이 1건, 404가 6건, 400이 1건이다.

## 4.2 MCP 집계

```text
{"ok":true,"surface":"mcp","checks":[{"name":"GET /healthz (200)","method":"GET","path":"/healthz","expected_status":200,"status":200,"ok":true},{"name":"HEAD /healthz (200)","method":"HEAD","path":"/healthz","expected_status":200,"status":200,"ok":true},{"name":"GET /health (200)","method":"GET","path":"/health","expected_status":200,"status":200,"ok":true},{"name":"POST /mcp (401)","method":"POST","path":"/mcp","expected_status":401,"status":401,"ok":true},{"name":"POST /demo/run (404)","method":"POST","path":"/demo/run","expected_status":404,"status":404,"ok":true},{"name":"GET /demo/state (404)","method":"GET","path":"/demo/state","expected_status":404,"status":404,"ok":true},{"name":"GET /demo/health (404)","method":"GET","path":"/demo/health","expected_status":404,"status":404,"ok":true},{"name":"GET /demo/approval (404)","method":"GET","path":"/demo/approval","expected_status":404,"status":404,"ok":true},{"name":"GET /admin (404)","method":"GET","path":"/admin","expected_status":404,"status":404,"ok":true},{"name":"GET /docs (404)","method":"GET","path":"/docs","expected_status":404,"status":404,"ok":true},{"name":"GET /healthz (400)","method":"GET","path":"/healthz","expected_status":400,"status":400,"ok":true}],"summary":{"passed":11,"failed":0}}
```

## 4.3 데모

```text
{"ok":true,"surface":"demo","checks":[{"method":"GET","path":"/healthz","expected_status":200,"status":200,"length":31,"ok":true},{"method":"HEAD","path":"/healthz","expected_status":200,"status":200,"length":0,"ok":true},{"method":"POST","path":"/demo/run","expected_status":200,"status":200,"length":11312,"ok":true},{"method":"GET","path":"/demo/state","expected_status":200,"status":200,"length":223,"ok":true},{"method":"GET","path":"/demo/health","expected_status":200,"status":200,"length":28,"ok":true},{"method":"GET","path":"/demo/approval","expected_status":200,"status":200,"length":2343,"ok":true},{"method":"GET","path":"/health","expected_status":404,"status":404,"length":21,"ok":true},{"method":"POST","path":"/mcp","expected_status":404,"status":404,"length":21,"ok":true},{"method":"GET","path":"/admin","expected_status":404,"status":404,"length":21,"ok":true},{"method":"GET","path":"/docs","expected_status":404,"status":404,"length":21,"ok":true},{"method":"GET","path":"/healthz","expected_status":400,"status":400,"length":24,"ok":true}]}
```

200이 6건, 404가 4건, 400이 1건이다.

## 4.4 데모 집계

```text
{"ok":true,"surface":"demo","checks":[{"name":"GET /healthz (200)","method":"GET","path":"/healthz","expected_status":200,"status":200,"ok":true},{"name":"HEAD /healthz (200)","method":"HEAD","path":"/healthz","expected_status":200,"status":200,"ok":true},{"name":"POST /demo/run (200)","method":"POST","path":"/demo/run","expected_status":200,"status":200,"ok":true},{"name":"GET /demo/state (200)","method":"GET","path":"/demo/state","expected_status":200,"status":200,"ok":true},{"name":"GET /demo/health (200)","method":"GET","path":"/demo/health","expected_status":200,"status":200,"ok":true},{"name":"GET /demo/approval (200)","method":"GET","path":"/demo/approval","expected_status":200,"status":200,"ok":true},{"name":"GET /health (404)","method":"GET","path":"/health","expected_status":404,"status":404,"ok":true},{"name":"POST /mcp (404)","method":"POST","path":"/mcp","expected_status":404,"status":404,"ok":true},{"name":"GET /admin (404)","method":"GET","path":"/admin","expected_status":404,"status":404,"ok":true},{"name":"GET /docs (404)","method":"GET","path":"/docs","expected_status":404,"status":404,"ok":true},{"name":"GET /healthz (400)","method":"GET","path":"/healthz","expected_status":400,"status":400,"ok":true}],"summary":{"passed":11,"failed":0}}
```

## 4.5 같은 시드

```text
run=1 status=200 audit_root=sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996 summary={'scenario': 'S1', 'step_count': 8, 'audit_root_prefix': 'sha256:27183bff0', 'completed': True}
run=2 status=200 audit_root=sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996 summary={'scenario': 'S1', 'step_count': 8, 'audit_root_prefix': 'sha256:27183bff0', 'completed': True}
equal=True
```

## 5 스모크

```text
PASS healthz=200 mcp_without_bearer=401 oversized_body=413 unknown_path=404 demo_run=404
S1 body_sha256=f9b78320636c1841bf7ec9813f4af0843df48079898400684e53128bcebe6af5 audit_root=sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996
S2 body_sha256=db8a34a576e90072014cd5cef34befc3d5d8334976b780fd533404d9fadd1a82 audit_root=sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177
S3 body_sha256=e8000af114bd1749fe554482f22ae176139380b50d3341e12d5a21870df43c1f audit_root=sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0
PASS interleaved=S1,S2,S3,S1,S3,S2 bytes_equal state_snapshot=last_run
```

자식 환경은 `GATEWAY_MCP_HTTP_HOST=127.0.0.1`, MCP `BUILDER_PORT=46185`, 데모 `BUILDER_SURFACE=demo` `BUILDER_PORT=51957`이다.

## 6.1 종료 뒤

```text
mcp_shell_alive=no
demo_shell_alive=no
mcp_child_alive=no
demo_child_alive=no
mcp_workdir_exists=no
demo_workdir_exists=no
```

`wait` 종료 코드는 MCP 셸 143, 데모 셸 143이다.

## 문서 대조

`deploy/Dockerfile` 8–15행과 33–35행을 읽었다. `BUILDER_PORT=8765`, `GATEWAY_MCP_HTTP_HOST=0.0.0.0`, `DEMO_MODE=1`, `GATEWAY_SCENARIO=S1`, `GATEWAY_SQLITE_PATH=/tmp/gateway.sqlite3`이다. `HEALTHCHECK` 옵션은 `--interval=30s --timeout=3s --start-period=30s --retries=3`이고 URL은 `http://127.0.0.1:8765/healthz`이다. `deploy/BUILDER.md`의 이미지 표와 HEALTHCHECK 문장과 같다. `docker`는 호출하지 않았다.

`BUILDER_PORT` 행은 프로세스가 19021과 19022로 받은 결과와 달랐다. 그 행의 설명만 고쳤다. 기본값 `8765`는 그대로다. 2.1–2.7, 4.1–4.5, 5의 출력은 고치기 전 문서의 기대와 같다. `summary`의 `audit_root_prefix`는 `sha256:27183bff0`이다.
