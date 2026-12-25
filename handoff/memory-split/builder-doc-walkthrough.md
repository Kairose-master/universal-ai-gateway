# 빌더 문서 절차 실행 기록

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `969ac2fbe23dbc3e8be3b6b38842aa622bfca865`였다. 작업 사본 `/workspace/kakao-gateway/wt-q567`의 브랜치 `q567-builder-doc-walkthrough`는 그 커밋에서 만들었다. 그 커밋은 `c14071c`의 자손이다. 동결일은 2026-12-09이다. 속성 ID는 (속성 ID 없음)이다. 세 문서와 제품 코드는 고치지 않았다.

실행은 저장소 루트에서 했다. 리스너와 `--base`는 `127.0.0.1:8772`이다. 토큰 표는 `deploy.local_support.write_token_table`이 만든 합성 파일이고 모드가 `0600`이다. 표의 값은 기록하지 않았다. HTTP는 루프백만 사용하고 클라이언트는 환경 프록시를 쓰지 않았다. 외부 망으로 이미지를 받지 않았다. `docker` 실행 파일은 없다.

이 환경에는 `python`이라는 명령이 없다. `env -i`가 PATH를 지우면 기본 검색 경로에도 `python`이 없다. 문서가 적은 `python` 그대로의 종료 코드는 127이다. 이어서 같은 절차를 게이트웨이 의존성이 설치된 `/home/box/gate-venv-t/bin/python`으로 실행했다. `PYTHON=python`인 로컬 실행은 그 디렉터리를 PATH 앞에 두었다.

띄운 PID만 종료했다. `pkill`은 쓰지 않았다. 종료한 PID는 `1714415`(자식 `1714425`), `1714616`(자식 `1714626`), `1714771`, `1714845`이다. 종료 뒤 그 PID는 남아 있지 않고 `127.0.0.1:8772` 연결은 거부되었다(errno 111). 합성 토큰 파일은 지웠다. `/workspace/kakao-gateway-secrets`는 읽지 않았다.

## docs/builder.md

### 환경변수 점검

문서 명령과 기대는 `docs/builder.md:47-61`이다.

| 실행 | 명령 | 종료 코드 | 관찰 | 기대 |
| --- | --- | --- | --- | --- |
| 문서 그대로, 필수 값 있음 | `env -i DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN=/tmp/builder-token-table.json python -B deploy/env_check.py` | 127 | stderr `env: ‘python’: No such file or directory`. stdout 0바이트 | 출력 없이 0. 이번 결과는 다르다 |
| 설치 인터프리터, 필수 값 있음 | `env -i DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN=/tmp/builder-token-table.json /home/box/gate-venv-t/bin/python -B deploy/env_check.py` | 0 | stdout 0바이트, stderr 0바이트. 토큰 경로는 합성 표 | 출력 없이 0. 같다 |
| 문서 그대로, 환경 비움 | `env -i python -B deploy/env_check.py` | 127 | stderr는 위와 같은 `python` 없음 | 1, stderr에 `DEMO_MODE`와 `GATEWAY_CONNECTION_TOKEN`. 이번 결과는 다르다 |
| 설치 인터프리터, 환경 비움 | `env -i /home/box/gate-venv-t/bin/python -B deploy/env_check.py` | 1 | stderr 두 줄 `DEMO_MODE`, `GATEWAY_CONNECTION_TOKEN`. stdout 0바이트 | 같다 |

### 기동 조건 점검

문서 명령과 기대는 `docs/builder.md:67-84`이다.

| 실행 | 명령 | 종료 코드 | 관찰 | 기대 |
| --- | --- | --- | --- | --- |
| 문서 그대로 | `env -i BUILDER_PORT=18765 python -B deploy/startup_check.py` | 127 | `python` 없음 | 0과 OK 네 줄. 이번 결과는 다르다 |
| 설치 인터프리터 | `env -i BUILDER_PORT=18765 /home/box/gate-venv-t/bin/python -B deploy/startup_check.py` | 0 | stdout `OK python`, `OK imports`, `OK data_directory`, `OK port`. stderr 0바이트 | 같다 |
| 문서가 보인 실패 출력 | `env -i BUILDER_PORT=65536 /home/box/gate-venv-t/bin/python -B deploy/startup_check.py` | 1 | `OK python`, `OK imports`, `OK data_directory`, `FAIL port: BUILDER_PORT must be an integer between 1 and 65535` | 같다 |
| 이번 리스너 포트 | `env -i BUILDER_PORT=8772 /home/box/gate-venv-t/bin/python -B deploy/startup_check.py` | 0 | OK 네 줄. 문서 예시 포트는 18765이다 | 통과 출력과 같다 |

