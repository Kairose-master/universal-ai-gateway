# 빌더 배포 체크리스트

동결일은 2026-12-09이다. 배포 담당자는 아래 순서를 지킨다. 로컬 점검의 작업 디렉터리는 `/tmp/q693-run`이고 수신 주소는 `127.0.0.1`이다. 로컬 포트는 19000번대이다. 이미지의 `HEALTHCHECK`와 컨테이너 수신 포트는 8765이다. 데모 컨테이너를 호스트 8766에 게시하는 예는 `docs/builder.md`에 있다.

비밀 값은 적지 않는다. 토큰 표 환경 변수 이름은 `GATEWAY_CONNECTION_TOKEN`이다. 표의 키 이름은 `owner-A`, `owner-B`, `owner-C`, `orchestrator`이다.

| 이름 | 이 점검의 값 |
| --- | --- |
| `ROOT` | `/workspace/kakao-gateway/wt-q693` |
| `RUN_DIR` | `/tmp/q693-run` |
| `PY` | `/home/box/gate-venv-t/bin/python` |
| `MCP_PORT` | `19021` |
| `DEMO_PORT` | `19022` |
| `CHECK_PORT` | `19011` |
| `BUSY_PORT` | `19013` |

명령은 `ROOT`에서 실행한다. `PY`는 게이트웨이 의존성이 설치된 Python 3.11 이상이다.

## 1. 사전 준비

### 1.1 작업 트리

명령:

```sh
git -C "$ROOT" rev-parse HEAD
```

기대 출력: 실행 시점 HEAD의 SHA 한 줄. 종료 코드 0. 이 브랜치의 분기점은 `a3620f2b4853bf1e0577512307dc5e5597335ebc`이다.

실패 시 조치: 배포 리비전으로 작업 트리를 맞춘 뒤 1.1부터 다시 실행한다.

### 1.2 기준 커밋의 선후

명령:

```sh
git -C "$ROOT" merge-base --is-ancestor f10a873 HEAD
```

기대 출력: 출력이 없고 종료 코드 0.

실패 시 조치: `f10a873` 이후 커밋으로 작업 트리를 맞춘 뒤 1.1부터 다시 실행한다.

### 1.3 입력 파일

명령:

```sh
test -f deploy/BUILDER.md && test -f docs/builder.md && test -f deploy/deploy.sh && test -f deploy/run_local.sh && test -f deploy/endpoint_check.py && test -f deploy/smoke_local.py && test -f deploy/env_check.py && test -f deploy/startup_check.py && echo files-ok
```

기대 출력: `files-ok`. 종료 코드 0.

실패 시 조치: 없는 경로를 배포 리비전에 맞춘 뒤 1.3을 다시 실행한다.

### 1.4 Python

명령:

```sh
command -v python >/dev/null 2>&1 && python -V || echo python-not-on-PATH
"$PY" -c 'import sys; print("%d.%d.%d" % sys.version_info[:3]); raise SystemExit(0 if sys.version_info >= (3, 11) else 1)'
```

기대 출력: `PY`의 버전이 `3.11` 이상인 한 줄. 종료 코드 0. 이 호스트의 `PATH`에는 `python`이 없으면 첫 줄이 `python-not-on-PATH`이다.

실패 시 조치: `PYTHON`에 게이트웨이 의존성이 설치된 Python 3.11 이상을 지정한다.

### 1.5 토큰 표의 키 이름

명령:

```sh
"$PY" -B -c 'from deploy.local_support import ACTORS; print(",".join(ACTORS))'
```

기대 출력: `owner-A,owner-B,owner-C,orchestrator`. 종료 코드 0. 토큰 값은 출력하지 않는다.

실패 시 조치: `deploy/local_support.py`의 `ACTORS`와 토큰 표의 키 이름을 맞춘다. 값은 로그에 남기지 않는다.

### 1.6 작업 디렉터리

명령:

```sh
mkdir -p "$RUN_DIR/data" "$RUN_DIR/tmp" "$RUN_DIR/logs" && echo dir-ok
```

기대 출력: `dir-ok`. 종료 코드 0.

실패 시 조치: `RUN_DIR`의 소유와 쓰기 권한을 맞춘 뒤 1.6을 다시 실행한다.

