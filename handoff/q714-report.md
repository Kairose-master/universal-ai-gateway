보안 감사 대상

- `deploy/deploy.sh`의 레지스트리 식, 종료 코드 2의 사용법 문장, `--rollback-tag`의 태그 식, 단계 1–6의 echo 출력. docker 실행 파일 호출이 있는지 본다.
- `deploy/tests/test_deploy_dry_steps.py`의 LIVE-P555 다섯 노드. 단계 순서, 되돌리기 태그, 종료 코드 2, 센티널 docker, 같은 입력의 바이트 일치를 본다.
- `security/properties.md`의 LIVE-P555 행과 시험 노드 연결을 본다.
- 이 보고서의 기준 커밋, 변경 전 출력, 변경 후 실행 표, 시험 결과, 체크리스트 1.7과의 차이를 본다.

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 결과는 `a4235441e8b2349514c8d5ac3fa0d2445915b4ed`이다. 이 커밋은 `feat/r21-multihost`의 `f10a87364a1d8675483d64fc48c9004e0a211f36` 이후이다. 작업 분기는 `integration/r21`에서 만든 `q714-deploy-sh-dry-run-steps`이다. 작업 사본은 `/workspace/kakao-gateway/wt-q714`이다. 동결일은 2026-12-09이다.

## 변경 파일

- `deploy/deploy.sh`
- `deploy/tests/test_deploy_dry_steps.py`
- `security/properties.md`
- `handoff/q714-report.md`

`deploy/builder_app.py`, `deploy/endpoint_check.py`, `deploy/smoke_local.py`, `deploy/BUILDER.md`는 그대로다. 기존 deploy 시험 파일의 기대값은 그대로다. `gateway/gateway`와 `mesh/rules`는 그대로다.

## 변경 전 DRY RUN

기준 스크립트는 13행이었다. 2행은 `set -euo pipefail`이다.

인자 검증은 4–7행이었다. 인자가 하나이고 `^[a-z0-9][a-z0-9.:-]*(/[a-z0-9][a-z0-9._-]*)*$`에 맞을 때만 계속했다. 어긋나면 `DRY RUN: usage: deploy/deploy.sh REGISTRY[/NAMESPACE]`를 출력하고 종료 코드 2로 끝났다.

9행은 로컬 이미지 이름을 `kakao-gateway-builder:local`로 두었다. 10행은 원격 이미지 이름을 `인자/kakao-gateway-builder:local`로 두었다. 11–13행은 빌드, 태그, 푸시를 `echo`로 출력했다. 스크립트에 docker 호출은 없었다.

`deploy/Dockerfile`의 로컬 태그는 `kakao-gateway-builder:local`이다. 기반은 `python:3.12-slim`이고 진입점은 `python -m deploy.builder_app`이다. `EXPOSE`는 8765이다. `HEALTHCHECK`는 `--interval=30s --timeout=3s --start-period=30s --retries=3`으로 `http://127.0.0.1:8765/healthz`를 확인한다.

`deploy/tests`의 기존 시험은 `deploy.sh`를 실행하지 않는다. `handoff/builder-deploy-checklist.md` 1.7은 스크립트를 호출하지 않고 1–13행을 표로 적는다. 1.8은 1–13행에 계정 연결 명령이 없다고 적는다. 6.2는 11–13행이 푸시 문자열만 출력하므로 이 점검에서 원격 이미지가 생기지 않는다고 적는다.

변경 전 스크립트를 `bash deploy/deploy.sh`로 각 입력마다 두 번 실행했다. docker 실행 파일은 PATH에 없었다. 네트워크와 레지스트리 명령은 호출하지 않았다. 표준 오류는 비어 있었다.

| 입력 | 종료 코드 | 표준 출력 | 두 번 실행 |
| --- | --- | --- | --- |
| 인자 없음 | 2 | `DRY RUN: usage: deploy/deploy.sh REGISTRY[/NAMESPACE]` | 바이트 같음 |
| `REGISTRY[/NAMESPACE]` | 2 | 위 사용법과 같음 | 바이트 같음 |
| `BadRegistry` | 2 | 위 사용법과 같음 | 바이트 같음 |
| `registry.example.com/Team` | 2 | 위 사용법과 같음 | 바이트 같음 |
| `registry.example.com/team --rollback-tag previous` | 2 | 위 사용법과 같음 | 바이트 같음 |
| `registry.invalid` | 0 | 빌드, 태그, 푸시 세 줄 | 바이트 같음 |
| `registry.example.com/team` | 0 | 아래 세 줄 | 바이트 같음 |

`registry.example.com/team`의 변경 전 표준 출력:

