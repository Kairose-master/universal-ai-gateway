보안 감사 대상

- `deploy/builder_app.py`의 오류 응답과 HEAD 처리.
- `deploy/tests/test_endpoint_check.py`의 HTTP 응답표와 반복 응답 검증.
- `security/properties.md`의 LIVE-P522 정의와 시험 연결.
- `handoff/q671-report.md`의 수정 전후 실측 결과.

작업 시작 시 `integration/r21`은 `716fe5086901c61e695a9e92286536cc2083f235`다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `4fee54f0d4d4cfaec2142fcd5118ca56ac18b493`다. 동결일은 2026-12-09다.

## 실측 조건

두 표면을 각각 루프백 19000번대 포트에 열었다. `DEMO_MODE=1`과 `write_token_table`로 생성한 임시 토큰 표를 사용했다. HTTP/1.1 소켓에서 연결 종료까지 읽어 본문을 셌다. MCP 요청은 Bearer 헤더 없이 보냈다. 데모 실행 요청은 S1, seed 42와 `X-Demo-Read-Only: 1`을 사용했고 나머지 POST는 빈 JSON 객체를 보냈다.

각 칸은 상태 · Content-Type · Content-Length/실제 본문 바이트 순서다. HEAD의 길이 수치가 다른 것은 GET 표현의 길이를 선언하고 본문을 0바이트 전송하는 HTTP 동작이다. 마지막 열은 GET과 HEAD의 헤더 이름 및 값 차이를 표시하며, 서버 시각을 담는 Date는 값 비교에서 제외했다. 각 칸을 두 번 호출해 상태와 본문 바이트를 비교했다. 각 측정을 끝낸 뒤 표에 적힌 자식 PID만 종료했다.

## 수정 전

### demo · 127.0.0.1:19671 · PID 2782330

| 경로 | GET | HEAD | POST | PUT | DELETE | OPTIONS | HEAD 헤더 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `/healthz` | 200 · application/json · 31/31 일치 | 200 · application/json · 31/0 불일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 일치 |
| `/health` | 404 · application/json · 21/21 일치 | 404 · application/json · 21/0 불일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 일치 |
| `/mcp` | 404 · application/json · 21/21 일치 | 404 · application/json · 21/0 불일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 일치 |
| `/demo/run` | 405 · application/json · 31/31 일치 | 405 · application/json · 31/0 불일치 | 200 · application/json · 11213/11213 일치 | 405 · application/json · 31/31 일치 | 405 · application/json · 31/31 일치 | 405 · application/json · 31/31 일치 | 일치 |
| `/demo/health` | 200 · application/json · 28/28 일치 | 405 · application/json · 31/0 불일치 | 405 · application/json · 31/31 일치 | 405 · application/json · 31/31 일치 | 405 · application/json · 31/31 일치 | 405 · application/json · 31/31 일치 | allow, content-length |
| `/demo/state` | 200 · application/json · 223/223 일치 | 405 · application/json · 31/0 불일치 | 405 · application/json · 31/31 일치 | 405 · application/json · 31/31 일치 | 405 · application/json · 31/31 일치 | 405 · application/json · 31/31 일치 | allow, content-length |
| `/demo/approval` | 200 · text/html; charset=utf-8 · 2343/2343 일치 | 405 · application/json · 31/0 불일치 | 405 · application/json · 31/31 일치 | 405 · application/json · 31/31 일치 | 405 · application/json · 31/31 일치 | 405 · application/json · 31/31 일치 | allow, content-length, content-security-policy, content-type, x-content-type-options |
| `/admin` | 404 · application/json · 21/21 일치 | 404 · application/json · 21/0 불일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 일치 |
| `/docs` | 404 · application/json · 21/21 일치 | 404 · application/json · 21/0 불일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 일치 |

### mcp · 127.0.0.1:19672 · PID 2782440

| 경로 | GET | HEAD | POST | PUT | DELETE | OPTIONS | HEAD 헤더 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `/healthz` | 200 · application/json · 31/31 일치 | 200 · application/json · 31/0 불일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 일치 |
| `/health` | 200 · application/json · 11/11 일치 | 404 · application/json · 21/0 불일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | content-length |
| `/mcp` | 401 · application/json · 85/85 일치 | 401 · application/json · 85/0 불일치 | 401 · application/json · 85/85 일치 | 401 · application/json · 85/85 일치 | 401 · application/json · 85/85 일치 | 401 · application/json · 85/85 일치 | 일치 |
| `/demo/run` | 404 · application/json · 21/21 일치 | 404 · application/json · 21/0 불일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 일치 |
| `/demo/health` | 404 · application/json · 21/21 일치 | 404 · application/json · 21/0 불일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 일치 |
| `/demo/state` | 404 · application/json · 21/21 일치 | 404 · application/json · 21/0 불일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 일치 |
| `/demo/approval` | 404 · application/json · 21/21 일치 | 404 · application/json · 21/0 불일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 일치 |
| `/admin` | 404 · application/json · 21/21 일치 | 404 · application/json · 21/0 불일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 일치 |
| `/docs` | 404 · application/json · 21/21 일치 | 404 · application/json · 21/0 불일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 일치 |

## 수정 후

### demo · 127.0.0.1:19675 · PID 2785522