### 1.7 배포 스크립트

이 항목은 실행하지 않는다. `deploy/deploy.sh`를 호출하지 않는다. 파일의 줄이 하는 일은 아래와 같다.

| 줄 | 동작 |
| --- | --- |
| 1 | `bash`로 이 파일을 실행한다. |
| 2 | 명령 실패, 미정의 변수, 파이프 실패에서 즉시 중단한다. |
| 4–7 | 인자가 하나이고 `^[a-z0-9][a-z0-9.:-]*(/[a-z0-9][a-z0-9._-]*)*$`에 맞을 때만 계속한다. 아니면 `DRY RUN: usage: deploy/deploy.sh REGISTRY[/NAMESPACE]`를 출력하고 종료 코드 2로 끝난다. |
| 9 | 로컬 이미지 이름을 `kakao-gateway-builder:local`로 둔다. |
| 10 | 원격 이미지 이름을 `인자/kakao-gateway-builder:local`로 둔다. |
| 11 | `DRY RUN: docker build -f deploy/Dockerfile -t kakao-gateway-builder:local .`를 표준 출력에 쓴다. |
| 12 | `DRY RUN: docker tag kakao-gateway-builder:local 인자/kakao-gateway-builder:local`를 표준 출력에 쓴다. |
| 13 | `DRY RUN: docker push 인자/kakao-gateway-builder:local`를 표준 출력에 쓴다. |

11–13행은 문자열을 출력한다. `docker`를 호출하지 않는다.

기대 출력: 이 항목에는 실행 출력이 없다.

실패 시 조치: 인자 형식이 어긋나면 4–7행의 사용법과 종료 코드 2를 확인하고 레지스트리 문자열을 고친다. 이미지를 빌드하거나 푸시하지 않는다.

### 1.8 계정 연결

이 항목은 실행하지 않는다. `deploy/deploy.sh` 1–13행에 계정 연결 명령은 없다. 빌더 계정, 배포 권한, 심사위원 접근 정보, 도메인, 토큰 발급 주체는 `docs/builder.md`의 확인 목록으로 담당자가 저장소 밖에서 확인한다.

기대 출력: 이 항목에는 실행 출력이 없다.

실패 시 조치: 계정과 권한 확인이 끝나기 전에는 1.7의 출력 문자열도 실행으로 바꾸지 않는다.

## 2. 환경 점검

### 2.1 환경 변수 통과

명령:

```sh
env -i PATH="$PATH" DEMO_MODE=1 \
  GATEWAY_CONNECTION_TOKEN="$RUN_DIR/data/token-table.json" \
  BUILDER_PORT="$CHECK_PORT" \
  GATEWAY_SQLITE_PATH="$RUN_DIR/data/startup.sqlite3" \
  PYTHON="$PY" \
  "$PY" -B deploy/env_check.py
```

`GATEWAY_CONNECTION_TOKEN`에는 경로 문자열만 넣는다. `env_check.py`는 그 파일을 열지 않는다.

기대 출력: 표준 출력과 표준 오류가 비어 있고 종료 코드 0.

실패 시 조치: 표준 오류의 변수 이름을 고치고 2.1을 다시 실행한다. 토큰 값은 출력하지 않는다.

### 2.2 필수 값 누락

명령:

```sh
env -i PATH="$PATH" "$PY" -B deploy/env_check.py
```

기대 출력: 표준 오류에 다음 두 줄, 표준 출력은 비어 있음, 종료 코드 1.

```text
DEMO_MODE
GATEWAY_CONNECTION_TOKEN
```

실패 시 조치: 표준 오류의 이름이 이 두 줄과 다르면 `deploy/env_check.py`의 `validate_env` 순서를 읽고 2.1의 환경을 다시 맞춘다.

### 2.3 포트 값 형식

명령:

```sh
env -i PATH="$PATH" DEMO_MODE=1 \
  GATEWAY_CONNECTION_TOKEN="$RUN_DIR/data/token-table.json" \
  BUILDER_PORT=65536 \
  PYTHON="$PY" \
  "$PY" -B deploy/env_check.py
```

기대 출력: 표준 오류에 `BUILDER_PORT` 한 줄, 표준 출력은 비어 있음, 종료 코드 1.

