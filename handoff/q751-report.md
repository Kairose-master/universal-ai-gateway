보안 감사 대상

| 변경 파일 | 감사자가 확인할 지점 |
| --- | --- |
| `scripts/image_tree_smoke.py` | 이미지 복사 경계, 데모 빌더의 실제 HTTP 응답, 자식 PID 종료 |
| `gateway/tests/test_image_tree_smoke.py` | CLI 계약, 복사본의 모듈 누락과 감사 루트 재현성 |
| `security/properties.md` | LIVE-P599 정의와 시험 노드 |
| `handoff/q751-report.md` | 기동 및 HTTP 실행 증거 |

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과와 `integration/r21` 기준은 모두 `ff2b3fafebaa36f69dcce364a0bf34dc7b4b2480`이다. 동결일은 2026-12-09이다.

Dockerfile은 락 파일을 이미지 루트에, 게이트웨이 패키지·어댑터·픽스처·정책을 각 디렉터리에, 지정된 빌더 도구를 `deploy/`에 복사한다. `deploy/Dockerfile.dockerignore`는 기본 제외와 재포함 규칙을 적용하고 캐시와 비밀 이름 패턴을 후순위에서 제외한다. 기존 복사 시험의 함수는 COPY 경로를 계산하며 ignore 처리는 구현하지 않는다.

## 실제 실행

빌더 호스트는 루프백이고 포트는 운영체제가 배정한 빈 포트다. 토큰 표와 SQLite 파일은 복사 트리 옆 임시 디렉터리에 뒀다. 빌더 프로세스는 작업 디렉터리를 복사 트리로 설정하고 `-S`를 적용해 편집 가능 설치의 소스 경로 유입을 막았다. 설치된 런타임 의존성은 인터프리터의 site-packages 경로에서 읽었다.

재현 명령은 저장소 루트의 `/tmp/q694-venv/bin/python scripts/image_tree_smoke.py --json`이다. 세 번 실행해 모두 복사 파일 119개, 종료 코드 1을 얻었다. 두 번의 `cmp`가 모두 통과했고 JSON의 SHA-256은 `7c98825dfc420aa3a566156c7308e0e91c985ef98f6daa7ebe17e5a607dbb0a7`이다. 같은 명령에서 `--json`을 빼면 아래 표와 누락 모듈 이름을 출력한다.

| 단계 | 요청 | 실행 1 | 실행 2 | 실행 3 |
| --- | --- | --- | --- | --- |
| 기동 확인 | GET /healthz | PASS 200 | PASS 200 | PASS 200 |
| 광장 화면 | GET /plaza/ | FAIL 404 | FAIL 404 | FAIL 404 |
| 스타일 | GET /plaza/static/harness.css | FAIL 404 | FAIL 404 | FAIL 404 |
| 스크립트 | GET /plaza/static/harness.js | FAIL 404 | FAIL 404 | FAIL 404 |
| 초기 상태 | GET /plaza/api/state | FAIL 404 | FAIL 404 | FAIL 404 |
| A 꽂기 | POST /plaza/api/attach | FAIL 404 | FAIL 404 | FAIL 404 |
| B 꽂기 | POST /plaza/api/attach | FAIL 404 | FAIL 404 | FAIL 404 |
| C 꽂기 | POST /plaza/api/attach | FAIL 404 | FAIL 404 | FAIL 404 |
| 실행 | POST /plaza/api/advance | FAIL 404 | FAIL 404 | FAIL 404 |
| 확인 한 번 | POST /plaza/api/confirm | FAIL 404 | FAIL 404 | FAIL 404 |
| 감사 조회 | GET /plaza/api/audit | FAIL 404 | FAIL 404 | FAIL 404 |

`web/harness/api.py`가 빠져 빌더의 광장 모듈 가져오기가 실패했고 빌더가 모든 광장 요청을 404로 처리했다. 화면 파일 `web/harness/static/index.html`, `harness.js`, `harness.css`도 빠져 있다. 상태와 실행에는 `mesh/harness_plaza.py`, 감사 조회에는 `mesh/harness_audit.py`, 실제 SDK 꽂기에는 `sdk/assistant_adapters/plaza_attach.py`가 각각 필요하다. 이 파일들은 COPY 목록과 ignore 재포함 목록에 모두 없다. 첫 모듈 누락에서 요청이 끝나므로 메시 단계, SDK 꽂기 및 감사 체인은 실행되지 않았다. 세 번 모두 `audit_roots`는 빈 객체다.

## 시험과 커밋

- 수용 명령은 종료 코드 0이다. 문서 속성 검사 두 파일을 포함한 병렬 실행은 120 passed, 1 xfailed다. 실제 HTTP 시험은 같은 시드의 두 복사본을 비교하고 종료 코드 1과 누락 이름, HTTP 행을 검증한다. 광장 네 모듈의 누락과 404를 확인한 뒤 감사 루트 조회 단언에만 strict xfail 사유가 적용된다.
- `test_live_p339_m1_and_s_pins_unchanged`와 `test_live_p325_m1_twice_matches_pin`은 모두 통과했다. `scripts/ci_audit_roots.py`에서 공식 S1~S3은 3/3 일치했다.
- 변경은 점검 스크립트, 시험, 속성 정의, 이 보고서에 한정했다. 제품 코드 변경이 없어 변이 검사는 필요 없다. 전체 pytest 확인은 `scripts/ci_gate.sh --only pytest`로 실행했다.
- 스크립트 추가 `8d3f17fa082f30eb863b88257a5293ea8d077d7b`, 시험 및 LIVE-P599 정의 `34ce86cef935206b4d72f4eb43636bb154be68d0`, 도움말 및 복사 제외 보완 `5d921b11b65d730f09e851a95b7d9fbb53f5674d`.
- 실행 결과 집계 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `14d757c3c16f333d5a779f8ba03688e455e755c6`이다. 재현은 작업 시작 기준으로 수행했다.
- 전체 pytest 첫 실행은 기존 `tests/live/test_p19_isolation.py::test_p19_signer_recovers_stale_socket_and_preserves_live_listener`의 서명기 종료 대기 30초 초과로 실패했다. 같은 명령의 재실행은 1631 passed, 1 skipped, 30 xfailed로 통과했다. 기존 시험과 서명기 코드는 그대로 뒀다.
- 세 차례의 HTTP 결과와 감사 핀 확인을 기록한 보고서 커밋 SHA는 `684c6cf`다.
