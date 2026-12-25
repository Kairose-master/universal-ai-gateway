# 워크스루 어긋남 분류

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `6b38ff3de43fb89989846e89a7013145f89cbcc4`이다. 동결일은 2026-12-09이다. 출처는 `handoff/memory-split/clean-clone-readme-run.md`와 `handoff/memory-split/builder-doc-walkthrough.md`이다. 두 출처의 비교 기준은 `969ac2fbe23dbc3e8be3b6b38842aa622bfca865`이다. `969ac2f..6b38ff3`에서 어긋남 표의 빌더 문서와 코드는 커밋 차이가 없다. `README.md`는 7행과 60행만 바뀌었다. 60행은 M9-2owner를 감사 루트 대조 기대에 넣었다. 54행 기대 문장은 그대로다.

분류 대상은 clean-clone 결과 표에서 기대와 어긋난 1행과 builder-doc-walkthrough.md 어긋난 값 표 12행이다. 상태 `미해결`은 현재 트리에서 그 차이가 남아 있다는 뜻이다. 고친 커밋이 있는 행은 없다. 동결 전 `필요`는 문서 명령을 그대로 실행하거나 배포 당일 절차의 문장을 그대로 보관하면 종료 코드, 포트, 바이트, 이미지 내용이 어긋나는 행이다. `선택`은 적힌 명령과 기본값으로 기동과 점검이 되고, 표에 이름이나 추가 검사 항목이 빠진 행이다.

## 어긋남

| ID | 출처 | 상태 | 고칠 파일:줄 | 고칠 내용 | 동결 전 | 제안 브리프 |
| --- | --- | --- | --- | --- | --- | --- |
| R1 | `clean-clone-readme-run.md:35`, `:45` | 미해결 | `README.md:54` | 기대 문장을 저장 JSON의 pass, verify 1, settle 1, headers_built 1, 수취인 `0x519d13cb124f6c1bf5a88b725009e8d4ba8e9550`로 적는다. | 필요 | 후보 4 |
| B1 | `builder-doc-walkthrough.md:214` | 미해결 | `docs/builder-endpoint-runbook.md:14`, `deploy/BUILDER.md:37` | 데모 `--base`에 호스트 포트 8766과 컨테이너 안 포트 8765를 같이 적는다. | 필요 | 후보 2, 후보 3 |
| B2 | `builder-doc-walkthrough.md:215` | 미해결 | `docs/builder.md:65` | 로컬 프로세스와 `startup_check.py`는 포트를 바꿀 수 있고, 이미지 HEALTHCHECK는 8765 고정이라 컨테이너의 `BUILDER_PORT`는 8765로 둔다고 적는다. | 필요 | 후보 1 |
| B3 | `builder-doc-walkthrough.md:216` | 미해결 | `docs/builder-endpoint-runbook.md:7` | 점검 스크립트가 빠졌다는 문장을 `deploy/Dockerfile:27`이 `deploy/endpoint_check.py`를 복사한다는 문장으로 고친다. | 필요 | 후보 2 |
| B4 | `builder-doc-walkthrough.md:217` | 미해결 | `docs/builder.md:101` | HEAD `/healthz`, 데모 표면 점검 11건, `S1,S2,S3,S1,S3,S2` 교차, 상태 스냅샷, `POST /mcp` 404, `GET /health` 404를 보탠다. | 선택 | 후보 1 |
| B5 | `builder-doc-walkthrough.md:218` | 미해결 | `docs/builder.md:174` | 경로를 `gateway/docs/deploy.md`로 고친다. 그 파일에 `docs/builder.md` 링크를 넣는 수정은 후보 5이다. | 선택 | 후보 1, 후보 5 |
| B6 | `builder-doc-walkthrough.md:219` | 미해결 | `docs/builder.md:20`, `deploy/BUILDER.md:49` | 두 환경변수 표에 `PYTHON` 행을 넣어 기본값 `python`과 공백 값 거부를 적는다. | 선택 | 후보 1, 후보 3 |
| B7 | `builder-doc-walkthrough.md:220` | 미해결 | `deploy/BUILDER.md:16` | 변수 이름 `GATEWAY_MCP_HTTP_PORT`와 기본값 8765를 적는다. | 선택 | 후보 3 |
| B8 | `builder-doc-walkthrough.md:221` | 미해결 | `deploy/BUILDER.md:17` | `GATEWAY_HOST` 기본 `0.0.0.0`과 `GATEWAY_PORT` 기본 8000을 적는다. | 선택 | 후보 3 |
| B9 | `builder-doc-walkthrough.md:222` | 미해결 | `docs/builder.md:37`, `deploy/BUILDER.md:54` | FastAPI `/demo/run` 시간 제한 5초를 적고, 어댑터 POST 상한 30초와 자리를 구분한다. | 필요 | 후보 1, 후보 3 |
| B10 | `builder-doc-walkthrough.md:223` | 미해결 | `docs/builder-endpoint-runbook.md:49` | 오류 JSON을 `{"ok": false, "error": "invalid_arguments"}`와 `{"ok": false, "error": "invalid_base"}`로 고친다. | 필요 | 후보 2 |
| B11 | `builder-doc-walkthrough.md:224` | 미해결 | `docs/builder.md:136` | 예시를 `./deploy/deploy.sh registry.example.com/team`으로 적고, `REGISTRY[/NAMESPACE]`는 사용법 표기라고 적는다. | 필요 | 후보 1 |
| B12 | `builder-doc-walkthrough.md:225` | 미해결 | `docs/builder.md:45` | `GATEWAY_ALLOWED_HOSTS`의 형식 거부는 기동 시 `gateway/gateway/host_check.py`의 `allowed_hosts`가 한다고 적는다. | 필요 | 후보 1 |

