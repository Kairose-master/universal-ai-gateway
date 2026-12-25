# 새 복제본 재현 기록(2026-12-04, q632)

기준 커밋은 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 출력 `72748be6854b4b15504800098026dc45dfb94617`이다. 같은 시각 `integration/r21`도 이 커밋이고, `6f56738`을 조상으로 둔다. 복제본 `/tmp/q632-clone`의 HEAD도 같은 커밋이다. 인터프리터는 CPython 3.13.5다.

README 설치 블록은 `gateway/.venv`를 만든다. 브리프는 가상환경 경로를 `/tmp/q632-venv`로 정하고 게이트 인터프리터를 그 경로로 지정한다. 02에서 `/tmp/q632-venv`를 만들고, 03에서 README 블록을 `gateway/.venv`에 그대로 실행한 뒤, 04에서 같은 `pip install -e '.[dev]'`를 `/tmp/q632-venv`에 실행했다. 이후 빠른 시작의 `.venv/bin/python`은 `gateway/.venv`이고, 저장소 루트 명령과 게이트는 `/tmp/q632-venv/bin/python`이다. 03 뒤 `git status --porcelain`은 비어 있다. `gateway/.gitignore`의 `.venv/`가 실제 디렉터리를 제외한다.

초는 `date +%s.%N` 차이이고 소수 첫째 자리까지 적는다. 서버 행의 초는 기동부터 HTTP 200까지다. 로그는 `/tmp/q632-work/<단계>.log`에 남긴다. 패키지 휠 78개가 모두 로컬 캐시(`Using cached`)에서 설치되었다. 캐시가 없는 머신에서는 내려받기 시간이 더해진다.

## 1. 설치

| 단계 | 명령 | 초 | 종료 코드 | 출력 한 줄 | 막힌 점 |
| --- | --- | ---: | ---: | --- | --- |
| 01 | `git clone /workspace/kakao-gateway/wt-r21 /tmp/q632-clone` | 0.5 | 0 | `done.` | 없음 |
| 02 | `python3 -m venv /tmp/q632-venv` | 1.5 | 0 | 출력 없음 | 없음 |
| 03 | `cd /tmp/q632-clone/gateway && python3 -m venv .venv && . .venv/bin/activate && python -m pip install -e '.[dev]'` | 7.3 | 0 | `Successfully installed ... kakao-gateway-0.1.0 mcp-2.3.0 ... pytest-9.2.0 ...` | 없음. `pytest-xdist`는 설치되지 않는다. |
| 04 | `cd /tmp/q632-clone/gateway && /tmp/q632-venv/bin/python -m pip install -e '.[dev]'` | 5.6 | 0 | 03과 같은 `Successfully installed` 줄 | 없음. 게이트가 이 인터프리터를 쓰므로 README와 같은 설치 명령을 이 경로에 한 번 더 실행했다. |

## 2. 빠른 시작과 시연

빠른 시작(05~07)은 `gateway/`에서 `gateway/.venv`로 실행했다. M1(08~11)과 시나리오 런(12~31)은 저장소 루트에서 `/tmp/q632-venv/bin/python`, `PYTHONPATH="$PWD/gateway:$PWD"`, `D=/tmp/q632-D`로 실행했다. 서버는 모두 `127.0.0.1`에서 띄웠고 응답을 확인한 뒤 띄운 PID에만 `kill`을 보냈다. 종료 뒤 8765·8767·8768은 비어 있었다.