실패 시 조치: `BUILDER_PORT`를 1–65535의 ASCII 십진수로 고친다.

### 2.4 기동 조건 통과

명령:

```sh
env -i PATH="$PATH" BUILDER_PORT="$CHECK_PORT" \
  GATEWAY_SQLITE_PATH="$RUN_DIR/data/startup.sqlite3" \
  "$PY" -B deploy/startup_check.py
```

기대 출력: 종료 코드 0.

```text
OK python
OK imports
OK data_directory
OK port
```

실패 시 조치: `FAIL` 행의 항목을 고친다. `imports`이면 의존성을 설치하고, `data_directory`이면 `GATEWAY_SQLITE_PATH`의 상위 디렉터리 쓰기를 맞추고, `port`이면 다른 19000번대 빈 포트로 바꾼다.

### 2.5 포트 상한

명령:

```sh
env -i PATH="$PATH" BUILDER_PORT=65536 \
  GATEWAY_SQLITE_PATH="$RUN_DIR/data/startup.sqlite3" \
  "$PY" -B deploy/startup_check.py
```

기대 출력: 종료 코드 1.

```text
OK python
OK imports
OK data_directory
FAIL port: BUILDER_PORT must be an integer between 1 and 65535
```

실패 시 조치: `BUILDER_PORT`를 1–65535로 고치고 2.4를 다시 실행한다.

### 2.6 점유된 포트

`127.0.0.1:19013`에 리스너를 잠시 둔 뒤 점검한다. 점검이 끝나면 그 PID만 종료한다.

명령:

```sh
env -i PATH="$PATH" BUILDER_PORT="$BUSY_PORT" \
  GATEWAY_SQLITE_PATH="$RUN_DIR/data/startup.sqlite3" \
  "$PY" -B deploy/startup_check.py
```

기대 출력: 앞의 세 줄은 `OK`이고 마지막 줄은 `FAIL port: 127.0.0.1:19013: Address already in use`. 종료 코드 1.

실패 시 조치: 점유한 PID를 종료하거나 `BUILDER_PORT`를 빈 포트로 바꾼 뒤 2.4를 다시 실행한다.

### 2.7 기동 거부

명령:

```sh
env -i PATH="$PATH" DEMO_MODE=1 \
  GATEWAY_CONNECTION_TOKEN="$RUN_DIR/data/token-table.json" \
  BUILDER_PORT=65536 GATEWAY_MCP_HTTP_HOST=127.0.0.1 \
  "$PY" -B -m deploy.builder_app
```

기대 출력: 표준 오류에 `BUILDER_PORT must be an integer between 1 and 65535`. 표준 출력은 비어 있음. 종료 코드 1. 리스너는 열리지 않는다.

실패 시 조치: 프로세스가 남으면 그 PID만 종료하고 `BUILDER_PORT`를 1–65535로 고친다.

## 3. 기동

각 프로세스는 전용 터미널에서 둔다. `deploy/run_local.sh`가 임시 디렉터리에 토큰 표와 SQLite 경로를 만든다. 토큰 값은 출력하지 않는다. `TMPDIR`은 `$RUN_DIR/tmp`이다.

### 3.1 MCP 표면

명령:

```sh
TMPDIR="$RUN_DIR/tmp" BUILDER_PORT="$MCP_PORT" BUILDER_SURFACE=mcp PYTHON="$PY" ./deploy/run_local.sh
```

기대 출력: 프로세스가 종료되지 않는다. 표준 오류에 `Uvicorn running on http://127.0.0.1:19021`이 있다.

실패 시 조치: 그 셸 PID만 종료하고 표준 오류의 `DEMO_MODE`, `GATEWAY_CONNECTION_TOKEN`, `BUILDER_SURFACE`, `BUILDER_PORT` 메시지를 고친 뒤 3.1을 다시 실행한다.

### 3.2 MCP 준비 응답

명령:

```sh
"$PY" -B -c 'import urllib.request,sys; r=urllib.request.urlopen(sys.argv[1], timeout=5); print(r.status); print(r.read().decode())' "http://127.0.0.1:${MCP_PORT}/healthz"
```

기대 출력:

```text
200
{"ok":true,"mode":"demo-fixed"}
```

