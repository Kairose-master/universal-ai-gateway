# 새 복제본 재점검 기록(2026-12-04, q656)

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 출력은 `999457278dabb89db96491c7f86f48b0e8b5410d`이다. 같은 시각 `integration/r21`도 이 커밋이고, `f10a87364a1d8675483d64fc48c9004e0a211f36`의 자손이다. 동결일은 2026-12-09다. 복제 시점의 `/workspace/kakao-gateway/wt-r21`은 `feat/r21-multihost` `1f60570a0a66358574c676266141682126a4c776`이다. 아래 01은 작업 시작의 `integration/r21`을 지정해 복제했고, 복제본 HEAD도 `999457278dabb89db96491c7f86f48b0e8b5410d`이다.

복제본은 `/tmp/q656-work`다. 가상환경은 README 설치 블록의 `gateway/.venv`이고 인터프리터는 CPython 3.13.5다. 초는 `date +%s.%N` 차이를 소수 첫째 자리로 적는다. 로그는 `/tmp/q656-logs/<단계>.log`다. 03의 `Using cached`는 78줄이고 `Downloading`은 0줄이다.

## 1. README 설치와 시작

| 단계 | 명령 | 초 | 종료 코드 | 출력 한 줄 |
| --- | --- | ---: | ---: | --- |
| 01 | `git clone --branch integration/r21 /workspace/kakao-gateway/remote-push /tmp/q656-work` | 1.3 | 0 | `Cloning into '/tmp/q656-work'...` |
| 02 | `cd /tmp/q656-work/gateway && python3 -m venv .venv` | 1.8 | 0 | 출력 없음 |
| 03 | `cd /tmp/q656-work/gateway && . .venv/bin/activate && python -m pip install -e '.[dev]'` | 5.5 | 0 | `Successfully installed ... kakao-gateway-0.1.0 ... pytest-9.2.0 ...` |
| 03b | `git -C /tmp/q656-work status --porcelain` | 0.1 | 0 | 출력 없음. `.venv/`는 무시된다 |
| 04 | `cd /tmp/q656-work/gateway && JUDGE_DIR=$(mktemp -d) && .venv/bin/python scripts/judge_setup.py --out "$JUDGE_DIR"` | 0.0 | 0 | `.venv/bin/python -m adapters.mcp_server --http` |
| 05 | `cd /tmp/q656-work/gateway && DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN="$JUDGE_DIR/tokens.json" bash scripts/repro_10x.sh` | 29.8 | 0 | `REPRO PASS: S1, S2, S3 seed=42 reproduced 10 times with the recorded v3 audit_root values` |
| 06 | `cd /tmp/q656-work/gateway && . .venv/bin/activate && python -m pip install pytest-xdist` | 0.6 | 0 | `Successfully installed execnet-2.1.2 pytest-xdist-3.8.0` |
| 07 | `command -v gitleaks && gitleaks version` | 0.3 | 0 | `8.28.0` |
| 08 | `git -C /tmp/q656-work rev-parse --is-shallow-repository && git -C /tmp/q656-work rev-parse HEAD && git -C /tmp/q656-work rev-list --count HEAD` | 0.0 | 0 | `shallow=true`, HEAD는 기준 커밋, `count=701` |
| 09 | `command -v flock && flock /tmp/q656-flock.lock -c true` | 0.0 | 0 | `flock-ok` |

04의 디렉터리는 `/tmp/tmp.jeJ99aRBjg`이고 `tokens.json`을 포함한 파일이 있다. 05의 원본 줄은 `source commit 999457278dabb89db96491c7f86f48b0e8b5410d`이다. 07의 경로는 `/home/box/.local/bin/gitleaks`이다. 09의 경로는 `/usr/bin/flock`이다.

## 2. 게이트

명령은 복제본 루트에서 `GATE_OUT=/tmp/q656-logs/gate GATE_PYTHON=/tmp/q656-work/gateway/.venv/bin/python scripts/ci_gate.sh --skip-mutants`이다. 벽시계는 88.7초, 종료 코드는 0, 마지막 줄은 `OVERALL: PASS`이다.

