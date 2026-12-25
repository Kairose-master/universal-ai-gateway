# 빌더 엔드포인트 최종 점검 기록 (q622)

동결(2026-12-09) 전 빌더 엔드포인트 점검의 마지막 로컬 기록이다. 파일 이름의 날짜는 동결 직전 기록이라는 뜻이다. (속성 ID 없음)

- 기준 커밋: integration/r21 `787101640f838e22980512fb78e5495552ef1650`. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 출력과 같고, feat/r21-multihost `7871016`과 같은 커밋이다.
- 실행일: 2026-12-04 (KST).
- 파이썬: `/home/box/gate-venv-t/bin/python` (Python 3.13.5). 이 환경의 `PATH`에는 `python`이 없다. 그래서 문서 명령의 `python`은 이 경로로 바꿔 실행했고, 바꾸지 않은 원문 실행 결과도 표에 따로 적었다.
- Docker: 이 환경에 `docker` 실행 파일이 없다.
- 모든 HTTP 연결은 루프백으로 보냈다. 시크릿 파일은 읽지 않았다. 토큰 표는 `deploy/run_local.sh`와 `deploy/smoke_local.py`가 임시 디렉터리에 만든 합성 표다.

## 1. 로컬 스모크

명령: `/home/box/gate-venv-t/bin/python deploy/smoke_local.py` (저장소 루트)

```text
PASS healthz=200 mcp_without_bearer=401 oversized_body=413 unknown_path=404 demo_run=404
S1 body_sha256=b6a6df07e8fdb677270f90c350f85ce41490b09e4bbb71d87e5daffd337a59f5 audit_root=sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996
S2 body_sha256=88bac9d0e62f4cc75c17c241fc9edacf602b73f3fa5d8685bbfc05738c9821f2 audit_root=sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177
S3 body_sha256=e4fa59f5d11922ed401e08f9dd23929f329ef5e378024c25b5309392fa096390 audit_root=sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0
PASS interleaved=S1,S2,S3,S1,S3,S2 bytes_equal state_snapshot=last_run
```

종료 코드 `0`. 소요 약 2.0초.

| 표면 | 결과 |
| --- | --- |
| MCP | `HEAD /healthz` 200 빈 본문, `/healthz` 200, Bearer 없는 `/mcp` 401, 65537바이트 본문 413, 미등록 경로 404, `POST /demo/run` 404 |
| 데모 | S1·S2·S3 seed 42 응답 바이트 동일, 감사 루트가 `gateway/scripts/endpoint_watch.py`의 `EXPECTED_V3`와 같다. `endpoint_check.py` 데모 점검 11건 통과, 교차 실행 `S1,S2,S3,S1,S3,S2` 바이트 동일, `/demo/state` 스냅샷이 직전 응답의 `state`와 같다. 데모 프로세스의 `POST /mcp`·`GET /health` 404(`deploy/smoke_local.py` 84–85행에서 검사하며 출력 줄은 따로 없다). |

감사 루트 세 값은 `EXPECTED_V3`(q94 공식 핀)와 같다. 핀은 바꾸지 않았다.

## 2. run_local.sh 두 프로세스에 대한 endpoint_check

```sh
BUILDER_PORT=18765 PYTHON=/home/box/gate-venv-t/bin/python ./deploy/run_local.sh &          # PID 2057625
BUILDER_SURFACE=demo BUILDER_PORT=18766 PYTHON=/home/box/gate-venv-t/bin/python ./deploy/run_local.sh &   # PID 2057626
```

두 포트의 `/healthz` 응답을 확인한 뒤 점검을 한 번씩 실행했다.

`python deploy/endpoint_check.py --base http://127.0.0.1:18765 --surface mcp` → `exit=0`

