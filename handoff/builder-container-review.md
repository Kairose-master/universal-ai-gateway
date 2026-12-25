# 빌더 컨테이너 구성 점검

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `c81927ba7988d412880feb91f3fd87dd69fa599f`였다. 작업 사본은 `/workspace/kakao-gateway/wt-q694`, 브랜치는 `q694-builder-container-review`, 기준 `integration/r21`은 `a3620f2b4853bf1e0577512307dc5e5597335ebc`이다. `f10a873`은 이 커밋의 조상이다. 동결일은 2026-12-09이다. 실행일은 2026-12-04이다. 속성 ID는 (속성 ID 없음)이다.

보고서를 쓸 때 같은 `wt-r21` 명령은 `2fc72c85cc2cbc436a8fd7877a129c41ecf1c38e`를 반환했다. 그 커밋과 작업 사본의 `deploy/` , `.github/workflows/deploy-smoke.yml` 차이는 없다.

`/workspace/kakao-gateway-secrets`는 읽지 않았다. 코드와 워크플로는 고치지 않았다.

## 빌드 도구

| 항목 | 문서·파일의 값 | 실제 확인 결과 | 판정 |
| --- | --- | --- | --- |
| docker | 워크플로 `deploy-smoke.yml`은 `docker build -f deploy/Dockerfile -t kakao-gateway-builder:local .`를 실행한다. | `command -v docker`는 출력 없이 종료 코드 127이다. `docker info`도 종료 코드 127이다. | 확인 불가 |
| podman | 문서에 대체 빌더 이름은 없다. | `command -v podman`은 출력 없이 종료 코드가 0이 아니다. | 확인 불가 |
| buildah | 문서에 대체 빌더 이름은 없다. | `command -v buildah`은 출력 없이 종료 코드가 0이 아니다. | 확인 불가 |
| nerdctl | 문서에 대체 빌더 이름은 없다. | `command -v nerdctl`은 출력 없이 종료 코드가 0이 아니다. | 확인 불가 |

이미지 빌드와 `docker run`은 하지 않았다. HTTP 확인은 Dockerfile의 COPY가 만드는 디렉터리 `/tmp/q694-image/app`와, `requirements.lock`만 설치한 `/tmp/q694-venv`(CPython 3.12.16)로 했다. 프로세스는 `python -m deploy.builder_app`이고 환경 변수는 Dockerfile `ENV`와 같다. 띄운 PID `3553753`, `3556036`, `3556138`, `3561665`, `3561683`은 SIGTERM으로 종료했다.

## Dockerfile과 저장소