```text
DRY RUN: docker build -f deploy/Dockerfile -t kakao-gateway-builder:local .
DRY RUN: docker tag kakao-gateway-builder:local registry.example.com/team/kakao-gateway-builder:local
DRY RUN: docker push registry.example.com/team/kakao-gateway-builder:local
```

사용법 출력의 SHA-256 앞 16자는 `1f282b3a7cc77297`이다. `registry.example.com/team` 출력의 SHA-256 앞 16자는 `59f29c0a3d1b9689`이다. `registry.invalid` 출력의 SHA-256 앞 16자는 `ba97c522db8f0731`이다.

## 확장

레지스트리 식은 4행의 식과 같다. 사용법 문장도 같다. 레지스트리가 없거나 식에 맞지 않거나, 위치 인자가 둘 이상이거나, 알 수 없는 옵션이 있으면 종료 코드 2와 그 사용법을 낸다.

`--rollback-tag TAG`를 한 번 받을 수 있다. 레지스트리 앞이나 뒤 모두 받는다. TAG 식은 `^[a-z0-9][a-z0-9._-]{0,127}$`이다. 값이 없거나 식에 맞지 않거나 옵션이 두 번이면 종료 코드 2와 같은 사용법을 낸다. 옵션을 생략하면 되돌리기 태그는 `previous`이다.

원격 이미지 이름은 `레지스트리/kakao-gateway-builder:local`이다. 이 이름이 `^[a-z0-9][a-z0-9.:-]*(/[a-z0-9][a-z0-9._-]*)+:[a-z0-9][a-z0-9._-]*$`에 맞으면 `DRY RUN: image name ok` 줄을 출력한다. 이어서 변경 전의 빌드, 태그, 푸시 세 줄을 출력하고, 단계 번호를 붙인 명령을 출력한다.

| 단계 | 명령 |
| --- | --- |
| 1 | `docker build -f deploy/Dockerfile -t kakao-gateway-builder:local .` |
| 2 | `docker tag`로 로컬 이름을 원격 이름에 붙인다 |
| 3 | `docker push`로 원격 이름을 푸시한다 |
| 4 | `docker run --rm --name kakao-gateway-builder -p 127.0.0.1:8765:8765`와 문서의 토큰 마운트 문자열, 원격 이미지 |
| 5 | `docker logs kakao-gateway-builder` |
| 6 | `docker tag`로 `레지스트리/kakao-gateway-builder:되돌리기태그`를 원격 이름에 붙인다 |

4단계의 마운트 문자열은 `docs/builder.md`의 `${TOKEN_TABLE:?}` 형태를 그대로 둔다. 셸은 그 값을 확장하지 않는다. 출력에 시각은 없다. 각 줄은 `echo`이다.

## 실행

확장 뒤 네 입력을 `/usr/bin/bash deploy/deploy.sh`로 각각 두 번 실행했다. 작업 디렉터리는 `/workspace/kakao-gateway/wt-q714`이다. 환경은 `TZ=UTC`, `LANG=C`, `LC_ALL=C`이다. PATH 맨 앞은 `/tmp/q714-sentinel`이다. 그 디렉터리의 `docker`는 `DOCKER_INVOKED`를 출력하고 `/tmp/q714-sentinel/called`를 만든 뒤 종료 코드 42로 끝나도록 두었다. 네 입력의 실행이 끝난 뒤 `called` 파일은 없다. docker 데몬, 네트워크, 레지스트리 클라이언트는 호출하지 않았다. 표준 오류는 네 경우 모두 비어 있다.

| 입력 | 종료 코드 | 표준 출력 SHA-256 | 두 번 실행 |
| --- | --- | --- | --- |
| `registry.example.com/team` | 0 | `3bee6e6780b5be35ff56e5b4f3b41ea89257a98822b37f99c947dc2f899c8463` | 바이트 같음 |
| `BadRegistry` | 2 | `1f282b3a7cc7729783dce0339cc668c134fe81a85504a50ac5eba573661c120e` | 바이트 같음 |
| `registry.example.com/team --rollback-tag prev1` | 0 | `9651c2a2bcb9d81bb1372e5416e9274eece0dc928d409babafd2fa1d42ef1a3d` | 바이트 같음 |
| `registry.example.com/team --rollback-tag Latest` | 2 | `1f282b3a7cc7729783dce0339cc668c134fe81a85504a50ac5eba573661c120e` | 바이트 같음 |

사용법 SHA-256의 앞 16자 `1f282b3a7cc77297`는 변경 전 사용법과 같다. `BadRegistry`와 `Latest`의 표준 출력은 같다. `Latest`는 대문자로 시작해 태그 식에 맞지 않는다. `prev1`은 6단계의 `kakao-gateway-builder:prev1`에 들어간다.