| 단계 | 명령 | 초 | 종료 코드 | 출력 한 줄 | 막힌 점 |
| --- | --- | ---: | ---: | --- | --- |
| 05 | `cd gateway && .venv/bin/python scripts/judge_setup.py --out "$JUDGE_DIR"` | 0.0 | 0 | `.venv/bin/python -m adapters.mcp_server --http` | 없음. `tokens.json` 등 5개 파일 생성. 디렉터리는 `/tmp/q632-judge.nijY` |
| 06 | `DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN="$JUDGE_DIR/tokens.json" bash scripts/repro_10x.sh`(1회차) | 29.5 | 0 | `REPRO PASS: S1, S2, S3 seed=42 reproduced 10 times with the recorded v3 audit_root values` | 없음. 원본 줄은 `source commit 72748be6854b4b15504800098026dc45dfb94617` |
| 07 | 06과 같은 명령(2회차) | 29.4 | 0 | 06과 같은 `REPRO PASS` 줄 | 없음. 두 회차의 S1~S3 줄이 같다. |
| 08 | `python -m mesh.run_demo --dir /tmp/q632-m1a --json` | 2.0 | 0 | `{"run_id": "m1", "seed": 42, ... "steps_ok": true ...}` | 없음. 두 실행의 디렉터리는 `/tmp/q632-m1a`와 `/tmp/q632-m1b`다. |
| 09 | `python -m mesh.run_demo --dir /tmp/q632-m1b --json` | 1.9 | 0 | 08과 같은 JSON | 없음 |
| 10 | `python -m mesh.verify_audit /tmp/q632-m1a --expect /tmp/q632-m1a/mesh-run.json` | 0.1 | 0 | `{"ok": true, ... "links": 14, "errors": []}` | 없음 |
| 11 | `python -m mesh.verify_audit /tmp/q632-m1b --expect /tmp/q632-m1b/mesh-run.json` | 0.1 | 0 | 10과 같은 JSON | 없음 |
| 12 | `python -m mesh.scenarios.a2_decision --dir "$D/m3"` | 2.8 | 0 | `ok` | 없음 |
| 13 | `python -m mesh.scenarios.a4_protect --dir "$D/m4"` | 0.9 | 0 | `ok` | 없음 |
| 14 | `python -m mesh.scenarios.b1_handoff --dir "$D/m5"` | 1.5 | 0 | `ok` | 없음 |
| 15 | `python -m mesh.scenarios.b2_deal --dir "$D/m6"` | 1.9 | 0 | `ok` | 없음 |
| 16 | `python -m mesh.scenarios.b4_care --dir "$D/m7"` | 1.6 | 0 | `ok` | 없음 |
| 17 | `python -m mesh.scenarios.b5_notice --dir "$D/m8"` | 1.4 | 0 | `ok` | 없음 |
| 18 | `python -m mesh.scenarios.b5_notice --dir "$D/m8-kakao" --channel mock-kakao` | 1.8 | 0 | `ok` | 없음 |
| 19 | `python -m mesh.scenarios.m9_plaza --dir "$D/m9"` | 2.7 | 0 | `ok` | 없음 |
| 20 | `python -m mesh.scenarios.m9_plaza --dir "$D/m9-2owner" --owners 2 --run-id m9-2owner` | 2.1 | 0 | `ok` | 없음 |
| 21 | `python -m mesh.launch init --out "$D/owner-c" --owner-c` | 0.2 | 0 | `{"ok": true, "out": "/tmp/q632-D/owner-c", "bundles": [..., "machine-C", "owner-C"], "scheme": "http"}` | 없음. `topology.json`에 `private-C`가 있다. |
| 22 | `python gateway/scripts/scenario_b3_copurchase.py --seed 42 --payment x402 --x402-version 2 --x402-network mock:test --json > "$D/b3-x402.json"` | 1.4 | 0 | 저장 JSON: `pass=true`, `verify=1 settle=1 headers_built=1`, `plan.payee=mock-merchant-01` | 없음 |
| 23 | `python gateway/scripts/scenario_b3_copurchase.py --seed 42 --payment x402 --x402-version 1 --x402-network eip155:84532 --json > "$D/b3-x402-v1.json"` | 1.4 | 0 | 저장 JSON: `pass=true`, `verify=1 settle=1 headers_built=1`, `plan.payee=0x519d13cb124f6c1bf5a88b725009e8d4ba8e9550` | 없음 |
| 24 | `python web/mesh/server.py --run m3` | 0.2 | 0 | `Listening on ('127.0.0.1', 8767)` | 없음. 응답 확인 뒤 PID 2288159 종료 |
| 24b | `curl --noproxy '*' -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8767/` | 0.0 | 0 | `200` | 없음 |
| 25 | `python web/mesh/server.py --state "$D/m9/mesh-run-m9.json"` | 0.2 | 0 | `Listening on ('127.0.0.1', 8767)` | 없음. PID 2288200 종료 |
| 25b | `curl --noproxy '*' -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8767/` | 0.0 | 0 | `200` | 없음 |
| 26 | `python web/x402view/server.py --result "$D/b3-x402.json"` | 0.2 | 0 | `http://127.0.0.1:8768/` | 없음. PID 2288241 종료 |
| 26b | `curl --noproxy '*' -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8768/` | 0.0 | 0 | `200` | 없음 |
| 27 | `BUILDER_SURFACE=mcp DEMO_MODE=1 GATEWAY_MCP_HTTP_HOST=127.0.0.1 python -B -m deploy.builder_app` | 0.6 | 0 | `Uvicorn running on http://127.0.0.1:8765` | README는 빌더 기동을 `deploy/BUILDER.md`로 넘긴다. 토큰 표는 `deploy/run_local.sh`와 같이 `deploy.local_support.write_token_table`로 임시 디렉터리에 만들었다. PID 2288279 종료 |
| 28 | `python deploy/endpoint_check.py --base http://127.0.0.1:8765 --surface mcp` | 0.1 | 0 | `{"ok":true,"surface":"mcp","checks":[...]}` | 없음 |
| 29 | `BUILDER_SURFACE=demo DEMO_MODE=1 GATEWAY_MCP_HTTP_HOST=127.0.0.1 python -B -m deploy.builder_app` | 0.8 | 0 | `Uvicorn running on http://127.0.0.1:8765` | 27과 같다. PID 2288324 종료 |
| 30 | `python deploy/endpoint_check.py --base http://127.0.0.1:8765 --surface demo` | 0.1 | 0 | `{"ok":true,"surface":"demo","checks":[...]}` | 없음 |
| 31 | `python scripts/ci_scenario_roots.py` | 45.2 | 0 | 13줄 `M3 감사 루트 일치` … `B3-x402-sepolia 감사 루트 일치` | 없음 |

