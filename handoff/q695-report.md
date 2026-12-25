보안 감사 대상

## 변경 파일

- `handoff/builder-ops-runbook.md`
- `handoff/builder-ops-runbook-run.md`
- `handoff/q695-report.md`

런북 두 파일의 커밋은 `b7f1cbcc74076f8f0a483a796fc9efdcdb13aeeb`이다. 초안 커밋은 `ede8b4df771ddd34241cb50f5e253eb359091d79`이다. 이 보고서를 담은 커밋은 `39698df60e3ac14ac7c581c6be5d3fe0cee353eb`이다.

## 감사 지점

작업 사본은 `/workspace/kakao-gateway/wt-q695`이고 브랜치는 `q695-builder-ops-runbook`이다. `git -C /workspace/kakao-gateway/wt-int21 worktree add /workspace/kakao-gateway/wt-q695 -b q695-builder-ops-runbook integration/r21`이 가리킨 커밋은 `2fc72c85cc2cbc436a8fd7877a129c41ecf1c38e`이다. 세션에서 처음 실행한 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `c81927ba7988d412880feb91f3fd87dd69fa599f`이다. 작업 사본을 만들기 직전 같은 명령은 `2fc72c85cc2cbc436a8fd7877a129c41ecf1c38e`이다. 보고서 작성 시점의 같은 명령도 `2fc72c85cc2cbc436a8fd7877a129c41ecf1c38e`이다. 실행한 코드는 그 커밋이다. `f10a873`의 후손이다. 동결일은 2026-12-09이다. push하지 않았다.

제품 코드, 시험, `security/properties.md`, M1 18단계 감사 루트, 공식 S1~S3 핀은 그대로다. 속성 ID는 (속성 ID 없음)이다. `security/properties.md`는 수정 범위 밖이라 정의 행을 추가하지 않았다. handoff 문서는 속성 정의 시험의 검색 범위 밖이다. 같은 시드 확인은 S1, seed 42를 두 번 보내는 하나이다. 새 시험 파일은 없다.

변이 검사는 필요하지 않다. `gateway/gateway` 변경이 없다. 변이 단계, `run_mutants.py`, `ci_mutants_sharded.py`는 실행하지 않았다. 통합 담당 실행은 `handoff/hr/mutlock2.sh --shards 3`이다. `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`는 2026-12-04T11:18:25+09:00에 시작해 2026-12-04T11:19:32+09:00에 끝났다. pytest는 67초, `1609 passed, 0 failed, 1 skipped, 0 errors`, OVERALL PASS이다. mutants, roots, gitleaks, p23, rerecord, diffcheck는 `--only pytest`로 SKIP이다.

시크릿 경로는 읽지 않았다. 토큰 표의 값은 출력하지 않았다. 로그와 응답과 실행 표를 토큰 표의 값으로 검색한 결과는 `leaked_names none`, 종료 코드 0이다.

종료한 PID는 3548145, 3548240, 3548302, 3548382, 3548400, 3548423, 3548446, 3548532, 3548557, 3548579, 3556893, 3560471이다. 각 PID에 SIGTERM을 보낸 뒤 `kill -0`은 실패했다. 종료 코드 3으로 끝난 PID 3548279, 3548317에는 신호를 보내지 않았다. `pkill`은 쓰지 않았다. 확인 뒤 19081부터 19086까지 리스너는 없었다.

## 실행

기록 디렉터리는 `/tmp/q695-run`이다. 포트는 루프백 19081 MCP, 19082 데모, 19083 포트 점유, 19084 토큰 표 경로, 19085 Host, 19086 `curl -I`이다. 실행 표는 100행이다. 명령, 소요 초, 종료 코드, 출력을 담는다. 런북의 명령 울타리는 그 표에 있다.

`GET /healthz`는 종료 0, `http_code=200 size=31`, 본문 `{"ok":true,"mode":"demo-fixed"}`이다. `GET /health`는 종료 0, `http_code=200 size=11`, 본문 `{"ok":true}`이다. `deploy/endpoint_check.py --base http://127.0.0.1:19081 --surface mcp`는 종료 0, `ok` true, 11항목이다. 데모 `GET /demo/health` 본문은 `{"ok":true,"demo_mode":true}`이다. `--surface demo`는 종료 0, `ok` true, 11항목이고 `POST /demo/run` 길이는 11312이다.

