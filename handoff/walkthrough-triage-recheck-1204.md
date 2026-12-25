# 워크스루 분류 재확인 (2026-12-04)

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `1f60570a0a66358574c676266141682126a4c776`이다. 작업 사본은 `integration/r21`의 `999457278dabb89db96491c7f86f48b0e8b5410d`에서 만든 `q658-walkthrough-triage-recheck`이다. `f10a87364a1d8675483d64fc48c9004e0a211f36`은 이 사본의 조상이다. 동결일은 2026-12-09다. 출처는 `handoff/walkthrough-triage-status.md`의 항목별 현황 13행이다. 그 문서의 기준 커밋 `a446cfd06874b270bad229b4073913faa5695639`도 이 사본의 조상이다.

Python은 `/home/box/gate-venv-t/bin/python`이다. 확인 명령은 저장소 루트에서 실행했다. 판정 `유지`는 문서의 상태 값 `처리`가 현재 트리와 같다는 뜻이다.

## 항목

| 항목 | 문서의 상태 | 확인 명령 | 실제 결과 | 판정 |
| --- | --- | --- | --- | --- |
| R1 | 처리 | `rg -n '0x519d13cb124f6c1bf5a88b725009e8d4ba8e9550' README.md`<br>`git log -S'0x519d13cb124f6c1bf5a88b725009e8d4ba8e9550' --oneline -- README.md`<br>`PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python gateway/scripts/scenario_b3_copurchase.py --seed 42 --payment x402 --x402-version 1 --x402-network eip155:84532 --json` | `rg`는 62행이다. 완료 문장은 저장 JSON의 `pass`가 true이고 `x402`의 `verify`·`settle`·`headers_built`가 각각 1이며 `plan.payee`가 `0x519d13cb124f6c1bf5a88b725009e8d4ba8e9550`이면 완료다. 현황표가 적은 55행에서 7행 아래로 옮긴 이유는 `bc27678`이 그 위에 설치 항목 7행을 넣었기 때문이다. `git log -S`는 `6898b64`만 출력한다. 시나리오 종료 코드는 0이다. `pass`는 true, `verify`·`settle`·`headers_built`는 각 1, `plan.payee`는 그 주소다. 저장 JSON에 `X-PAYMENT`, `X-PAYMENT-RESPONSE`, `eip155:84532` 문자열은 없다. | 유지 |
| B1 | 처리 | `rg -n '127.0.0.1:8766 --surface demo' docs/builder-endpoint-runbook.md deploy/BUILDER.md`<br>`git log -S'127.0.0.1:8766 --surface demo' --oneline -- docs/builder-endpoint-runbook.md deploy/BUILDER.md`<br>`/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_builder_docs_ports.py::test_live_p498_builder_docs_ports -q -n 4` | 절차서 14행은 호스트 `http://127.0.0.1:8766 --surface demo`와 컨테이너 안 `http://127.0.0.1:8765 --surface demo`를 같이 적는다. `deploy/BUILDER.md` 37행도 호스트 8766과 컨테이너 안 8765를 같이 적는다. 줄 번호와 문장은 현황표와 같다. `git log -S`는 `575436a`, `2390c8c`이다. 시험 `test_live_p498_builder_docs_ports`는 종료 코드 0이다. | 유지 |
| B2 | 처리 | `rg -n 'HEALTHCHECK.는 포트 .8765.로 고정' docs/builder.md`<br>``git log -S'HEALTHCHECK`는 포트' --oneline -- docs/builder.md``<br>`/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_builder_docs_ports.py::test_live_p498_builder_docs_ports -q -n 4` | `docs/builder.md` 66행에 로컬 기본 포트 8765, `BUILDER_PORT` 변경, 이미지 `HEALTHCHECK` 8765 고정, 컨테이너 `BUILDER_PORT` 8765 유지가 있다. `9b483e3`이 같은 행 끝에 TIME-WAIT 문장을 붙였다. `git log -S`는 `70c1b06`이다. `deploy/Dockerfile` 33–34행 HEALTHCHECK URL은 `http://127.0.0.1:8765/healthz`이다. 위 시험의 종료 코드는 0이다. | 유지 |
| B3 | 처리 | `rg -n '27행의 COPY' docs/builder-endpoint-runbook.md`<br>`git log -S'27행의 COPY' --oneline -- docs/builder-endpoint-runbook.md` | 절차서 7행은 `deploy/Dockerfile` 27행의 COPY가 `deploy/endpoint_check.py`를 `/app/deploy/`에 복사한다고 적는다. `git log -S`는 `575436a`이다. `deploy/Dockerfile` 27행은 `COPY deploy/__init__.py deploy/builder_app.py deploy/mcp_alias.py deploy/endpoint_check.py deploy/`이다. | 유지 |
| B4 | 처리 | `rg -n 'HEAD /healthz' docs/builder.md`<br>`git log -S'HEAD /healthz' --oneline -- docs/builder.md` | `docs/builder.md` 102행에 `HEAD /healthz`, 데모 표면 점검 11건, `S1, S2, S3, S1, S3, S2`, `GET /demo/state` 스냅샷, `POST /mcp`와 `GET /health`의 404가 있다. `git log -S`는 `70c1b06`이다. `deploy/smoke_local.py` 45행은 `HEAD /healthz`, 54행은 데모 표면 `check_endpoints`, 74행은 같은 교차 순서, 77–80행은 상태 스냅샷, 84–85행은 두 404이다. 데모 표면에서 `check`가 도는 횟수는 11이다. GET `/healthz`, HEAD `/healthz`, 데모 경로 4개, 제외 경로 2개, `/admin`, `/docs`, 잘못된 Host의 GET `/healthz`이다. | 유지 |
| B5 | 처리 | `rg -n -e 'docs/builder.md\]' -e 'gateway/docs/deploy.md' docs/builder.md gateway/docs/deploy.md`<br>`git log -S'gateway/docs/deploy.md' --oneline -- docs/builder.md`<br>`git log -S'docs/builder.md' --oneline -- gateway/docs/deploy.md` | `docs/builder.md` 175행은 `gateway/docs/deploy.md`에 이 문서로 연결하는 한 줄 링크를 추가한다고 적는다. `gateway/docs/deploy.md` 32행에 `[docs/builder.md](../../docs/builder.md)` 링크가 있다. `git log -S`는 각각 `70c1b06`, `6898b64`이다. 저장소 루트 `docs/deploy.md`는 없다. | 유지 |
| B6 | 처리 | `rg -n '빈 값과 공백만 있는 값을 거부' docs/builder.md deploy/BUILDER.md`<br>`git log -S'빈 값과 공백만 있는 값을 거부' --oneline -- docs/builder.md deploy/BUILDER.md` | `docs/builder.md` 34행과 `deploy/BUILDER.md` 58행에 `PYTHON` 기본값 `python`과 빈 값·공백 값 거부가 있다. `git log -S`는 `70c1b06`, `2390c8c`이다. `deploy/run_local.sh` 4행은 `python=${PYTHON:-python}`이다. `validate_env`에 `PYTHON`이 공백이면 오류 목록은 `['PYTHON']`이고, 키가 없으면 그 이름은 없다. | 유지 |
| B7 | 처리 | `rg -n 'GATEWAY_MCP_HTTP_PORT. 기본' deploy/BUILDER.md`<br>`git log -S'GATEWAY_MCP_HTTP_PORT' --oneline -- deploy/BUILDER.md` | `deploy/BUILDER.md` 16행은 `GATEWAY_MCP_HTTP_PORT` 기본 `8765`이다. `git log -S`는 `2390c8c`이다. `gateway/adapters/mcp_server.py` 68행 이름은 `GATEWAY_MCP_HTTP_PORT`, 71행 기본값은 8765이다. | 유지 |
| B8 | 처리 | `rg -n 'GATEWAY_PORT. 기본 .8000.' deploy/BUILDER.md`<br>`git log -S'GATEWAY_HOST' --oneline -- deploy/BUILDER.md` | `deploy/BUILDER.md` 17행은 `GATEWAY_PORT` 기본 `8000`, `GATEWAY_HOST` 기본 `0.0.0.0`이다. `git log -S`는 `2390c8c`이다. `gateway/gateway/start_http.py` 27–28행 기본값은 `0.0.0.0`과 8000이다. | 유지 |
| B9 | 처리 | `rg -n '시간 제한 5초' docs/builder.md deploy/BUILDER.md`<br>`git log -S'시간 제한 5초' --oneline -- docs/builder.md deploy/BUILDER.md` | `docs/builder.md` 38행은 `/demo/run`의 FastAPI 시간 제한 5초와 어댑터 POST 상한 기본 30초를 같이 적는다. `deploy/BUILDER.md` 54행도 처리 시간 제한 5초와 어댑터 POST 상한 기본 30초를 같이 적는다. `git log -S`는 `70c1b06`, `2390c8c`이다. `gateway/gateway/api.py` 57행 `REQUEST_TIMEOUT_SECONDS`는 5이고 152행이 `/demo/run`에 적용한다. `deploy/builder_app.py` 145행 기본 시간 상한은 30초다. | 유지 |
| B10 | 처리 | `rg -n -F '{"ok": false, "error": "invalid_base"}' docs/builder-endpoint-runbook.md`<br>`git log -S'{"ok": false, "error": "invalid_base"}' --oneline -- docs/builder-endpoint-runbook.md`<br>`/home/box/gate-venv-t/bin/python deploy/endpoint_check.py --surface other`<br>`/home/box/gate-venv-t/bin/python deploy/endpoint_check.py --base http://127.0.0.1:8772/extra --surface demo` | 절차서 67행은 `{"ok": false, "error": "invalid_arguments"}`와 `{"ok": false, "error": "invalid_base"}`를 적는다. `git log -S`는 `575436a`이다. 첫 명령의 표준 출력은 `{"ok": false, "error": "invalid_arguments"}`이고 종료 코드는 1이다. 둘째 명령의 표준 출력은 `{"ok": false, "error": "invalid_base"}`이고 종료 코드는 1이다. 표준 오류는 둘 다 비어 있다. | 유지 |
| B11 | 처리 | `rg -n 'deploy.sh registry.example.com/team' docs/builder.md`<br>`git log -S'deploy.sh registry.example.com/team' --oneline -- docs/builder.md`<br>`./deploy/deploy.sh registry.example.com/team` | `docs/builder.md` 137행은 `./deploy/deploy.sh registry.example.com/team`이 `DRY RUN:` 줄을 출력하고 `REGISTRY[/NAMESPACE]`는 사용법 표기라고 적는다. `git log -S`는 `70c1b06`이다. 실행 종료 코드는 0이고 표준 출력은 `DRY RUN:` 세 줄이다. | 유지 |
| B12 | 처리 | `rg -n 'host_check.py.의 .allowed_hosts.' docs/builder.md`<br>`git log -S'host_check.py' --oneline -- docs/builder.md` | `docs/builder.md` 46행은 `GATEWAY_ALLOWED_HOSTS` 형식 거부를 기동 시 `gateway/gateway/host_check.py`의 `allowed_hosts`로 적는다. `git log -S`는 `70c1b06`이다. `3b849b9`는 같은 행의 다음 예 문장만 바꿨다. `DEMO_MODE=1`, 토큰 있음, `GATEWAY_ALLOWED_HOSTS=***`일 때 `deploy.env_check.validate_env`의 오류 목록은 비어 있다. `allowed_hosts('***')`는 `SystemExit`로 `GATEWAY_ALLOWED_HOSTS must be a comma-separated list of exact host names`를 낸다. `deploy/builder_app.py` 180행이 기동 때 `allowed_hosts`를 호출한다. | 유지 |