단계 번호는 `/tmp/q632-work/<번호>.log`와 같다. 24·25·26·27·29의 초는 기동부터 HTTP 200까지다.

### 공식 S1~S3 두 번 실행

06과 07의 출력이 같다. 각 회차는 시나리오마다 새 프로세스 10회를 돌린다.

| 시나리오 | 06 `audit_root` | 07 `audit_root` | 결과 |
| --- | --- | --- | --- |
| S1 | `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996` | 같음 | `10/10 identical, pass=true`, steps_auto=7, steps_held=1 |
| S2 | `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177` | 같음 | `10/10 identical, pass=true`, steps_auto=2, steps_held=0 |
| S3 | `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` | 같음 | `10/10 identical, pass=true`, steps_auto=1, steps_held=2 |

세 값은 `gateway/docs/judge-runbook.md` 2절 표의 q94 핀과 같다. 재현은 끝까지 실행했다.

### M1 18단계

08과 09의 `mesh-run.json`은 `steps` 18개이고 모든 단계의 판정·사유 코드가 `expected`와 같다. 노드별 감사 루트와 레코드 수는 두 실행과 핀 `mesh/fixtures/m1-state.sample.json`이 모두 같다. `verify_audit`는 두 디렉터리에서 `ok: true`, links 14다.

| 노드 | 감사 루트 | 레코드 |
| --- | --- | ---: |
| private-A | `sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088` | 9 |
| gateway | `sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849` | 30 |
| shared | `sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3` | 7 |
| private-B | `sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa` | 7 |

### `scripts/ci_scenario_roots.py` 13개 런

출력 순서대로 적는다. 모두 `감사 루트 일치`이고 종료 코드는 0이다.