```json
{"ok":true,"surface":"mcp","checks":[{"method":"GET","path":"/healthz","expected_status":200,"status":200,"length":31,"ok":true},{"method":"HEAD","path":"/healthz","expected_status":200,"status":200,"length":0,"ok":true},{"method":"GET","path":"/health","expected_status":200,"status":200,"length":11,"ok":true},{"method":"POST","path":"/mcp","expected_status":401,"status":401,"length":85,"ok":true},{"method":"POST","path":"/demo/run","expected_status":404,"status":404,"length":21,"ok":true},{"method":"GET","path":"/demo/state","expected_status":404,"status":404,"length":21,"ok":true},{"method":"GET","path":"/demo/health","expected_status":404,"status":404,"length":21,"ok":true},{"method":"GET","path":"/demo/approval","expected_status":404,"status":404,"length":21,"ok":true},{"method":"GET","path":"/admin","expected_status":404,"status":404,"length":21,"ok":true},{"method":"GET","path":"/docs","expected_status":404,"status":404,"length":21,"ok":true},{"method":"GET","path":"/healthz","expected_status":400,"status":400,"length":24,"ok":true}]}
```

`python deploy/endpoint_check.py --base http://127.0.0.1:18766 --surface demo` → `exit=0`

```json
{"ok":true,"surface":"demo","checks":[{"method":"GET","path":"/healthz","expected_status":200,"status":200,"length":31,"ok":true},{"method":"HEAD","path":"/healthz","expected_status":200,"status":200,"length":0,"ok":true},{"method":"POST","path":"/demo/run","expected_status":200,"status":200,"length":11213,"ok":true},{"method":"GET","path":"/demo/state","expected_status":200,"status":200,"length":223,"ok":true},{"method":"GET","path":"/demo/health","expected_status":200,"status":200,"length":28,"ok":true},{"method":"GET","path":"/demo/approval","expected_status":200,"status":200,"length":2343,"ok":true},{"method":"GET","path":"/health","expected_status":404,"status":404,"length":21,"ok":true},{"method":"POST","path":"/mcp","expected_status":404,"status":404,"length":21,"ok":true},{"method":"GET","path":"/admin","expected_status":404,"status":404,"length":21,"ok":true},{"method":"GET","path":"/docs","expected_status":404,"status":404,"length":21,"ok":true},{"method":"GET","path":"/healthz","expected_status":400,"status":400,"length":24,"ok":true}]}
```

종료: `kill -TERM 2057625 2057626`. `run_local.sh`의 트랩이 자식 `deploy.builder_app`(PID 2057638, 2057641)을 종료하고 임시 디렉터리를 지웠다. `wait` 결과는 두 PID 모두 `143`(TERM 트랩의 `exit 143`)이다. 종료 뒤 18765·18766에 리스너가 없고 `deploy.builder_app` 프로세스도 남지 않았다. pkill은 쓰지 않았다.

## 3. 문서 명령 대조

판정 기호: 일치 = 문서 기대값과 실제 출력이 같다. 어긋남 = 다르다(고치지 않았다). 환경 = 이 환경의 차이로 원문 그대로는 실행되지 않는다. CI = CI Builder container smoke 확인 대상.

