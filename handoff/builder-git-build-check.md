# Git 소스 빌드 준비 점검

`scripts/builder_git_build_check.py`는 현재 Git 저장소의 추적 파일만 임시 트리에 복사하고 `deploy/Dockerfile.dockerignore`를 적용한 뒤 빌더 이미지 준비를 확인한다. 규칙 적용에는 `*`, `**`, 부정 패턴 `!`가 들어간다. 확인 항목은 COPY 원본의 존재, `USER`가 비루트인지, `EXPOSE` 포트와 `BUILDER_PORT` 기본값이 같은지, `deploy/requirements.lock`의 패키지 줄이 `==`로 고정됐는지다. 이어서 그 트리에서 `import deploy.builder_app`를 실행하고, 비어 있는 127.0.0.1 포트로 `python -m deploy.builder_app`를 띄워 `GET /healthz`와 `HEAD /healthz`가 200인지 본다. 프로세스는 자기 PID만 종료한다. 마지막 항목은 트리를 읽기 전용으로 바꾼 뒤 SQLite 파일만 다른 임시 디렉터리에 두고 다시 기동해 `GET /healthz`가 200인지 본다.

저장소 루트에서 실행한다. 배포, 계정 연결, 외부 주소 접속은 하지 않는다.

## 사용법

```text
usage: builder_git_build_check.py [--json] [--context {root,deploy}]
```

| 옵션 | 동작 |
| --- | --- |
| `--context root` | 빌드 컨텍스트를 저장소 루트로 둔다. Dockerfile은 `deploy/Dockerfile`이다. 기본값이다. |
| `--context deploy` | 빌드 컨텍스트를 `deploy/`로 둔다. Dockerfile은 그 폴더의 `Dockerfile`이다. |
| `--json` | 컨텍스트, 통과 여부, 항목 이름과 판정을 JSON 한 줄로 낸다. |
| `--help` | Usage를 출력하고 종료 코드 0으로 끝난다. |

종료 코드는 열 개 항목이 모두 통과하면 0, 하나라도 실패하면 1, 사용 오류면 2다.

표준 출력에는 시각, 절대 경로, 환경 변수 값을 넣지 않는다. 같은 인자는 같은 표준 출력을 낸다. 텍스트 모드는 `context=` 한 줄 뒤에 `이름=pass` 또는 `이름=fail` 열 줄이다.

## 항목

| 이름 | 통과 조건 |
| --- | --- |
| `tracked-tree` | `git ls-files`로 추적 파일을 임시 트리에 복사한다. |
| `dockerignore` | `deploy/Dockerfile.dockerignore`를 읽어 컨텍스트에 적용한다. |
| `copy-sources` | Dockerfile의 COPY 원본이 적용 후 컨텍스트에 있다. |
| `user-nonroot` | 마지막 `USER`의 사용자 번호가 루트가 아니다. |
| `expose-port` | `EXPOSE` 포트가 `BUILDER_PORT` 기본값과 같다. |
| `requirements-pin` | `deploy/requirements.lock`의 패키지 줄이 `name==version`이다. |
| `import-builder-app` | 컨텍스트에서 `import deploy.builder_app`가 끝난다. |
| `healthz-get` | 기동한 프로세스의 `GET /healthz`가 200이다. |
| `healthz-head` | 같은 프로세스의 `HEAD /healthz`가 200이다. |
| `readonly-root` | 읽기 전용 트리와 바깥 SQLite 경로로 `GET /healthz`가 200이다. |

임포트는 사이트 패키지와 컨텍스트만 `PYTHONPATH`에 둔다. 기동은 거기에 `DEMO_MODE`, `GATEWAY_SCENARIO`, `GATEWAY_CONNECTION_TOKEN`, `GATEWAY_SQLITE_PATH`, `BUILDER_PORT`, `GATEWAY_MCP_HTTP_HOST`를 더한다. 토큰 표는 합성 값이고 출력에 남기지 않는다.

## 컨텍스트

가이드의 Git 소스 빌드 창은 Dockerfile 경로의 초기값을 `Dockerfile`로 둔다. 빌드 컨텍스트가 저장소 루트인지 Dockerfile이 있는 폴더인지는 적혀 있지 않다.

`root`는 저장소 루트를 컨텍스트로 본다. 현재 Dockerfile의 COPY 경로는 `deploy/...`와 `gateway/...`이고, dockerignore 예외도 그 경로를 다시 포함한다. 이 컨텍스트에서 열 개 항목이 통과한다.

`deploy`는 `deploy/` 폴더를 컨텍스트로 본다. COPY 원본은 `deploy/requirements.lock`, `gateway/gateway/`처럼 저장소 루트 기준 경로라 그 폴더 안에 없다. dockerignore의 `**`가 컨텍스트를 제외하고, `!deploy/...`와 `!gateway/...` 예외는 폴더 안 경로와 맞지 않는다. 그래서 `copy-sources`, `import-builder-app`, `healthz-get`, `healthz-head`, `readonly-root`가 실패하고 종료 코드는 1이다. `USER`, `EXPOSE`, 잠금 파일 내용 항목은 Dockerfile과 잠금 파일을 저장소에서 읽으므로 통과한다.

빌더 등록 창의 Dockerfile 경로는 `deploy/Dockerfile`로 두고, 컨텍스트는 저장소 루트로 두는 구성이 현재 파일과 맞다.

## 속성

정의는 `security/properties.md`의 LIVE-P614다. 시험은 `gateway/tests/test_builder_git_build_check.py`다.