| 항목 | 문서·파일의 값 | 실제 확인 결과 | 판정 |
| --- | --- | --- | --- |
| 기준 이미지 | `deploy/Dockerfile:4` `FROM python:3.12-slim`. 1–3행 TODO는 다이제스트를 고정하지 않았다고 적는다. | 이미지 태그는 가져오지 못했다. 락 설치에 쓴 인터프리터는 CPython 3.12.16이다. | 확인 불가 |
| 작업 디렉터리 | `WORKDIR /app` (`deploy/Dockerfile:6`). `deploy/BUILDER.md`는 저장소 루트에서 빌드한다고 적는다. | 워크플로 빌드 명령의 컨텍스트는 `.`이다. 대용 디렉터리는 `/tmp/q694-image/app`이고 거기서 `python -m deploy.builder_app`이 기동했다. | 일치 |
| 기동 명령 | `CMD ["python", "-m", "deploy.builder_app"]` (`deploy/Dockerfile:35`). `BUILDER.md`와 `docs/builder.md`도 같은 모듈을 적는다. | `PYTHONPATH`를 이미지 배치 디렉터리로 둔 대용 프로세스의 모듈 기동이 됐다. mcp와 demo 모두 `/healthz` 200이다. | 일치 |
| 노출 포트 | `EXPOSE 8765`, `ENV BUILDER_PORT=8765` (`deploy/Dockerfile:9`, `:30`). HEALTHCHECK와 워크플로는 `8765`를 쓴다. | 포트 8765에 바인드해 mcp·demo를 각각 확인했다. `endpoint_check.py`는 표면마다 11건, 실패 0건, 종료 코드 0이다. | 일치 |
| 사용자 | `USER 10001:10001` (`deploy/Dockerfile:29`). 워크플로는 토큰 파일을 `sudo chown 10001:10001` 한다. | 컨테이너 UID는 실행하지 못했다. 대용 프로세스는 현재 사용자로 돌았다. | 확인 불가 |
| HEALTHCHECK | `--interval=30s --timeout=3s --start-period=30s --retries=3`, `python -c`로 `http://127.0.0.1:8765/healthz` (`deploy/Dockerfile:33-34`). `BUILDER.md:35`와 같다. | `docker inspect`의 health 상태는 없다. 같은 URL의 GET은 200, 본문 `{"ok":true,"mode":"demo-fixed"}` 31바이트, `content-type: application/json`, `content-length: 31`이다. | 부분 |
| 이미지 환경 변수 | `GATEWAY_MCP_HTTP_HOST=0.0.0.0`, `BUILDER_PORT=8765`, `DEMO_MODE=1`, `GATEWAY_SCENARIO=S1`, `GATEWAY_SQLITE_PATH=/tmp/gateway.sqlite3`, `PYTHONPATH=/app` (`deploy/Dockerfile:8-15`). | 대용 프로세스에 같은 값을 넣었다. SQLite 경로만 `/tmp/q694-run/p8765-mcp.sqlite3`와 `p8765-demo.sqlite3`로 두어 기존 `/tmp/gateway.sqlite3`를 건드리지 않았다. 기동은 성공했다. | 일치 |
| COPY `deploy/requirements.lock` | `COPY deploy/requirements.lock ./` (`deploy/Dockerfile:19`). dockerignore `!deploy/requirements.lock`. | 파일이 있다. 패턴매처 결과는 포함이다. 대용 디렉터리 `/app`에 해당하는 위치에 복사했다. | 일치 |
| COPY `gateway/gateway/` | `COPY gateway/gateway/ gateway/` (`deploy/Dockerfile:22`). dockerignore `!gateway/gateway/**`. | 디렉터리가 있다. 포함 파일 70개. 제외 0개. | 일치 |
| COPY `gateway/adapters/` | `COPY gateway/adapters/ adapters/` (`deploy/Dockerfile:23`). | 디렉터리가 있다. 포함 파일 7개. 제외 0개. | 일치 |
| COPY `gateway/fixtures/` | `COPY gateway/fixtures/ fixtures/` (`deploy/Dockerfile:24`). `gateway/gateway/enforce.py`의 `ROOT`는 패키지 부모의 부모라 이미지에서는 `/app/fixtures`를 본다. | 디렉터리가 있다. 포함 파일 33개. 제외 0개. `gateway.live.core_commit`과 공식 S1 응답이 핀과 같다. | 일치 |
| COPY `gateway/policies/` | `COPY gateway/policies/ policies/` (`deploy/Dockerfile:25`). | 디렉터리가 있다. 포함 파일 3개(`external_tools.schema.json`, `gateway.cedar`, `schema.cedarschema`). 제외 0개. | 일치 |
| COPY `deploy/*.py` | `deploy/__init__.py`, `builder_app.py`, `mcp_alias.py`, `endpoint_check.py`를 `deploy/`로 복사한다 (`deploy/Dockerfile:27`). | 네 파일이 있다. dockerignore에 `!deploy/endpoint_check.py`가 있다. 대용 디렉터리에서 `endpoint_check.py`가 종료 코드 0이다. | 일치 |
| pip 설치 | `python -m pip install --no-cache-dir --no-compile --no-deps -r requirements.lock` 다음 `pip check` (`deploy/Dockerfile:20-21`). 락 헤더는 해시 미고정을 TODO로 적는다. | `/tmp/q694-venv`(CPython 3.12.16)에 같은 플래그로 34개 배포판이 설치됐다. `pip check` 종료 코드 0, `No broken requirements found.` | 일치 |
| 코어 파일 해시 | 공식 감사 루트 핀은 `gateway/scripts/endpoint_watch.py`의 `EXPECTED_V3`이다. 이미지 배치가 `gateway.live.core_commit`을 바꾸면 서명이 어긋난다. | 이미지 배치에서 `gateway.live.core_commit()`은 `sha256:03a316fefdcab17fc5815ba39ae1fe76b5b64c6663bef2eb1bd566e294a69735`이다. 저장소 `gateway/`에 `live.py`와 같은 계산을 적용하면 파일 73개, 같은 해시이다. S1을 시드 42로 두 번 호출한 감사 루트는 서로 같고 `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996`이다. S2·S3 한 번씩도 `EXPECTED_V3`와 같다. | 일치 |