종료 코드 0.

실패 시 조치: 3.1의 프로세스가 살아 있는지, `BUILDER_PORT`와 주소가 `127.0.0.1:19021`인지 확인한 뒤 3.2를 다시 실행한다.

### 3.3 MCP 토큰 표 권한

3.1 자식의 환경에서 `GATEWAY_CONNECTION_TOKEN` 경로만 읽고 권한을 본다. 파일 내용은 읽지 않는다.

명령:

```sh
stat -c '%a' "$GATEWAY_CONNECTION_TOKEN"
```

기대 출력: `600`. 종료 코드 0.

실패 시 조치: 3.1의 셸 PID만 종료하고 `deploy/run_local.sh`로 다시 기동한다.

### 3.4 데모 표면

명령:

```sh
TMPDIR="$RUN_DIR/tmp" BUILDER_PORT="$DEMO_PORT" BUILDER_SURFACE=demo PYTHON="$PY" ./deploy/run_local.sh
```

기대 출력: 프로세스가 종료되지 않는다. 표준 오류에 `Uvicorn running on http://127.0.0.1:19022`이 있다.

실패 시 조치: 그 셸 PID만 종료하고 3.1의 실패 조치와 같은 환경 값을 고친 뒤 3.4를 다시 실행한다.

### 3.5 데모 준비 응답

명령:

```sh
"$PY" -B -c 'import urllib.request,sys; r=urllib.request.urlopen(sys.argv[1], timeout=5); print(r.status); print(r.read().decode())' "http://127.0.0.1:${DEMO_PORT}/healthz"
```

기대 출력:

```text
200
{"ok":true,"mode":"demo-fixed"}
```

종료 코드 0.

실패 시 조치: 3.4의 프로세스와 `127.0.0.1:19022`를 확인한 뒤 3.5를 다시 실행한다.

### 3.6 데모 토큰 표 권한

3.3과 같이 데모 프로세스의 `GATEWAY_CONNECTION_TOKEN` 경로만 확인한다.

기대 출력: `600`. 종료 코드 0.

실패 시 조치: 3.4의 셸 PID만 종료하고 3.4를 다시 실행한다.

## 4. 엔드포인트 점검

### 4.1 MCP 표면

명령:

```sh
"$PY" -B deploy/endpoint_check.py --base "http://127.0.0.1:${MCP_PORT}" --surface mcp
```

기대 출력: JSON 한 줄에 `"ok":true`, `"surface":"mcp"`가 있고 `checks` 11건이 모두 `"ok":true`이다. 상태 합계는 200이 3건, 401이 1건, 404가 6건, 400이 1건이다. 종료 코드 0.

실패 시 조치: `"ok":false`인 `method`, `path`, `expected_status`, `status`를 보고 3.1의 표면과 `--surface`를 맞춘 뒤 4.1을 다시 실행한다.

### 4.2 MCP 집계

명령:

```sh
"$PY" -B deploy/endpoint_check.py --base "http://127.0.0.1:${MCP_PORT}" --surface mcp --json
```

기대 출력: JSON 한 줄에 `"summary":{"passed":11,"failed":0}`가 있다. 종료 코드 0.

실패 시 조치: `summary.failed`가 0이 아니면 4.1의 실패 조치를 따른다.

### 4.3 데모 표면

명령:

```sh
"$PY" -B deploy/endpoint_check.py --base "http://127.0.0.1:${DEMO_PORT}" --surface demo
```

기대 출력: JSON 한 줄에 `"ok":true`, `"surface":"demo"`가 있고 `checks` 11건이 모두 `"ok":true`이다. 상태 합계는 200이 6건, 404가 4건, 400이 1건이다. 종료 코드 0.

실패 시 조치: `"ok":false`인 항목의 상태와 3.4의 `BUILDER_SURFACE=demo`를 맞춘 뒤 4.3을 다시 실행한다.

### 4.4 데모 집계

명령:

```sh
"$PY" -B deploy/endpoint_check.py --base "http://127.0.0.1:${DEMO_PORT}" --surface demo --json
```

기대 출력: JSON 한 줄에 `"summary":{"passed":11,"failed":0}`가 있다. 종료 코드 0.