### 로컬 실행

문서 명령은 `docs/builder.md:91-105`이다. 리스너 포트는 8772로 두었다. 문서의 데모 예시는 `BUILDER_PORT=8766`이다.

| 단계 | 명령 | 결과 | 기대 |
| --- | --- | --- | --- |
| MCP | `BUILDER_PORT=8772 PYTHON=python ./deploy/run_local.sh` | 셸 PID `1714415`, 자식 `1714425`. `GET /healthz` 200, 본문 `{"ok":true,"mode":"demo-fixed"}`. 자식 환경의 토큰 파일 모드 `0600`. 로그에 `Uvicorn running on http://127.0.0.1:8772`. 자식과 셸을 SIGTERM으로 끝냈다. 로그에 `Finished server process [1714425]` | 기본 MCP 프로세스가 돈다. 기동 응답은 문서 7행과 같다. 예시 포트 8765와 이번 포트는 다르다 |
| 데모 | `BUILDER_SURFACE=demo BUILDER_PORT=8772 PYTHON=python ./deploy/run_local.sh` | 셸 PID `1714616`, 자식 `1714626`. healthz 200, 같은 본문. 토큰 모드 `0600`. SIGTERM 후 프로세스 종료 | 별도 데모 프로세스가 돈다. 문서 예시 포트 8766과 이번 포트는 다르다 |
| 스모크 | `/home/box/gate-venv-t/bin/python deploy/smoke_local.py` | 종료 코드 0, stderr 0바이트. stdout은 아래 네 줄 | 문서가 적은 상태, 바이트 동일, `pass`, `EXPECTED_V3`는 성립한다. 스크립트는 그 밖에 HEAD와 데모 점검 11건, 교차 순서를 더 검사한다 |

```text
PASS healthz=200 mcp_without_bearer=401 oversized_body=413 unknown_path=404 demo_run=404
S1 body_sha256=b6a6df07e8fdb677270f90c350f85ce41490b09e4bbb71d87e5daffd337a59f5 audit_root=sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996
S2 body_sha256=88bac9d0e62f4cc75c17c241fc9edacf602b73f3fa5d8685bbfc05738c9821f2 audit_root=sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177
S3 body_sha256=e4fa59f5d11922ed401e08f9dd23929f329ef5e378024c25b5309392fa096390 audit_root=sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0
PASS interleaved=S1,S2,S3,S1,S3,S2 bytes_equal state_snapshot=last_run
```

세 감사 루트는 `gateway/scripts/endpoint_watch.py:26-28`의 `EXPECTED_V3`와 같다. 스모크는 임시 포트를 직접 고르고 합성 토큰 표를 만든 뒤 자신의 프로세스를 종료한다.

### 컨테이너

| 단계 | 문서 | 실행한 명령 | 종료 코드 | 기대 |
| --- | --- | --- | --- | --- |
| 이미지 빌드 | `docs/builder.md:111-113` | `docker build -f deploy/Dockerfile -t kakao-gateway-builder:local .` | 127 | 로컬 태그 이미지를 만든다. 이번 결과는 `docker: command not found`. 기대를 충족하지 못했다 |
| MCP 컨테이너 | `docs/builder.md:117-122` | `TOKEN_TABLE`은 합성 표. `docker run --rm -p 127.0.0.1:8772:8765`와 문서의 마운트, `GATEWAY_CONNECTION_TOKEN=/run/gateway-tokens.json` | 127 | 문서 호스트 포트는 8765. 컨테이너는 뜨지 않았다 |
| 데모 컨테이너 | `docs/builder.md:126-132` | 위와 같고 `-p 127.0.0.1:8772:8765`, `-e BUILDER_SURFACE=demo` | 127 | 문서 호스트 포트는 8766, 컨테이너 포트는 8765. 컨테이너는 뜨지 않았다 |
| 배포 스크립트 | `docs/builder.md:136` | `./deploy/deploy.sh registry.invalid` | 0 | DRY RUN 세 줄. 같다 |
| 문서 표기 그대로 | `docs/builder.md:136` | `./deploy/deploy.sh 'REGISTRY[/NAMESPACE]'` | 2 | stdout `DRY RUN: usage: deploy/deploy.sh REGISTRY[/NAMESPACE]` |

