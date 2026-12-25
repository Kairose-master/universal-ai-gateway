보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `scripts/builder_git_build_check.py` | 추적 파일 복사, dockerignore, COPY·USER·EXPOSE·잠금 확인, 임포트, `/healthz`, 읽기 전용 기동, 종료 코드, 출력에 시각·절대 경로·환경 변수 값이 없는 점 |
| `gateway/tests/test_builder_git_build_check.py` | 도움말, 사용 오류 2, 항목 수, JSON 재실행 일치, 빠진 COPY 실패, 금지 출력 부재 |
| `security/properties.md` | LIVE-P614 정의와 시험 노드 |
| `handoff/builder-git-build-check.md` | 사용법과 컨텍스트 두 가지 |
| `handoff/q767-report.md` | 기준 커밋, 가이드 요점, 실측, 커밋 SHA |

## 기준

작업 시작 때 `integration/r21`의 HEAD는 `8dd0d3390c64545b80f149837003278c94bf0f83`이다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `386330fd9972d31d4824f89c16994015dfb7fc74`이다. `f10a87364a1d8675483d64fc48c9004e0a211f36`은 두 커밋의 조상이다. 작업 사본은 `/workspace/kakao-gateway/wt-q767`이고 브랜치는 `q767-builder-git-build-readiness`다. 동결일은 2026-12-09다. 배포, 계정 연결, 외부 서비스 접속은 하지 않는다. `gateway/gateway`는 변경하지 않는다. 이 작업 기록의 속성 ID는 (속성 ID 없음)이다.

## 가이드 요점

MCP Server 등록은 직접 띄우기와 외부 MCP 연결로 나뉜다. 직접 띄우기는 Git 소스 빌드 또는 이미지 등록이고, 릴리즈 생성, 검수, 배포 뒤에 운영 중이 된다. 외부 연결은 연결 직후 사용할 수 있고 상품 등록은 되지 않는다.

Git 소스 빌드 창은 Git URL, 브랜치/ref(초기값 main), Dockerfile 경로(초기값 Dockerfile), 비공개 저장소의 인증 토큰, 환경 변수 10개, 시크릿 5개, 컨테이너 포트를 받는다. 감출 값은 시크릿에 넣는다. 이미지 등록은 레지스트리 주소, 이미지 이름, 태그, 필요하면 레지스트리 자격, 그리고 Git 소스 빌드와 같은 추가 옵션을 받는다. 외부 MCP 연결은 공인 MCP URL과 인증 헤더 10개까지를 받는다. 저장한 헤더 값은 다시 보이지 않는다.

서버는 MCP Streamable HTTP로 요청을 받아야 한다. 직접 띄울 때 컨테이너 안에서 듣는 포트를 등록 창의 컨테이너 포트에 적는다. 도구 목록과 설명은 서버가 내려 주며 에이전트가 도구를 고를 때 읽는다. 설명은 서버 코드에 한국어로 적는다.

빌드 컨텍스트가 저장소 루트인지 Dockerfile이 있는 폴더인지는 가이드에 없다. 점검기는 `--context root`와 `--context deploy`를 따로 돌린다.

릴리즈는 버전, 내용(2,000자), 인스턴스 자원(최소 1 vCPU / 2 GB), 자원 수를 적은 뒤 검수를 받는다. 검수 완료 뒤 배포하기를 눌러야 운영 중이 되고, 그때부터 중지할 때까지 자원 사용료가 붙는다. 릴리즈 Endpoint 호출은 운영 주소와 `x-api-key`를 쓴다. 이 점검은 그 호출을 하지 않는다.

## 배포 파일

`deploy/BUILDER.md`는 저장소 루트에서 `docker build -f deploy/Dockerfile`을 한다. 진입점은 `python -m deploy.builder_app`이고 포트는 8765다. `GET /healthz`와 `HEAD /healthz`는 200이다. 의존성은 `deploy/requirements.lock`의 `==` 버전만 `--no-deps`로 설치한다.