`registry.example.com/team`:

```text
DRY RUN: image name ok registry.example.com/team/kakao-gateway-builder:local
DRY RUN: docker build -f deploy/Dockerfile -t kakao-gateway-builder:local .
DRY RUN: docker tag kakao-gateway-builder:local registry.example.com/team/kakao-gateway-builder:local
DRY RUN: docker push registry.example.com/team/kakao-gateway-builder:local
DRY RUN: 1 docker build -f deploy/Dockerfile -t kakao-gateway-builder:local .
DRY RUN: 2 docker tag kakao-gateway-builder:local registry.example.com/team/kakao-gateway-builder:local
DRY RUN: 3 docker push registry.example.com/team/kakao-gateway-builder:local
DRY RUN: 4 docker run --rm --name kakao-gateway-builder -p 127.0.0.1:8765:8765 --mount "type=bind,src=${TOKEN_TABLE:?},dst=/run/gateway-tokens.json,readonly" -e GATEWAY_CONNECTION_TOKEN=/run/gateway-tokens.json registry.example.com/team/kakao-gateway-builder:local
DRY RUN: 5 docker logs kakao-gateway-builder
DRY RUN: 6 docker tag registry.example.com/team/kakao-gateway-builder:previous registry.example.com/team/kakao-gateway-builder:local
```

`BadRegistry`와 `registry.example.com/team --rollback-tag Latest`:

```text
DRY RUN: usage: deploy/deploy.sh REGISTRY[/NAMESPACE]
```

`registry.example.com/team --rollback-tag prev1`의 1–5단계와 이미지 이름 줄은 위 정상 출력과 같다. 6단계만 아래다.

```text
DRY RUN: 6 docker tag registry.example.com/team/kakao-gateway-builder:prev1 registry.example.com/team/kakao-gateway-builder:local
```

## 시험

LIVE-P555는 `security/properties.md`의 배포 스크립트 모의 단계 표에 있다. 시험 노드는 아래 다섯이다.

- `deploy/tests/test_deploy_dry_steps.py::test_live_p555_step_order`
- `deploy/tests/test_deploy_dry_steps.py::test_live_p555_rollback_tag`
- `deploy/tests/test_deploy_dry_steps.py::test_live_p555_bad_input`
- `deploy/tests/test_deploy_dry_steps.py::test_live_p555_no_docker_call`
- `deploy/tests/test_deploy_dry_steps.py::test_live_p555_repeat_bytes`

`/home/box/gate-venv-t/bin/python -m pytest deploy -q -n 4`는 `76 passed in 16.55s`이다. `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`는 `1610 passed, 0 failed, 1 skipped, 0 errors`, `pytest PASS`, `OVERALL: PASS`, 194초이다. 변이 단계는 `SKIP`이다.

같은 시드의 시나리오 시험을 추가하지 않았다. M1 18단계 감사 루트와 공식 S1~S3 핀은 그대로다.

## 문서

`deploy/BUILDER.md`는 그대로다. `handoff/builder-deploy-checklist.md` 1.7은 인자가 하나일 때만 계속한다고 적고, 출력을 11–13행의 세 줄로 적는다. 스크립트는 그 세 줄을 유지하고 이미지 이름 확인과 단계 1–6을 뒤에 둔다. `--rollback-tag TAG`가 있으면 인자는 세 개다. 체크리스트 파일은 수정 범위 밖이다. 본문은 유지한다. `docs/builder.md` 137행이 말하는 빌드·태그·푸시 `DRY RUN:` 줄은 출력에 남아 있다.

## 변이 검사

변경은 `deploy/deploy.sh`와 시험, 속성 정의, 이 보고서이다. `gateway/gateway` 제품 코드는 그대로다. 변이 검사는 필요하지 않다. `ci_gate.sh`의 mutants 단계, `run_mutants.py`, `ci_mutants_sharded.py`는 실행하지 않았다. 통합 담당의 실행 명령은 `handoff/hr/mutlock2.sh --shards 3`이다.

## 커밋

기준 커밋은 `a4235441e8b2349514c8d5ac3fa0d2445915b4ed`이다. 초안은 `2daa5353c4874a5f87168d554b2fe827ba731afe`이다. `deploy/deploy.sh`는 `1597fcf07e2ccf2c6a6605774918817399e0e10b`이다. LIVE-P555 시험과 속성 정의는 `c073e8acbd55bfc4cbaa424958308b55f93dcb77`이다. 실행 결과와 시험 결과를 담은 커밋은 `5e124a55dedc2b45b44ba97e57c49c084bb61a36`이다. 파일 모드는 `deploy/deploy.sh`가 `100755`이다.