## 표 밖 문장

- q593 브랜치 `q593-endpoint-runbook-fix`는 `b2f8c56848b92e6e8226d9a2228573344ed2a7a4`를 가리킨다. `git rev-list --count HEAD..q593-endpoint-runbook-fix`는 0이다. 후보 2의 내용 커밋은 `575436a`이고 병합은 `1bbcd39`이다.
- q596 병합 `08144ff`는 `.github/workflows/deploy-smoke.yml`과 시험, `security/properties.md`를 바꾼다. 13행의 파일은 그 병합에 없다.
- q614 병합 `f98c863`의 시험 `gateway/tests/test_builder_docs_ports.py::test_live_p498_builder_docs_ports`는 위 B1·B2 행에서 종료 코드 0이다.
- 후보 병합 `b265cb6`, `1bbcd39`, `da4cb78`, `d78b1d0`과 내용 커밋 `70c1b06`, `575436a`, `2390c8c`, `6898b64`는 현재 HEAD의 조상이다.

## 원 문서

상태 값이 바뀐 행은 없다. `handoff/walkthrough-triage-status.md`는 그대로 둔다. R1의 결과 열에 적힌 55행은 현재 62행이다. 상태 열은 `처리`로 유지되므로 그 행은 고치지 않았다.

## 동결 전 닫을 항목

기준일은 2026-12-09다. 13행의 상태는 모두 `처리`로 유지된다. 동결 전에 닫아야 하는 항목은 없다.

| 항목 | 담당 후보 | 예상 작업량 |
| --- | --- | --- |
| 없음 |  |  |

B5의 `docs/builder.md` 175행은 링크를 추가한다는 예정 문장으로 남아 있다. 링크는 `gateway/docs/deploy.md` 32행에 있다. 현황표는 이 문장 변경을 별도 브리프에 남겨 두었고, 출처 `handoff/memory-split/walkthrough-triage.md`의 B5 동결 전 열은 선택이다. 위 목록에 넣지 않는다.