`registry.invalid`의 stdout:

```text
DRY RUN: docker build -f deploy/Dockerfile -t kakao-gateway-builder:local .
DRY RUN: docker tag kakao-gateway-builder:local registry.invalid/kakao-gateway-builder:local
DRY RUN: docker push registry.invalid/kakao-gateway-builder:local
```

이 스크립트는 docker를 호출하지 않는다.

### 12/4 확인 항목

`docs/builder.md:140-147`의 여섯 행은 로컬 명령이 없다. 외부 가이드를 조회하지 않았다. `docs/builder.md:172`는 이 표의 빌더 사양이 확인 대기라고 적는다.

| 항목 | 이번 실행 |
| --- | --- |
| 엔드포인트 형식 | 명령 없음. 로컬에서 확인한 표면은 MCP Streamable HTTP와 데모 REST이다 |
| 배포 경로 | 명령 없음. 이미지 빌드는 `docker`가 없어 하지 못했다. 소스에서 `python -m deploy.builder_app`은 기동했다 |
| 인증과 접근 정보 | 명령 없음. 로컬 MCP는 Bearer 없는 `POST /mcp`가 401이다. 심사위원 전달 방식은 확인하지 않았다 |
| MCP 이름과 도구 메타데이터 | 명령 없음. 서버명 기본값은 코드의 `kakao-gateway`이다. annotations 필수 여부는 외부 가이드 확인이 남아 있다 |
| 요청 제한과 세션 | 명령 없음. 스모크가 65537바이트 본문 413을 통과했다. 세션 가능 여부의 외부 확인은 하지 않았다 |
| 제출 뒤 운영 | 명령 없음. 12/21 유지와 재배포 범위는 확인하지 않았다 |

### 배포 유형별 사용

`docs/builder.md:151-155`는 추가 명령이 없다.

| 유형 | 문서가 가리키는 것 | 이번 실행 |
| --- | --- | --- |
| A | MCP `/mcp`, 별도 데모 `POST /demo/run` | 위 로컬 프로세스와 점검으로 그 경로의 상태 코드를 보았다 |
| B | 외부 게이트웨이 연결과 12/21 가동 | 로컬 명령 없음. 외부 망을 쓰지 않았다 |
| C | 빌더 도구로 축소 이식, 고정 자료는 별도 데모 | 로컬 명령 없음 |

### 실제 배포에 필요한 사용자 확인

`docs/builder.md:159-162`의 네 항목은 로컬 명령이 없다. 빌더 계정과 배포 권한, 심사위원 접근 정보 제출 방식, 도메인과 HTTPS 관리 주체, 연결 토큰 발급 주체는 확인하지 않았다.

### 배포 당일 점검

`docs/builder.md:166-168`은 절차서 링크와 `python deploy/endpoint_check.py --base http://127.0.0.1:8765 --surface mcp`, 데모는 `--surface demo`를 적는다. 링크 대상 `docs/builder-endpoint-runbook.md`는 있다. 점검은 아래 절차서 절의 기동 중 실행과 같다. MCP와 데모 모두 종료 코드 0, `ok` 참, 11건 모두 참이다. `--base` 포트는 8772이다.

### 제한 사항

`docs/builder.md:172-174`는 명령이 없다. 174행은 `docs/deploy.md`에 링크를 추가한다고 적는다. 저장소 루트 `docs/deploy.md`는 없다. `gateway/docs/deploy.md`는 있다. 이번 작업은 문서를 고치지 않아 링크를 넣지 않았다.

## docs/builder-endpoint-runbook.md

### 배포 당일 실행

