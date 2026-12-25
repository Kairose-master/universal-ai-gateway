# 워크스루 어긋남 처리 현황

기준은 `integration/r21`과 `feat/r21-multihost`의 `a446cfd06874b270bad229b4073913faa5695639`이다. 동결일은 2026-12-09다. 출처는 `handoff/memory-split/walkthrough-triage.md`(q585, 병합 `98f2454`)의 어긋남 표 13행(R1, B1~B12)이다.

## 후보와 브리프

| 후보 | 수정 범위 | 처리한 브리프 | 병합 커밋 | 내용 커밋 |
| --- | --- | --- | --- | --- |
| 후보 1 | `docs/builder.md` | q592 | `b265cb6` | `70c1b06` |
| 후보 2 | `docs/builder-endpoint-runbook.md` | q601 | `1bbcd39` | `575436a` |
| 후보 3 | `deploy/BUILDER.md` | q594 | `da4cb78` | `2390c8c` |
| 후보 4 | `README.md` | q602 | `d78b1d0` | `6898b64` |
| 후보 5 | `gateway/docs/deploy.md` | q602 | `d78b1d0` | `6898b64` |

q593(`q593-endpoint-runbook-fix`)은 `b2f8c56`에서 커밋이 없고 병합되지 않았다. 후보 2는 q601이 처리했다. q596(`08144ff`)은 `.github/workflows/deploy-smoke.yml`의 MCP 표면 단계를 다루며 triage 행과 연결되지 않는다. q614(`f98c863`)는 `gateway/tests/test_builder_docs_ports.py`(LIVE-P498)로 B1·B2의 포트 값을 시험에 묶었다.

병합 커밋은 `git log --merges --oneline -n 80`에서 찾았다. 내용 커밋은 `git log -S'<문구>' --oneline -- <파일>`로 찾았다. 예를 들어 `git log -S'27행의 COPY' --oneline -- docs/builder-endpoint-runbook.md`는 `575436a`를 출력한다.

## 항목별 현황

확인 명령은 저장소 루트에서 실행한다. 표 안에서 코드 표기가 깨지지 않도록 백틱 자리는 정규식 `.`로 적었다. 결과 열은 `rg -n` 출력에서 파일, 줄 번호, 일치 부분 앞뒤를 옮겼다. 결과 안의 백틱은 지웠고 `…`는 생략한 부분이다. 두 파일을 보는 명령은 출력 두 줄을 `<br>`로 나눴다.

