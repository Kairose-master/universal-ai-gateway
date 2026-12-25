# 빌더 배포 준비

동결일은 2026-12-09다. 실행 기록은 [q761 보고서](q761-report.md)에 있다.

## (a) 엔트리포인트와 표면

| 표면 | 엔트리포인트와 선택 | 상태 확인 | 제공 경로 |
| --- | --- | --- | --- |
| MCP | `deploy.builder_app` 모듈의 `main()`. 기본 표면이다. 고정 데모 모드에서 지정된 공식 시나리오 하나를 적재한다. | `GET /healthz`, `HEAD /healthz`, `GET /health` | `/mcp`는 Bearer 인증을 사용하는 MCP Streamable HTTP다. `/demo/*`와 `/plaza/*`는 404다. |
| 데모 | 같은 엔트리포인트에서 `BUILDER_SURFACE`로 선택한다. 공식 S1~S3를 시드 42로 기동 중 계산한다. | `GET /healthz`, `HEAD /healthz`, `GET /demo/health` | `POST /demo/run`, `GET /demo/state`, `GET /demo/approval`을 제공한다. `/plaza/` 화면, 정적 자원과 `/plaza/api/*`의 GET·POST는 하네스 모듈에 위임한다. 모듈이 빠지면 광장 요청은 404다. `/mcp`와 `/health`는 404다. |

소스에서 기동하려면 저장소 루트와 `gateway/`를 Python 모듈 검색 경로에 둔다. `deploy/Dockerfile`의 CMD는 같은 모듈을 실행하며, 의존성을 잠금 파일 기준으로 설치하고 UID·GID 10001로 실행한다. `deploy/deploy.sh`는 레지스트리 인자와 되돌림 태그 형식을 검증하고 이미지 작업 절차를 출력하는 드라이런이다.

## (b) 환경 변수

기본값은 코드와 이미지가 제공하는 공개 기본값이다. 배포 환경의 설정값과 자격 증명은 기재하지 않는다. 필수 여부는 소스 기동 기준이다. 환경 템플릿은 기본 MCP 표면에 맞춰 필수 항목을 표시한다.

| 이름 | 필수 여부 | 기본값 | 누락 시 동작 |
| --- | --- | --- | --- |
| `DEMO_MODE` | 양쪽 필수 | 소스 없음, 이미지 `1` | 소스 기동을 거부한다. |
| `GATEWAY_CONNECTION_TOKEN` | 양쪽 필수 | 없음 | 기동을 거부한다. 토큰 표는 JSON 객체 또는 읽을 수 있는 파일이며 주인 A·B·C와 오케스트레이터에 각각 유효한 고유 토큰이 필요하다. |
| `GATEWAY_SQLITE_PATH` | MCP 필수 | 소스 없음, 이미지 `/tmp/gateway.sqlite3` | MCP 기동을 거부한다. 고정 데모는 메모리 DB를 쓴다. |
| `BUILDER_SURFACE` | 선택 | `mcp` | MCP를 연다. |
| `BUILDER_PORT` | 선택 | `8765` | 기본 포트에서 수신한다. |
| `GATEWAY_MCP_HTTP_HOST` | 선택 | 소스 `127.0.0.1`, 이미지 `0.0.0.0` | 소스는 루프백에서 수신한다. |
| `GATEWAY_ALLOWED_HOSTS` | 선택 | `localhost,127.0.0.1` | 기본 Host 허용 목록을 적용한다. 목록은 쉼표로 구분하며 호스트 이름만 정확히 일치시킨다. |
| `GATEWAY_SCENARIO` | 선택 | MCP `S1`, 이미지 `S1` | MCP는 S1을 적재하고 데모는 S1~S3를 캐시한다. 두 표면에서 LIVE를 거부한다. |
| `BUILDER_MAX_BODY_BYTES` | 선택 | `65536` | 빌더 기본 본문 상한을 적용한다. 데모 런과 광장에는 각 경로의 상한도 적용한다. |
| `BUILDER_REQUEST_TIMEOUT_SECONDS` | 선택 | `30` | POST에 기본 시간 상한을 적용한다. |
| `BUILDER_REQUEST_LOG` | 선택 | 꺼짐 | 기동·종료 로그를 유지하고 요청 요약을 생략한다. |
| `BUILDER_MCP_SERVER_NAME` | 선택 | `kakao-gateway` | MCP 초기화에서 어댑터 서버 이름을 유지한다. |
| `BUILDER_TOOL_NAME_ALIAS` | 선택 | 꺼짐 | 도구 이름의 점을 유지한다. 활성화 시 점을 밑줄로 표시하고 호출에서 원래 이름으로 복원한다. 이름 충돌 시 기동을 거부한다. |
| `BUILDER_HEALTH_PATH` | 선택, 헬스 점검 전용 | `/healthz` | 헬스 점검이 공통 경로를 요청한다. |
| `FORWARDED_ALLOW_IPS` | 선택 | 루프백 전달자 신뢰 | Uvicorn이 기본 신뢰 범위를 적용한다. |
| `WEB_CONCURRENCY` | 선택 | `1` | Uvicorn 워커 하나로 동작한다. 이 엔트리포인트는 복수 워커 설정을 거부한다. |
| `GATEWAY_BROWSER` | 선택 | 모의 브라우저 | MCP에서 모의 브라우저를 사용한다. |
| `GATEWAY_OWNER_PUBKEYS` | 선택 | 추가 키 없음 | MCP에서 데모 픽스처 키를 유지한다. |
| `GATEWAY_EXTERNAL_TOOLS` | 선택 | 저장소 기본 등록부 | 데모 화면의 등록 정보를 기본 등록부에서 읽는다. |
| `GATEWAY_AUDIT_PATH` | 선택 | 파일 감사 꺼짐 | MCP에서 파일 감사 싱크를 열지 않는다. |
| `GATEWAY_AUDIT_CHECKPOINT_EVERY` | 선택 | `100` | 파일 감사가 켜졌을 때 기본 체크포인트 간격을 사용한다. |
| `GATEWAY_AUDIT_PUBLIC_KEY_HEX` | 파일 감사 사용 시 필수 | 없음 | 파일 감사 설정이 켜진 경우 공개키 검증 설정이 없어 기동을 거부한다. |
| `GATEWAY_AUDIT_SIGNER_SOCKET` | 파일 감사 사용 시 필수 | 없음 | 파일 감사 설정이 켜진 경우 서명기 소켓 설정이 없어 기동을 거부한다. |
| `PYTHON` | 선택, 로컬 실행기 전용 | `python` | 로컬 실행 스크립트가 기본 인터프리터를 사용한다. |

