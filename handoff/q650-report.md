보안 감사 대상

# q650 보고서: 빌더 엔드포인트 실행 점검

## 변경 파일

- `handoff/builder-endpoint-run-1204.md` (신규, 수용 기준 파일)
- `handoff/q650-report.md` (이 보고서)

`handoff/builder-endpoint-final-0912.md`, `docs/builder.md`, `docs/builder-endpoint-runbook.md`, `deploy/BUILDER.md`는 고치지 않았다. `web/` 아래 빌더 문서는 없다. 제품 코드와 시험 기대값은 바꾸지 않았다.

## 감사자가 봐야 할 지점

- 대조 표 1–41행은 문서의 상태 코드·응답 필드와 같다. 판정은 일치이다.
- 42–43행은 웹소켓 업그레이드이다. 이 환경의 uvicorn에 `websockets`·`wsproto`가 없어 HTTP 401·404로 끝났고, `builder_app.py`의 닫기 코드 1008 분기에는 들어가지 않았다. 문서 문장은 그 분기를 말하므로 고치지 않았다.
- 읽기 전용 `POST /demo/run` 직후의 `GET /demo/state`는 223바이트이고 `scenario`가 null이다. 헤더 없는 실행 직후 스냅샷은 응답의 `state`와 같다(S1 227바이트, S2 957바이트). 두 결과 모두 문서 문장 안에 있다.
- S1을 seed 42로 두 번 호출하면 감사 루트와 본문 바이트가 같다. S1·S2·S3 감사 루트는 `EXPECTED_V3`와 같다. 핀과 기존 시험 기대값은 바꾸지 않았다.
- 토큰 표는 임시 합성 표이다. 시크릿 파일은 읽지 않았다. 인증 설정은 바꾸지 않았다. Bearer 없는 `/mcp`는 401이다.
- `scripts/ci_gate.sh --only pytest`는 `tests/test_scripts_help.py::test_live_p504_scripts_help` 1건이 실패한다. `scripts/freeze_check.sh --help`가 `사용법`만 출력한다. 이 브랜치에서 그 스크립트는 바꾸지 않았다. `a403576`은 이 브랜치의 조상이 아니다.

## 기준

- `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`: `a40357668cd85292c306d88dce1e2ea9ef6c84d9`
- 작업 시작 때 `integration/r21`: `7a08aa94b8f88f976ec0d2ae660dfe798beabb82`
- `f10a873`은 두 HEAD의 조상이다. 동결일은 2026-12-09이다.
- 작업 사본: `/workspace/kakao-gateway/wt-q650`, 브랜치 `q650-builder-endpoint-run-1204`. push하지 않았다.
- 속성 ID는 (속성 ID 없음)이다. `handoff/`는 `test_docs_property_ids_defined.py`와 `test_design_docs_property_refs.py`의 검사 대상 밖이라 `security/properties.md`는 바꾸지 않았다.

## 호출

서버는 `127.0.0.1`의 19065(mcp, PID 2462130), 19066(demo, PID 2462133), 19067(demo 점검, PID 2487255)이다. 호출 뒤 이 세 PID만 `kill -TERM`으로 종료했다. 포트는 닫혔다. 외부 네트워크는 쓰지 않았다. `docker` 실행 파일은 없다.

| 구분 | 결과 |
| --- | --- |
| mcp 11항 점검 | `endpoint_check.py` 종료 코드 0. 상태와 길이가 0912 기록과 같다 |
| demo 11항 점검 | 깨끗한 19067에서 종료 코드 0. `/demo/state` 길이 223을 포함해 0912 기록과 같다 |
| 공식 핀 | S1 `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996`, S2 `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177`, S3 `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` |
| 문서 수정 | 없음 |

## 컨테이너 스모크와 표의 겹침

`.github/workflows/deploy-smoke.yml`의 이름는 `Builder container smoke`이다. 로컬에는 `docker`가 없어 이미지 빌드와 `docker run`·`docker exec`는 실행하지 않았다. 그 워크플로가 보는 HTTP 항목은 표에서 루프백으로 확인했다.

| 워크플로 항목 | 표 |
| --- | --- |
| MCP `GET /healthz` 200, JSON `ok`가 참 | 1행. 표는 `mode`와 `Content-Length`까지 본다 |
| MCP `POST /mcp` 본문 `{}`의 상태 401 | 4행. 표는 `WWW-Authenticate`와 JSON-RPC 본문까지 본다 |
| MCP `POST /demo/run` 본문 `{}`의 상태 404 | 7행. `{}`와 S1 본문 모두 21바이트 `{"error":"not_found"}` |
| 컨테이너 안 `endpoint_check.py --surface mcp` | mcp 점검 JSON 11항, 종료 코드 0 |
| 데모 컨테이너의 `/healthz` 접속 | 22행의 200 |
| 컨테이너 안 `endpoint_check.py --surface demo` | 19067 점검 JSON 11항, 종료 코드 0. `/demo/state` 223바이트 |

워크플로에만 있는 항목은 이미지 빌드, UID 10001의 토큰 마운트, 데모 컨테이너의 `--network none`, 기동 재시도이다. 표에만 있는 항목은 `HEAD /healthz`, `GET /health`, 데모 필드, 본문 상한 413, `localhost`, S2·S3 핀, 스냅샷, 웹소켓 시도이다.

## 시험

- `web/` 아래 이름에 `builder`가 있는 시험 파일은 0개이다. `test_*.py`는 25개이다.
- `gateway/tests/test_builder_docs_ports.py`: `pytest -q -n 4` 1건 통과, 종료 코드 0.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`: `1593 passed, 1 failed, 1 skipped, 0 errors`. 실패는 위 `test_live_p504_scripts_help`이다. 이 작업의 변경 파일과 무관하다.
- 변이 검사: 필요 없다. `gateway/gateway`를 바꾸지 않았다. `handoff/hr/mutlock2.sh`는 돌리지 않았다.
- 새 시험은 두지 않았다. M1 18단계 감사 루트, q94 S1~S3 핀, `mesh/rules`의 `RULE_ID`는 바꾸지 않았다.

## 코드 변경

엔드포인트 문서와 응답이 같아 코드 변경 후보는 없다. `freeze_check.sh`의 도움말 실패를 고치려면 도움말 첫 줄에 `Usage`를 넣는 변경이 있고, 그 변경은 `feat/r21-multihost`의 `a403576`에 있다. 이 작업의 수정 범위 밖이라 적용하지 않았다.

## 커밋

- `5826d52785f4c40b5862ebfa73492c4ebe13d105` 보고서 초안
- `1fe5da6c0ffa54fdd85b2884ee6a62312cdbbe03` 호출 기록
- 보고서 본문 커밋: `d57108979d734b0599b98444a3d46b9693f1ac63`