| 경로 | GET | HEAD | POST | PUT | DELETE | OPTIONS | HEAD 헤더 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `/healthz` | 200 · application/json · 31/31 일치 | 200 · application/json · 31/0 불일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 일치 |
| `/health` | 404 · application/json · 21/21 일치 | 404 · application/json · 21/0 불일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 일치 |
| `/mcp` | 404 · application/json · 21/21 일치 | 404 · application/json · 21/0 불일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 일치 |
| `/demo/run` | 405 · application/json · 30/30 일치 | 405 · application/json · 30/0 불일치 | 200 · application/json · 11213/11213 일치 | 405 · application/json · 30/30 일치 | 405 · application/json · 30/30 일치 | 405 · application/json · 30/30 일치 | 일치 |
| `/demo/health` | 200 · application/json · 28/28 일치 | 200 · application/json · 28/0 불일치 | 405 · application/json · 30/30 일치 | 405 · application/json · 30/30 일치 | 405 · application/json · 30/30 일치 | 405 · application/json · 30/30 일치 | 일치 |
| `/demo/state` | 200 · application/json · 223/223 일치 | 200 · application/json · 223/0 불일치 | 405 · application/json · 30/30 일치 | 405 · application/json · 30/30 일치 | 405 · application/json · 30/30 일치 | 405 · application/json · 30/30 일치 | 일치 |
| `/demo/approval` | 200 · text/html; charset=utf-8 · 2343/2343 일치 | 200 · text/html; charset=utf-8 · 2343/0 불일치 | 405 · application/json · 30/30 일치 | 405 · application/json · 30/30 일치 | 405 · application/json · 30/30 일치 | 405 · application/json · 30/30 일치 | 일치 |
| `/admin` | 404 · application/json · 21/21 일치 | 404 · application/json · 21/0 불일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 일치 |
| `/docs` | 404 · application/json · 21/21 일치 | 404 · application/json · 21/0 불일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 일치 |

### mcp · 127.0.0.1:19676 · PID 2785626

| 경로 | GET | HEAD | POST | PUT | DELETE | OPTIONS | HEAD 헤더 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `/healthz` | 200 · application/json · 31/31 일치 | 200 · application/json · 31/0 불일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 일치 |
| `/health` | 200 · application/json · 11/11 일치 | 200 · application/json · 11/0 불일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 일치 |
| `/mcp` | 401 · application/json · 85/85 일치 | 401 · application/json · 85/0 불일치 | 401 · application/json · 85/85 일치 | 401 · application/json · 85/85 일치 | 401 · application/json · 85/85 일치 | 401 · application/json · 85/85 일치 | 일치 |
| `/demo/run` | 404 · application/json · 21/21 일치 | 404 · application/json · 21/0 불일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 일치 |
| `/demo/health` | 404 · application/json · 21/21 일치 | 404 · application/json · 21/0 불일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 일치 |
| `/demo/state` | 404 · application/json · 21/21 일치 | 404 · application/json · 21/0 불일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 일치 |
| `/demo/approval` | 404 · application/json · 21/21 일치 | 404 · application/json · 21/0 불일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 일치 |
| `/admin` | 404 · application/json · 21/21 일치 | 404 · application/json · 21/0 불일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 일치 |
| `/docs` | 404 · application/json · 21/21 일치 | 404 · application/json · 21/0 불일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 404 · application/json · 21/21 일치 | 일치 |

## 감사 확인 지점

- `deploy/builder_app.py`에서 데모의 허용되지 않은 메서드는 기존 405 상태와 `Allow` 헤더를 반환하며 본문은 `{"error":"method_not_allowed"}`다. 조회 경로의 `Allow`에 HEAD를 추가했다. 데모 조회 세 경로와 MCP `/health`는 HEAD를 GET 조회로 위임한 뒤 응답 본문을 비운다. 두 표면의 실측에서 모든 HEAD가 GET과 같은 상태와 비교 대상 헤더를 반환했다.
- `deploy/tests/test_endpoint_check.py::test_live_p522_builder_response_matrix`는 표면당 서버 하나에서 54개 조합을 두 번 호출한다. 소켓 수신 바이트로 HEAD의 빈 본문과 GET의 길이를 검사한다. 공식 S1 기대 루트는 기존의 `EXPECTED_V3`를 참조한다.
- `deploy/endpoint_check.py`와 겹치는 칸은 표면별 10개다. 두 표면에서 `GET /healthz`, `HEAD /healthz`, `GET /health`, `POST /mcp`, `POST /demo/run`, `GET /demo/state`, `GET /demo/health`, `GET /demo/approval`, `GET /admin`, `GET /docs`를 이미 점검한다. 이 스크립트는 추가로 허용 목록 밖 Host의 `GET /healthz`도 검사한다.
- 측정한 MCP 응답은 Bearer 없는 요청의 인증 거절이다. 인증된 MCP 스트림과 HTTP 파서가 앱에 전달하기 전에 거절한 요청은 표의 범위 밖이다.
- gateway 제품 코드와 기존 기대값을 수정하지 않았으므로 변이 검사는 필요하지 않다. M1 18단계 감사 루트와 공식 S1~S3 핀에 해당하는 파일의 변경이 없다.

## 커밋

- `b43d1ceb971860bb486e04d004abde4e12def4ba` 빌더 응답 수정.
- `c0e37edd6610f1f8ff911c0cd84ef92ff43d668d` LIVE-P522 정의와 회귀 시험.

## 검증 결과

- `/home/box/gate-venv-t/bin/python -m pytest deploy -q -n 4`에서 58개가 통과했다.
- `test_docs_property_ids_defined.py`와 `test_design_docs_property_refs.py`를 배포 시험과 함께 같은 인터프리터 및 워커 수로 실행했으며 종료 코드는 0이었다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`에서 1600개가 통과했다. 실패와 오류는 0개이며 건너뜀은 1개다.
- 표의 빌더 PID 네 개가 모두 종료됐다. 작업 브랜치는 `q671-builder-error-responses`다.
