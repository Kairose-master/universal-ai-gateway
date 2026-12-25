보안 감사 대상

- `deploy/smoke_local.py`의 단계 판정, JSON 재현성, 텍스트 모드 호환성을 확인한다.
- `deploy/tests/test_smoke_local_json.py`의 단계 수, 재현성, 실패 종료 코드를 확인한다.
- `security/properties.md`의 LIVE-P538과 시험 노드 연결을 확인한다.

작업 시작 시 integration/r21은 `a3620f2b4853bf1e0577512307dc5e5597335ebc`였다.
작업 시작 시 wt-r21 HEAD는 `c81927ba7988d412880feb91f3fd87dd69fa599f`였다.
동결일은 2026-12-09다.

## 워크플로 항목 비교

`.github/workflows/deploy-smoke.yml`의 직접 HTTP 검사와 두 표면의 `endpoint_check.py` 호출을 대조했다. 아래 HTTP 결과는 19000번대 루프백에서 빌더를 실제로 기동해 얻었다. 같은 프로세스를 대상으로 `endpoint_check.py --json`을 따로 실행해 표면별 `checks`의 필드, 순서, 값이 모두 일치함을 확인했다.

| Builder container smoke 확인 항목 | 로컬 단계 또는 범위 | 실행 결과 |
| --- | --- | --- |
| MCP 준비 확인과 두 표면의 `GET /healthz` | `mcp`, 데모 시작 확인, 양쪽 표면의 엔드포인트 결과 | 양쪽 200, `ok=true`, `mode=demo-fixed`, 본문 길이 헤더 일치 |
| 두 표면의 `HEAD /healthz` | 양쪽 표면의 엔드포인트 결과 | 양쪽 200, 빈 본문, GET과 헤더 일치 |
| MCP의 `GET /health`, 데모의 같은 경로 차단 | 양쪽 표면의 엔드포인트 결과 | MCP 200과 `ok=true`, 데모 404와 `not_found` |
| 인증 헤더 없는 `POST /mcp`와 데모 표면의 같은 경로 차단 | `mcp`, 양쪽 표면의 엔드포인트 결과 | MCP 401과 Bearer 인증 오류 계약 통과, 데모 404와 `not_found` |
| `POST /demo/run` | `mcp`, 양쪽 표면의 엔드포인트 결과 | MCP 404와 `not_found`, 데모 200과 S1 결과·감사 루트 형식 통과 |
| `GET /demo/state` | 양쪽 표면의 엔드포인트 결과 | MCP 404와 `not_found`, 데모 200과 상태 형식 통과 |
| `GET /demo/health` | 양쪽 표면의 엔드포인트 결과 | MCP 404와 `not_found`, 데모 200과 데모 모드 응답 통과 |
| `GET /demo/approval` | 양쪽 표면의 엔드포인트 결과 | MCP 404와 `not_found`, 데모 200과 HTML 제목 점검 통과 |
| `GET /admin`, `GET /docs` | 양쪽 표면의 엔드포인트 결과 | 네 응답 모두 404와 `not_found` |
| 허용 목록 밖의 Host로 `GET /healthz` | 양쪽 표면의 엔드포인트 결과 | 양쪽 400과 `invalid_host` 응답 계약 통과 |
| 이미지 빌드, MCP 포트 게시와 읽기 전용 토큰 마운트, 데모 컨테이너의 `--network none`, 두 표면의 `docker exec` | 로컬 스모크 범위 밖 | Docker 실행 파일을 찾지 못해 컨테이너 실행 결과는 미확인이다. 워크플로 정의는 기존 `test_deploy_smoke_workflow.py`를 실행해 검사했다. |

로컬의 `mcp` 단계에서 추가로 본문 크기 제한 413과 알 수 없는 경로 404를 확인했다. `S1`, `S2`, `S3` 단계에서 기존 공식 감사 루트와 응답 바이트 재현성을 확인했다. `interleaved` 단계에서 교차 실행의 응답 바이트, 마지막 실행의 상태 스냅샷, 데모 표면 제외 경로를 확인했다.

## 실행 결과

- 검증용 래퍼에서 포트 할당을 MCP `127.0.0.1:19374`, 데모 `127.0.0.1:19375`로 고정하고 `--json`을 두 번 실행했다. 두 종료 코드는 0이었다. `cmp`에서 3,325바이트가 모두 같았고 SHA-256은 두 파일 모두 `7aa265f1abf55d085dae644c421cf2fab238c3950007cb601b8a9cfbff6fe978`였다. 단계는 통과 5개, 실패 0개였다. HTTP 항목은 표면당 통과 11개였다.
- 최초 고정 포트 검증에서는 두 번째 실행의 소켓 바인딩이 실패했다. 검증용 래퍼에서 새 포트 쌍과 `SO_REUSEADDR`를 사용해 다시 두 번 실행했다.
- 시작 기준 커밋과 변경 후의 기본 텍스트 모드를 각각 실행했다. 두 종료 코드는 0이었고 `cmp`에서 결과 다섯 줄이 바이트 단위로 같았다.
- `/home/box/gate-venv-t/bin/python -m pytest deploy -q -n 4`에서 61개 시험이 통과했다. LIVE-P538 시험에서 `GET /demo/health` 항목 하나의 실패 판정, 요약의 실패 수 1, 두 출력 모드의 종료 코드 1을 확인했다.
- 두 문서 속성 검사와 워크플로 검사 파일을 함께 실행해 118개 시험이 통과했다.
- 변경 경로를 대조해 워크플로, 공식 핀, M1 18단계 감사 루트, 기존 시험 기대값이 작업 시작 기준과 동일함을 확인했다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`가 통과했다. 1,609개 통과, 1개 건너뜀, 실패와 오류는 0개였다.
- 변이 검사는 제품 코드 `gateway/gateway` 변경이 없어 필요하지 않다.

## 변경 커밋

- JSON 구현은 `240d67b433e94a38d0a98318d2d102ae6f5cdf8a`에 있다.
- LIVE-P538과 시험은 `87505ce10c7a19bdc3a701d1de4c14991edd85d3`에 있다.
- 워크플로 비교표와 루프백 검증은 `014903d997234c85deeefc7e8723d3ca86224911`에 있다.