| # | 출처 | 명령 | 문서 기대값 | 실제 출력 | 판정 |
| --- | --- | --- | --- | --- | --- |
| 1 | builder.md 환경변수 점검 | `env -i DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN=/tmp/builder-token-table.json python -B deploy/env_check.py` (원문) | 출력 없음, `0` | 표준 오류 `env: ‘python’: No such file or directory`, `127` | 환경 |
| 2 | 같은 곳 | 1번에서 `python`을 venv 경로로 바꿈 | 출력 없음, `0` | 출력 없음, `0` | 일치 |
| 3 | builder.md 환경변수 점검 | `env -i python -B deploy/env_check.py` (원문) | 표준 오류 `DEMO_MODE`, `GATEWAY_CONNECTION_TOKEN`, `1` | `env: ‘python’: No such file or directory`, `127` | 환경 |
| 4 | 같은 곳 | 3번에서 `python`을 venv 경로로 바꿈 | 위와 같음 | 표준 출력 없음, 표준 오류 `DEMO_MODE` / `GATEWAY_CONNECTION_TOKEN` 두 줄, `1` | 일치 |
| 5 | builder.md 기동 조건 점검 | `env -i BUILDER_PORT=18765 python -B deploy/startup_check.py` (원문) | `OK python`·`OK imports`·`OK data_directory`·`OK port`, `0` | `env: ‘python’: No such file or directory`, `127` | 환경 |
| 6 | 같은 곳 | 5번에서 `python`을 venv 경로로 바꿈. 2단계 직후 실행 | 위와 같음 | `OK python`·`OK imports`·`OK data_directory`·`FAIL port: 127.0.0.1:18765: Address already in use`, `1`. 이때 리스너는 없고 2단계 연결의 `TIME-WAIT` 소켓 2개가 18765에 남아 있었다. 같은 명령을 `BUILDER_PORT=18767`로 실행하면 4줄 모두 `OK`, `0` | 어긋남 |
| 7 | 같은 곳 | 6번을 18765의 `TIME-WAIT`가 사라진 뒤(06:19:57 KST) 재실행 | 위와 같음 | `OK python`·`OK imports`·`OK data_directory`·`OK port`, `0` | 일치 |
| 8 | builder.md 기동 조건 점검 | `env -i BUILDER_PORT=65536 python -B deploy/startup_check.py` (venv 경로) | 세 줄 `OK`와 `FAIL port: BUILDER_PORT must be an integer between 1 and 65535`, `1` | 같은 네 줄, `1` | 일치 |
| 9 | builder.md 로컬 실행 | `PYTHON=python ./deploy/run_local.sh` (원문) | 기본 MCP 프로세스가 8765에서 기동 | `./deploy/run_local.sh: line 26: python: command not found`, `127` | 환경 |
| 10 | 같은 곳 | `PYTHON=<venv> ./deploy/run_local.sh` (PID 2061554) | 8765에서 MCP 기동 | 8765에서 기동. 12번 점검 11/11 참. TERM 뒤 `wait` `143` | 일치 |
| 11 | 같은 곳 | `BUILDER_SURFACE=demo BUILDER_PORT=8766 PYTHON=<venv> ./deploy/run_local.sh` (PID 2061555) | 8766에서 데모 기동 | 8766에서 기동. 13번 점검 11/11 참. TERM 뒤 `wait` `143` | 일치 |
| 12 | builder.md 배포 당일 점검, runbook `mcp` 행, BUILDER.md | `python deploy/endpoint_check.py --base http://127.0.0.1:8765 --surface mcp` (10번 프로세스) | `ok: true`, `0`. runbook 표: 200 3건, 401 1건, 404 6건, 400 1건 | `ok: true`, 11/11 참. 200 3건(`/healthz` 길이 31, `HEAD` 0, `/health` 11), 401 1건(85바이트), 404 6건(각 21바이트), 400 1건(24바이트). `exit=0` | 일치 |
| 13 | runbook `demo` 행(호스트), BUILDER.md | `python deploy/endpoint_check.py --base http://127.0.0.1:8766 --surface demo` (11번 프로세스) | `ok: true`, `0`. runbook 표: 200 6건, 404 4건, 400 1건 | `ok: true`, 11/11 참. 200 6건(`/demo/run` 11213바이트, `/demo/state` 223, `/demo/health` 28, `/demo/approval` 2343), 404 4건, 400 1건. `exit=0` | 일치 |
| 14 | runbook 옵션 표 `--base` 기본값 | `python deploy/endpoint_check.py --surface mcp` (10번 프로세스) | 기본 `http://127.0.0.1:8765` 사용 | `exit=0` | 일치 |
| 15 | runbook 로컬 실측 표 | 2단계 실행(18765·18766)의 집계 | mcp 11/11, 200 3·401 1·404 6·400 1, `0` / demo 11/11, 200 6·404 4·400 1, `0` | 2단계 JSON의 집계가 같다. 두 종료 코드 `0` | 일치 |
| 16 | runbook 옵션 표 `-h`, `--help` | `python deploy/endpoint_check.py -h`, `--help` | 도움말 출력 후 종료, `0` | `usage: endpoint_check.py [-h] [--base BASE] [--surface {mcp,demo}]`와 설명 한 줄, 옵션 목록. 두 명령 모두 `0` | 일치 |
| 17 | runbook 종료 코드 표(인자 오류) | `python deploy/endpoint_check.py --surface bogus` | `{"ok": false, "error": "invalid_arguments"}`, `1` | `{"ok": false, "error": "invalid_arguments"}`, `1` | 일치 |
| 18 | runbook `--base` 행(사용자 정보) | `--base http://user@127.0.0.1:8765` | `invalid_base`, `1` | `{"ok": false, "error": "invalid_base"}`, `1` | 일치 |
| 19 | runbook `--base` 행(루트 이외 경로) | `--base http://127.0.0.1:8765/mcp` | `invalid_base`, `1` | `{"ok": false, "error": "invalid_base"}`, `1` | 일치 |
| 20 | runbook `--base` 행(쿼리) | `--base 'http://127.0.0.1:8765/?a=1'` | `invalid_base`, `1` | `{"ok": false, "error": "invalid_base"}`, `1` | 일치 |
| 21 | runbook `--base` 행(프래그먼트) | `--base 'http://127.0.0.1:8765/#f'` | `invalid_base`, `1` | `{"ok": false, "error": "invalid_base"}`, `1` | 일치 |
| 22 | runbook `--base` 행(포트 범위) | `--base http://127.0.0.1:65536`, `--base http://127.0.0.1:0` | `invalid_base`, `1` | 두 명령 모두 `{"ok": false, "error": "invalid_base"}`, `1` | 일치 |
| 23 | runbook `--base` 행(HTTP·HTTPS만) | `--base ftp://127.0.0.1:8765` | `invalid_base`, `1` | `{"ok": false, "error": "invalid_base"}`, `1` | 일치 |
| 24 | runbook 종료 코드·`checks` 설명(요청 예외) | `--base http://127.0.0.1:1 --surface mcp` (리스너 없음) | `ok: false`, 예외 행의 `status`·`length`가 `null`, `1` | `ok: false`, 11행 모두 `status: null`, `length: null`, `ok: false`. `1` | 일치 |
| 25 | builder.md 로컬 실행, BUILDER.md 재현성 | `python deploy/smoke_local.py` | 1단계 설명 항목 통과 | 1단계 출력, `0` | 일치 |
| 26 | BUILDER.md 재현성 시험 | `python -m pytest deploy/tests/test_builder_app.py::test_fixed_demo_interleaved_replays ::test_demo_state_reads_do_not_change_runs ::test_mcp_sessions_repeat_tool_results -q -n 4` | 통과 | `3 passed in 1.45s` | 일치 |
| 27 | builder.md 컨테이너 | `./deploy/deploy.sh registry.example.com/team` | `DRY RUN:` 줄로 빌드·태그·푸시 명령 출력 | `DRY RUN: docker build -f deploy/Dockerfile -t kakao-gateway-builder:local .` / `DRY RUN: docker tag kakao-gateway-builder:local registry.example.com/team/kakao-gateway-builder:local` / `DRY RUN: docker push registry.example.com/team/kakao-gateway-builder:local`, `0`. 스크립트는 `echo`만 한다. | 일치 |
| 28 | builder.md `REGISTRY[/NAMESPACE]` 사용법 | `./deploy/deploy.sh` (인자 없음) | 사용법 표기 | `DRY RUN: usage: deploy/deploy.sh REGISTRY[/NAMESPACE]`, `2` | 일치 |
| 29 | runbook 1번 절차 | `sed -n 27p deploy/Dockerfile` | 27행 COPY가 `deploy/endpoint_check.py`를 `/app/deploy/`로 복사 | `COPY deploy/__init__.py deploy/builder_app.py deploy/mcp_alias.py deploy/endpoint_check.py deploy/` 6행 `WORKDIR /app`이므로 대상은 `/app/deploy/`다. | 일치(정적) |
| 30 | BUILDER.md 노출 경로 | `grep -n HEALTHCHECK -A1 deploy/Dockerfile` | `--interval=30s --timeout=3s --start-period=30s --retries=3`, `http://127.0.0.1:8765/healthz` GET | 33–34행 같은 옵션, `urlopen('http://127.0.0.1:8765/healthz', timeout=2)` | 일치(정적) |
| 31 | runbook 머리말 | `git merge-base --is-ancestor 89f9662 HEAD` | 기준이 `89f9662` 이후 | 조상이다 | 일치 |
| 32 | runbook 로컬 실측 | `git merge-base --is-ancestor a7c24fa4e024c438f91a59334acb2e8505cf83e5 HEAD` | 실측 기준이 현재 기준의 조상 | 조상이다 | 일치 |
| 33 | builder.md 컨테이너, BUILDER.md | `docker build -f deploy/Dockerfile -t kakao-gateway-builder:local .` | 이미지 빌드 | 실행하지 않았다(`docker` 없음) | CI Builder container smoke 확인 대상 |
| 34 | builder.md 컨테이너 | `docker run --rm -p 127.0.0.1:8765:8765 --mount ... -e GATEWAY_CONNECTION_TOKEN=/run/gateway-tokens.json kakao-gateway-builder:local` | MCP 컨테이너 기동 | 실행하지 않았다(`docker` 없음) | CI Builder container smoke 확인 대상 |
| 35 | builder.md 컨테이너 | `docker run --rm -p 127.0.0.1:8766:8765 ... -e BUILDER_SURFACE=demo kakao-gateway-builder:local` | 데모 컨테이너 기동 | 실행하지 않았다(`docker` 없음) | CI Builder container smoke 확인 대상 |
| 36 | runbook `demo` 행(컨테이너 안) | `docker exec <데모 컨테이너> python deploy/endpoint_check.py --base http://127.0.0.1:8765 --surface demo` | `ok: true`, `0` | 실행하지 않았다(`docker` 없음) | CI Builder container smoke 확인 대상 |
| 37 | builder.md 컨테이너 마지막 문단 | GitHub Actions 컨테이너 스모크(`/healthz` 200, Bearer 없는 `/mcp` 401, `POST /demo/run` 404) | 통과 | 로컬에서 실행할 수 없다 | CI Builder container smoke 확인 대상 |