`grep -n builder-ready`는 출력이 없고 종료 코드가 1이다. 준비 완료로 읽은 줄은 `Uvicorn running on http://127.0.0.1:19081`이다.

`curl -X HEAD --max-time 5`는 종료 28이다. 표준 출력은 `http_code=200 size=0`이고 표준 오류는 `curl: (28) Operation timed out after 5001 milliseconds with 0 out of 31 bytes received`이다. `curl -I --max-time 3`은 종료 0, `http_code=200 size=0`, 헤더 `content-length: 31`이다. HEAD 판정은 `endpoint_check.py`의 HEAD 항목이다. 그 항목은 길이 0, `ok` true이다.

포트 사용 중은 19081의 두 번째 프로세스 PID 3548279이다. 종료 코드는 3이고 로그는 `[Errno 98] address already in use`이다. 같은 포트의 `startup_check.py`는 종료 1, `FAIL port: 127.0.0.1:19081: Address already in use`이다. 19083의 PID 3548302를 끝낸 뒤 `startup_check.py`는 종료 0이다. 다시 띄운 PID 3548382의 `GET /healthz`는 200이다.

토큰 표 경로 오류에서 `env_check.py`는 없는 경로에도 출력이 없고 종료 코드가 0이다. 기동 명령은 종료 1, 0.682초이다. 마지막 줄은 `RuntimeError: GATEWAY_CONNECTION_TOKEN must be a JSON object or a path to one`이다. 메시지에 토큰 값은 없다. 이어진 `curl`은 종료 7, `http_code=000`이다. 준비된 표는 `600 /tmp/q695-run/tokens.json`이다. 그 경로로 띄운 PID 3548423의 `GET /healthz`는 200이다. 드라이버가 트레이스백의 변수 이름을 준비 완료로 보고 SIGTERM한 PID는 3548400, 3548557이고 그때 기록된 종료 코드는 -15이다. 실행 표의 토큰 표 경로 오류 행은 신호를 보내지 않은 종료 코드 1이다.

허용 Host 밖 요청은 `Host: builder-endpoint-check.invalid`이다. curl 종료 코드는 0, HTTP 400, 본문 `{"error":"invalid_host"}`이다. 19085는 `GATEWAY_ALLOWED_HOSTS=127.0.0.1,ops.example`이다. `Host: ops.example`은 200 `{"ok":true,"mode":"demo-fixed"}`이다. 같은 목록 밖 Host는 400이다. Host 헤더를 생략한 루프백 요청은 200이다.

재기동은 PID 3548145를 끝낸 뒤 PID 3548532이다. `GATEWAY_SQLITE_PATH`는 `/tmp/q695-run/mcp.sqlite3`이다. `GET /healthz`는 200이고 `endpoint_check.py`는 종료 0이다.

되돌림 실측의 `git rev-parse HEAD`는 `ede8b4df771ddd34241cb50f5e253eb359091d79`이다. 당시 HEAD와 `2fc72c85cc2cbc436a8fd7877a129c41ecf1c38e`의 `deploy/builder_app.py` 블롭은 같다. 두 줄은 실행 표의 빌더 파일 리비전 행에 있다. 되돌림 기동은 PID 3548579, `GET /healthz` 200, `endpoint_check.py` 종료 0이다. `command -v docker`는 종료 1이다. 이미지 태그를 바꾸는 명령은 실행하지 않았다.

같은 시드 두 번은 종료 0, 0.056초이다. 두 줄은 `200 S1 True sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996`이고 마지막 줄은 `same True`이다. 요청 헤더는 `X-Demo-Read-Only: 1`이다. 핀 확인은 데모 PID 3556893에 S1, S2, S3을 한 번씩 보낸 출력이다. `S1 200 True True sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996`, `S2 200 True True sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177`, `S3 200 True True sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0`이다. 세 번째 값은 `pass`이고 네 번째 값은 `gateway/scripts/endpoint_watch.py`의 `EXPECTED_V3`와 같다. 이 세 호출은 런북의 시나리오 밖에 있다. 핀이 달라져 중단한 경우는 없다. M1 18단계는 실행하지 않았다.