1. `docs/builder-endpoint-runbook.md:7`은 같은 리비전의 저장소 루트에서 httpx가 있는 Python으로 실행한다고 적고, `deploy/Dockerfile` 복사 목록에 점검 스크립트가 빠져 있다고 적는다. 실행 위치와 인터프리터는 그 문장대로다. 복사 목록 문장은 아래 표의 어긋남이다. `deploy/Dockerfile:27`은 `deploy/endpoint_check.py`를 복사한다.
2. `docs/builder-endpoint-runbook.md:8`의 표면과 주소. MCP 한 번, 데모 한 번. 리스너는 `127.0.0.1:8772`, `GATEWAY_MCP_HTTP_HOST=127.0.0.1`. 문서 예시 포트는 8765이다.
3. `docs/builder-endpoint-runbook.md:9-16`. 표면별 명령과 `rc=$?; printf 'exit=%s\n' "$rc"`.

리스너가 없을 때의 MCP:

`/home/box/gate-venv-t/bin/python deploy/endpoint_check.py --base http://127.0.0.1:8772 --surface mcp`

종료 코드 1, stderr 0바이트. `ok` 거짓, `surface` mcp, 11건 모두 `status` null, `length` null, `ok` 거짓. `printf` 출력은 `exit=1`. 문서 51행의 null 설명, 49행의 실패 출력과 같다. 성공 기대(종료 코드 0)와는 다르다. 이 상태는 실패 확인 순서 1의 포트 증상이다.

같은 명령을 리스너가 있을 때 다시 실행했다. 기동은 아래 로컬 실측과 같다. 종료 코드 0, stderr 0바이트, `printf`는 `exit=0`. `ok` 참, 11건 모두 참. 200이 3건, 401이 1건, 404가 6건, 400이 1건이다.

| 메서드와 경로 | 기대 | 상태 | 길이 | ok |
| --- | --- | --- | --- | --- |
| `GET /healthz` | 200 | 200 | 31 | 참 |
| `HEAD /healthz` | 200 | 200 | 0 | 참 |
| `GET /health` | 200 | 200 | 11 | 참 |
| `POST /mcp` | 401 | 401 | 85 | 참 |
| `POST /demo/run` | 404 | 404 | 21 | 참 |
| `GET /demo/state` | 404 | 404 | 21 | 참 |
| `GET /demo/health` | 404 | 404 | 21 | 참 |
| `GET /demo/approval` | 404 | 404 | 21 | 참 |
| `GET /admin` | 404 | 404 | 21 | 참 |
| `GET /docs` | 404 | 404 | 21 | 참 |
| `GET /healthz` 목록 밖 Host | 400 | 400 | 24 | 참 |

데모를 리스너 없이 실행한 명령은 `--surface demo`만 다르다. 종료 코드 1, stderr 0바이트, 11건 모두 null. `printf`는 `exit=1`.

데모 리스너가 있을 때 같은 명령은 종료 코드 0, stderr 0바이트, `printf`는 `exit=0`. `ok` 참, 11건 모두 참. 200이 6건, 404가 4건, 400이 1건이다.

| 메서드와 경로 | 기대 | 상태 | 길이 | ok |
| --- | --- | --- | --- | --- |
| `GET /healthz` | 200 | 200 | 31 | 참 |
| `HEAD /healthz` | 200 | 200 | 0 | 참 |
| `POST /demo/run` | 200 | 200 | 11213 | 참 |
| `GET /demo/state` | 200 | 200 | 223 | 참 |
| `GET /demo/health` | 200 | 200 | 28 | 참 |
| `GET /demo/approval` | 200 | 200 | 2343 | 참 |
| `GET /health` | 404 | 404 | 21 | 참 |
| `POST /mcp` | 404 | 404 | 21 | 참 |
| `GET /admin` | 404 | 404 | 21 | 참 |
| `GET /docs` | 404 | 404 | 21 | 참 |
| `GET /healthz` 목록 밖 Host | 400 | 400 | 24 | 참 |

`ok`가 참인 행은 `deploy/endpoint_check.py`가 문서 32–41행의 본문, 헤더, 미디어 타입 조건을 만족한 것이다. 404 길이 21은 `{"error":"not_found"}`이다. 400 길이 24는 `{"error":"invalid_host"}`이다. healthz 길이 31은 `{"ok":true,"mode":"demo-fixed"}`이다.

옵션 표 `docs/builder-endpoint-runbook.md:18-22`:

| 옵션 | 명령 | 종료 코드 | 관찰 | 기대 |
| --- | --- | --- | --- | --- |
| `--surface` 기본 `mcp` | `--base http://127.0.0.1:8772`만 지정, 리스너 없음 | 1 | stderr 0바이트. `surface`는 `mcp`, 점검 11건 | 기본 표면은 mcp. 같다. 포트가 닫혀 종료 코드는 1 |
| `--base` 기본값 | 이번 실행은 `--base`를 항상 8772로 지정 | 해당 없음 | 코드 기본값은 `deploy/endpoint_check.py:10`의 `http://127.0.0.1:8765` | 문서 기본 포트 8765와 코드는 같다. 이번 `--base`는 8772 |
| `--help` | `deploy/endpoint_check.py --help` | 0 | stderr 0바이트. usage와 옵션 세 개 | 도움말 후 0. 같다 |
| `-h` | `deploy/endpoint_check.py -h` | 0 | `--help`와 같은 텍스트, stderr 0바이트 | 같다 |
| 잘못된 `--base` | `--base http://127.0.0.1:8772/extra` | 1 | stdout `{"ok": false, "error": "invalid_base"}`, stderr 0바이트 | 키와 값은 같다. 공백은 아래 표 |
| 포트 65536 | `--base http://127.0.0.1:65536` | 1 | 같은 `invalid_base` | 문서 21행의 포트 범위 거부와 같다 |
| 잘못된 `--surface` | `--surface other` | 1 | stdout `{"ok": false, "error": "invalid_arguments"}`, stderr 0바이트 | 키와 값은 같다. 공백은 아래 표 |

### 로컬 실측

`docs/builder-endpoint-runbook.md:53-60`을 포트 8772로 반복했다. 표면마다 `python -m deploy.builder_app`를 한 번 실행했다. 환경은 `DEMO_MODE=1`, `GATEWAY_SCENARIO=S1`, `GATEWAY_MCP_HTTP_HOST=127.0.0.1`, `GATEWAY_ALLOWED_HOSTS=127.0.0.1`, 합성 토큰 표, 표면별 SQLite이다. healthz 200을 본 뒤 해당 표면 점검을 한 번 실행했다. 요청은 루프백이다.

| 표면 | PID | `--base` | 출력 요약 | 종료 코드 | 문서 59–60행 |
| --- | --- | --- | --- | --- | --- |
| mcp | `1714771` | `http://127.0.0.1:8772` | `ok` 참, 11/11. 200 3건, 401 1건, 404 6건, 400 1건 | 0 | 건수와 종료 코드는 같다. 문서 측정 포트는 34233 |
| demo | `1714845` | `http://127.0.0.1:8772` | `ok` 참, 11/11. 200 6건, 404 4건, 400 1건 | 0 | 건수와 종료 코드는 같다. 문서 측정 포트는 48697 |

두 PID를 SIGTERM으로 종료했다. 데모 로그에도 기동 완료와 `Finished server process [1714845]`가 있다.

### 실패 확인 순서

`docs/builder-endpoint-runbook.md:64-71`.

| 순서 | 이번 실행 |
| --- | --- |
| 1. 포트 | 리스너가 없을 때 11건의 `status`가 null이고 종료 코드가 1이었다. 같은 포트에 빌더를 띄운 뒤 다시 실행해 종료 코드 0을 받았다. healthz 본문은 `{"ok":true,"mode":"demo-fixed"}`이다 |
| 2. Host | 성공 실행에서 기본 Host의 `GET /healthz`는 200, 목록 밖 Host는 400이고 그 행의 `ok`가 참이다. 본문 길이는 24이다. 실패 후의 재수정 루프는 타지 않았다 |
| 3. 토큰 표 | 리스너가 열렸다. `POST /mcp`는 401이고 그 행의 `ok`가 참이다. 토큰 값은 출력하지 않았다. 401이 404가 된 경우는 없었다 |
| 4. 정적 파일 | 데모 `GET /demo/approval`은 200, 길이 2343, `ok` 참이다. `GET /docs`는 두 표면 모두 404, `ok` 참이다 |

## deploy/BUILDER.md

