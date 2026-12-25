보안 감사 대상

## 변경 파일

- `handoff/memory-split/rehearsal-builder-endpoints.md`
- `handoff/q534-report.md`

코드, 시험, 픽스처, `scripts/scenario_roots.json`, `security/properties.md`는 그대로다.

## 감사 지점

작업 시작 때 `integration/r21` HEAD는 `a7c24fa4e024c438f91a59334acb2e8505cf83e5`이다. 작업 사본은 `/workspace/kakao-gateway/wt-q534`, 브랜치는 `q534-builder-endpoint-rehearsal`이다. push하지 않았다. 동결일은 2026-12-09이다. 실행 시각은 2026-12-04 02:43:05 +0900이다.

[리허설 기록](memory-split/rehearsal-builder-endpoints.md)은 포트 8771의 mcp 표면이다. PID `1457369`. `DEMO_MODE=1`, `BUILDER_SURFACE=mcp`, `GATEWAY_SCENARIO=S1`, `GATEWAY_MCP_HTTP_HOST=127.0.0.1`, `BUILDER_PORT=8771`. 토큰 표는 `deploy.local_support.write_token_table`이 만든 합성 파일이고 모드가 `0600`이다. 프로세스 환경에 `GATEWAY_EXTERNAL_TOOLS`는 없다. `/healthz` 200까지 0.612초, 본문은 `{"ok":true,"mode":"demo-fixed"}` 31바이트다.

`deploy/endpoint_check.py --base http://127.0.0.1:8771 --surface mcp`는 0.115초, 종료 코드 0, stderr 0바이트, 점검 11건이 참이다. Host `builder-endpoint-check.invalid`의 `GET /healthz` 한 건은 `HTTP/1.1 400 Bad Request`이고 본문은 `{"error":"invalid_host"}` 24바이트다.

그 PID에 SIGTERM을 보냈다. 대기 상태는 -15이고 `kill -0`은 실패했다. 로그에 `Finished server process [1457369]`가 있다. 자식 프로세스는 없었다. 종료 뒤 같은 명령은 0.107초, 종료 코드 1, stderr 0바이트다. 점검 11건의 상태와 길이는 비어 있고 `ok`는 거짓이다. `ss -ltn`에 8771 리슨은 없다.

시크릿 디렉터리 `/workspace/kakao-gateway-secrets`는 읽지 않았다. 합성 토큰 파일은 실행 뒤 지웠다.

속성 ID는 (속성 ID 없음)이다. 새 시험은 없다. `security/properties.md`는 수정 범위 밖이라 정의 행을 추가하지 않았다. 점검 JSON에 감사 루트가 없다. 시나리오 실행은 없다.

M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험의 기대값은 변경하지 않았다. `gateway/gateway` 제품 코드 변경이 없다. `handoff/hr/mutlock2.sh`는 실행하지 않았다. 코드·시험 변경이 없어 `pytest`와 `scripts/ci_gate.sh --only pytest`도 실행하지 않았다.

이번 실행에서 상태 코드가 점검 기대와 어긋난 항목은 없다.

리허설 기록 커밋은 `f4c578a2811822384827b3ca43aea5c7382ebce3`이다.
