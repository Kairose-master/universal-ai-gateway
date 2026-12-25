# r23-w3 빌더 이미지·기동 점검

기준 커밋은 `c2876837`이고 게이트웨이 트리 핀은 `2ede608b`이다.

LIVE-P766부터 LIVE-P770까지 기동 정책과 이미지 재현성을 점검한다. CPython 3.13 이미지 모사 환경과 게이트 환경에서 설치와 시험 결과를 기록한다.

## 변경 사항

| 커밋 | 파일과 변경 |
| --- | --- |
| `d3fc7b09` | `handoff/r23-w3-image-report.md` 초안을 작성했다. |
| `8f114d4b` | `deploy/token_policy.py`에 LIVE-P766 검사와 CLI를 추가했다. `deploy/builder_app.py`의 MCP 기동에서 검사한다. 두 Dockerfile과 두 dockerignore에 정책 모듈을 포함했다. `deploy/tests/test_token_policy.py`와 `security/properties.md`에 조건을 기록했다. |
| `295621ad` | `deploy/builder_app.py`에 LIVE-P767 기동 거부 조건을 추가했다. `deploy/tests/test_link_routes.py`와 `security/properties.md`에 조건을 기록했다. |
| `adb63d38` | `deploy/endpoint_check.py`에 LIVE-P768 외부 HTTP 거부를 추가했다. `deploy/tests/test_endpoint_check.py`, `docs/builder-endpoint-runbook.md`, `security/properties.md`에 조건을 기록했다. |
| `1ac557f1` | `deploy/requirements.lock`의 런타임 34개 버전을 게이트 제약과 맞추고 PyPI 배포 파일 SHA-256 518개를 넣었다. 두 Dockerfile에 해시 강제 설치를 적용했다. `deploy/tests/test_requirements_lock.py`와 `security/properties.md`에 LIVE-P769를 기록했다. |
| `cda451bf` | 두 Dockerfile의 베이스를 같은 CPython 3.13 digest로 고정했다. `deploy/tests/test_builder_dockerfile.py`와 `security/properties.md`에 LIVE-P770을 기록했다. |
| `1edefcd0` | `scripts/pinned_env.sh`에 두 환경 생성 명령을 추가했다. 기존 대상 디렉터리에서는 종료한다. |
| `5e5a1293`, `f1f3644e` | `deploy/tests/test_builder_plaza.py`와 `deploy/tests/test_healthcheck.py`의 파일명 검사에서 `deploy/token_policy.py`의 이름을 허용했다. `deploy/tests/test_plaza_mcp.py`의 합성 토큰을 `token_urlsafe(32)`로 생성한다. |
| `d3ca9d5a` | `deploy/tests/test_token_policy.py`에서 128비트 미만인 거부 입력을 사용한다. |

## 링크 경로와 TLS

현재 이미지의 COPY 목록에는 `deploy/link_routes.py`가 없다. 복사 트리에서도 파일이 없음을 확인했다. 링크 경로 설정은 루프백 리스너를 쓰는 소스 실행에서 사용한다.

빌더 Git 소스 빌드는 플랫폼 앞단에서 TLS를 종료한다. 컨테이너는 8765 포트에서 평문 HTTP를 받는다. `deploy/BUILDER.md`의 컨테이너 리스너와 헬스 체크, `docs/builder-endpoint-runbook.md`의 루프백·포트 매핑, `handoff/builder-deploy-prep.md`의 TLS 종료·업스트림 연결 항목을 근거로 삼았다.

## 이미지와 핀 환경

2026-12-11 01:59:15 KST에 Docker Hub Registry API로 `library/python:3.13-slim`을 조회했다. 다중 아키텍처 응답의 `Docker-Content-Digest`는 `sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7`이고 응답 본문의 SHA-256과 일치했다.

- 이미지 모사 환경은 `/usr/bin/python3.13 -m venv /tmp/r23-imgvenv`로 만들었다. Python 3.13.5에서 해시 강제 설치와 `pip check`를 통과했다.
- `scripts/image_tree_smoke.py`의 COPY·ignore 적용 함수로 `/tmp/r23-imgroot`에 120개 파일을 복사했다. 복사 트리에서 `PYTHONPATH=/tmp/r23-imgroot`로 `import deploy.builder_app`을 통과했다.
- 복사 트리에서 `python -m deploy.builder_app`을 루프백에 띄웠다. `scripts/builder_mcp_smoke.py`의 클라이언트로 MCP 초기화, 13개 도구 목록 조회, `gw.calendar.read` 호출에서 HTTP 200을 받았다. 읽기 판정은 `allow`였다. 끝점 검사 11개가 통과했다. 직접 기동한 서버에 종료 신호를 보내 종료 코드 0을 확인했다.
- 합성 토큰 표에 `python -m deploy.token_policy --table PATH`를 실행했다. 행위자 4명이 모두 통과했다.
- 게이트 환경은 `scripts/pinned_env.sh gate /tmp/r23-gatevenv`로 만들었다. `/tmp/r23-builder/gateway[dev]`를 편집 가능 모드로 설치했다. `pip check`와 LIVE-P718 단독 시험 1개가 통과했다.
- 두 Dockerfile은 바이트 단위로 일치한다. `git diff --stat origin/main -- gateway/` 출력은 비어 있고 현재 게이트웨이 트리 핀은 `2ede608b`이다.

## 전체 시험

두 환경에서 워크트리 루트의 `python -m pytest -q -p no:cacheprovider deploy/tests`를 실행했다. 기존 `PY`는 초기 수집에서 게이트웨이 모듈을 찾지 못해 오류 7개가 났다. 저장소 루트와 `gateway/`를 `PYTHONPATH`에 넣어 다시 실행했다.

| 환경 | 통과 | 실패 |
| --- | ---: | ---: |
| 기존 `PY`와 저장소 `PYTHONPATH` | 151 | 5 |
| `/tmp/r23-gatevenv/bin/python` | 156 | 0 |

기존 `PY`에서 LIVE-P718은 설치 버전 차이로 실패했다. LIVE-P472 두 건, LIVE-P538, LIVE-P544는 스모크 자식 프로세스의 기동 실패로 끝났다. 자식과 같은 정리된 환경에서 기존 `PY`의 `import gateway.types`가 실패함을 확인했다. 기준 커밋 `c2876837`을 별도 임시 경로에 풀어 이 다섯 건을 실행했고 같은 실패를 재현했다.

## 남은 확인

Docker가 없는 환경에서 설치, 복사 트리, 기동을 가상환경으로 확인했다. Docker 이미지 빌드와 배포 플랫폼에서의 TLS 연결 시험은 남아 있다. 토큰 강도는 생성 방식과 함께 실제 문자 빈도에 영향을 받는다. 기존 `tok_test_`와 16바이트 hex 형식은 대표 합성 입력으로 통과를 확인했다. 문자가 편중된 표는 같은 형식이어도 엔트로피 하한에 따라 거부된다.