실패 시 조치: `summary.failed`가 0이 아니면 4.3의 실패 조치를 따른다.

### 4.5 같은 시드 두 번

S1, seed 42를 두 번 호출해 감사 루트를 비교한다. 이 시나리오 확인은 이 한 건이다.

명령:

```sh
"$PY" -B -c 'import httpx
base = "http://127.0.0.1:19022"
roots = []
with httpx.Client(base_url=base, trust_env=False, timeout=10) as client:
    for index in (1, 2):
        response = client.post("/demo/run", json={"scenario": "S1", "seed": 42}, headers={"X-Demo-Read-Only": "1"})
        body = response.json()
        roots.append(body.get("audit_root"))
        print("run=%s status=%s audit_root=%s summary=%s" % (index, response.status_code, body.get("audit_root"), body.get("summary")))
print("equal=%s" % (roots[0] == roots[1] and roots[0] is not None))'
```

기대 출력: 두 줄의 `status=200`과 같은 `audit_root=sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996`. 마지막 줄 `equal=True`. 종료 코드 0.

실패 시 조치: 3.4가 데모 표면인지 확인하고 4.5를 한 번 더 실행한다. 두 감사 루트가 다르면 배포를 멈추고 공식 S1 핀을 대조한다.

## 5. 스모크

명령:

```sh
TMPDIR="$RUN_DIR/tmp" "$PY" -B deploy/smoke_local.py
```

`deploy/smoke_local.py`는 `127.0.0.1`에서 빈 포트 두 개를 골라 MCP 프로세스와 데모 프로세스를 차례로 띄우고 각 프로세스를 스스로 종료한다. `BUILDER_PORT`는 읽지 않는다.

기대 출력: 종료 코드 0. 줄 순서는 아래와 같다.

```text
PASS healthz=200 mcp_without_bearer=401 oversized_body=413 unknown_path=404 demo_run=404
S1 body_sha256=f9b78320636c1841bf7ec9813f4af0843df48079898400684e53128bcebe6af5 audit_root=sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996
S2 body_sha256=db8a34a576e90072014cd5cef34befc3d5d8334976b780fd533404d9fadd1a82 audit_root=sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177
S3 body_sha256=e8000af114bd1749fe554482f22ae176139380b50d3341e12d5a21870df43c1f audit_root=sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0
PASS interleaved=S1,S2,S3,S1,S3,S2 bytes_equal state_snapshot=last_run
```

실패 시 조치: `FAIL`로 시작하면 그 문장의 경로와 상태를 고친 뒤 5를 다시 실행한다. 자식 PID가 남으면 그 PID만 종료한다.

## 6. 되돌림

### 6.1 로컬 프로세스

3.1과 3.4에서 기록한 셸 PID만 `TERM`으로 종료한다. `deploy/run_local.sh`의 `EXIT` 트랩이 자식과 임시 디렉터리를 정리한다.

명령:

```sh
kill -TERM "$MCP_SHELL_PID"
kill -TERM "$DEMO_SHELL_PID"
```

기대 출력: 두 셸의 `wait` 종료 코드는 143이다. 셸, 자식, 임시 디렉터리는 없다. 종료 직후 `SO_REUSEADDR` 없이 19021과 19022에 바인드하면 `Address already in use`가 남을 수 있다. 그 뒤에는 두 포트의 `startup_check.py`가 `OK port`와 종료 코드 0을 낸다.

실패 시 조치: 남은 자식 PID만 `TERM`으로 종료한다. 다른 프로세스는 종료하지 않는다.

### 6.2 배포 산출물

이 항목은 실행하지 않는다. 1.7의 11–13행은 푸시 문자열만 출력하므로 원격 이미지가 생기지 않는다. 지울 원격 태그가 없다. 컨테이너를 `docker run --rm`으로 띄운 경우에는 그 컨테이너를 멈추면 컨테이너가 삭제된다. 이 점검에서는 `docker`를 호출하지 않는다.

기대 출력: 이 항목에는 실행 출력이 없다.

실패 시 조치: 원격에 올린 이미지가 있으면 그 태그의 삭제는 레지스트리 담당 절차로 하고, 이 저장소의 `deploy.sh`를 푸시 명령으로 바꾸지 않는다.