`deploy/Dockerfile`의 기반 이미지는 `python:3.12-slim`이다. 다이제스트는 파일의 TODO대로 고정되어 있지 않다. `ENV`는 `BUILDER_PORT=8765`, `GATEWAY_SQLITE_PATH=/tmp/gateway.sqlite3`, `DEMO_MODE=1`, `GATEWAY_SCENARIO=S1`, `GATEWAY_MCP_HTTP_HOST=0.0.0.0`을 둔다. `USER 10001:10001`, `EXPOSE 8765`다. `COPY` 원본은 `deploy/requirements.lock`, `gateway/gateway/`, `gateway/adapters/`, `gateway/fixtures/`, `gateway/policies/`, `deploy/__init__.py`, `deploy/builder_app.py`, `deploy/mcp_alias.py`, `deploy/endpoint_check.py`, `deploy/healthcheck.py`다.

`deploy/Dockerfile.dockerignore`는 `**`로 전체를 제외한 뒤 `!`로 위 경로를 다시 포함한다. `*`, `**`, `!`가 모두 있다. 뒤쪽 규칙은 `**/.env*`, `**/*secret*`, `**/*token*.json`, `**/*.pem`, `**/*.key`, `**/*.sqlite*`, `**/*.db` 등을 다시 제외한다.

`deploy/requirements.lock`의 패키지 줄은 모두 `name==version`이다. 휠 해시와 `--require-hashes`는 TODO로 남아 있다.

## 조사 1절과 H1, H11

`handoff/r20-deploy-survey.md` 1절은 2026-12-03 기준의 구성을 적는다. 기반 이미지는 태그 `python:3.12-slim`이고 다이제스트가 없다. 그 시점의 서술에는 잠금 파일이 없고 `pyproject.toml` 범위를 빌드 때 받는다고 되어 있다. 실행 사용자는 `10001:10001`, 바인드는 `0.0.0.0`, 포트는 `BUILDER_PORT=8765`, `EXPOSE 8765`다. 기동은 `python -m deploy.builder_app`이고 `DEMO_MODE=1`, `GATEWAY_SCENARIO=S1`이다. SQLite 기본 경로는 `/tmp/gateway.sqlite3`다. 토큰 표가 없으면 기동을 거부한다.

현재 트리에는 `deploy/requirements.lock`과 `==` 고정, `--no-deps` 설치가 있다. 1절의 "잠금 파일 없음"은 현재 파일과 다르다. 다이제스트와 패키지 해시는 여전히 없다.

H1은 기반 이미지 다이제스트와 의존성 해시 잠금이다. 순위는 높음이다. 현재 Dockerfile과 잠금 파일의 TODO가 같은 간극을 적어 둔다. 이 작업은 그 값을 바꾸지 않고, 잠금 줄이 `==`인지와 COPY 원본이 컨텍스트에 있는지를 확인한다.

H11은 읽기 전용 루트 파일 시스템에서 기동하는지 확인하는 항목이다. 쓰기 경로는 `/tmp`뿐이다. 순위는 낮음이다. 점검기는 복사한 트리를 읽기 전용으로 바꾼 뒤 SQLite 파일만 다른 임시 디렉터리에 두고 기동을 확인한다.

## 변이 검사

`gateway/gateway` 제품 코드를 바꾸지 않으므로 변이 검사가 필요하지 않다. 이 작업은 `ci_gate.sh`의 mutants 단계, `run_mutants.py`, `ci_mutants_sharded.py`를 실행하지 않는다. 통합 담당이 필요하면 `handoff/hr/mutlock2.sh --shards 3`으로 실행한다.

## 실측

저장소 루트에서 `/home/box/gate-venv-t/bin/python scripts/builder_git_build_check.py`를 실행했다. 아래 여섯 실행의 표준 오류는 0바이트다.

`--context root` 텍스트는 2.351초, 종료 코드 0이다.

```text
context=root
tracked-tree=pass
dockerignore=pass
copy-sources=pass
user-nonroot=pass
expose-port=pass
requirements-pin=pass
import-builder-app=pass
healthz-get=pass
healthz-head=pass
readonly-root=pass
```

`--context root --json`은 2.294초와 2.246초, 종료 코드 0이다. 표준 출력 402바이트가 두 번 같다.

```text
{"checks":[{"name":"tracked-tree","ok":true},{"name":"dockerignore","ok":true},{"missing":[],"name":"copy-sources","ok":true},{"name":"user-nonroot","ok":true},{"name":"expose-port","ok":true},{"name":"requirements-pin","ok":true},{"name":"import-builder-app","ok":true},{"name":"healthz-get","ok":true},{"name":"healthz-head","ok":true},{"name":"readonly-root","ok":true}],"context":"root","ok":true}
```