| 순서 | 런 | 출력 |
| ---: | --- | --- |
| 1 | M3 | `M3 감사 루트 일치` |
| 2 | M4 | `M4 감사 루트 일치` |
| 3 | M5 | `M5 감사 루트 일치` |
| 4 | M6 | `M6 감사 루트 일치` |
| 5 | M7 | `M7 감사 루트 일치` |
| 6 | M8 | `M8 감사 루트 일치` |
| 7 | M9 | `M9 감사 루트 일치` |
| 8 | M8-kakao | `M8-kakao 감사 루트 일치` |
| 9 | M9-2owner | `M9-2owner 감사 루트 일치` |
| 10 | B3 | `B3 감사 루트 일치` |
| 11 | B3-x402 | `B3-x402 감사 루트 일치` |
| 12 | B3-x402-v1 | `B3-x402-v1 감사 루트 일치` |
| 13 | B3-x402-sepolia | `B3-x402-sepolia 감사 루트 일치` |

## 3. 게이트

명령은 복제본 루트에서 `GATE_OUT=<디렉터리> GATE_PYTHON=/tmp/q632-venv/bin/python scripts/ci_gate.sh --skip-mutants`다. 1회차 전에 `/tmp/q632-venv`에는 `.[dev]`만 있다.

| 단계 | 명령 | 초 | 종료 코드 | 출력 한 줄 | 막힌 점 |
| --- | --- | ---: | ---: | --- | --- |
| 32 | `GATE_OUT=/tmp/q632-work/gate1 GATE_PYTHON=/tmp/q632-venv/bin/python scripts/ci_gate.sh --skip-mutants` | 136.1 | 1 | `OVERALL: FAIL` | pytest 단계 실패. 아래 1회차 표 참조 |
| 33 | `/tmp/q632-venv/bin/python -m pip install pytest-xdist` | 0.6 | 0 | `Successfully installed execnet-2.1.2 pytest-xdist-3.8.0` | 없음. `.github/workflows/gate.yml`이 같은 패키지를 설치한다. |
| 34 | `GATE_OUT=/tmp/q632-work/gate2 GATE_PYTHON=/tmp/q632-venv/bin/python scripts/ci_gate.sh --skip-mutants` | 58.9 | 0 | `OVERALL: PASS` | 없음 |
| 35 | `GATE_OUT=/tmp/q632-work/gate-gitleaks GATE_PYTHON=/tmp/q632-clone/gateway/.venv/bin/python scripts/ci_gate.sh --only gitleaks` | 1.5 | 0 | `OVERALL: PASS` | 없음. `gateway/.venv`가 트리에 있는 상태에서 gitleaks만 돌렸다. `git status`도 깨끗했다. |

### 1회차 단계별 결과(32)

| 단계 | 결과 | 값 | 비고 | 초 |
| --- | --- | --- | ---: | ---: |
| pytest | FAIL | 1492 passed, 1 failed, 23 skipped, 0 errors | `xdist unavailable, serial`. 시험 로그는 `1 failed, 1492 passed, 23 skipped, 29 xfailed in 125.56s` | 127 |
| mutants | SKIP | - | `--skip-mutants` | - |
| roots | PASS | 3/3 match | S1=27183bff058e6df3 S2=5a57d162134cb289 S3=3f48bae765900949 M9=match | 8 |
| gitleaks | PASS | history=0 tree=0 | baseline=32 | 1 |
| p23 | PASS | 75b2d713fb90abb7acd7104cbc1f3ec76392485e | - | 0 |
| rerecord | PASS | - | - | 0 |
| diffcheck | PASS | clean | - | 0 |

실패한 시험은 `tests/test_doc_commands_dryrun.py::test_live_p471_doc_command[freeze-property-references]` 하나다. 이 시험은 `docs/freeze-checklist.md`의 `-n 4` 명령을 `PYTEST_PLUGINS=xdist.plugin`으로 실행하고, 출력은 `ERROR: Error importing plugin "xdist.plugin": No module named 'xdist'`, 종료 코드는 4다. 게이트 스크립트는 xdist가 없으면 pytest를 직렬로 실행한다. 이 시험은 xdist 모듈을 요구한다.