`github.com/moby/patternmatcher` v0.6.0의 `ignorefile.ReadAll`과 `MatchesUsingParentResults`로 `deploy/Dockerfile.dockerignore`를 저장소 루트에 적용했다. COPY 대상 파일 118개는 모두 포함이고 제외는 0개다.

## 락 패키지 임포트

`/tmp/q694-venv/bin/python -c "import <모듈>"` 결과다. 34개 모두 종료 코드 0이다.

| 항목 | 문서·파일의 값 | 실제 확인 결과 | 판정 |
| --- | --- | --- | --- |
| annotated-doc==0.0.7 | 락 11행 | `import annotated_doc` 성공 | 일치 |
| annotated-types==0.8.0 | 락 12행 | `import annotated_types` 성공 | 일치 |
| anyio==4.16.0 | 락 13행. 복사된 코드가 `anyio`를 임포트한다. | `import anyio` 성공 | 일치 |
| attrs==26.1.0 | 락 14행 | `import attrs` 성공 | 일치 |
| cedarpy==4.12.2 | 락 15행. `gateway/pyproject.toml` 직접 의존성. `cedar_runtime.py`가 임포트한다. | `import cedarpy` 성공. cp312 휠이 설치됐다. | 일치 |
| certifi==2026.11.20 | 락 16행. httpx 의존성. | `import certifi` 성공 | 일치 |
| cffi==2.1.1 | 락 17행. cryptography 의존성. | `import cffi` 성공 | 일치 |
| click==8.5.1 | 락 18행. uvicorn 의존성. | `import click` 성공 | 일치 |
| cryptography==50.0.2 | 락 19행. pyproject 직접 의존성. | `import cryptography` 성공 | 일치 |
| fastapi==0.165.0 | 락 20행. pyproject 직접 의존성. | `import fastapi` 성공 | 일치 |
| h11==0.16.0 | 락 21행. uvicorn 의존성. | `import h11` 성공 | 일치 |
| httpcore==1.0.9 | 락 22행. httpx 0.29가 `httpcore==1.*`를 요구한다. | `import httpcore` 성공 | 일치 |
| httpcore2==2.17.0 | 락 23행. httpx2 2.17.0이 `httpcore2==2.17.0`을 요구한다. | `import httpcore2` 성공 | 일치 |
| httpx==0.29.0 | 락 24행. pyproject 직접 의존성. `endpoint_check.py`가 임포트한다. | `import httpx` 성공 | 일치 |
| httpx2==2.17.0 | 락 25행. 배포판 mcp 2.3.0이 `httpx2>=2.10.0`을 요구한다. | `import httpx2` 성공 | 일치 |
| idna==3.20 | 락 26행 | `import idna` 성공 | 일치 |
| jsonschema==4.26.0 | 락 27행. pyproject 직접 의존성. | `import jsonschema` 성공 | 일치 |
| jsonschema-specifications==2025.9.1 | 락 28행 | `import jsonschema_specifications` 성공 | 일치 |
| mcp==2.3.0 | 락 29행. pyproject 직접 의존성. `adapters/mcp_server.py`가 `mcp`를 임포트한다. | `import mcp` 성공 | 일치 |
| mcp-types==2.3.0 | 락 30행. mcp가 `mcp-types==2.3.0`을 요구한다. `mcp_server.py`가 `mcp_types`를 임포트한다. | `import mcp_types` 성공 | 일치 |
| opentelemetry-api==1.45.2 | 락 31행. fastapi와 mcp의 필수 의존성. | `import opentelemetry` 성공 | 일치 |
| pycparser==3.12 | 락 32행 | `import pycparser` 성공 | 일치 |
| pydantic==2.14.4 | 락 33행. pyproject 직접 의존성. | `import pydantic` 성공 | 일치 |
| pydantic-core==2.50.5 | 락 34행 | `import pydantic_core` 성공 | 일치 |
| pyjwt==2.15.1 | 락 35행. mcp가 `pyjwt[crypto]`를 요구한다. | `import jwt` 성공 | 일치 |
| python-multipart==0.0.34 | 락 36행. mcp가 요구한다. | `import multipart` 성공 | 일치 |
| referencing==0.37.0 | 락 37행. 복사된 코드가 임포트한다. | `import referencing` 성공 | 일치 |
| rpds-py==2026.9.1 | 락 38행 | `import rpds` 성공 | 일치 |
| sse-starlette==3.7.1 | 락 39행. mcp가 요구한다. 이 배포판은 `starlette>=0.49.1`을 요구하고 락의 starlette 1.10.0이 맞는다. | `import sse_starlette` 성공. `pip check` 통과. | 일치 |
| starlette==1.10.0 | 락 40행. `builder_app.py`가 임포트한다. | `import starlette` 성공 | 일치 |
| truststore==0.10.5 | 락 41행. httpx2가 요구한다. | `import truststore` 성공 | 일치 |
| typing-extensions==4.16.0 | 락 42행 | `import typing_extensions` 성공 | 일치 |
| typing-inspection==0.4.5 | 락 43행 | `import typing_inspection` 성공 | 일치 |
| uvicorn==0.55.0 | 락 44행. pyproject 직접 의존성. `builder_app.main`이 임포트한다. | `import uvicorn` 성공 | 일치 |
| 앱 초기화 mcp | `BUILDER_SURFACE` 기본값 `mcp`. `DEMO_MODE=1`, 토큰 표 필요. | `deploy.builder_app.build_app()` 종료 코드 0, 타입 `BuilderApp`. | 일치 |
| 앱 초기화 demo | `BUILDER_SURFACE=demo`. 임포트 때 S1–S3 시드 42 캐시를 채운다. | `build_app()` 종료 코드 0, 타입 `BuilderApp`. | 일치 |
| playwright | 락에 없다. `adapters/browser.py`는 `GATEWAY_BROWSER=playwright`일 때만 임포트한다. | 기본 `build_app()`은 playwright 없이 끝났다. | 일치 |
| examples | 이미지 COPY에 없다. `demo_views.py`는 `ImportError`를 잡아 넘긴다. | 기본 `build_app()`은 examples 없이 끝났다. | 일치 |

