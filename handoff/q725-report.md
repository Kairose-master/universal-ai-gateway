보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `deploy/env_template.py` | 변수 목록, 출력 재현성, 진단의 값 비노출 |
| `deploy/tests/test_env_template.py` | CLI 종료 코드와 진단 출력 |
| `security/properties.md` | LIVE-P566과 시험 노드 |
| `handoff/builder-env-template.md` | 템플릿 생성과 검증 절차 |
| `handoff/q725-report.md` | 기준 커밋, 조사, 실측 결과 |

작업 시작 시 `wt-r21` HEAD와 `integration/r21` 기준은 모두 `6e4bccb7b0ad8a8d3d319647c96d90e3ed9482e9`이다.
동결일은 2026-12-09이다.

## 환경 변수 조사

필수는 기본 MCP 표면을 저장소에서 직접 기동하는 기준이다. Docker 이미지의 설정은 기본값 열에 함께 적었다. 실제 배포에서 설정한 값과 토큰 표 내용은 기록하지 않았다.

| 이름 | 필수 여부 | 소스 기본값 | 쓰임과 확인 위치 |
| --- | --- | --- | --- |
| `BUILDER_MAX_BODY_BYTES` | 선택 | `65536` | `builder_app.py` 요청 본문 상한. `env_check.py`에서 정수 검사. |
| `BUILDER_MCP_SERVER_NAME` | 선택 | 빈 값 | `builder_app.py` MCP 초기화 응답의 서버 이름 재정의. |
| `BUILDER_PORT` | 선택 | `8765` | `builder_app.py` 리슨 포트. `env_check.py`에서 정수 검사. `startup_check.py`에서 바인드 가능 여부 검사. |
| `BUILDER_REQUEST_LOG` | 선택 | 미설정 시 비활성 | `builder_app.py` 요청 요약 로그 활성화. |
| `BUILDER_REQUEST_TIMEOUT_SECONDS` | 선택 | `30` | `builder_app.py` POST 처리 시간 상한. `env_check.py`에서 정수 검사. |
| `BUILDER_SURFACE` | 선택 | `mcp` | `builder_app.py`, `env_check.py`, `run_local.sh`에서 MCP 또는 데모 표면 선택. |
| `BUILDER_TOOL_NAME_ALIAS` | 선택 | 미설정 시 비활성 | `builder_app.py` MCP 도구 이름 별칭 활성화. 빈 값 설정은 `env_check.py`에서 거부한다. |
| `DEMO_MODE` | 필수 | 직접 기동 시 없음, Docker에서 `1` | `builder_app.py`, `env_check.py`, `gateway/demo.py`에서 고정 데모 기동 조건 검사. |
| `FORWARDED_ALLOW_IPS` | 선택 | `127.0.0.1,::1` | Uvicorn `Config`가 읽는 전달 헤더 신뢰 주소 목록. |
| `GATEWAY_ALLOWED_HOSTS` | 선택 | `localhost,127.0.0.1` | `builder_app.py`의 Host 헤더 허용 목록. |
| `GATEWAY_AUDIT_CHECKPOINT_EVERY` | 선택 | `100` | `gateway/audit_file.py`에서 파일 감사 체크포인트 간격 설정. |
| `GATEWAY_AUDIT_PATH` | 선택 | 미설정 시 파일 감사 비활성 | `gateway/audit_file.py`의 파일 감사 경로. |
| `GATEWAY_AUDIT_PUBLIC_KEY_HEX` | 파일 감사 사용 시 필수 | 빈 값 | `gateway/audit_file.py`의 감사 서명 검증 공개키. |
| `GATEWAY_AUDIT_SIGNER_SOCKET` | 파일 감사 사용 시 필수 | 빈 값 | `gateway/audit_file.py`의 감사 서명기 소켓. |
| `GATEWAY_BROWSER` | 선택 | 모의 브라우저 | `adapters/browser.py`의 MCP 브라우저 어댑터 선택. |
| `GATEWAY_CONNECTION_TOKEN` | 필수 | 없음 | `gateway/demo.py`, `gateway/types.py`의 토큰 표. `env_check.py`는 존재 여부를 확인하고 두 점검의 `--strict`는 파일 메타데이터를 확인한다. |
| `GATEWAY_EXTERNAL_TOOLS` | 선택 | `gateway/policies/external_tools.json` | `gateway/demo_views.py`의 데모 화면 도구 등록부 경로. 로컬 실행기는 설정을 해제한다. |
| `GATEWAY_MCP_HTTP_HOST` | 선택 | 직접 기동 시 `127.0.0.1`, Docker에서 `0.0.0.0` | `builder_app.py` 리슨 주소. `env_check.py`에서 공백 검사. |
| `GATEWAY_OWNER_PUBKEYS` | 선택 | 별도 키 없음 | `gateway/crypto.py`의 MCP 소유자 공개키 추가 설정. 로컬 실행기는 설정을 해제한다. |
| `GATEWAY_SCENARIO` | 선택 | `S1` | `adapters/mcp_server.py` 공식 시나리오 선택. `builder_app.py`에서 LIVE를 거부하고 `env_check.py`에서 S1~S3을 검사한다. |
| `GATEWAY_SQLITE_PATH` | 기본 MCP 표면에서 필수 | 직접 기동 시 없음, Docker에서 `/tmp/gateway.sqlite3` | `gateway/enforce.py`의 멱등 결과와 승인 nonce 저장. `startup_check.py`는 미설정 시 시스템 임시 디렉터리의 쓰기 가능 여부를 검사한다. 데모 표면의 공식 실행은 메모리 저장소를 사용한다. |
| `PYTHON` | 선택 | `python` | `run_local.sh` 실행 인터프리터. `env_check.py`에서 공백 검사. |
| `WEB_CONCURRENCY` | 선택 | `1` | Uvicorn `Config`의 워커 수. `builder_app.py`는 1을 초과하면 기동을 거부한다. |