| 단계 | 결과 | 값 | 비고 | 초 |
| --- | --- | --- | --- | ---: |
| pytest | PASS | 1575 passed, 0 failed, 23 skipped, 0 errors | 시험 로그는 `1575 passed, 23 skipped, 29 xfailed in 78.40s` | 79 |
| mutants | SKIP | - | `--skip-mutants` | - |
| roots | PASS | 3/3 match | S1=27183bff058e6df3 S2=5a57d162134cb289 S3=3f48bae765900949 M9=match | 8 |
| gitleaks | PASS | history=0 tree=0 | baseline=32; shallow | 1 |
| p23 | PASS | 475774cd866cba4cc6060c06be20cf675dd7d64e | - | 0 |
| rerecord | PASS | - | - | 0 |
| diffcheck | PASS | clean | - | 0 |

pytest 비고는 `-`이다. 단계 초는 게이트가 출력한 정수 초다.

## 3. 외부 네트워크

| 단계 | 이유 | 이번 실행 |
| --- | --- | --- |
| 03 `pip install -e '.[dev]'` | `gateway[dev]`의 배포 패키지. 캐시가 없으면 패키지 인덱스가 필요하다 | `Using cached` 78줄, `Downloading` 0줄 |
| 05·11 안의 `pip install -e ".[dev]"` | `scripts/repro_10x.sh`가 임시 가상환경을 만들고 같은 설치를 `--quiet`로 실행한다 | `Downloading` 줄은 0이다 |
| 06 `pip install pytest-xdist` | pytest-xdist와 execnet. 캐시가 없으면 패키지 인덱스가 필요하다 | `Using cached` |
| gitleaks 릴리스 | `.github/workflows/gate.yml`은 GitHub 릴리스 `v8.28.0` 아카이브를 받아 `GITLEAKS_SHA256`을 확인한다 | PATH의 `/home/box/.local/bin/gitleaks` 8.28.0을 썼다 |
| 전체 이력 | 원본 `/workspace/kakao-gateway/remote-push`이 shallow이고 경계는 `b56a9fedfa25deb818e22ec349bc1e88bc6acd71`이다. 경계 너머는 `origin` `https://github.com/Kairose-master/kakao-ai-gateway.git`에 대한 `git fetch --unshallow`가 필요하다 | 복제본은 shallow로 남았고 gitleaks 비고는 `baseline=32; shallow`이다 |

## 4. README 13–16행

| 줄 | README 문장 | 실행 |
| --- | --- | --- |
| 13 | 같은 가상환경에서 `python -m pip install pytest-xdist`를 실행한다. 없으면 pytest가 직렬로 돌고 `freeze-property-references`가 `xdist.plugin`을 가져오지 못한다 | 06이 종료 코드 0이다. pytest 결과는 PASS이고 비고는 `-`이다. 복제본의 `scripts/ci_gate.sh`는 `xdist`가 없으면 `xdist unavailable, serial`을 남기고, `gateway/tests/test_doc_commands_dryrun.py`의 `freeze-property-references`는 `PYTEST_PLUGINS=xdist.plugin`을 넣는다 |
| 14 | gitleaks 8.28.0을 `PATH`에 둔다. 없으면 `gitleaks missing`으로 실패한다 | 07이 `8.28.0`이다. `gate.yml`의 `GITLEAKS_VERSION`도 `8.28.0`이다. gitleaks 단계는 PASS다. 복제본의 `run_gitleaks`는 바이너리가 없으면 비고 `gitleaks missing`으로 실패한다 |
| 15 | gitleaks, p23, rerecord, diffcheck가 `git`을 부른다. 얕은 복제에서는 이력 검사 비고에 `shallow`가 붙는다 | 08이 `shallow=true`이다. 네 단계가 PASS이고 gitleaks 비고는 `baseline=32; shallow`이다 |
| 16 | `flock`은 변이 단계에 필요하고 `GATE_MUTANTS_LOCK`도 지정한다. `--skip-mutants`로 그 단계를 건너뛸 수 있다 | 09가 `flock-ok`이다. mutants는 SKIP이다 |

네 줄과 실행이 같다. `README.md` 13–16행은 그대로 둔다.

## 5. 공식 S1~S3

05와 11의 S1·S2·S3 감사 루트는 같다. S1 `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996`, S2 `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177`, S3 `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0`. 각 회차는 시드 42로 시나리오마다 10회이고, 세 값은 `gateway/scripts/repro_10x.sh`의 v3 핀과 같다. 11의 초는 28.3, 종료 코드는 0, 마지막 줄은 05와 같은 `REPRO PASS`이다.

표의 초를 합하면 156.4초다.