| 항목 | 문제 한 줄 | 처리한 브리프 | 병합 커밋 SHA | 확인 명령 | 현재 결과 | 상태 |
| --- | --- | --- | --- | --- | --- | --- |
| R1 | README B3 x402 v1 기대 문장이 저장 JSON에 없는 v1 헤더·Base Sepolia 문자열을 완료 조건으로 적었다. | q602 (후보 4) | `d78b1d0` | `rg -n '0x519d13cb124f6c1bf5a88b725009e8d4ba8e9550' README.md` | `55:\| B3 x402 v1 \| … \| 저장 JSON의 pass가 true이고 x402의 verify·settle·headers_built가 각각 1이며 plan.payee가 0x519d13cb124f6c1bf5a88b725009e8d4ba8e9550이면 완료다. \| 루프백 모의 결제 \|` | 처리 |
| B1 | 데모 점검 `--base`가 8765라 호스트 8766에 게시한 데모 컨테이너와 다르다. | q601 (후보 2), q594 (후보 3) | `1bbcd39`, `da4cb78` | `rg -n '127.0.0.1:8766 --surface demo' docs/builder-endpoint-runbook.md deploy/BUILDER.md` | `docs/builder-endpoint-runbook.md:14:\| demo \| 호스트에서 python deploy/endpoint_check.py --base http://127.0.0.1:8766 --surface demo. … 컨테이너 안에서는 docker exec <데모 컨테이너> python deploy/endpoint_check.py --base http://127.0.0.1:8765 --surface demo로 실행한다. \|`<br>`deploy/BUILDER.md:37:… 호스트 포트 8766을 컨테이너 안 포트 8765에 연결한 데모 배포는 호스트에서 python deploy/endpoint_check.py --base http://127.0.0.1:8766 --surface demo로 점검한다.` | 처리 |
| B2 | `BUILDER_PORT` 변경 가능 문장이 이미지 HEALTHCHECK 8765 고정과 충돌한다. | q592 (후보 1) | `b265cb6` | `rg -n 'HEALTHCHECK.는 포트 .8765.로 고정' docs/builder.md` | `66:… 로컬 프로세스와 startup_check.py의 기본 포트는 8765이며 BUILDER_PORT로 바꿀 수 있다. 이미지의 HEALTHCHECK는 포트 8765로 고정되어 있으므로 컨테이너의 BUILDER_PORT는 8765로 둔다. …` | 처리 |
| B3 | 절차서가 `deploy/Dockerfile` 복사 목록에 점검 스크립트가 빠졌다고 적었다. | q601 (후보 2) | `1bbcd39` | `rg -n '27행의 COPY' docs/builder-endpoint-runbook.md` | `7:1. … deploy/Dockerfile 27행의 COPY가 deploy/endpoint_check.py를 이미지의 /app/deploy/에 복사하므로 컨테이너 안에서도 docker exec로 같은 명령을 실행할 수 있다.` | 처리 |
| B4 | 로컬 스모크 설명에 HEAD `/healthz`, 데모 점검 11건, 교차 순서, 상태 스냅샷, 404 두 건이 빠졌다. | q592 (후보 1) | `b265cb6` | `rg -n 'HEAD /healthz' docs/builder.md` | `102:… 두 프로세스 모두 HEAD /healthz가 본문 없이 200을 반환하는지 확인한다. … 데모 표면에는 endpoint_check.py의 점검 11건을 적용한다. seed 42로 S1, S2, S3, S1, S3, S2 순서로 교차 실행해 … GET /demo/state의 스냅샷이 … 데모 프로세스의 POST /mcp와 GET /health가 각각 404를 반환하는지도 확인한다.` | 처리 |
| B5 | 없는 경로 `docs/deploy.md`를 가리키고 `gateway/docs/deploy.md`에 `docs/builder.md` 링크가 없다. | q592 (후보 1), q602 (후보 5) | `b265cb6`, `d78b1d0` | `rg -n -e 'docs/builder.md\]' -e 'gateway/docs/deploy.md' docs/builder.md gateway/docs/deploy.md` | `docs/builder.md:175:q116 병합 뒤 기존 gateway/docs/deploy.md에 이 문서로 연결하는 한 줄 링크를 추가한다.`<br>`gateway/docs/deploy.md:32:빌더 기동, 환경변수, 상태 점검과 배포 스크립트 사용법은 [docs/builder.md](../../docs/builder.md)에 적는다.` | 처리 |
| B6 | 두 환경변수 표에 `PYTHON`(기본 `python`, 공백 값 거부)이 없다. | q592 (후보 1), q594 (후보 3) | `b265cb6`, `da4cb78` | `rg -n '빈 값과 공백만 있는 값을 거부' docs/builder.md deploy/BUILDER.md` | `docs/builder.md:34:\| PYTHON \| 로컬 실행 스크립트의 기본값은 python이다. env_check.py는 빈 값과 공백만 있는 값을 거부한다. \|`<br>`deploy/BUILDER.md:58:\| PYTHON \| python \| 로컬 실행 스크립트가 사용하는 Python 실행 파일이다. 환경 점검은 빈 값과 공백만 있는 값을 거부한다. \|` | 처리 |
| B7 | `gateway/Dockerfile` mcp 타깃 행에 포트 숫자만 있고 변수 이름이 없다. | q594 (후보 3) | `da4cb78` | `rg -n 'GATEWAY_MCP_HTTP_PORT. 기본' deploy/BUILDER.md` | `16:\| gateway/Dockerfile 타깃 mcp \| python -m adapters.mcp_server --http \| GATEWAY_MCP_HTTP_PORT 기본 8765 \| /health, /mcp \|` | 처리 |
| B8 | demo-api 타깃 행에 `GATEWAY_HOST`, `GATEWAY_PORT` 기본값이 없다. | q594 (후보 3) | `da4cb78` | `rg -n 'GATEWAY_PORT. 기본 .8000.' deploy/BUILDER.md` | `17:\| gateway/Dockerfile 타깃 demo-api \| python -m gateway.start_http \| GATEWAY_PORT 기본 8000, GATEWAY_HOST 기본 0.0.0.0 \| 데모 FastAPI 앱 전체 \|` | 처리 |
| B9 | `/demo/run`의 FastAPI 시간 제한 5초가 없고 어댑터 POST 상한 30초와 구분되지 않는다. | q592 (후보 1), q594 (후보 3) | `b265cb6`, `da4cb78` | `rg -n '시간 제한 5초' docs/builder.md deploy/BUILDER.md` | `docs/builder.md:38:… /demo/run은 FastAPI가 기본 1024바이트 상한과 자체 시간 제한 5초를 적용한다. … 이 상한의 기본값은 30초이며 BUILDER_REQUEST_TIMEOUT_SECONDS로 설정한다. …`<br>`deploy/BUILDER.md:54:\| BUILDER_MAX_BODY_BYTES \| 65536 \| … /demo/run 은 데모 앱의 본문 상한 1024바이트와 처리 시간 제한 5초를 적용한다. 어댑터의 POST 처리 상한 기본값은 30초다. \|` | 처리 |
| B10 | 절차서의 오류 JSON이 공백 없는 바이트라 `endpoint_check.py` 출력과 다르다. | q601 (후보 2) | `1bbcd39` | `rg -n -F '{"ok": false, "error": "invalid_base"}' docs/builder-endpoint-runbook.md` | `67:\| 1 \| … 인자 오류는 {"ok": false, "error": "invalid_arguments"}, URL 검증 오류는 {"ok": false, "error": "invalid_base"}를 출력한다. \|` | 처리 |
| B11 | 예시 `./deploy/deploy.sh REGISTRY[/NAMESPACE]`를 그대로 넣으면 종료 코드 2다. | q592 (후보 1) | `b265cb6` | `rg -n 'deploy.sh registry.example.com/team' docs/builder.md` | `137:예시 명령 ./deploy/deploy.sh registry.example.com/team은 이미지 빌드·태그·푸시 명령을 DRY RUN: 줄로 출력한다. REGISTRY[/NAMESPACE]는 레지스트리와 선택 네임스페이스를 나타내는 사용법 표기다.` | 처리 |
| B12 | `GATEWAY_ALLOWED_HOSTS` 형식 거부를 `env_check.py`가 하는 것처럼 적었다. | q592 (후보 1) | `b265cb6` | `rg -n 'host_check.py.의 .allowed_hosts.' docs/builder.md` | `46:… GATEWAY_ALLOWED_HOSTS의 형식이 잘못되면 기동 시 gateway/gateway/host_check.py의 allowed_hosts가 거부한다. …` | 처리 |

