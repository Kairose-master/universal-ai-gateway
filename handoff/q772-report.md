보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `deploy/link_routes.py` | GET만 받는다. 다른 메서드는 405, Allow는 GET이다. 확인·서명 실행 입력이 없다. 본문은 공개 요약만 담고 값을 이스케이프한다. `--help`는 usage를 출력하고 종료 코드 0이다. |
| `deploy/builder_app.py` | `BUILDER_LINK_ROUTES=1`일 때만 경로를 허용하고 처리기를 연결한다. 허용 조건 한 줄, 디스패치 분기, `build_app`의 연결이 추가분이다. 본문 상한, POST 시간 상한, Host 검사는 기존 경로다. 기본값에서 `link_app`은 None이다. |
| `deploy/tests/test_link_routes.py` | LIVE-P619 시험. 읽기 전용, 이스케이프, 금지 값 부재, 기본 모드의 404, 시드 42 감사 요약 두 회. |
| `deploy/BUILDER.md` | 경로 표와 환경 변수 설명 한 단락. |
| `deploy/env_template.py` | 선택 변수 `BUILDER_LINK_ROUTES` 한 줄. 출력 형식은 기존과 같다. |
| `security/properties.md` | LIVE-P619 정의와 시험 노드. |
| `handoff/q772-report.md` | 이 문서. |

작업 시작에 실행한 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `3ed28fa8bf4267492ec17bff4f5707869090e26d`이다. 보고서 작성 시점의 같은 명령은 `344f705a07cebe9f242cffe7235921fc64ec7d4f`이다. 작업 사본 `q772-builder-link-routes`의 부모는 작업 시작 시점의 `integration/r21`인 `b7098ac5b148c7ab1e6ebecb3792e2c4c13c5398`이다. `f10a873`은 그 부모와 작업 시작 시점 wt-r21의 조상이다. 동결은 2026-12-09다. 커밋은 이 브랜치에만 있다.

속성 ID는 LIVE-P619이다. 추가 속성 ID는 (속성 ID 없음)이다. 같은 시드로 두 번 돌려 감사 루트를 보는 시험은 `deploy/tests/test_link_routes.py::test_live_p619_same_seed_same_audit_root` 한 건이다.

## 공개 값과 비공개 값

읽은 코드는 `gateway/gateway/demo_approval.py`의 `render_approval`·`render_bundle_section`, `gateway/gateway/api.py`의 `GET /demo/approval`·`GET /demo/state`, `deploy/builder_app.py`의 경로 허용 목록·본문 상한 65536바이트·POST 시간 상한 30초, `gateway/gateway/approval.py`의 `PendingStore.pending_snapshot`, `gateway/gateway/audit.py`의 `verify_chain`·`AuditLog.audit_root`이다.

| 구분 | 값 | 근거 |
| --- | --- | --- |
| 공개 | 상태 `대기` `확인됨` `거부됨` `없음` | 확인 화면이 보일 상태 어휘 |
| 공개 | 도구 이름 | `pending_snapshot`의 `tool`. 예: `gw.payment.create` |
| 공개 | 단계 | `pending_snapshot`의 `transition_id`. 예: `PAY` |
| 공개 | 해시 앞 8자 | `sha256:` 다음 16진수 8자. 확인 화면 본문에만 둔다 |
| 공개 | 사유 코드 | `t2`는 `pending_owner_approval`, `declassify`는 `held_pending_declassification`, 확인은 `ok`, 거부는 승인 실패 코드 |
| 공개 | 확인할 주인 | `resource_owner` 또는 `approver_id`. 예: `owner-A` |
| 공개 | 감사 행 수, 체인 검증 결과, 노드별 루트 앞 16자 | `verify_chain` 결과와 `audit_root[:16]`. 접두사 `sha256:`을 포함한 16자다 |
| 비공개 | 개인 원문 | 일정 문장, 메시지 본문, 수취인, 금액. `PendingAction.caveats`와 `/demo/state`의 memory |
| 비공개 | 서명값 | 승인 레코드, `Capability.record`, 서명 16진수, nonce, 공개키 |
| 비공개 | 토큰 | `Authorization` 값, 토큰 표 |
| 비공개 | 전체 해시 | `action_hash`, `audit_root`, `ir_hash`, `args_hash` 전체. 기존 승인 화면의 묶음 목록은 행동 해시 전체를 보여 주므로 이 경로의 본문에는 앞부분만 둔다 |
| 비공개 | 내부 경로 | 저장소 경로, 픽스처 경로, SQLite 경로 |
| 비공개 | 시각과 요청 경로 | `expires_at`, 벽시계, `/link/...` 원문. 데모 상태의 seed·marking·카운터도 넣지 않는다 |