`deploy/deploy.sh`는 레지스트리를 위치 인자로 받고, `endpoint_check.py`는 대상 주소를 인자로 받으며 HTTPX 환경 사용을 끈다. `smoke_local.py`는 위 설정과 `os.defpath`로 정한 `PATH`를 자식에 직접 전달한다. 이 기준에는 `deploy/healthcheck.py`가 없으며 Dockerfile의 건강 점검은 고정 URL을 사용한다. Dockerfile의 `PYTHONPATH`·`PYTHONDONTWRITEBYTECODE`·`PYTHONUNBUFFERED`와 셸·임시 디렉터리 등 범용 런타임 변수는 빌더 설정 목록의 범위 밖이다. BUILDER.md의 게이트웨이 전용 진입점은 별도 배포 경로다.

## CLI 실측

저장소 루트에서 `/home/box/gate-venv-t/bin/python`으로 실행했다. 임시 파일에는 합성 입력만 넣었다. 표의 `<br>`은 표준 출력의 줄 경계다. 모든 행의 표준 오류는 비어 있었다.

| 입력 | `--check` 표준 출력 | 종료 코드 | `--check --json` 표준 출력 | 종료 코드 |
| --- | --- | --- | --- | --- |
| 출력한 빈 템플릿 | `empty_required DEMO_MODE`<br>`empty_required GATEWAY_CONNECTION_TOKEN`<br>`empty_required GATEWAY_SQLITE_PATH` | 1 | `{"missing": [], "unknown": [], "duplicate": [], "empty_required": ["DEMO_MODE", "GATEWAY_CONNECTION_TOKEN", "GATEWAY_SQLITE_PATH"], "invalid_lines": []}` | 1 |
| 필수 세 항목만 채움 | 출력 없음 | 0 | `{"missing": [], "unknown": [], "duplicate": [], "empty_required": [], "invalid_lines": []}` | 0 |
| 필수 경로 누락, 모르는 이름, 중복 이름 | `missing GATEWAY_SQLITE_PATH`<br>`unknown UNRECOGNIZED`<br>`duplicate DEMO_MODE` | 1 | `{"missing": ["GATEWAY_SQLITE_PATH"], "unknown": ["UNRECOGNIZED"], "duplicate": ["DEMO_MODE"], "empty_required": [], "invalid_lines": []}` | 1 |
| 필수 경로만 따옴표로 감싼 빈 값 | `empty_required GATEWAY_SQLITE_PATH` | 1 | `{"missing": [], "unknown": [], "duplicate": [], "empty_required": ["GATEWAY_SQLITE_PATH"], "invalid_lines": []}` | 1 |

두 번의 `--print`는 각각 0으로 종료했다. 출력 1,982바이트가 일치했고 SHA-256은 `14fefa86bbeac26dc2f4937d008bb5d5252b4dec2894cb7e43957087686268ae`였다. `--help`는 `Usage`로 시작했다.

## 커밋

| 작업 | SHA |
| --- | --- |
| 보고서 초안 | `35223759795894edb31c92f69d7ebef3fa327323` |
| 환경 변수 조사 | `147b0b3f08ef2cc0d8f31859437b33961f2b304a` |
| 템플릿과 검사 명령 | `d76c37292a6f48a224215382abb28b836f2582df` |
| 도움말 표기 | `18ed498abad4c6bc4512c4559e0195524bf0f791` |
| 속성 정의와 시험 | `c36dbe9eabe03268618d68069739d2f5e32b3791` |
| 사용법 | `93ec3198ab1d13164daacf96b8815ef858cead99` |
| CLI 실측 기록 | `b664d03b91195bd3dab44c74c0a47a34c934278d` |
| 값 내부 줄 구분 문자 처리 | `c9f06d1ae9a03e6cb5fd5ec838024f9ed7c1698b` |

## 검증 결과

| 확인 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest deploy -q -n 4` | 최종 구현에서 85개 통과, 종료 코드 0 |
| `gateway/tests/test_docs_property_ids_defined.py`, `gateway/tests/test_design_docs_property_refs.py` | 지정 인터프리터와 `-q -n 4`로 실행, 종료 코드 0 |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` | 1,611개 통과, 실패 0개, 건너뜀 1개, 오류 0개, 종료 코드 0 |
| M1 18단계 감사 루트 | 기존 `test_live_p325_m1_twice_matches_pin`과 `test_live_p339_m1_and_s_pins_unchanged` 2개 통과. 시드 42 재실행 결과와 핀이 일치했다. |
| 공식 S1~S3 q94 감사 루트 | `gateway`에서 `../scripts/ci_audit_roots.py` 실행, 3개 핀 모두 일치, 종료 코드 0 |
| 변경 범위 | 기준 커밋 대비 기존 배포 파일, 기존 시험과 감사 루트 핀의 변경 0개. `git diff --check` 통과. |

변이 검사 필요 여부는 해당 없음이다. 변경은 독립 배포 도구와 그 시험·문서에 한정되며 `gateway/gateway`의 제품 코드 변경은 0개다. 전체 확인은 `--only pytest`로 실행했다.