## 재확인

재확인은 작업 사본 `/workspace/kakao-gateway/wt-q585`의 `6b38ff3`에서 했다. 시드 42의 B3 x402 v1 명령은 `PYTHONPATH=gateway:.`와 `/home/box/gate-venv-t/bin/python gateway/scripts/scenario_b3_copurchase.py --seed 42 --payment x402 --x402-version 1 --x402-network eip155:84532 --json`이다.

- R1. 종료 코드 0, pass true, `x402.verify` 1, `x402.settle` 1, `x402.headers_built` 1, `plan.payee`는 위 주소다. 저장 JSON에 `X-PAYMENT`, `X-PAYMENT-RESPONSE`, `eip155:84532`는 없다. `_x402_summary`는 횟수와 불리언만 넣는다. README 시나리오 표가 이 문자열을 완료 문장에 두므로 동결 전 필요하다.
- B1. `docs/builder.md:98`은 로컬 데모 `BUILDER_PORT=8766`이고 `:127`은 호스트 8766, 컨테이너 8765다. 절차서 14행과 `deploy/BUILDER.md:37`의 데모 `--base`는 `http://127.0.0.1:8765`다. `deploy/endpoint_check.py:10`과 `deploy/builder_app.py:179`의 기본 포트는 8765다. 8766에 띄운 데모를 8765 예시로 점검하면 다른 표면이나 닫힌 포트를 본다.
- B2. `docs/builder.md:65`는 `BUILDER_PORT`로 바꿀 수 있다고 적고 `:98`은 8766을 넣는다. `deploy/BUILDER.md:52`는 HEALTHCHECK가 8765를 보므로 값을 바꾸지 않는다고 적는다. `deploy/builder_app.py:179`는 `BUILDER_PORT`로 리슨하고 `deploy/Dockerfile:33`의 HEALTHCHECK URL은 8765다.
- B3. 절차서 7행은 점검 스크립트가 `deploy/Dockerfile` 복사 목록에 빠졌다고 적는다. `deploy/Dockerfile:27`의 COPY에 `deploy/endpoint_check.py`가 있고 `deploy/Dockerfile.dockerignore:15`는 `!deploy/endpoint_check.py`다.
- B4. `deploy/smoke_local.py:45`는 HEAD `/healthz`를 보고 `:54`는 데모 표면 11건을 돌리며 `:73`부터 교차 순서, 상태 스냅샷, `POST /mcp` 404, `GET /health` 404를 본다. `docs/builder.md:101`은 그중 일부만 적는다. 적힌 검사는 스크립트에 있다.
- B5. 저장소 루트 `docs/deploy.md`는 없다. `gateway/docs/deploy.md:30`은 `deploy/BUILDER.md`로 연결되고 `docs/builder.md` 링크는 그 파일에 없다. README 66행이 배포 당일 절차서로 연결된다.
- B6. `deploy/env_check.py:37`은 `PYTHON`이 환경에 있고 공백이면 오류 이름에 넣는다. `deploy/run_local.sh:4`는 `PYTHON`의 기본값을 `python`으로 둔다. `docs/builder.md:20` 표와 `deploy/BUILDER.md:49` 표에 그 이름이 없다. 문서의 `PYTHON=python ./deploy/run_local.sh`는 그 기본값과 같다.
- B7. `gateway/adapters/mcp_server.py:68`의 이름은 `GATEWAY_MCP_HTTP_PORT`이고 `:71`의 기본값은 8765다. `gateway/Dockerfile:36`은 `EXPOSE 8765`다. `deploy/BUILDER.md:16`은 포트 숫자만 적는다. 빌더 프로세스는 `BUILDER_PORT`를 쓴다.
- B8. `gateway/gateway/start_http.py:27`은 `GATEWAY_HOST` 기본 `0.0.0.0`, `:28`은 `GATEWAY_PORT` 기본 8000이다. `gateway/Dockerfile:41`은 `EXPOSE 8000`다. `deploy/BUILDER.md:17`은 포트 숫자만 적는다.
- B9. `gateway/gateway/api.py:57`의 `REQUEST_TIMEOUT_SECONDS`는 5이고 `:152`가 `/demo/run`에 적용한다. 본문 상한 1024는 `api.py:56`과 두 문서가 같다. `deploy/builder_app.py:145`의 어댑터 기본은 30초이고 `deploy/BUILDER.md:55`도 30초다. `docs/builder.md:37`은 FastAPI 시간 제한의 초가 없다. 공식 시드 42 응답은 캐시에 있고, 배포 문서의 POST 상한과 데모 라우트 상한이 다르므로 동결 전 필요하다.
- B10. `deploy/endpoint_check.py --surface other`의 stdout은 `{"ok": false, "error": "invalid_arguments"}`이고 종료 코드는 1이다. `--base http://127.0.0.1:8772/extra`의 stdout은 `{"ok": false, "error": "invalid_base"}`이다. 두 호출은 `:18`과 `:142`의 `json.dumps` 기본 구분자다. 성공 JSON은 `:148`의 `separators=(",", ":")`라 공백이 없다. 절차서 49행은 공백 없는 오류 JSON을 적는다.
- B11. `./deploy/deploy.sh 'REGISTRY[/NAMESPACE]'`는 종료 코드 2와 `DRY RUN: usage: deploy/deploy.sh REGISTRY[/NAMESPACE]`이다. `./deploy/deploy.sh registry.invalid`는 종료 코드 0과 DRY RUN 세 줄이다. 거부는 `deploy/deploy.sh:4`의 정규식이다.
- B12. `DEMO_MODE=1`, `GATEWAY_CONNECTION_TOKEN`이 있고 `GATEWAY_ALLOWED_HOSTS=***`일 때 `deploy.env_check.validate_env`의 오류 목록은 비어 있다. `gateway/gateway/host_check.py:42`의 `allowed_hosts`는 형식이 틀린 목록에서 기동을 거부하고, `deploy/builder_app.py:180`이 그 함수를 기동 때 호출한다. `docs/builder.md:29`는 형식과 거부를 적고 `:45`는 `env_check.py`가 선택 설정의 형식과 범위를 검사한다고 적는다.

