# r23-w1 빌더 MCP 세션 격리

## 변경 파일

- `deploy/session_isolation.py`, `deploy/builder_app.py`에 MCP 세션별 게이트웨이, 임시 SQLite, `extras`, 상한 및 유휴 정리를 연결했다. MCP 2.3의 `ctx.session`은 요청별 프록시여서 프록시가 가리키는 연결 객체를 약한 참조 키로 쓴다.
- `deploy/tests/test_session_isolation.py`, `deploy/tests/test_demo_tools.py`, `security/properties.md`에 LIVE-P760, LIVE-P761과 재사용한 Streamable HTTP 세션 도우미를 추가했다.
- `deploy/tests/test_builder_app.py`의 `test_aliased_availability_preserves_audit_tool`과 `test_mcp_sessions_repeat_tool_results`에 `BUILDER_SESSION_ISOLATION=0`을 지정했다. 기존 감사 기록과 멱등 재생 기대값을 유지했다.
- `deploy/BUILDER.md`에 환경 변수 세 개와 새 세션의 상태 초기화를 기록했다.
- `.dockerignore`와 `deploy/Dockerfile.dockerignore`의 빌드 컨텍스트에 새 모듈을 추가했다.

## 커밋

| 해시 | 변경 |
| --- | --- |
| `1c0b7bbb` | 작업 보고서 초안 |
| `fa51c68f` | 세션 격리 구현 |
| `e6aed1dc` | MCP 요청 프록시의 연결 객체를 키로 사용 |
| `a0ba11a6` | LIVE-P760 및 LIVE-P761 시험과 속성 등록 |
| `ea518e90` | 빌더 설정 문서 |
| `1d6e8f29` | 공유 상태 회귀 시험의 격리 해제 |
| `0fcacd8c` | 세션 도우미의 핸드셰이크 버전 확인 유지 |
| `98f262a9` | Docker 빌드 컨텍스트에 새 모듈 포함 |

## 검증

워크트리 루트에서 지정된 가상환경 Python과 `PYTHONPATH`의 워크트리 `gateway` 및 루트 경로를 사용했다.

| 시험 | 결과 |
| --- | --- |
| `pytest -q -p no:cacheprovider deploy/tests/test_session_isolation.py` | 2 통과 |
| `pytest -q -p no:cacheprovider deploy/tests/test_demo_tools.py deploy/tests/test_session_isolation.py deploy/tests/test_builder_app.py` | 33 통과 |
| `pytest -q -p no:cacheprovider deploy/tests` | 143 통과, 6 실패 |
| `pytest -q -p no:cacheprovider`와 `gateway/tests`의 파일명에 `builder` 또는 `mcp`가 있는 시험 19개 | 171 통과, 4 예상 실패 |
| 스모크 하위 프로세스에만 워크트리 `PYTHONPATH`를 추가한 별도 실행 | 5단계 통과 |

LIVE-P760은 공식 S3에서 대기 승인 3건과 네 번째 요청 거부를 확인한 뒤 두 번째 세션에서 같은 요청이 승인 대기로 진행되는지 확인한다. 고정 데모 `Gateway`의 기본 승인 상한은 비활성이므로 이 시험에서 3건과 60초당 5건의 한도를 주입했다. 메모리 시험은 공식 S1에서 쓰고, 시험 중 각 묶음의 메모리를 보존한 채 공식 S2의 서명된 읽기 계획을 적재한다.

`git diff --stat origin/main -- gateway/` 출력은 비어 있다. `gateway/` 트리 핀은 `2ede608b`이며 회귀 JSON 변경은 없었다. `git diff --check origin/main`을 통과했다.

## 남은 문제

- `test_dockerfile_copy_imports`는 이미지 파일 목록에 `deploy/session_isolation.py`가 빠져 실패했다. 루트와 배포 Dockerfile의 COPY 반영은 통합 단계 작업이다.
- `test_live_p718_gateway_dependency_pins`는 지정된 가상환경의 설치 버전이 `constraints-gateway.txt`와 달라 실패했다. 차이에는 `httpcore2`, `fastapi`, `idna`가 포함된다.
- `test_live_p472_smoke_uses_demo_endpoint_result`의 두 경우와 `test_live_p538_smoke_local_json`, `test_live_p544_smoke_only`는 스모크 하위 프로세스의 환경에서 `adapters` 또는 `gateway.api`를 찾지 못했다. 같은 하위 프로세스 환경에서 가져오기 실패를 재현했다.
