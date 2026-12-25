# 기획서 숫자 대조

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 출력은 `999457278dabb89db96491c7f86f48b0e8b5410d`이다. 측정 트리는 그 커밋의 `integration/r21`이다. `wt-int21` HEAD도 같다. 이후 `wt-r21`은 `1f60570a0a66358574c676266141682126a4c776`로 전진했다. 이 표의 측정은 시작 커밋에서 했다. 동결일은 2026-12-09이다. 측정 시각은 2026-12-04 08:39–08:49 KST이다.

공통 실행기 `PY=/home/box/gate-venv-t/bin/python`. 저장소 루트는 `/workspace/kakao-gateway/wt-q657`이다.

- `COL`: `cd gateway && DEMO_MODE=1 $PY -m pytest --collect-only -q -n 4`. 파일별 건수의 합은 1,627이다. `-n` 없이 `--collect-only -q -p no:cacheprovider -o addopts=`의 마지막 줄은 `1627 tests collected in 2.10s`이다.
- `GATE`: `GATE_PYTHON=$PY GATE_VENV=/home/box/gate-venv-t GATE_JOBS=4 GATE_OUT=/tmp/q657-gate scripts/ci_gate.sh --only pytest`. 요약은 `1597 passed, 0 failed, 1 skipped, 0 errors`이다. 상세 로그는 `1597 passed, 1 skipped, 29 xfailed in 77.97s`이다.
- `AUDIT`: `PYTHONPATH=$PWD/gateway:$PWD $PY scripts/ci_audit_roots.py`. `ROOTS 3/3 match`.
- `SCEN`: 같은 `PYTHONPATH`로 `$PY scripts/ci_scenario_roots.py`. 13줄이 모두 `감사 루트 일치`이고 종료 코드는 0이다.
- `TEN`: `DEMO_MODE=1`으로 `gateway.demo.run(scenario, 42)`를 S1·S2·S3 각 10회. `unique_roots=1`, `unique_bytes=1`, 단계 수는 8·7·9, `steps_auto`/`steps_held`는 7/1·2/0·1/2이다. S3 `s3.quote`의 `amount`는 30000, `currency`는 KRW이다.
- `TOOLS`: `PYTHONPATH=gateway:. $PY`로 `openai_tools.json` 길이와 `TOOL_SPECS - LIVE_ONLY_TOOLS`. `openai_json=13`, `official_mcp=13`, `tool_specs=15`, `live_only=2`.
- `LIMITS`: `rg -n "MAX_BODY_BYTES = |BoundedSemaphore\\(|REQUEST_TIMEOUT_SECONDS = " gateway/gateway/api.py`. `MAX_BODY_BYTES = 1024`, `BoundedSemaphore(2)`, `REQUEST_TIMEOUT_SECONDS = 5`.
- `ONE`: `rg -n "인스턴스 1개와 SQLite 파일 1개" plan.md`는 `plan.md:603`이다. `rg -n "프로세스 하나" gateway/docs/deployment.md`는 프로세스 하나와 SQLite 파일 하나이다.

기록 시점 값의 판정은 `scripts/proposal_marks.py`의 표기 `(기록 시점 값, YYYY-MM-DD)`에 맞는지만 본다. 그 숫자는 다시 세지 않는다. 불일치 행의 주장은 수정 전 문장이다. 기획서에 TCP 포트 숫자는 없다. `02_impl_status.md:149`의 선택 포트는 `PlaywrightBrowserPort` 이름이다. `01_problem.md`의 77%, 84%, 15배는 외부 인용이다.

## 현재형