## 이미지에 들어가면 안 되는 파일

COPY가 이미지에 넣는 파일은 118개다. 그 안에 시험 파일은 0개다. 이름에 secret, cookie, vault, token, credential, api_key, private_key, `.pem`, `.key`, `.env`가 걸리는 파일은 0개다. 파일 내용에서 `BEGIN PRIVATE KEY`, `BEGIN CERTIFICATE`, `AKIA` 패턴은 0건이다. `gateway/gateway/types.py`의 토큰 문자열은 `GATEWAY_CONNECTION_TOKEN`을 읽는 코드와 카나리아 상수 하나이다.

| 항목 | 문서·파일의 값 | 실제 확인 결과 | 판정 |
| --- | --- | --- | --- |
| 시크릿 파일 | `BUILDER.md:45`는 토큰 표가 이미지에 없고 `.dockerignore`가 `*token*.json` 등을 뺀다고 적는다. | 프로브 `gateway/fixtures/tokens.json`, `gateway/gateway/demo.pem`, `gateway/gateway/.env`, `gateway/gateway/api_keys.py`는 제외다. 실제 COPY 트리에는 그 이름과 맞는 파일이 없다. `fixtures/keys` 5개는 `public_key_hex` 필드만 있는 JSON이다. | 일치 |
| 시험 | 이미지에 시험이 들어가면 안 된다. | 이미지 배치 118개에 `test_` 파일과 `tests/` 경로가 없다. `deploy/tests`는 COPY 목록에 없다. | 일치 |
| 문서 | 이미지에 문서가 들어가면 안 된다. | COPY `gateway/gateway/` 안에 문서 4개가 있다. `gateway/kakao_mock/README.md` 6609바이트, `gateway/x402/README.md` 3736바이트, `gateway/assets/fonts/OFL-Pretendard.txt` 4418바이트, `gateway/assets/fonts/OFL-JetBrainsMono.txt` 4398바이트. 같은 트리의 `PretendardVariable.woff2`는 2057688바이트다. | 불일치 |
| 빌드 컨텍스트의 시험·문서 | dockerignore는 `**` 뒤에 `!gateway/`와 `!deploy/`로 다시 넣는다. 이후 패턴이 `security/`, `**/.git`, `**/__pycache__`를 뺀다. | 컨텍스트에 남는 파일은 `gateway/tests` 173, `gateway/docs` 68, `gateway/scripts` 32, `gateway/examples` 3, `deploy/tests` 12, `deploy/BUILDER.md`, `deploy/smoke_local.py`, `deploy/local_support.py`를 포함한다. COPY는 이 경로를 이미지 레이어에 넣지 않는다. 프로브 `security/properties.md`, `.git/config`, `docs/builder.md`, `handoff/q694-report.md`, `plan.md`는 제외다. | 불일치 |
| `.venv` | `gateway/.dockerignore`는 `**/.venv`를 뺀다. 빌더 ignore에는 그 줄이 없다. | 프로브 `gateway/.venv/bin/python`은 포함이다. 이 작업 사본의 `gateway/.venv`는 없다. | 불일치 |
| ignore 파일 이름 | `BUILDER.md:45`는 `.dockerignore`라고 적는다. Docker 문서는 `docker build -f deploy/Dockerfile`일 때 `deploy/Dockerfile.dockerignore`를 읽고, 이 파일이 컨텍스트 루트 `.dockerignore`보다 우선한다고 적는다. | 컨텍스트 루트 `.dockerignore`와 `deploy/.dockerignore`는 없다. `deploy/Dockerfile.dockerignore`는 있다. `gateway/.dockerignore`는 `gateway/Dockerfile`용이며 이 빌드 명령이 읽지 않는다. | 불일치 |