`GET /demo/approval`은 S3 미리보기 HTML이고 금액, 수취인, 수신처, IR 해시 `sha256:` 다음 12자, 묶음 행동 해시 전체를 담는다. `GET /demo/state`는 마지막 런의 memory 스냅샷을 담을 수 있다. 새 경로는 위 공개 행만 만든다.

식별자는 행동 해시 16진수의 앞 16자이다. 경로 검사는 `^[A-Za-z0-9_-]{8,64}$`이다. 같은 16자에 행동 해시가 둘이면 그 식별자는 목록에서 빠지고 404이다. 주인·도구·단계가 안전한 문자 집합 밖이면 그 행은 빠진다. 감사 노드 이름과 루트 앞 16자가 형식을 벗어나면 그 노드는 빠진다.

## 실서버 응답

MCP 표면, `DEMO_MODE=1`, `GATEWAY_SCENARIO=S3`, `BUILDER_LINK_ROUTES=1`, 바인드 `127.0.0.1`의 빈 포트에서 `python -m deploy.builder_app`을 실행했다. 준비 로그는 `builder-ready mode=demo port=40959 endpoints=3`이다. 토큰 표는 임시 파일이고 값은 이 문서에 없다. `gw.payment.quote`는 `allow/ok`, `gw.payment.create`는 `pending/pending_owner_approval`이다. 같은 인자의 로컬 게이트웨이 대기 1건에서 해시 앞 8자 `b615afba`를 읽었고 확인 화면이 그 값을 보였다. 프로세스는 PID 1219407만 종료했다. 이 측정은 커밋 `8bb5908`에 있다. 그 뒤 커밋은 도움말 진입점과 시험·속성 정의이고 응답 바이트는 같다.