| 단계 | 문서 | 실행 | 종료 코드 | 기대 |
| --- | --- | --- | --- | --- |
| 이미지 빌드 | `deploy/BUILDER.md:5-7` | `docs/builder.md`와 같은 `docker build` | 127 | `docker` 없음. 이미지를 만들지 못했다 |
| 이미지 차이 표 | `deploy/BUILDER.md:13-17` | 명령 없음. Dockerfile을 읽었다 | 해당 없음 | `deploy/Dockerfile` 진입점은 `python -m deploy.builder_app`, `EXPOSE 8765`. `gateway/Dockerfile:28-37` 타깃 `mcp`는 `python -m adapters.mcp_server --http`, `EXPOSE 8765`. `gateway/Dockerfile:39-42` 타깃 `demo-api`는 `python -m gateway.start_http`, `EXPOSE 8000`. 표와 같다 |
| 노출 경로 | `deploy/BUILDER.md:25-33` | 위 endpoint_check 두 표면 | 0 | 상태와 404 본문 조건은 성공 JSON과 같다 |
| HEALTHCHECK | `deploy/BUILDER.md:35` | 명령 없음. `deploy/Dockerfile:33-34` | 해당 없음 | 간격 30s, 타임아웃 3s, start-period 30s, retries 3, URL `http://127.0.0.1:8765/healthz`의 GET. 문서와 같다 |
| 배포 직후 점검 | `deploy/BUILDER.md:37` | 위 MCP·데모 endpoint_check | 0 | `ok` 참. `--base` 포트는 8772 |
| 인증 | `deploy/BUILDER.md:41-43` | MCP `POST /mcp` 401 행 | 0 | Bearer 없는 요청이 401. 토큰 값은 출력하지 않았다. 이미지에 토큰 표를 넣지 못한 것은 docker 빌드를 하지 않아서이다 |
| 환경 변수 표 | `deploy/BUILDER.md:49-69` | 기동에 사용한 값은 표의 허용 값이다. 이미지 전용 값 `0.0.0.0`과 `/tmp/gateway.sqlite3`은 컨테이너를 띄우지 않아 관찰하지 못했다 | 해당 없음 | 로컬 바인드는 `127.0.0.1`이다 |
| 재현과 시험 | `deploy/BUILDER.md:73-77` | 위 `python deploy/smoke_local.py` | 0 | 교차 순서 줄과 세 감사 루트가 있다 |
| 이름 있는 시험 | `deploy/BUILDER.md:77` | `/home/box/gate-venv-t/bin/python -m pytest deploy/tests/test_builder_app.py::test_fixed_demo_interleaved_replays deploy/tests/test_builder_app.py::test_demo_state_reads_do_not_change_runs deploy/tests/test_builder_app.py::test_mcp_sessions_repeat_tool_results -q -n 4` | 0 | `3 passed in 2.42s` |

의존성 문장 `deploy/BUILDER.md:21`은 `deploy/Dockerfile:20-21`의 `--no-deps`와 `pip check`와 같다. 이미지 빌드를 하지 않아 `pip check` 출력은 없다.

## 어긋난 값