`deploy/env_template.py`는 설정 파일의 이름과 필수 항목의 공란을 검사한다. `deploy/env_check.py`의 기본 모드는 필수 이름과 형식을 검사한다. 운영 토큰 표를 파일로 주입할 때는 환경·기동 점검의 엄격 모드에서 파일 존재 및 소유자 외 읽기·쓰기 권한을 확인하고, 실행 UID가 파일을 읽을 수 있게 한다.

## (c) 포트·헬스·종료 신호

- 호스팅 런타임이 할당한 포트를 `BUILDER_PORT`에 전달한다. 포트는 1~65535다. 리스너와 프록시의 업스트림 및 상태 확인 대상 포트를 일치시킨다. 이미지 헬스 점검은 포트 재정의도 읽는다.
- 두 표면의 `GET /healthz`는 200과 고정 데모 상태 JSON을 반환한다. HEAD는 같은 헤더와 빈 본문을 반환한다. 리스너는 앱 준비와 lifespan 시작을 마친 뒤 열리며 `builder-ready`를 한 줄 남긴다. 상태 확인은 도구와 SQLite를 호출하지 않는다.
- 헬스 요청의 Host를 허용 목록에 포함한다. 이미지 점검은 루프백에 GET을 보내며 간격 30초, 시작 유예 30초, 실행 제한 3초, 연속 실패 허용 기준 3회를 사용한다.
- 런타임은 서버 프로세스에 SIGTERM을 전달하고 처리 중인 요청과 lifespan 정리를 마칠 시간을 준다. SIGINT도 같은 종료 절차를 탄다. 정상 종료에서 `builder-stop`과 종료 코드 0을 확인한다. MCP 장기 스트림이 있으면 프록시 드레이닝 기한과 서버 종료 유예를 함께 정한다.

## (d) HTTP 호스팅과 MCP 연결 확인