### 2회차 단계별 결과(34)

| 단계 | 결과 | 값 | 비고 | 초 |
| --- | --- | --- | ---: | ---: |
| pytest | PASS | 1493 passed, 0 failed, 23 skipped, 0 errors | 시험 로그는 `1493 passed, 23 skipped, 29 xfailed in 48.67s` | 50 |
| mutants | SKIP | - | `--skip-mutants` | - |
| roots | PASS | 3/3 match | S1=27183bff058e6df3 S2=5a57d162134cb289 S3=3f48bae765900949 M9=match | 7 |
| gitleaks | PASS | history=0 tree=0 | baseline=32 | 2 |
| p23 | PASS | 75b2d713fb90abb7acd7104cbc1f3ec76392485e | - | 0 |
| rerecord | PASS | - | - | 0 |
| diffcheck | PASS | clean | - | 0 |

## README가 안내하지 않은 설치 항목

| 항목 | 필요한 단계 | 근거 | 이 머신의 상태 |
| --- | --- | --- | --- |
| `pytest-xdist` | pytest | 32의 실패, 34의 통과. `gate.yml`의 `pip install -e "gateway[dev]" pytest-xdist` | README의 `.[dev]`에는 `pytest`만 있다. 33에서 설치했다. 의존성으로 `execnet`이 같이 들어온다. |
| gitleaks 8.28.0 | gitleaks | `ci_gate.sh`의 `run_gitleaks`는 `PATH`에서 찾고, 없으면 `/home/box/.local/bin/gitleaks`를 쓴다. 둘 다 없으면 `gitleaks missing`으로 실패한다. `gate.yml`은 `GITLEAKS_VERSION=8.28.0`과 SHA256 `a65b5253807a68ac0cafa4414031fd740aeb55f54fb7e55f386acb52e6a840eb`로 받는다. | `/home/box/.local/bin/gitleaks` 버전 `8.28.0`이 있어서 통과했다. 이 경로가 없는 머신에서는 실패한다. 바이너리를 지우는 시험은 하지 않았다. |
| `git`과 전체 이력 | gitleaks, p23, rerecord, diffcheck | `run_gitleaks`·`run_p23`·`run_rerecord`·`run_diffcheck`가 `git`을 부른다. 얕은 복제면 비고에 `shallow`가 붙는다. `gate.yml`은 `fetch-depth: 0`이다. | 로컬 `git clone`은 전체 이력이라 비고에 `shallow`가 없었다. |
| `flock`(util-linux) | mutants | `run_mutants`가 `command -v flock`을 확인하고 `GATE_MUTANTS_LOCK`을 요구한다. | `/usr/bin/flock`이 있다. 이번 실행은 `--skip-mutants`라 쓰지 않았다. |

1회차 pytest의 실패는 위 xdist 시험 한 건이고 1492건은 통과했다. xdist를 넣은 뒤 같은 스위트를 `-rs`로 다시 세면 1493 passed, 23 skipped다. 건너뛴 23건 가운데 21건은 `tests/test_reviews_dir_format.py`가 형제 저장소 사본 `gateway`를 찾지 못한 것이고, 1건은 `yaml`, 1건은 `x402`가 없어서다. 그 두 모듈이 없어도 해당 시험은 건너뛰고 게이트는 통과한다. `.github/workflows/gate.yml`도 이 두 패키지를 설치하지 않는다. README에 넣지 않았다. 네 항목을 `README.md`의 설치 안내 문단 아래에 한 줄씩 더했다.

## 총 시간

1단계(01~03)는 9.3초, 게이트용 같은 설치(04)는 5.6초, 2단계(05~31)는 130.1초, 3단계의 통과 경로(33~34)는 59.5초다. 1회차 게이트 136.1초와 gitleaks 확인 1.5초는 합에서 뺐다.