`--context deploy` 텍스트는 0.202초, 종료 코드 1이다.

```text
context=deploy
tracked-tree=pass
dockerignore=pass
copy-sources=fail
user-nonroot=pass
expose-port=pass
requirements-pin=pass
import-builder-app=fail
healthz-get=fail
healthz-head=fail
readonly-root=fail
```

`--context deploy --json`은 0.186초와 0.175초, 종료 코드 1이다. 표준 출력 633바이트가 두 번 같다.

```text
{"checks":[{"name":"tracked-tree","ok":true},{"name":"dockerignore","ok":true},{"missing":["deploy/requirements.lock","gateway/gateway/","gateway/adapters/","gateway/fixtures/","gateway/policies/","deploy/__init__.py","deploy/builder_app.py","deploy/mcp_alias.py","deploy/endpoint_check.py","deploy/healthcheck.py"],"name":"copy-sources","ok":false},{"name":"user-nonroot","ok":true},{"name":"expose-port","ok":true},{"name":"requirements-pin","ok":true},{"name":"import-builder-app","ok":false},{"name":"healthz-get","ok":false},{"name":"healthz-head","ok":false},{"name":"readonly-root","ok":false}],"context":"deploy","ok":false}
```

deploy 컨텍스트에서 실패한 항목은 `copy-sources`, `import-builder-app`, `healthz-get`, `healthz-head`, `readonly-root`다. Dockerfile의 COPY 원본은 `deploy/requirements.lock`, `gateway/gateway/`처럼 저장소 루트 기준 경로다. 컨텍스트를 `deploy/`로 두면 그 경로가 폴더 안에 없다. `deploy/Dockerfile.dockerignore`의 `**`는 컨텍스트를 제외하고, `!deploy/...`와 `!gateway/...` 예외는 그 폴더의 상대 경로와 맞지 않아 `builder_app.py`가 남지 않는다. 임포트와 기동 항목은 그 파일이 없으면 프로세스를 띄우지 않는다. `tracked-tree`, `dockerignore`, `user-nonroot`, `expose-port`, `requirements-pin`은 통과한다. USER, EXPOSE, 잠금 판정은 무시 규칙을 적용하기 전에 복사한 트리의 Dockerfile과 `deploy/requirements.lock`을 읽는다.

가이드는 빌드 컨텍스트의 기준 폴더를 적지 않는다. 현재 파일과 맞는 구성은 Dockerfile 경로 `deploy/Dockerfile`, 컨텍스트 저장소 루트다. root 컨텍스트는 열 개 항목이 통과한다.

## 시험

`cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_builder_git_build_check.py tests/test_scripts_help.py -q`는 종료 코드 0이다. 출력은 점 6개다. `gateway/pyproject.toml`의 addopts가 `-q`라 이 명령은 요약 줄을 내지 않는다. 같은 명령의 벽시계는 26.338초다. 같은 명령을 한 번 더 실행해도 종료 코드는 0이다.

속성 표 형식, 시험 경로, 시험 노드, 문서 속성 ID, 설계 문서 참조, 보고서 머리, 마크다운 공백, 보고서 커밋 SHA 시험을 위 두 파일과 함께 `-q -n 4`로 실행한 결과도 종료 코드 0이다. 결과 점은 130개다.

`GATE_PYTHON=/home/box/gate-venv-t/bin/python bash scripts/ci_gate.sh --only pytest`는 종료 코드 0, OVERALL PASS다. pytest 값은 `1647 passed, 0 failed, 1 skipped, 0 errors`다. 로그 마지막 줄은 `1647 passed, 1 skipped, 30 xfailed in 271.56s`다. 단계 소요는 275초다. mutants 단계는 `--only pytest`로 실행하지 않았다.

`gateway/gateway`의 차이는 없다. M1 18단계 감사 루트와 공식 S1~S3 핀은 그대로다. 기존 시험의 기대값은 바꾸지 않았다.

## 커밋

| 내용 | SHA |
| --- | --- |
| 보고서 초안 | `5afe28c2264285c1d54a27024dbd924bb037e98b` |
| 점검 스크립트 | `71dd5833cc603b7fb16e814f3e491009d1002353` |
| 시험, LIVE-P614, 사용법 | `0673e1a03abefb2ea54d2628f25947b4fbc5e664` |

실측을 담은 보고서 커밋은 `26246794ae9ff3b92a047dc427c1c67281d4eda8`이다.