| 요청 | 상태 | 헤더 | 본문 요약 |
| --- | --- | --- | --- |
| `GET /link/confirm/<id>` | 200 | `text/html; charset=utf-8`, `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, 길이 536 | 대기. owner-A가 `gw.payment.create`의 PAY를 확인해야 한다. 해시 `b615afba`. 사유 `pending_owner_approval`. CLI 안내 한 문장 |
| 같은 확인 GET 한 번 더 | 200 | 위 헤더와 같음 | 본문 SHA-256 앞 16자 `fa0f00ba7b7143b1`로 첫 응답과 같음 |
| `GET /link/audit` | 200 | 같은 보안 헤더, 길이 227 | 행 수 3. 체인 검증 통과. 노드 S3 루트 앞 16자 `sha256:ec27dce3b` |
| 같은 감사 GET 한 번 더 | 200 | 위 헤더와 같음 | 본문 SHA-256 앞 16자 `ff6f1a24bb53f072`로 첫 응답과 같음 |
| `GET /link/audit`, `Accept: application/json` | 200 | `application/json; charset=utf-8`, `no-store`, `nosniff`, 길이 54 | 키 `nodes`, `ok`, `rows`. `ok` true, 행 수 3, S3 접두 동일 |
| `GET /link/confirm/missing1` | 404 | HTML, `no-store`, `nosniff` | 상태 없음. 식별자 문자열 0건 |
| `GET /link/confirm/abcd.efg` | 404 | HTML, `no-store`, `nosniff` | 형식 안내. 식별자 문자열 0건. 없음 페이지와 본문이 다름 |
| `POST /link/audit` | 405 | `Allow: GET`, `no-store`, `nosniff` | 수신 메서드는 GET. 요청 본문 카나리 0건 |
| `POST /link/audit` 65537바이트 | 413 | `application/json` | `{"error":"body_too_large"}` |
| `GET /link/audit`, Host `evil.example` | 400 | `application/json` | `{"error":"invalid_host"}` |
| `GET /healthz` | 200 | `application/json` | `{"ok":true,"mode":"demo-fixed"}` |

플래그를 끈 프로세스는 포트 56077, 준비 로그 `builder-ready mode=demo port=56077 endpoints=3`, PID 1220473만 종료했다. `GET /link/audit`, `GET /link/confirm/abcdefgh`, `GET /no-such-path`는 모두 404이고 본문은 `{"error":"not_found"}`로 같다. `GET /healthz` 본문은 플래그를 켠 프로세스와 같다.

확인 본문에서 수취인, 금액 `30000`, 토큰, `sha256:` 접두, 16자 식별자, 전체 해시는 0건이다. 감사 본문에서 토큰과 전체 해시는 0건이다. 본문은 상태 요약이다. 모듈이 붙이는 헤더는 content-type, content-length, cache-control, x-content-type-options이다. 실서버에서는 Uvicorn이 Date를 덧붙였다.

## 시험

작업 사본에서 실행했다.

| 명령 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest deploy -q -n 4` | 119 passed, 69.47s, 종료 코드 0 |
| `PYTHONPATH=gateway:.` 로 같은 배포 시험 | 119 passed, 76.37s, 종료 코드 0. 이 경로는 작업 사본의 gateway 패키지를 쓴다 |
| `gateway/tests/test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_properties_table_format.py`, `test_properties_test_paths.py`, `test_properties_nodes_exist.py`, `test_scripts_help.py` | 수집 121건, 종료 코드 0 |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` | 2026-12-04T16:06:20+09:00 시작, 16:09:46 종료, 206초. 1657 passed, 0 failed, 1 skipped, 0 errors. OVERALL PASS. mutants 단계는 `--only pytest`로 빠졌다 |

첫 배포 시험은 가상환경의 편집 가능 설치가 gateway를 wt-r21에서 연다. 두 번째 실행과 `ci_gate.sh`는 이 작업 사본의 gateway를 연다. 두 배치 모두 종료 코드 0이다.

M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험의 기대값은 그대로다. 기대값이 어긋난 기존 시험은 없다. `mesh/rules`와 `mesh/tests/test_rules_registry.py`는 그대로다.

`deploy/Dockerfile`의 COPY 목록에 `deploy/link_routes.py`는 없다. 플래그 기본값은 미설정이라 이미지의 `build_app`은 이 모듈을 불러오지 않는다. Dockerfile은 수정 범위 밖이다.

## 변이 검사

제품 코드 `gateway/gateway`의 변경은 없다. 변이 검사는 필요하지 않다. `ci_gate.sh`의 mutants 단계, `run_mutants.py`, `ci_mutants_sharded.py`는 실행하지 않았다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다.

## 구현 커밋

| 내용 | SHA |
| --- | --- |
| 공개 값 표 | `068d27af8b56041d707e62fcdd60c9fd6504e564` |
| `deploy/link_routes.py` | `dced39894c5501d5193b357d6dc34a11d340b325` |
| 빌더 연결, `deploy/BUILDER.md`, `deploy/env_template.py` | `b17cb0f16ac771153c1283a1613f8b6512478c8a` |
| 실서버 응답 표 | `8bb5908a2b8967b75c145823770604244edbef0f` |
| `link_routes` 도움말 | `442ed5e32d5faae832040b452159ec9bac63dcab` |
| LIVE-P619 시험과 속성 정의 | `da88b3a5bfed6179d3a567e68aefceb1f696248c` |
| 시험 결과와 이 문서 | `05e9182d4080bd2cb0115bb232127a68035b80c5` |
