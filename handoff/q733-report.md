보안 감사 대상

- `deploy/builder_app.py`에서 Host 검사 뒤 데모 표면에만 광장 접두사를 허용한다. 기존 리터럴 경로 허용 목록과 로그 경로 마스킹은 유지한다.
- `deploy/tests/test_builder_plaza.py`와 `security/properties.md`에서 LIVE-P574의 라우팅, 경계 응답과 이미지 파일 규칙을 대조한다.
- `deploy/BUILDER.md`에서 데모 표면의 광장 경로를 확인한다.
- `deploy/Dockerfile`의 COPY 대상과 `deploy/Dockerfile.dockerignore`의 컨텍스트 허용 목록을 대조한다.

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `c9b104425034feba49280dba40ca22e459713a04`다. `integration/r21`의 같은 커밋에서 `q733-harness-builder-mount`를 만들었다. `f10a873`은 기준의 조상이다. 동결은 2026-12-09다.

`main()`의 HostCheck 안쪽에서 `BuilderApp.__call__`이 경로를 허용하고, POST 시간 제한 안의 `_forward`가 선언 길이와 수신 길이를 검사한다. 광장 위임은 이 두 지점을 사용한다. `/demo/run`은 계속 전용 본문 경계와 요약 처리를 사용한다. 로그는 기존 네 필드를 유지한다.

`deploy/Dockerfile.dockerignore`는 `**`로 시작하고 `mesh/`, `web/`, `sdk/`를 다시 포함하지 않는다. Dockerfile COPY 줄만으로는 해당 입력을 빌드 컨텍스트에 넣을 수 없다. 이 작업 사본에는 계약의 하네스 모듈과 화면 파일도 아직 없다.

## 연결과 감사 지점

`deploy/builder_app.py`는 데모의 `/plaza/` 접두사에서만 `web.harness.api`를 지연 임포트한다. API 모듈 또는 상위 패키지가 없으면 기존 404를 보낸다. 모듈 내부의 의존성 오류는 전파한다. API의 `RunStore(workdir)`를 빌더마다 첫 요청에 한 번 만들고, API 계약의 메서드·경로·본문·저장소를 전달한다. 작업 디렉터리는 빌더가 소유한 임시 디렉터리다. 시드는 하네스의 고정값 42를 따른다.

광장 본문은 선언 길이와 수신 길이 모두에서 `min(BUILDER_MAX_BODY_BYTES, 4096)`를 검사한다. POST의 기존 시간 상한은 본문 수신과 응답 대기에 적용한다. 동기 API 호출이 진행 중일 때 시간 상한으로 504가 나가도 호출은 완료될 수 있다. 저장소는 그 호출이 끝날 때까지 다음 광장 요청에 잠겨 있다. 보안 판정과 감사 자료 생성은 하네스에 위임한다.

`deploy/tests/test_builder_plaza.py`는 LIVE-P574에 연결한다. 표면·Host 검사, 응답 전달, 선언·스트리밍 본문 상한, POST 504, 모듈 부재 시 404, 기존 경로 응답과 이미지 파일 규칙을 확인한다. `deploy/BUILDER.md`의 노출 표에 광장 행을 추가했다.

## 루프백 HTTP 확인

기준 커밋의 빌더와 현재 빌더를 별도 프로세스로 실행했다. 현재 demo와 mcp에는 같은 계약의 모의 `web.harness.api.handle`과 저장소를 주입했다. 기준과 비교할 때 전송 시각을 담는 HTTP `Date` 헤더를 제외했다. 기동한 PID 50415, 50602, 50782, 50905에 각각 SIGTERM을 보내 종료 코드 0을 확인했다.