## 실행 확인

문서 문장과 실제 출력이 같은지 `a446cfd`에서 다시 실행했다. Python은 `/home/box/gate-venv-t/bin/python`이다.

- R1. `PYTHONPATH=gateway:.`로 시드 42 B3 x402 v1 명령을 실행했다. 종료 코드 0, `pass` true, `x402.verify` 1, `x402.settle` 1, `x402.headers_built` 1, `plan.payee` `0x519d13cb124f6c1bf5a88b725009e8d4ba8e9550`이다.
- B10. `deploy/endpoint_check.py --surface other`는 `{"ok": false, "error": "invalid_arguments"}`, `--base http://127.0.0.1:8772/extra --surface demo`는 `{"ok": false, "error": "invalid_base"}`를 출력하고 종료 코드는 둘 다 1이다.
- B11. `./deploy/deploy.sh registry.example.com/team`은 종료 코드 0과 `DRY RUN:` 세 줄을 출력한다.

## 미처리와 남은 점

상태가 `미처리`인 항목은 없다.

B5의 `docs/builder.md:175`는 "`gateway/docs/deploy.md`에 … 링크를 추가한다"는 예정 문장으로 남아 있다. 링크는 `gateway/docs/deploy.md:32`에 이미 있다. triage가 요구한 경로 정정은 끝났고, 예정 문장을 완료 문장으로 바꿀지는 별도 브리프에서 정한다.