## 브리프 후보

필요 행은 후보 1부터 후보 4까지다. 한 후보의 파일은 다른 후보에 없다. B1과 B9는 파일을 둘로 나눠 각 후보의 수용 기준에 한 줄씩 들어간다. 선택 행은 같은 파일의 후보에 나중에 넣는다.

### 후보 1

수정 범위: `docs/builder.md`

필요 행: B2, B9의 37행, B11, B12

선택 행: B4, B5의 174행, B6의 `docs/builder.md` 표

수용 기준: 37행에 `/demo/run`의 FastAPI 시간 제한 5초가 있고, 45행은 `GATEWAY_ALLOWED_HOSTS` 형식 거부를 기동 시 `host_check.allowed_hosts`로 적고, 65행은 로컬 포트 변경과 이미지 HEALTHCHECK 8765 유지를 같이 적고, 136행 예시는 `deploy/deploy.sh`에 넣어 종료 코드 0이다.

### 후보 2

수정 범위: `docs/builder-endpoint-runbook.md`

필요 행: B1의 14행, B3, B10

수용 기준: 7행은 `deploy/Dockerfile`이 `deploy/endpoint_check.py`를 복사한다고 적고, 14행 데모 `--base`는 호스트 포트 8766과 컨테이너 포트 8765를 구분하고, 49행 오류 JSON 두 문자열은 `deploy/endpoint_check.py`의 출력 바이트와 같다.

