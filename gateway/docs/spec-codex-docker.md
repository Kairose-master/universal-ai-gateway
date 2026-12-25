# Codex 세션 B — Dockerfile과 로컬 실행 스크립트

작업 디렉터리: `/workspace/kakao-gateway/gateway`.
문체: 주석과 스크립트 안내는 긍정문으로 적는다.
이 세션은 아래 「쓸 수 있는 파일」만 만들고 고친다. 그 밖의 경로는 읽기만 한다. 커밋·push·레지스트리 업로드·클라우드·빌더 배포·실결제·외부 발신은 하지 않는다.

병렬 세션이 동시에 돌아간다.
- 세션 A(Cedar): `policies/`, `fixtures/tuples/`, `fixtures/cedar/`, `scripts/eval_cedar.py`, `tests/test_cedar_properties.py`
- 세션 C(테스트 정리): 기존 `tests/` 정리
- Claude: MCP 어댑터 파일과 `pyproject.toml`

## 쓸 수 있는 파일 (이 목록만)

- `Dockerfile`
- `.dockerignore`
- `scripts/docker_local_check.sh`

테스트 파일, 정책 파일, 파이썬 패키지 소스, `pyproject.toml`은 수정하지 않는다.

## 내용

- `Dockerfile`: 빌더에 올릴 이미지를 로컬에서 빌드하기 위한 정의. 기본 명령은 `DEMO_MODE=1 uvicorn gateway.api:app --host 0.0.0.0 --port 8000`(컨테이너 포트). 이미지에 `.venv`, `__pycache__`, `.pytest_cache`, `.git`, 비밀 파일은 넣지 않는다. `fixtures/keys/` 데모 키는 포함해도 된다(데모 키이며 비밀이 아니다). 비루트 사용자로 실행한다. 의존성은 `pyproject.toml`의 런타임 목록만 설치한다.
- `.dockerignore`: 위 제외 목록.
- `scripts/docker_local_check.sh`: `docker build` 후 컨테이너를 띄워 `GET /demo/health`와 `POST /demo/run` S1(seed 42)이 `pass: true`인지 확인한다. 호스트 바인드는 `127.0.0.1:18000`이다(이미 쓰일 수 있는 `127.0.0.1:8000`과 겹치지 않게). 끝나면 컨테이너와 임시 자원을 제거한다. `-p 0.0.0.0` 호스트 공개, 레지스트리 push, 클라우드 배포는 하지 않는다.

이 환경에 `docker`/`podman`이 없으면 스크립트가 그 사실을 한 줄로 보고하고 0이 아닌 코드로 끝낸다. Dockerfile과 `.dockerignore`는 남겨 둔다. 가짜 성공을 만들지 않는다. 패키지 매니저로 Docker를 설치해 로컬 빌드까지 확인하는 것은 허용한다. 설치에 루트가 필요해 실패하면 그 이유를 적는다.

## 테스트 규칙

이 세션에서는 pytest를 추가하지 않는다. Dockerfile 문자열·이미지 레이어·스크립트 파싱에 대한 테스트도 작성하지 않는다. 확인은 `scripts/docker_local_check.sh`의 로컬 실행뿐이다.

완료 기준: 세 파일이 존재하고, docker가 있는 환경에서 스크립트 종료 코드 0, 없는 환경에서 0이 아닌 코드와 이유 한 줄. 로컬 git 커밋과 push는 하지 않는다.