| 파일 | 줄 | 주장 | 현재 값 명령 | 현재 값 | 판정 |
| --- | --- | --- | --- | --- | --- |
| `proposal/00_toc.md` | 5 | 현재 기준 `integration/r21 2b49f76` (2026-12-04 02:19:08 Asia/Seoul) | 작업 시작 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` | `999457278dabb89db96491c7f86f48b0e8b5410d` | 불일치 |
| `proposal/01_problem.md` | 5 | 현재 기준 `integration/r21 2b49f76` (2026-12-04 02:19:08 Asia/Seoul) | 위와 같은 명령 | `999457278dabb89db96491c7f86f48b0e8b5410d` | 불일치 |
| `proposal/02_impl_status.md` | 4 | 현재 기준 `integration/r21 b2f8c56` | 위와 같은 명령 | `999457278dabb89db96491c7f86f48b0e8b5410d` | 불일치 |
| `proposal/03_scenario_matrix.md` | 4 | 기준 커밋 `integration/r21 b2f8c56`, 공식 S1~S3 루트가 q94 핀과 일치 | 위 HEAD와 `AUDIT` | HEAD `9994572`. `ROOTS 3/3 match` | 커밋 불일치. 루트 일치 |
| `proposal/02_impl_status.md` | 77 | 수집 1,537. 통과 1,507, 실패 0, 건너뜀 1, 오류 0, 예상 실패 29 (b2f8c56 측정) | `COL`, `GATE` | 수집 1,627. 게이트 `1597 passed, 0 failed, 1 skipped, 0 errors`. 상세 `1597 passed, 1 skipped, 29 xfailed in 77.97s` | 불일치 |
| `proposal/02_impl_status.md` | 78 | mutation 표식과 `test_mutations.py` 각 18개 통과 | `COL`에 `-m mutation`, `COL`의 파일 줄 | `tests/test_mutations.py: 18`. `-m mutation` 합 18 | 일치 |
| `proposal/02_impl_status.md` | 79, 144, 237 | Cedar `test_cedar_properties.py` 15개 | `COL` | `tests/test_cedar_properties.py: 15` | 일치 |
| `proposal/02_impl_status.md` | 80, 150 | MCP 11개, stdio handshake 10개, prepare registry 1개, 합 22개. 도구 13개 | `COL`, `TOOLS` | 11, 10, 1, 합 22. `official_mcp=13` | 일치 |
| `proposal/02_impl_status.md` | 81, 143 | `test_memory_sqlite_properties.py` 13개 | `COL` | `tests/test_memory_sqlite_properties.py: 13` | 일치 |
| `proposal/02_impl_status.md` | 82 | S1 26개, S2 19개, S3 28개 | `COL` | 26, 19, 28 | 일치 |
| `proposal/02_impl_status.md` | 83 | S1 `steps_auto=7`, `steps_held=1`, 루트 접두 `27183bff` | `AUDIT` | `S1 OK root=sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996 auto=7 held=1` | 일치 |
| `proposal/02_impl_status.md` | 84 | S2 `steps_auto=2`, `steps_held=0`, 루트 접두 `5a57d162` | `AUDIT` | `S2 OK root=sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177 auto=2 held=0` | 일치 |
| `proposal/02_impl_status.md` | 85 | S3 `steps_auto=1`, `steps_held=2`, 루트 접두 `3f48bae7` | `AUDIT` | `S3 OK root=sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0 auto=1 held=2` | 일치 |
| `proposal/02_impl_status.md` | 86 | 시나리오마다 10회, `unique_roots=1` | `TEN` | S1·S2·S3 각각 `n10=10 unique_roots=1 unique_bytes=1` | 일치 |
| `proposal/00_toc.md` | 42, 72, 83 | 현재 `steps_auto`/`steps_held` S1 7/1, S2 2/0, S3 1/2 | `AUDIT` | auto/held 7/1, 2/0, 1/2 | 일치 |
| `proposal/00_toc.md` | 43, 99 | 2026-12-01 23:00 기준 seed 42의 같은 단계 수와 10회 루트 | `AUDIT`, `TEN` | 단계 수와 10회 루트가 본문과 같다 | 일치 |
| `proposal/01_problem.md` | 45 | 공식 S2 승인 대기 0건 | `AUDIT` | S2 `held=0` | 일치 |
| `proposal/03_scenario_matrix.md` | 69 | S1 단계 수 8, auto 7, held 1, v3 루트 | `TEN`, `AUDIT` | `verdicts=8 auto=7 held=1`, 루트 접두 `27183bff` | 일치 |
| `proposal/03_scenario_matrix.md` | 70 | S2 단계 수 7, auto 2, held 0, v3 루트 | `TEN`, `AUDIT` | `verdicts=7 auto=2 held=0`, 루트 접두 `5a57d162` | 일치 |
| `proposal/03_scenario_matrix.md` | 71 | S3 단계 수 9, auto 1, held 2, v3 루트 | `TEN`, `AUDIT` | `verdicts=9 auto=1 held=2`, 루트 접두 `3f48bae7` | 일치 |
| `proposal/03_scenario_matrix.md` | 58 | S3 견적 30000 KRW | `TEN` | `{"step": "s3.quote", "actual": {"decision": "allow", "reason_code": "ok", "amount": 30000, "currency": "KRW"}}` | 일치 |
| `proposal/03_scenario_matrix.md` | 80 | 확장 런 13개, 시드 42 두 번, 감사 루트 일치 | `SCEN`과 `scripts/ci_scenario_roots.py`의 `RUN_NAMES` | `RUN_NAMES` 13개. stdout 13줄이 `감사 루트 일치`. 표의 데이터 행 13개 | 일치 |
| `proposal/00_toc.md` | 68, 70 | 공식 MCP 계약 ID 13개, OpenAI 도구 13개 | `TOOLS` | `openai_json=13 unique=13 official_mcp=13 tool_specs=15 live_only=2` | 일치 |
| `proposal/01_problem.md` | 51 | 도구 목록 13개 | `TOOLS` | `official_mcp=13` | 일치 |
| `proposal/02_impl_status.md` | 42, 148, 155, 294 | 공식 도구 13개 | `TOOLS` | `official_mcp=13` | 일치 |
| `proposal/00_toc.md` | 117 | 본문 상한 1024바이트, 동시 실행 상한 2, 요청 타임아웃 5초 | `LIMITS` | `MAX_BODY_BYTES = 1024`, `BoundedSemaphore(2)`, `REQUEST_TIMEOUT_SECONDS = 5` | 일치 |
| `proposal/02_impl_status.md` | 89 | 같은 상한과 `test_demo_run_limits.py` 8개 | `LIMITS`, `COL` | 상한 1024·2·5. `tests/test_demo_run_limits.py: 8` | 일치 |
| `proposal/02_impl_status.md` | 114, 152 | 본문 상한 1024, 동시 실행 2, 타임아웃 5초 | `LIMITS` | `MAX_BODY_BYTES = 1024`, `BoundedSemaphore(2)`, `REQUEST_TIMEOUT_SECONDS = 5` | 일치 |
| `proposal/00_toc.md` | 73 | 인스턴스 1개와 SQLite 파일 1개 | `ONE` | `plan.md:603`에 같은 문장. `deployment.md:55`는 프로세스 하나, SQLite 파일 하나 | 일치 |

현재형 행은 29개다. 숫자가 같은 `b2f8c56에서 측정` 인용은 그대로 두었다.

## 기록 시점 표기

판정 기준은 괄호 표기가 `(기록 시점 값, YYYY-MM-DD)`인지이다. 명령은 해당 파일에서 `기록 시점 값`을 찾고, 현재 값은 그 줄의 괄호 표기이다.

| 파일 | 줄 | 주장 | 현재 값 명령 | 현재 값 | 판정 |
| --- | --- | --- | --- | --- | --- |
| `proposal/00_toc.md` | 121 | - 로컬 컨테이너는 `gateway/docs/evidence/docker-check.log` 증거 로그 기준이다. 로그 첫 줄의 기록 시각은 `2026-12-01T11:07:23Z`, 커밋은 `bb5a42f`이고, 끝부분에 S1·S2·S3 seed 42의 `pass=True`가 있... | `rg -n "기록 시점 값" proposal/00_toc.md` | (기록 시점 값, 2026-12-04) | 시점 표기 일치 |
| `proposal/00_toc.md` | 131 | `qa/preview/approval.png`는 로컬 `qa/preview/approval.png`에는 있으나, 이 기준 커밋의 제출 저장소에는 없다 (기록 시점 값, 2026-12-04). | `rg -n "기록 시점 값" proposal/00_toc.md` | (기록 시점 값, 2026-12-04) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 5 | - 제출 저장소 확인 기록: 2026-12-01 23:00 (Asia/Seoul, UTC+9) — 당시 제출 저장소 GitHub main `65ce07586b97cb096ca89698e30f8424e6c5ee31`에서 비밀값 없이 pytest 319·mutation 24, `/de... | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) ×4 | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 7 | - 확장 기능의 판정은 작업 보고서와 기준 트리에 있는 실행 파일을 근거로 삼는다 (`handoff/proposal-run-check.md`). 아래 이력에는 당시 실행 결과를 보존한다 (기록 시점 값, 2026-12-01). | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 25 | 제출 저장소 기준 커밋 `65ce07586b97cb096ca89698e30f8424e6c5ee31`의 `gateway/`를 읽기 전용으로 별도 경로에 받아, 2026-12-01 23:00 (Asia/Seoul, UTC+9) 기준으로 `DEMO_MODE=1` pytest 319개(이... | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) ×4 | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 27 | 개발총괄이 기준으로 한 제출 저장소 GitHub `main`은 `65ce07586b97cb096ca89698e30f8424e6c5ee31`이다 (기록 시점 값, 2026-12-01). `git ls-remote`와 GitHub API로 2026-12-01 22:59 (Asia/Se... | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) ×5 | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 35 | 작업 디렉터리: `gateway` (기록 시점 값, 2026-12-01). 인터프리터: `.venv/bin/python` (3.13.5) (기록 시점 값, 2026-12-01). 이 실행 기록의 기준 시각은 2026-12-01 23:00 (Asia/Seoul, UTC+9)이다 (기... | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) ×3 | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 39 | `145 passed in 4.52s`. 실패한 테스트 없음. 외부 네트워크가 필요해 건너뛴 테스트는 없음 (기록 시점 값, 2026-12-01) | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 40 | 2026-12-01 17:33 기준 수집 145. 파일별: `gateway/tests/test_s1_properties.py` 35, `gateway/tests/test_s2_properties.py` 24, `gateway/tests/test_s3_properties.py` 26... | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 41 | 아래 0.2절. 라이브 `uvicorn`은 띄우지 않음. 기동에 필요한 환경은 테스트 `conftest`와 같이 이름만 사용했고, 토큰·비밀값·경로는 기록하지 않음 (기록 시점 값, 2026-12-01) | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 43 | 당시 이 환경에서 데몬에 연결하지 못함. 이후 서술은 0.2절의 증거 로그 기준 (기록 시점 값, 2026-12-01) | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 44 | 10 passed. 토큰 값·경로는 기록하지 않음 (기록 시점 값, 2026-12-01) | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 45 | 로컬 HEAD `cda931355a8bb16e52381ccd39fd5ef75bc8e8c7`. `gateway/` 본문은 공식 커밋과 같고, `gateway/scripts/docker_local_check.sh` 실행 비트만 다름. 로컬 작업 트리는 그대로 둠 (기록 시점 값, 20... | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 46 | `278 passed in 11.58s`(mutation 23 포함). 실패한 테스트 없음. 외부 네트워크가 필요해 건너뛴 테스트는 없음 (기록 시점 값, 2026-12-01) | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 47 | 수집 278. mutation 23, 그 외 255. 파일별 수는 0.2절 (기록 시점 값, 2026-12-01) | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 48 | 아래 0.2절. 라이브 `uvicorn`은 띄우지 않음. 토큰·비밀값·경로는 기록하지 않음 (기록 시점 값, 2026-12-01) | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 49 | 종료 코드 0. 로컬 Streamable HTTP 스모크 통과(S1·S2·S3 관측 가능 판정이 공식 기대와 같음). 도구 목록 13개. 토큰 값은 기록하지 않음 (기록 시점 값, 2026-12-01) | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 50 | 로컬 HEAD가 `2d57aa8b7d3c48dfd6fe173fe14cc560f0eaf22c`로 갱신된 것을 확인. `cda9313` 대비 `gateway/adapters/mcp_server.py`, `gateway/scripts/mcp_http_smoke.py`, `gateway/... | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 51 | `278 passed in 11.13s`(mutation 23 포함). 당시 기준 (기록 시점 값, 2026-12-01) | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 52 | 당시 0.2절 v3 해시·`steps_*`와 동일 (기록 시점 값, 2026-12-01) | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 53 | 종료 코드 0. Streamable HTTP 스모크 재통과. 당시 기준 (기록 시점 값, 2026-12-01) | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 54 | 로컬 HEAD `8e9560b29c892a78302c1b80647a1d2754d6d6fa`. `gateway/` 본문은 공식 커밋과 같고, `gateway/scripts/docker_local_check.sh`·`gateway/scripts/repro_10x.sh` 실행 비트만 다... | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 55 | `311 passed in 9.97s`(mutation 24 포함). 실패한 테스트 없음. 외부 네트워크가 필요해 건너뛴 테스트는 없음 (기록 시점 값, 2026-12-01) | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 56 | 수집 311. mutation 24, 그 외 287. 파일별 수는 0.2절 (기록 시점 값, 2026-12-01) | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 57 | v3 해시·`steps_*` 불변, 10회·동시 요청 모두 같은 바이트. 토큰·비밀값은 기록하지 않음 (기록 시점 값, 2026-12-01) | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 58 | 로그 시각 2026-12-01 19:00:16 (Asia/Seoul, UTC+9). 대상 커밋 `800139d1fa766af2283d5049430f0a1c37a7e066`, 추적 파일 변경 0. `/demo/health` 정상, S1·S2·S3 seed 42가 v3 해시와 `ste... | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 59 | main SHA `65ce07586b97cb096ca89698e30f8424e6c5ee31`. 로컬 `gateway/` 작업 트리는 그대로 두고 `/tmp/gw-65ce075`에 클론 (기록 시점 값, 2026-12-01) | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 60 | `319 passed in 12.77s`(mutation 24 포함). 실패한 테스트 없음 (기록 시점 값, 2026-12-01) | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 61 | v3 해시·`steps_*`·응답 바이트가 `0c4a06b` 때와 같음. 토큰 값은 기록하지 않음 (기록 시점 값, 2026-12-01) | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 62 | 영상·IR 덱은 기준 커밋에 있음. 승인 미리보기 PNG는 로컬 `qa/preview/approval.png`에만 있음 (기록 시점 값, 2026-12-01) | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 68 | 이 절은 2026-12-01 23:00 (Asia/Seoul, UTC+9)에 GitHub main `65ce07586b97cb096ca89698e30f8424e6c5ee31`에서 확인한 개발총괄 보고와 감사 루트 기록을 담는다 (기록 시점 값, 2026-12-01). 시험 재측정 ... | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 70 | 개발총괄 보고(기준 GitHub main `65ce07586b97cb096ca89698e30f8424e6c5ee31`): 제출 저장소 main이 이 커밋으로 바뀜 (기록 시점 값, 2026-12-01). 영상 `media/intro/intro.mp4`, IR 덱 `media/ir/... | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) ×3 | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 74 | 개발총괄 보고와의 관계 및 기록 시점 값 | `rg -n "기록 시점 값" proposal/02_impl_status.md` | 괄호 표기 없음 | 숫자 주장 없음 |
| `proposal/02_impl_status.md` | 76 | 로컬 단독 저장소와 제출 저장소의 커밋 해시는 다름. 보고한 main SHA는 일치 (기록 시점 값, 2026-12-01) | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 77 | 2026-12-01 23:00의 `65ce075`에서는 319개를 수집했고 319개가 통과했다 (기록 시점 값). | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값) | 시점 표기 불일치 |
| `proposal/02_impl_status.md` | 78 | 2026-12-01 23:00에는 24개 통과 (기록 시점 값) | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값) | 시점 표기 불일치 |
| `proposal/02_impl_status.md` | 79 | 파일 수는 이번 수집값 (기록 시점 값, 2026-12-01) | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 82 | 카탈로그 합계는 52개다 (`security/properties.md`, 기록 시점 값, 2026-12-01). | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (`security/properties.md`, 기록 시점 값, 2026-12-01) | 시점 표기 불일치 |
| `proposal/02_impl_status.md` | 88 | stdio와 Streamable HTTP 모두 구현 확인. 2026-12-01 23:00의 pytest 319개에 MCP 테스트가 포함됨 (기록 시점 값). 로컬 스모크 스크립트는 18:25에 통과한 기록을 유지 / 보고는 이번 세션의 스모크 재실행을 요구하지 않음 (기록 시점 값... | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값) / (기록 시점 값, 2026-12-01) | 시점 표기 불일치 |
| `proposal/02_impl_status.md` | 90 | 보고와 같게 증거 로그 기준으로 올림 (기록 시점 값, 2026-12-01) | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 139 | `gateway/gateway/labels.py`, `gateway/gateway/enforce.py`. 속성 테스트 `gateway/tests/test_s1_properties.py`, `gateway/tests/test_s2_properties.py`, `gateway/test... | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01 23:00, `65ce075`) | 시점 표기 불일치 |
| `proposal/02_impl_status.md` | 216 | `qa/preview/approval.png`는 로컬 `qa/preview/approval.png`에 있고, 이 기준 커밋에는 없다 (기록 시점 값, 2026-12-01). [근거 필요] 과거 실행 환경·시각·건수는 당시 실행 기록을 확인해야 한다. | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 222 | 세 저장소 모두 2026-12-01에 읽기 전용으로 클론했고, 출품 배포본으로 쓰지 않는다 (기록 시점 값, 2026-12-01). 라이선스 원문을 여기에 전부 붙여 넣지는 않았다(제출 증빙 PDF에서 전문 또는 SPDX와 고지 문구를 첨부) (제출 시 외부 근거 필요). [근거 ... | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 229 | 출품 소스 `.venv`에 설치된 `cedarpy` 4.12.2 (기록 시점 값, 2026-12-01). `gateway/tests/test_cedar_properties.py`·`gateway/scripts/eval_cedar.py`가 사용 / Apache License 2.0 ... | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-01) ×2 | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 275 | - 실비서 응답은 실행마다 달라질 수 있다 (운영 환경에서 확인). Claude Code와 Codex의 격리 설정 등록과 MCP SDK 호출을 각각 확인했다 (기록 시점 값, 2026-12-03). 두 실비서를 거친 전체 촬영 흐름은 해당 보고서의 검증 범위 밖이다 (기록 시점 값... | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-03) ×2 | 시점 표기 일치 |
| `proposal/02_impl_status.md` | 284 | 대조 기준: 기획서 시나리오 표의 id S1/S2/S3와 `steps_auto`/`steps_held`, 주요 사유 코드 (`qa/video-storyboard.md`, `proposal/03_scenario_matrix.md`). 스토리보드 파일은 이 작업에서 수정하지 않았다 (... | `rg -n "기록 시점 값" proposal/02_impl_status.md` | (기록 시점 값, 2026-12-04) | 시점 표기 일치 |

기록 시점 행은 46개다. 시점 표기 불일치는 `02_impl_status.md` 77, 78, 82, 88, 139행이다. 74행은 표 머리글이고 숫자 주장이 없다. 이 행들의 숫자는 수정하지 않았다.

77행의 `(기록 시점 값)`과 78행의 `(기록 시점 값)`에는 날짜가 없다. 82행은 `(`security/properties.md`, 기록 시점 값, 2026-12-01)`이라 날짜 앞의 경로가 괄호 안에 있다. 88행은 `(기록 시점 값)`과 `(기록 시점 값, 2026-12-01)`이 함께 있다. 139행은 `(기록 시점 값, 2026-12-01 23:00, `65ce075`)`이라 날짜 뒤에 시각과 커밋이 있다.

## 고친 줄

| 파일 | 줄 | 수정 후 |
| --- | --- | --- |
| `proposal/00_toc.md` | 5 | 현재 기준은 `integration/r21 9994572` (2026-12-04 08:49:20 Asia/Seoul 확인)다. |
| `proposal/01_problem.md` | 5 | 현재 기준은 `integration/r21 9994572` (2026-12-04 08:49:20 Asia/Seoul 확인)다. |
| `proposal/02_impl_status.md` | 4 | 현재 기준은 `integration/r21 9994572`이다 (2026-12-04). 시험 재측정 결과는 0.2절과 q657 보고서에 기록한다. |
| `proposal/02_impl_status.md` | 77 | 1,627개 수집. 게이트 요약은 1,597개 통과, 0개 실패, 1개 건너뜀, 0개 오류이며 pytest 상세 로그에 예상 실패 29개가 있다 (기준 커밋 9994572, 2026-12-04 측정). |
| `proposal/03_scenario_matrix.md` | 4 | 기준 커밋은 `integration/r21 9994572`이다 (2026-12-04). 공식 S1~S3 v3 `audit_root`는 q94 핀과 일치했다 (기준 커밋 9994572, 2026-12-04 측정). |

고친 줄은 5개다. M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험의 기대값은 바꾸지 않았다. `AUDIT`의 `ROOTS 3/3 match`와 `SCEN`의 13개 `감사 루트 일치`가 그 핀과 같다. 제품 코드 변경이 없어 `handoff/hr/mutlock2.sh` 변이 검사는 필요 없다.