| 항목 | 위치와 값 | 다른 위치와 값 |
| --- | --- | --- |
| 데모 포트 | `docs/builder.md:98` 로컬 데모 `BUILDER_PORT=8766`. `docs/builder.md:127` 호스트 포트 8766, 컨테이너 포트 8765 | `docs/builder-endpoint-runbook.md:14`와 `deploy/BUILDER.md:37`의 데모 점검 `--base`는 `http://127.0.0.1:8765` |
| `BUILDER_PORT` 변경 | `docs/builder.md:65`는 `BUILDER_PORT`로 포트를 바꿀 수 있다고 적고 `:98`은 8766을 넣는다 | `deploy/BUILDER.md:52`는 HEALTHCHECK가 8765를 보므로 이 값을 바꾸지 않는다고 적는다. `deploy/builder_app.py:179`는 `BUILDER_PORT`로 리슨한다. `deploy/Dockerfile:33-34`의 HEALTHCHECK URL은 8765로 고정이다 |
| 이미지 복사 목록 | `docs/builder-endpoint-runbook.md:7`은 점검 스크립트가 `deploy/Dockerfile` 복사 목록에 빠져 있다고 적는다 | `deploy/Dockerfile:27`의 COPY에 `deploy/endpoint_check.py`가 있다. `deploy/Dockerfile.dockerignore:15`는 `!deploy/endpoint_check.py`이다 |
| 스모크 점검 건수 | `docs/builder.md:101-102`는 MCP에서 healthz 200, Bearer 없는 `/mcp` 401, 65537바이트 413, 미등록 경로 404, `POST /demo/run` 404를 적는다. 데모는 공식 시나리오마다 seed 42를 세 번 받아 바이트, `pass`, `EXPECTED_V3`를 본다고 적는다 | `deploy/smoke_local.py:32-50`은 HEAD `/healthz`를 더 본다. `:54`는 데모 표면 점검 11건을 실행한다. `:73-86`은 `S1,S2,S3,S1,S3,S2` 교차와 상태 스냅샷, `POST /mcp` 404, `GET /health` 404를 더 본다. 이번 스모크 종료 코드는 0이다 |
| `docs/deploy.md` | `docs/builder.md:174`는 `docs/deploy.md`에 이 문서로 가는 링크를 추가한다고 적는다 | 그 경로는 없다. `gateway/docs/deploy.md`는 있다 |
| `PYTHON` | `docs/builder.md:20-33`과 `deploy/BUILDER.md:49-69`의 환경 변수 표에 `PYTHON`이 없다 | `deploy/env_check.py:37`은 `PYTHON`이 환경에 있고 공백이면 오류 이름에 넣는다. `deploy/run_local.sh:4`는 `PYTHON`을 인터프리터 이름으로 쓴다 |
| MCP 이미지 포트 변수 | `deploy/BUILDER.md:16`은 `gateway/Dockerfile` 타깃 `mcp`의 포트를 8765로 적는다. 환경 변수 이름은 없다 | `gateway/adapters/mcp_server.py:68`의 이름은 `GATEWAY_MCP_HTTP_PORT`이고 `:71`의 기본값은 8765이다. 빌더 프로세스는 `BUILDER_PORT`를 쓴다 |
| 데모 API 이미지 포트 변수 | `deploy/BUILDER.md:17`은 타깃 `demo-api`의 포트를 8000으로 적는다. 변수 이름은 없다 | `gateway/gateway/start_http.py:27-28`은 `GATEWAY_HOST` 기본 `0.0.0.0`, `GATEWAY_PORT` 기본 8000이다 |
| 데모 시간 제한 | `docs/builder.md:37`은 `/demo/run`에 FastAPI의 자체 시간 제한이 있다고 적고 초는 없다. `deploy/BUILDER.md:55`의 POST 상한은 30초이다 | `gateway/gateway/api.py:57`의 `REQUEST_TIMEOUT_SECONDS`는 5이다. 본문 상한 1024는 `api.py:56`과 두 문서가 같다 |
| 오류 JSON 바이트 | `docs/builder-endpoint-runbook.md:49`는 `{"ok":false,"error":"invalid_arguments"}`와 `{"ok":false,"error":"invalid_base"}`를 적는다 | `deploy/endpoint_check.py:18`과 `:142`의 `json.dumps`는 기본 구분자라 공백이 있다. 관찰값은 `{"ok": false, "error": "invalid_arguments"}`, `{"ok": false, "error": "invalid_base"}`이다. 성공 JSON은 `:148`의 `separators=(",", ":")`라 공백이 없다 |
| `deploy.sh` 인자 | `docs/builder.md:136`은 `./deploy/deploy.sh REGISTRY[/NAMESPACE]`라고 적는다 | `deploy/deploy.sh:4`의 정규식에 그 문자열은 맞지 않아 종료 코드 2이다. `registry.invalid`는 종료 코드 0과 DRY RUN 세 줄이다 |
| `GATEWAY_ALLOWED_HOSTS` 점검 | `docs/builder.md:29`는 이 변수의 형식과 거부를 적고 `:45`는 `env_check.py`가 선택 설정의 형식과 범위를 검사한다고 적는다 | `deploy/env_check.py:23-45`는 `GATEWAY_ALLOWED_HOSTS`를 읽지 않는다. 형식 거부는 `gateway/gateway/host_check.py:42-48`이 프로세스 기동 때 한다 |

절차서 59–60행의 11/11과 상태 건수는 `deploy/endpoint_check.py`의 두 표면 11행, 그리고 이번 8772 실행과 같다.
