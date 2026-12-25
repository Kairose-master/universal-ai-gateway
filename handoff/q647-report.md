보안 감사 대상

- `deploy/tests/test_dockerfile_copy_imports.py`에서 Dockerfile의 COPY 원본과 대상 경로를 재현하고 하위 프로세스의 종료 코드를 검사한다.
- `handoff/q647-report.md`에 시험 결과와 커밋을 기록한다.
- 감사 지점은 저장소 밖에서의 모듈 해석, 임시 토큰 표와 SQLite 경로, 파일 누락 시 실패 메시지다.

작업 시작 시 `integration/r21`은 `72748be6854b4b15504800098026dc45dfb94617`이다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `c84a10f0cf5960ba687b478c92ef6d7acac22d64`이다. 동결일은 2026-12-09다.

속성 ID는 (속성 ID 없음)이다. 변이 검사는 시험 파일만 추가하므로 필요 없다.

시험 커밋은 `9bf8805c5629eb7904037c3fb0b4b5f9ccbf9c20`이다.

하위 프로세스는 임시 복사본을 작업 디렉터리로 사용한다. 빌더 모듈을 임포트한 뒤 `build_app()`을 호출해 지연 임포트와 초기화를 실행한다. `-S`로 편집 가능 설치의 소스 경로 유입을 차단하고 시험 환경의 패키지 디렉터리를 명시한다. 토큰 표는 `deploy/local_support.py`의 도우미로 만들고 SQLite는 별도의 임시 경로를 사용한다.

| 검증 | 결과 |
| --- | --- |
| `python -m pytest deploy/tests/test_dockerfile_copy_imports.py -q -n 4` | 1개 통과. 빌더 앱 초기화와 endpoint 점검 명령 모두 종료 코드 0. |
| 임시 복사본에서 파일 하나를 빼면 실패 | 복사 직후 `deploy/endpoint_check.py` 하나를 삭제하는 pytest 플러그인을 주입해 재실행했다. 1개 실패. `--help`가 종료 코드 2를 반환했고 실패 메시지에 누락 경로가 표시됐다. |
| 빌더 모듈 의존 파일 누락 | 별도 임시 복사본에서 `adapters/mcp_server.py` 하나를 삭제했다. 빌더 초기화가 종료 코드 1을 반환했고 실패 메시지에 `adapters/mcp_server.py`가 누락 파일 후보로 표시됐다. |
| `python -m pytest deploy -q -n 4` | 56개 통과. |
| `python -m pytest deploy -q` | 56개 통과. |
| `scripts/ci_gate.sh --only pytest` | PASS. 1515개 통과, 1개 건너뜀, 실패 및 오류 0개. |

pytest와 CI 게이트는 `/home/box/gate-venv-t/bin/python`을 사용했다.
