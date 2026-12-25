# Codex 세션 E — 심사용 연결 정보 초안 (로컬)

작업 디렉터리: `/workspace/kakao-gateway/gateway`.
문체: 긍정문으로 적는다.
이 세션은 아래 파일만 만든다. 그 밖의 경로는 읽기만 한다. 커밋·push·배포·실결제·외부 발신은 하지 않는다.

근거: plan.md §7.2 12/10 항목의 「심사용 테스트 계정·연결 정보 초안」을 로컬 코어 기준으로 미리 적어 둔다. 12/4 빌더 가이드가 오기 전이므로 빌더 엔드포인트 URL·배포 형식은 빈 칸으로 남긴다. 로컬에서 이미 확정된 값만 채운다.

병렬 세션:
- Claude MCP 파일과 `pyproject.toml`은 고치지 않는다.
- 세션 D: `adapters/openai_tools.json`만.
- Cedar 세션 파일은 고치지 않는다.

## 쓸 수 있는 파일 (이 목록만)

- `docs/connection-info-draft.md`

포함할 확정 값:

- 로컬 재현 API: `http://127.0.0.1:8000`, `DEMO_MODE=1`, `POST /demo/run` `{scenario, seed:42}`, `GET /demo/health`, `GET /demo/state`.
- 실행 명령: `DEMO_MODE=1 uvicorn gateway.api:app --host 127.0.0.1 --port 8000`.
- 10회 재현: `GATEWAY_DEMO_BASE_URL=http://127.0.0.1:8000 python scripts/replay_audit_root.py`.
- 연결 토큰은 `GATEWAY_CONNECTION_TOKEN` 환경 변수로만 받는다.
- 공식 시나리오 S1·S2·S3만 `/demo/run`에 허용. S2b는 pytest 전용.
- MCP 로컬 진입은 stdio(`adapters/mcp_server.py`)이고, 토큰은 `GATEWAY_CONNECTION_TOKEN` 또는 initialize `_meta.connection_token`.
- 컨테이너 로컬 확인: `scripts/docker_local_check.sh`, 호스트 `127.0.0.1:18000`.
- 12/4 이후 채울 칸: 빌더 엔드포인트 URL, A/B/C 선택, 심사 계정, 외부 MCP 공개 주소.

테스트는 추가하지 않는다. 로컬 git 커밋과 push는 하지 않는다.