## 4. 어긋난 곳 (고치지 않음)

| # | 위치 | 내용 |
| --- | --- | --- |
| 1, 3, 5, 9 | `docs/builder.md` 환경변수 점검·기동 조건 점검·로컬 실행 | 예시 명령이 `python`을 쓴다. 이 환경에는 `PATH`에 `python`이 없어 원문은 `127`로 끝난다. 문서는 "게이트웨이 의존성이 설치된 파이썬"으로 실행하라고 적고 있으므로 실행 파일을 바꾼 결과(2, 4, 7, 10)는 일치한다. `env -i`는 `PATH`를 비우므로 `python`이 `/bin`·`/usr/bin`에 없으면 가상환경을 활성화해도 원문 명령은 실패한다. |
| 6 | `docs/builder.md` 기동 조건 점검, `deploy/startup_check.py` | 같은 포트를 방금 쓴 서버가 종료된 뒤 약 60초 동안 `TIME-WAIT` 소켓이 남으면 `OK port` 대신 `FAIL port: ...: Address already in use`와 종료 코드 `1`이 나온다. 리스너가 없는데도 실패한다. 문서는 이 경우를 적지 않았다. `startup_check.py` 53–55행의 탐색 소켓은 `SO_REUSEADDR` 없이 bind한다. uvicorn은 같은 상황에서 기동했다(10번 재기동은 다른 포트였으므로 18765 재기동은 확인하지 않았다). |

## 5. 정리 상태

- 직접 띄운 PID 2057625, 2057626, 2061554, 2061555만 `kill -TERM`으로 종료했다. 자식 프로세스는 `run_local.sh` 트랩이 회수했다. 종료 뒤 `deploy.builder_app` 프로세스와 8765·8766·18765·18766 리스너가 없다.
- 이 기록 외에 저장소 파일은 바꾸지 않았다.