| 요청 | 실제 상태 | 실제 결과 |
| --- | --- | --- |
| `GET /healthz`, 0바이트 | 200 | 기준과 헤더·본문 일치, 31바이트 |
| `HEAD /healthz`, 0바이트 | 200 | 기준과 헤더·본문 일치, 0바이트 |
| `GET /demo/health`, 0바이트 | 200 | 기준과 헤더·본문 일치, 28바이트 |
| `GET /demo/approval`, 0바이트 | 200 | 기준과 헤더·본문 일치, 2343바이트 |
| `POST /demo/run`, 27바이트 | 200 | 기준과 헤더·본문 일치, 11312바이트 |
| `GET /demo/state`, 0바이트 | 200 | 기준과 헤더·본문 일치, 227바이트 |
| `GET /demo/run`, 0바이트 | 405 | 기준과 헤더·본문 일치, 30바이트 |
| `POST /demo/run`, 1바이트 | 400 | 기준과 헤더·본문 일치, 29바이트 |
| `POST /demo/run`, 1025바이트 | 413 | 기준과 헤더·본문 일치, 35바이트 |
| `GET /plaza/api/state`, 0바이트 | 200 | `{"attached":{},"done":false,"seed":42}` |
| `POST /plaza/api/attach`, 38바이트 | 200 | `{"adapter":"openai","owner":"owner-A"}` |
| `GET /plaza/api/state`, 0바이트 | 200 | `{"attached":{"owner-A":"openai"},"done":false,"seed":42}` |
| `POST /plaza/api/attach`, 1바이트 | 400 | `{"error":"invalid_json"}` |
| `POST /plaza/api/attach`, 4097바이트 | 413 | `{"error":"body_too_large"}` |
| `POST /plaza/api/state`, 0바이트 | 405 | `{"error":"method_not_allowed"}` |
| `GET /plaza/api/state`, 허용 목록 밖 Host | 400 | `{"error":"invalid_host"}` |
| MCP `GET /plaza/api/state` | 404 | `{"error":"not_found"}` |
| MCP `POST /plaza/api/attach` | 404 | `{"error":"not_found"}` |
| API 모듈 없음, `GET /plaza/api/state` | 404 | `{"error":"not_found"}` |

## 이미지 파일 목록

Docker 실행 파일이 없어 COPY 목록 계산으로 대체했다. `github.com/moby/patternmatcher` v0.6.0으로 Dockerfile 전용 ignore를 적용했다. 추적 파일 중 기존 COPY 입력은 119개가 포함되고 제외는 0개다. COPY 배치 시험에서 시험 파일과 비밀 이름 파일은 각각 0개다. 기존 이미지 배치의 초기화·점검 명령 시험도 배포 시험에 포함해 통과했다.

| 경로 | COPY 배치 파일 수 | 컨텍스트 확인 |
| --- | ---: | --- |
| `mesh/` | 0 | 추적 파일 82개 모두 제외 |
| `web/harness/` | 0 | 작업 사본에 모듈이 없으며 계약의 `api.py`와 `static/index.html` 후보 경로도 제외 |
| `sdk/` | 0 | 추적 파일 37개 모두 제외 |

하네스 이미지 포함은 미완료다. 병렬 모듈 병합 뒤 COPY 목록과 Dockerfile 전용 ignore 허용 목록을 함께 수정해야 한다. 이 브리프의 변경 범위는 Dockerfile의 COPY 줄로 제한되어 있어 이미지 파일은 수정하지 않았다.

## 시험과 커밋

- `python -m pytest deploy -q -n 4`는 지정 가상환경과 저장소의 `PYTHONPATH`로 실행해 98개가 통과했다. 기존 이미지 시험과 공식 S1~S3 고정 루트 시험을 포함한다.
- `gateway/tests/test_docs_property_ids_defined.py`와 `gateway/tests/test_design_docs_property_refs.py`는 통과했다.
- `gateway/tests/test_demo_bundle.py::test_m1_recording_roots_repeat`는 통과했다. 시드 42로 두 번 실행한 M1 18단계의 감사 루트가 기록 핀과 일치했다.
- `scripts/ci_gate.sh --only pytest`는 1624개 통과, 1개 건너뜀, 실패·오류 0개다.
- `gateway/gateway` 변경이 없어 변이 검사 대상이 없다.
- 보고서 초안 `48c3928021e5c8ed0570be8c9f5db2ec62fa0c44`, 빌더 위임과 노출 경로 문서 `e1caa44ed3af78c8fd133462793dbb304a3a98fe`, LIVE-P574 정의와 시험 `4283cfde17fe602aba75941713abf9c581e687ed`.
- 루프백 및 이미지 목록 검증 보고서 커밋은 `463a9ab7216ae064b55177e0c8f6d78e236ebd92`다.
