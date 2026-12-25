보안 감사 대상

## 변경 파일

- `handoff/builder-container-review.md`
- `handoff/q694-report.md`

코드, 워크플로, 시험, `security/properties.md`, 공식 핀은 그대로다.

## 감사 지점

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `c81927ba7988d412880feb91f3fd87dd69fa599f`이다. 작업 사본은 `/workspace/kakao-gateway/wt-q694`, 브랜치는 `q694-builder-container-review`, 기준 `integration/r21`은 `a3620f2b4853bf1e0577512307dc5e5597335ebc`이다. `f10a873`은 그 조상이다. 동결일은 2026-12-09이다. 보고서를 쓸 때 `wt-r21` HEAD는 `2fc72c85cc2cbc436a8fd7877a129c41ecf1c38e`였고, 그 커밋과 작업 사본의 `deploy/`와 `deploy-smoke.yml` 차이는 없다. push하지 않았다.

대조표는 [빌더 컨테이너 구성 점검](builder-container-review.md)이다. 감사자가 볼 곳은 다음이다.

- 이 환경에 `docker`, `podman`, `buildah`, `nerdctl`이 없다. `command -v docker`와 `docker info`의 종료 코드는 127이다. 이미지 빌드는 하지 않았다.
- COPY 118개는 패턴매처에서 모두 포함이다. 그 안에 시험과 시크릿 이름 파일은 없다. README 2개와 OFL 텍스트 2개가 들어 있다.
- `!gateway/`와 `!deploy/` 때문에 빌드 컨텍스트에 `gateway/tests` 173개, `gateway/docs` 68개, `deploy/tests` 12개가 남는다. COPY는 그 경로를 이미지에 넣지 않는다.
- 컨텍스트 루트 `.dockerignore`는 없다. 빌더 파일은 `deploy/Dockerfile.dockerignore`이다.
- `/tmp/q694-venv`(CPython 3.12.16)에 락만 `--no-deps`로 설치했다. `pip check` 종료 코드 0. `python -c` 임포트 34개 성공. mcp와 demo의 `build_app()` 종료 코드 0.
- 포트 8765에서 `endpoint_check.py`는 mcp 11건, demo 11건이 모두 통과했다. 시드 42 S1 두 번의 감사 루트는 같고 `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996`이다.

속성 ID는 (속성 ID 없음)이다. 새 시험은 없다. `security/properties.md`는 수정 범위 밖이라 정의 행을 추가하지 않았다. 같은 시드 두 번 실행은 위 S1 호출 한 쌍이다. 시나리오 시험 파일은 새로 두지 않았다.

M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값은 바꾸지 않았다. S2·S3 한 번씩의 감사 루트도 `gateway/scripts/endpoint_watch.py`의 `EXPECTED_V3`와 같았다. 제품 코드 `gateway/gateway` 변경은 0건이다. `handoff/hr/mutlock2.sh`와 `ci_gate.sh`의 mutants 단계는 실행하지 않았다. 변이 검사는 필요 없다.

`PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest deploy/tests/test_builder_dockerfile.py deploy/tests/test_requirements_lock.py deploy/tests/test_dockerfile_copy_imports.py -q -n 4`는 4건 통과, 1.29초이다. `gateway/tests/test_docs_property_ids_defined.py`와 `gateway/tests/test_design_docs_property_refs.py`의 종료 코드는 0이다. `scripts/ci_gate.sh --only pytest`는 실행하지 않았다. 제품 코드와 기존 시험 기대값을 바꾸지 않았기 때문이다.

`/workspace/kakao-gateway-secrets`는 읽지 않았다. 합성 토큰 파일은 권한 `0600`으로 만들어 점검에 쓰고, 점검 뒤에 지웠다.

## 고칠 후보

1. 컨텍스트 루트 `.dockerignore`가 없다. 워크플로는 `DOCKER_BUILDKIT`을 지정하지 않는다.
2. `!gateway/`와 `!deploy/`가 시험·문서 디렉터리까지 빌드 컨텍스트에 남긴다.
3. 빌더 ignore에 `**/.venv`가 없다.
4. COPY `gateway/gateway/`가 README, OFL 텍스트, `PretendardVariable.woff2`를 이미지에 넣는다.
5. `deploy/BUILDER.md`의 `.dockerignore`라는 이름과 실제 파일 `deploy/Dockerfile.dockerignore`가 다르다.
6. 데모 문서의 호스트 포트 8766과 워크플로의 `--network none`, 컨테이너 포트 8765가 다르다.
7. 기준 이미지 다이제스트와 휠 해시는 Dockerfile과 락의 TODO 그대로다. CPython 3.12.16 설치는 확인했다. `python:3.12-slim` 안은 확인하지 못했다.

검토 본문 커밋은 `e669cea9de67f63936cef78adff72ad212d94c0c`이다.
