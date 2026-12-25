# 빌더 MCP 엔드포인트 리허설

기준은 `integration/r21`의 `a7c24fa4e024c438f91a59334acb2e8505cf83e5`이다. 작업 사본은 `/workspace/kakao-gateway/wt-q534`다. 저장소 루트에서 실행했다. 시간은 그 프로세스의 벽시계 초이고 소수 셋째 자리까지 적었다. 동결일은 2026-12-09이다. 실행 시각은 2026-12-04 02:43:05 +0900이다.

q521은 데모 표면 8765의 점검 11건을 기록했다. 이 기록은 mcp 표면 8771, 포트를 닫은 뒤의 같은 명령, Host를 잘못 준 요청 한 건이다.

## 실행 기록

| 장면 | 명령 | 실행 시간(초) | 판정 | 루트 앞 8자리 | 화면 확인 | 녹화 때 밝힐 말 |
|---|---|---:|---|---|---|---|
| 빌더 기동 | `env -i PATH=/usr/bin:/bin HOME=/home/box PYTHONPATH=gateway:. DEMO_MODE=1 BUILDER_SURFACE=mcp GATEWAY_SCENARIO=S1 GATEWAY_CONNECTION_TOKEN=/tmp/q534-takes/builder/tokens.json GATEWAY_MCP_HTTP_HOST=127.0.0.1 BUILDER_PORT=8771 GATEWAY_SQLITE_PATH=/tmp/q534-takes/builder/gateway.sqlite3 /home/box/gate-venv-t/bin/python -m deploy.builder_app` | 0.612 | PID `1457369`. 자식 프로세스는 없다. `GET /healthz` 200, 본문 `{"ok":true,"mode":"demo-fixed"}` 31바이트. 토큰 표는 `deploy.local_support.write_token_table`이 만든 합성 파일이고 모드가 `0600`이다. 프로세스 환경 키는 `BUILDER_PORT`, `BUILDER_SURFACE`, `DEMO_MODE`, `GATEWAY_CONNECTION_TOKEN`, `GATEWAY_MCP_HTTP_HOST`, `GATEWAY_SCENARIO`, `GATEWAY_SQLITE_PATH`, `HOME`, `PATH`, `PYTHONPATH`이다. `GATEWAY_EXTERNAL_TOOLS`는 없다. 바인드 주소는 `127.0.0.1:8771`이다. 잘못된 Host 요청과 기동 중 점검 뒤에 그 PID만 SIGTERM으로 종료했다. 대기 상태는 -15이다. 종료 뒤 `kill -0`은 실패했다. 로그에 `Finished server process [1457369]`가 있다 | 점검 JSON에 감사 루트가 없다 | `http://127.0.0.1:8771/healthz` 200. 로그의 리슨 줄은 `Uvicorn running on http://127.0.0.1:8771`이다 | 모의 |
| 빌더 MCP 점검 | `env -i PATH=/usr/bin:/bin HOME=/home/box /home/box/gate-venv-t/bin/python deploy/endpoint_check.py --base http://127.0.0.1:8771 --surface mcp` | 0.115 | 종료 코드 0, stderr 0바이트. stdout은 JSON 한 줄이고 `ok`는 참, `surface`는 `mcp`, 점검 11건이 모두 `ok` 참이다 | 점검 JSON에 감사 루트가 없다 | `GET /healthz` 200 길이 31, `HEAD /healthz` 200 길이 0, `GET /health` 200 길이 11, `POST /mcp` 401 길이 85, `POST /demo/run` 404 길이 21, `GET /demo/state` 404 길이 21, `GET /demo/health` 404 길이 21, `GET /demo/approval` 404 길이 21, `GET /admin` 404 길이 21, `GET /docs` 404 길이 21, Host `builder-endpoint-check.invalid`의 `GET /healthz` 400 길이 24 | 모의 |
| 잘못된 Host | `127.0.0.1:8771`로 `GET /healthz HTTP/1.1`, 머리글 `Host: builder-endpoint-check.invalid`, `Connection: close` | 0.001 | 상태 줄 `HTTP/1.1 400 Bad Request`. 본문 `{"error":"invalid_host"}`, 24바이트. 빌더가 떠 있는 동안의 요청이다 | 점검 JSON에 감사 루트가 없다 | 본문 24바이트가 위 문자열과 같다 | 모의 |
| 포트 닫힘 | 위 MCP 점검과 같은 명령 | 0.107 | 종료 코드 1, stderr 0바이트. stdout은 JSON 한 줄이고 `ok`는 거짓, `surface`는 `mcp`, 점검 11건의 `ok`가 모두 거짓이다. 실행 직전에 `kill -0`은 실패했다. 점검 뒤 `ss -ltn`에 8771 리슨이 없었다 | 점검 JSON에 감사 루트가 없다 | 11건 모두 `status` null, `length` null. 경로는 기동 중 점검과 같다 | 모의 |

합성 토큰 파일과 `/tmp/q534-takes/builder`는 기록 확인 뒤에 지웠다. `/workspace/kakao-gateway-secrets`는 읽지 않았다.

`scripts/scenario_roots.json`, M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험의 기대값은 바꾸지 않았다.
