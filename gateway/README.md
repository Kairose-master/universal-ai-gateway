# 범용 AI 게이트웨이 (로컬 코어)

이 디렉터리는 로컬 코어 패키지다. 대상은 로컬에서 설치하고 공식 시나리오와 범용 경로를 재현하려는 심사위원과 개발자다. 새 클론에서 설치하고 공식 S1–S3와 LIVE 예제를 실행하는 순서는 [심사위원 실행 안내서](docs/judge-runbook.md)를 따른다.

단계 이름과 사유 코드의 최종 출처는 [계약](docs/contract.md)이다. 테스트 범위는 [테스트 목록](docs/test-inventory.md)을 본다.

작업 디렉터리는 이 패키지 루트 `gateway/`다. Python 3.11 이상이 필요하다.

## 공식 10회 재현

공식 시나리오 S1·S2·S3(회의 조율, 주입 격리, 결제·발신)를 seed 42로 각 10회 다시 계산하려면 아래를 실행한다. `DEMO_MODE`와 `GATEWAY_CONNECTION_TOKEN`이 기동 필수다. 스크립트는 HTTP 서버를 쓰지 않고, 실행마다 새 파이썬 프로세스에서 `gateway.demo.run`을 호출한다.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
JUDGE_DIR="$(mktemp -d)"
.venv/bin/python scripts/judge_setup.py --out "$JUDGE_DIR"
DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN="$JUDGE_DIR/tokens.json" bash scripts/repro_10x.sh
```

토큰 표 경로만 쓸 때는 `DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN=/path/to/tokens.json bash scripts/repro_10x.sh`다. 값 원문은 이 문서에 적지 않는다.

기대한 `audit_root`(한 실행의 감사 해시체인 마지막 값)는 계획 18절의 v3와 같다.

- S1 `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996` (`steps_auto=7`, `steps_held=1`)
- S2 `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177` (`steps_auto=2`, `steps_held=0`)
- S3 `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` (`steps_auto=1`, `steps_held=2`)

마지막 줄은 `REPRO PASS`로 시작한다.

심사 안내서와 테스트 목록은 r10 커밋 `98abf68478b041f2c0253f79847deabce5937054`에서 전체 pytest 602개가 통과했고, 공식 MCP와 OpenAI 도구는 각각 13개이며, 공유 변이 러너는 90개 중 88개를 검출했다고 적는다. 현재 main tip은 `c670abbee10912879162b38c4f51d9dc7233e03e`이다.

## HTTP 데모 API

단건 API를 보려면 기동 필수 변수 두 개를 넣은 뒤 서버를 켠다. 모듈 기본 바인드는 `127.0.0.1:8000`이다. 실행 안내서의 단건 예시는 `127.0.0.1:18000`을 쓴다.

```bash
DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN=/path/to/tokens.json \
    uvicorn gateway.api:app --host 127.0.0.1 --port 8000
```

`DEMO_MODE=1`이면 기동 때 S1·S2·S3(seed 42) 공식 응답을 캐시에 미리 채운 뒤에만 프로세스가 뜨고, `GET /demo/health`는 그때 `ok: true`를 돌려준다.

`scripts/replay_audit_root.py`는 이미 떠 있는 HTTP 서버에 `POST /demo/run`을 보낸다. 기동이 끝난 서버에서는 공식 S1–S3(seed 42) 응답이 기동 때 채운 캐시일 수 있다. 새 프로세스에서 다시 계산하는 공식 10회 재현은 위의 `scripts/repro_10x.sh`다.

자세한 curl 예와 캐시 설명은 [빠른 시작](../docs/README.md#빠른-시작)에 있다.

영상 녹화용 결정적 터미널 출력은 `DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN='<토큰 표 JSON 또는 경로>' python -m scripts.record_demo`로 얻는다. 데모 Ed25519 키는 `fixtures/keys/`에 있으며, 각 파일 머리의 `notice`는 `NOT A SECRET — DEMO Ed25519 KEY`이다. 런타임이 신뢰하는 것은 공개키이고, 개인키는 저장소 밖에만 둔다.