## 워크플로와 endpoint_check

워크플로는 `.github/workflows/deploy-smoke.yml`이다. 점검 스크립트는 `deploy/endpoint_check.py`이다. 아래 실행은 포트 8765의 대용 프로세스다. mcp 잡의 curl 재현은 첫 기동(PID 3553753)에서 상태 코드 200, 401, 404를 확인했고, 같은 포트의 두 번째 기동에서 `endpoint_check.py --json`이 mcp 11건, demo 11건을 모두 통과했다.

| 항목 | 문서·파일의 값 | 실제 확인 결과 | 판정 |
| --- | --- | --- | --- |
| mcp 포트 | 워크플로 `127.0.0.1:8765:8765`. 컨테이너 안 기준 URL `http://127.0.0.1:8765`. | 대용 프로세스가 8765에서 응답했다. 포트 게시와 컨테이너 네트워크는 실행하지 못했다. | 부분 |
| mcp `GET /healthz` | 워크플로 curl은 200이고 JSON `ok`가 true이다. `endpoint_check.py`는 200, 본문 `{"ok":true,"mode":"demo-fixed"}`, `content-length`가 본문 길이와 같기를 요구한다. `BUILDER.md` 본문과 같다. | curl 종료 코드 0, 상태 200, 본문 `{"ok":true,"mode":"demo-fixed"}`. `ok is True` 단언 통과. `endpoint_check` 상태 200, ok true. | 일치 |
| mcp `HEAD /healthz` | 워크플로 curl에는 없다. `endpoint_check.py`는 200, 본문 없음, GET과 같은 `content-type`·`content-length`를 요구한다. | httpx HEAD는 상태 200, 본문 길이 0, `content-type: application/json`, `content-length: 31`이다. `endpoint_check` ok true. curl `-X HEAD`는 헤더 200과 `content-length: 31`을 찍고 종료 코드 18이다. | 부분 |
| mcp `GET /health` | 워크플로 curl에는 없다. `endpoint_check.py`는 200이고 JSON `ok`가 true이다. | `endpoint_check` 상태 200, ok true. | 부분 |
| mcp `POST /mcp` | 워크플로는 `Content-Type: application/json`, 본문 `{}`, 상태 401만 본다. `endpoint_check.py`는 `json={}`, 401, `WWW-Authenticate: Bearer`, JSON-RPC `-32001` `authentication_failed`를 본다. | 워크플로 curl 재현은 상태 401, 종료 코드 0이다. `endpoint_check` 상태 401, ok true. | 일치 |
| mcp `POST /demo/run` | 워크플로는 본문 `{}`와 상태 404를 본다. `endpoint_check.py`는 본문 없이 404와 `{"error":"not_found"}`를 본다. | curl 재현은 상태 404, 종료 코드 0이다. `endpoint_check` 상태 404, ok true. | 일치 |
| mcp `GET /demo/state` | 워크플로 curl에는 없다. `endpoint_check.py`는 404 `{"error":"not_found"}`이다. | `endpoint_check` 상태 404, ok true. | 부분 |
| mcp `GET /demo/health` | 워크플로 curl에는 없다. `endpoint_check.py`는 404 `{"error":"not_found"}`이다. | `endpoint_check` 상태 404, ok true. | 부분 |
| mcp `GET /demo/approval` | 워크플로 curl에는 없다. `endpoint_check.py`는 404 `{"error":"not_found"}`이다. | `endpoint_check` 상태 404, ok true. | 부분 |
| mcp `GET /admin` | 워크플로 curl에는 없다. `endpoint_check.py`는 404 `{"error":"not_found"}`이다. | `endpoint_check` 상태 404, ok true. | 부분 |
| mcp `GET /docs` | 워크플로 curl에는 없다. `endpoint_check.py`는 404 `{"error":"not_found"}`이다. | `endpoint_check` 상태 404, ok true. | 부분 |
| mcp Host 거부 | 워크플로 curl에는 없다. `endpoint_check.py`는 `Host: builder-endpoint-check.invalid`인 `GET /healthz`에 400과 본문 `{"error":"invalid_host"}`, `application/json`을 요구한다. | httpx 상태 400, 본문 `b'{"error":"invalid_host"}'`. `endpoint_check` 상태 400, ok true. | 부분 |
| mcp 점검 명령 | `docker exec ... python deploy/endpoint_check.py --base http://127.0.0.1:8765 --surface mcp`. | 같은 스크립트를 대용 앱에 실행했다. 통과 11, 실패 0, 종료 코드 0. `docker exec`는 실행하지 못했다. | 부분 |
| demo 네트워크 | 워크플로는 `docker run -d --network none`이고 호스트 포트를 게시하지 않는다. 준비 확인은 컨테이너 안 `urlopen("http://127.0.0.1:8765/healthz")`이다. | `--network none`은 실행하지 못했다. 호스트 8765의 `urlopen`은 예외 없이 끝났다. | 확인 불가 |
| demo 포트 문서 | `BUILDER.md:37`과 `docs/builder.md:125-132`는 데모를 호스트 8766에서 컨테이너 8765로 연다고 적는다. 워크플로 데모 잡은 호스트 8766을 게시하지 않는다. | 대용 demo 프로세스는 컨테이너와 같이 8765를 썼다. 호스트 8766은 열지 않았다. | 불일치 |
| demo `POST /demo/run` | `endpoint_check.py`는 200, `scenario` S1, `pass` true, `audit_root`가 `sha256:`와 64자리 소문자 16진수, `state`가 객체, 헤더 `X-Demo-Read-Only: 1`이다. 워크플로 curl에는 없다. | `endpoint_check` 상태 200, ok true. 시드 42 S1 두 번의 본문 바이트가 같고 감사 루트는 `EXPECTED_V3`의 S1과 같다. | 부분 |
| demo `GET /demo/state` | `endpoint_check.py`는 200, `scenario` 키가 있고 값이 None·S1·S2·S3 중 하나, `seed` 42, `ended`가 bool, `memory`와 `counters`가 객체이다. | `endpoint_check` 상태 200, ok true. | 부분 |
| demo `GET /demo/health` | `endpoint_check.py`는 200, `ok` true, `demo_mode` true이다. | `endpoint_check` 상태 200, ok true. | 부분 |
| demo `GET /demo/approval` | `endpoint_check.py`는 200, `text/html`, 본문이 `<!doctype html>`로 시작하고 `<title>S3 승인 대기</title>`을 포함한다. | `endpoint_check` 상태 200, ok true. | 부분 |
| demo `GET /health` | `endpoint_check.py`는 404 `{"error":"not_found"}`이다. 워크플로 curl에는 없다. | `endpoint_check` 상태 404, ok true. | 부분 |
| demo `POST /mcp` | `endpoint_check.py`는 404 `{"error":"not_found"}`이다. 워크플로 curl에는 없다. | `endpoint_check` 상태 404, ok true. | 부분 |
| demo `GET /admin` | `endpoint_check.py`는 404 `{"error":"not_found"}`이다. | `endpoint_check` 상태 404, ok true. | 부분 |
| demo `GET /docs` | `endpoint_check.py`는 404 `{"error":"not_found"}`이다. | `endpoint_check` 상태 404, ok true. | 부분 |
| demo `GET /healthz`와 `HEAD /healthz` | mcp와 같은 공통 항목이다. | `endpoint_check` 둘 다 상태 200, ok true. | 부분 |
| demo Host 거부 | mcp와 같은 `builder-endpoint-check.invalid` 400이다. | `endpoint_check` 상태 400, ok true. | 부분 |
| demo 점검 명령 | `docker exec ... python deploy/endpoint_check.py --base http://127.0.0.1:8765 --surface demo`. | 같은 스크립트 통과 11, 실패 0, 종료 코드 0. `docker exec`는 실행하지 못했다. | 부분 |
| `--json` | `BUILDER.md:39`는 집계에 `--json`을 더한다고 적는다. 워크플로는 `--json` 없이 호출한다. 스크립트는 기본 출력에도 항목 JSON을 찍고, `--json`은 이름과 통과·실패 수를 더한다. | 대용 실행은 `--json`을 붙였다. 통과 11, 실패 0. | 부분 |

