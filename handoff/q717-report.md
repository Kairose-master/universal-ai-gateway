보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `deploy/healthcheck.py` | 루프백 GET, HTTP 200 판정, 고정 실패 문구와 시간 제한 |
| `deploy/Dockerfile` | 점검 명령과 주기, 시작 유예, 실패 횟수 |
| `deploy/Dockerfile.dockerignore` | 명시적 COPY에 필요한 점검 파일 한 개의 허용 |
| `deploy/tests/test_healthcheck.py` | 실제 루프백 점검, 출력 재현성, 이미지 파일 목록 |
| `security/properties.md` | LIVE-P558 정의와 시험 노드 |
| `handoff/builder-healthcheck.md`, `handoff/q717-report.md` | 사용법과 실측 기록 |

## 기준과 기존 기동 흐름

작업 시작 때 `integration/r21`과 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 모두 `6e4bccb7b0ad8a8d3d319647c96d90e3ed9482e9`였다. `f10a873`은 그 조상이다. 작업 사본은 `/workspace/kakao-gateway/wt-q717`이고 브랜치는 `q717-container-healthcheck`다. 동결일은 2026-12-09다. 이 작업 기록의 속성 ID는 (속성 ID 없음)이다.

`handoff/builder-container-review.md`와 Dockerfile, 기동 코드 및 기존 COPY 시험을 대조했다. 저장소 루트에서 빌드하면 `python:3.12-slim`의 `/app`에 잠금 의존성과 명시한 경로를 배치한다. UID/GID 10001로 `python -m deploy.builder_app`을 실행한다. `deploy/deploy.sh`는 빌드·태그·푸시 명령을 출력하는 드라이런이다.

기본 MCP 표면과 선택 가능한 데모 표면은 고정 데모 모드에서 기동한다. 앱 초기화와 Uvicorn lifespan 시작을 마치면 기본 `0.0.0.0:8765` 리스너가 연결을 받고 `builder-ready` 로그를 한 번 남긴다. 호스트 검사 후 공통 `GET /healthz`는 하위 앱과 SQLite를 호출하지 않고 200을 반환한다. 기준 Dockerfile에는 30초 간격, 3초 제한, 30초 시작 유예, 3회 재시도의 인라인 점검이 있으며 `127.0.0.1:8765/healthz`를 호출한다.

변이 검사 대상인 `gateway/gateway` 제품 코드 변경이 없어 변이 검사가 필요하지 않다.

## 점검 실측

루프백 임시 포트에 모의 HTTP 서버를 띄우고 각 조건에서 `python -m deploy.healthcheck`를 같은 인자와 환경으로 두 번 실행했다. HTTP 200 행은 명령 인자로 환경 변수 값을 덮어썼다. HTTP 302와 연결 거부 행은 환경 변수로 포트와 경로를 지정했다. 시간 초과 행은 Docker 명령과 같은 `--default-url` 인자에 모의 서버 주소를 넣었다. HTTP 302 응답은 Location 헤더를 보냈다. 연결 거부 행은 리스닝하지 않는 바인드 소켓을 사용했고, 시간 초과 행은 GET을 받은 뒤 응답 헤더를 보내지 않았다.

| 조건 | 종료 코드 1회 / 2회 | 표준 출력 | 표준 오류 | 두 실행의 출력 비교 |
| --- | --- | --- | --- | --- |
| HTTP 200 | 0 / 0 | 비어 있음 | 비어 있음 | 바이트 일치 |
| HTTP 302 | 1 / 1 | 비어 있음 | `healthcheck: HTTP 302` | 바이트 일치 |
| 연결 거부 | 1 / 1 | 비어 있음 | `healthcheck: connection refused` | 바이트 일치 |
| 시간 초과 | 1 / 1 | 비어 있음 | `healthcheck: request timed out` | 바이트 일치 |

오류 행의 표준 오류에는 끝에 줄바꿈 하나가 있다. `docker --version`은 `docker: command not found`로 종료 코드 127을 반환해 이미지 빌드와 컨테이너 실행은 확인하지 못했다. Docker 없이 COPY 배치를 재현한 시험에서 점검 모듈은 포함됐으며 시험 파일과 비밀 이름 파일은 각각 0개였다. 컨텍스트의 기본 제외 규칙 때문에 명시된 수정 범위에 더해 `deploy/Dockerfile.dockerignore`에 `!deploy/healthcheck.py` 한 줄을 추가했다.

## 시험과 커밋

- `/home/box/gate-venv-t/bin/python -m pytest deploy -q -n 4`는 84개 통과했다.
- 같은 인터프리터와 `-q -n 4`로 실행한 `gateway/tests/test_docs_property_ids_defined.py`와 `gateway/tests/test_design_docs_property_refs.py`는 합계 117개 통과했다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python bash scripts/ci_gate.sh --only pytest`는 1,611개 통과, 실패 0개, 건너뜀 1개, 예상 실패 29개로 종료 코드 0을 반환했다.
- 브랜치 기준과의 차이에서 감사 루트 핀 파일과 기존 시험 기대값의 변경은 0건이다.

| 단계 | 커밋 SHA |
| --- | --- |
| 시작 흐름과 감사 지점 | `098720fec7519a7b5cf2c371eadb09fbf7172b2e` |
| 점검 스크립트 | `2b2b5d6c84824c82cec0d6afacec514cd9581c06` |
| Dockerfile과 컨텍스트 허용 목록 | `679d57bdbdc97c042f1d35db8c0fd5671543a00b` |
| 시험과 LIVE-P558 | `ad4ccdbc9d8c887c8b5512b6eac169c98f150c12` |
| 사용법 추가 | `45043dae6186a74b8457d67c808e9cee8c3cf7bb` |
| 1차 실측 기록 | `6e4d733` |
| Dockerfile 기본 URL 명시 | `96b355bee13593ecee4fcb7a47c2607f5d13f4c2` |
| 기본 URL 인자 시험 및 최종 구현 | `84699017c1faa4a5d5865ee568ba510262433668` |

첫 전체 게이트에서는 기존 포트 검사와 사전 점검이 HEALTHCHECK 명령에서 HTTP URL을 찾지 못했다. 동시에 실행 중이던 보고서 검사에서는 아직 추가 중이던 속성의 정의를 찾지 못했다. Dockerfile에 기본 URL을 실제 실행 인자로 넣고 정의를 커밋한 뒤 모의 점검 네 행과 전체 시험을 다시 실행해 통과를 확인했다.