| 대상 | 확인 항목 |
| --- | --- |
| 공통 HTTP | TLS 종료 및 업스트림 연결을 정한다. 프록시가 전달하는 Host와 헬스 Host를 허용 목록에 넣고, 신뢰할 전달 주소를 제한한다. 경로와 메서드를 그대로 전달한다. 목록 밖 Host는 400이고, 등록 밖 경로는 404다. |
| 제한과 저장소 | 프록시의 본문 크기와 POST 시간 제한을 빌더와 맞춘다. 광장 본문 상한은 빌더 상한과 4096바이트 중 작은 값이다. MCP SQLite 디렉터리는 실행 UID가 쓸 수 있어야 한다. 토큰 표는 실행 시 주입하고 이미지와 로그에서 제외한다. |
| 데모 광장 | 소스에서 `/plaza/`와 `/plaza/api/state`를 확인한다. 현재 Dockerfile의 COPY 목록에는 광장 모듈과 자원이 빠져 있다. 이미지에서 광장을 제공하려면 모듈·정적 자원 포함을 확정하고 이미지 트리에서 경로와 상태를 다시 확인한다. |
| MCP 인증 | 클라이언트 URL은 정확한 `/mcp` 경로를 쓴다. 토큰이 없거나 틀리면 401과 `WWW-Authenticate: Bearer`가 온다. 프록시는 `Authorization`을 서버로 전달하고 로그에서 제외한다. |
| MCP 세션 | Streamable HTTP 클라이언트의 초기화, `Mcp-Session-Id` 전달, 초기화 알림, 도구 목록과 세션 종료를 확인한다. JSON과 SSE 응답을 허용하고 프록시의 SSE 버퍼링과 유휴 제한을 확인한다. 같은 세션 요청은 그 세션을 연 프로세스로 전달한다. 설정한 서버 이름과 도구 이름 별칭을 클라이언트가 처리하는지도 확인한다. |

## (e) 배포 전 로컬 점검 명령

저장소 루트에서 실행한다. 다음 세 명령의 출력은 보고서에 기록했다.

```sh
/home/box/gate-venv-t/bin/python scripts/builder_prep_check.py
/home/box/gate-venv-t/bin/python scripts/builder_prep_check.py --json
/home/box/gate-venv-t/bin/python scripts/builder_prep_check.py --help
```

| 결과 항목 | 확인 내용 |
| --- | --- |
| `environment`, `startup` | 환경 점검을 기본 모드로 실행하고 Python·의존성·쓰기 가능 디렉터리·빈 포트의 기동 요건을 확인한다. |
| `demo-start`, `mcp-start` | 두 표면을 각각 임시 SQLite 설정과 합성 토큰 표로 띄우고 각 자식의 준비 로그를 확인한다. |
| `demo-health`, `mcp-health` | 루프백 GET 헬스 점검을 실행한다. |
| `demo-endpoints`, `mcp-endpoints` | 기존 엔드포인트와 추가 오류 응답을 점검한다. 데모는 광장 네 항목을 포함하고, MCP는 인증 없는 요청의 401을 포함한다. |
| `demo-replay` | 같은 S1과 시드 42로 두 번 실행해 감사 루트를 비교한다. |
| `mcp-initialize` | 임시 Bearer 토큰으로 `/mcp`에 초기화를 보내고 세션 헤더와 JSON-RPC 결과를 확인한다. |
| `demo-stop`, `mcp-stop` | 실행한 빌더 PID에만 TERM을 보내고 종료 로그와 종료 코드 0을 확인한다. |

점검은 12개 판정을 고정 순서로 출력한다. 통과는 0, 실패는 1, 사용 오류는 2다. 출력에는 시각, 경로, 환경 변수 값을 담지 않는다.

## (f) 하지 않는 일

- 외부 서비스 접속, 이미지 배포 및 레지스트리 게시를 작업 범위에서 제외한다.
- 계정 연결과 운영 자격 증명 발급을 작업 범위에서 제외한다.
- 도메인, DNS 및 TLS 인증서 설정을 작업 범위에서 제외한다.

## (g) 열려 있는 결정 사항

- 호스팅 대상과 포트 전달 방식, 공개·헬스 Host, 전달 헤더 신뢰 범위를 정한다.
- 데모 광장의 이미지 포함 여부와 MCP 클라이언트의 도구 이름 별칭 사용 여부를 정한다.
- 배포 시 사용할 토큰 표 주입 방식, SQLite 저장소 수명과 파일 감사 사용 여부를 정한다.
- 배포 이미지의 베이스 다이제스트와 패키지 해시 고정 여부, 헬스 유예 및 스트림 드레이닝 시간을 정한다.

근거는 [빌더 안내](../deploy/BUILDER.md), [배포 체크리스트](builder-deploy-checklist.md), [환경 템플릿](builder-env-template.md), [헬스체크](builder-healthcheck.md), [운영 런북](builder-ops-runbook.md)이다.