워크플로 curl에 없고 `endpoint_check.py` 호출에는 있는 항목은 `HEAD /healthz`, mcp `GET /health`, 404 본문, `/admin`, `/docs`, 허용 목록 밖 Host, demo의 `/demo/state`·`/demo/health`·`/demo/approval`·`GET /health`·`POST /mcp`이다. 같은 잡이 `endpoint_check.py`를 실행하므로 잡 전체에서 이 항목이 빠진 것은 아니다. curl 세 줄만 보면 본문 계약이 빠져 있다.

`docs/builder.md`의 로컬 스모크가 보는 65537바이트 413은 워크플로와 `endpoint_check.py` 양쪽에 없다.

## 고칠 후보

1. 컨텍스트 루트 `.dockerignore`가 없다. 워크플로는 `DOCKER_BUILDKIT`을 지정하지 않는다. BuildKit은 `deploy/Dockerfile.dockerignore`를 읽는다. 레거시 빌더는 루트 파일만 본다. 같은 규칙을 루트에 두거나 워크플로에서 BuildKit을 고정한다.
2. `!gateway/`와 `!deploy/`가 디렉터리 전체를 다시 넣는다. 빌드 컨텍스트에 `gateway/tests` 173개, `gateway/docs` 68개, `gateway/scripts` 32개, `deploy/tests` 12개, `deploy/BUILDER.md`가 남는다. 허용 목록을 COPY 대상으로 좁힌다.
3. 빌더 ignore에 `**/.venv`가 없다. `gateway/.venv`가 생기면 컨텍스트에 들어간다.
4. COPY `gateway/gateway/`가 README 2개, OFL 라이선스 텍스트 2개, `PretendardVariable.woff2` 2057688바이트를 이미지에 넣는다.
5. `deploy/BUILDER.md`의 파일 이름 `.dockerignore`를 `deploy/Dockerfile.dockerignore`와 맞춘다.
6. 데모 문서의 호스트 포트 8766과 워크플로의 `--network none`, 컨테이너 포트 8765를 맞춘다.
7. Dockerfile과 락의 TODO대로 기준 이미지 다이제스트와 휠 해시는 아직 없다. CPython 3.12.16에서 락 설치는 됐다. `python:3.12-slim` 안에서의 설치는 확인하지 못했다.