### 후보 3

수정 범위: `deploy/BUILDER.md`

필요 행: B1의 37행, B9의 54행

선택 행: B6의 환경변수 표, B7, B8

수용 기준: 37행 데모 `--base`는 호스트 포트 8766과 컨테이너 포트 8765를 구분하고, 54행은 데모 앱 `/demo/run` 시간 제한 5초와 어댑터 POST 상한 30초를 같이 적는다.

### 후보 4

수정 범위: `README.md`

필요 행: R1

수용 기준: 54행 기대 문장은 시드 42 저장 JSON의 pass, verify 1, settle 1, headers_built 1, 수취인 `0x519d13cb124f6c1bf5a88b725009e8d4ba8e9550`를 완료 조건으로 적는다.

### 후보 5

선택 행 B5의 링크 추가만 다룬다. 필요 행은 없다.

수정 범위: `gateway/docs/deploy.md`

수용 기준: 카카오 빌더 배포 절에 `docs/builder.md`로 가는 링크가 있다.

## 종료 코드 127

아래 행은 어긋난 값 표에 들어 있지 않다. 설치 인터프리터로 다시 실행한 같은 절차는 문서 기대와 같다. `docker` 행은 이미지를 만들지 못했다.

| 출처 | 명령 | 종료 코드 | 분류 |
| --- | --- | --- | --- |
| `builder-doc-walkthrough.md:20` | `env -i` 뒤 문서의 `python -B deploy/env_check.py`, 필수 값 있음 | 127 | PATH에 `python`이 없다 |
| `builder-doc-walkthrough.md:22` | `env -i` 뒤 문서의 `python -B deploy/env_check.py`, 환경 비움 | 127 | PATH에 `python`이 없다 |
| `builder-doc-walkthrough.md:30` | `env -i BUILDER_PORT=18765 python -B deploy/startup_check.py` | 127 | PATH에 `python`이 없다 |
| `builder-doc-walkthrough.md:59` | `docker build -f deploy/Dockerfile -t kakao-gateway-builder:local .` | 127 | `docker` 실행 파일이 없다 |
| `builder-doc-walkthrough.md:60` | 문서의 MCP `docker run` | 127 | `docker` 실행 파일이 없다 |
| `builder-doc-walkthrough.md:61` | 문서의 데모 `docker run` | 127 | `docker` 실행 파일이 없다 |
| `builder-doc-walkthrough.md:198` | `deploy/BUILDER.md:5`의 같은 `docker build` | 127 | `docker` 실행 파일이 없다 |
