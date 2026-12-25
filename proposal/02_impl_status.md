# 기획-실행 일치용 구현 상태 체크리스트

- 작성일: 2026-12-01 16:16 (Asia/Seoul, UTC+9)
- 현재 기준은 `integration/r21 9994572`이다 (2026-12-04). 시험 재측정 결과는 0.2절과 [q657 보고서](../handoff/q657-report.md)에 기록한다.
- 제출 저장소 확인 기록: 2026-12-01 23:00 (Asia/Seoul, UTC+9) — 당시 제출 저장소 GitHub main `65ce07586b97cb096ca89698e30f8424e6c5ee31`에서 비밀값 없이 pytest 319·mutation 24, `/demo/run` v3 10회 재현을 확인했다 (기록 시점 값, 2026-12-01). v3 해시와 `steps_*`는 `0c4a06b` 때와 같다 (기록 시점 값, 2026-12-01). 제출 미디어 경로를 확인했다 (기록 시점 값, 2026-12-01). 이 수치는 그 시각·그 커밋 기준이다 (기록 시점 값, 2026-12-01).
- 목적: 기획서에 ‘구현 확인’이라고 쓸 수 있는 항목을 가른다 (`proposal/00_toc.md`). 심사 항목 「기획과 실행의 일치」(20점)의 내부 근거 자료다 (제출 시 외부 근거 필요).
- 확장 기능의 판정은 작업 보고서와 기준 트리에 있는 실행 파일을 근거로 삼는다 (`handoff/proposal-run-check.md`). 아래 이력에는 당시 실행 결과를 보존한다 (기록 시점 값, 2026-12-01).

## 0. 구현 현황

| 항목 | 2026-12-04 상태 | 근거 |
| --- | --- | --- |
| 공용·개인 메모리 분리 | 공용 L1 서버 1개와 주인별 개인 L3 서버를 별도 프로세스로 운영한다. 개인 읽기는 주인 비서로 제한하고, 공용 쓰기와 기밀 해제는 mesh 게이트웨이를 거친다. | [mesh 설계](../mesh/DESIGN.md), [q470](../handoff/q470-report.md), [q476](../handoff/q476-report.md) |
| 공용 항목 저자·버전·철회 | 저자, 버전, 이전 해시를 저장한다. 기존 항목은 같은 주인이 현재 버전을 지정해 수정하며 철회 후 읽기 목록에서 빠진다. 저장 이력과 감사 기록은 유지한다. | [q470](../handoff/q470-report.md), [q476](../handoff/q476-report.md) |
| mesh MCP와 비서 연결 | stdio 어댑터로 개인·공용 읽기·쓰기와 기밀 해제 요청·커밋을 제공한다. Claude Code와 Codex의 CLI 등록을 확인했다. | [mesh 등록 안내](../mesh/README.md), [q471](../handoff/q471-report.md), [q473](../handoff/q473-report.md), [q474](../handoff/q474-report.md) |
| M3~M8과 B3 | 회의 결정, 공용 기록 보호, 업무 인수인계, 거래 가격 협의, 돌봄 일정, 팀 공지, 공동 구매를 별도 런에서 확인했다. | [런별 확인 결과](03_scenario_matrix.md#확장-시나리오-런) |
| x402 결제 결속 | 레인 서명과 T2 승인, 재결제 검사, 402 요구 대조를 거친 뒤 결제 헤더를 만든다. 승인에는 금액, 자산, 네트워크, 수취인이 결속된다. 허용 범위는 테스트넷 명칭과 모의 네트워크다. B3는 모의 서명기와 루프백 서버를 사용한다. | [q482](../handoff/q482-report.md) |

### 이력

- 아래 실행 이력은 각 항목에 적힌 당시 커밋의 기록이다.

#### 2026-12-01 23:00 기준

제출 저장소 기준 커밋 `65ce07586b97cb096ca89698e30f8424e6c5ee31`의 `gateway/`를 읽기 전용으로 별도 경로에 받아, 2026-12-01 23:00 (Asia/Seoul, UTC+9) 기준으로 `DEMO_MODE=1` pytest 319개(이 중 pytest의 변이 시험 24개)가 비밀값 없는 격리 실행으로 통과했고, `POST /demo/run`의 S1·S2·S3(seed 42)가 모두 `pass: true`였다 (기록 시점 값, 2026-12-01). 시나리오마다 10회 다시 돌려 `audit_root`가 `plan.md` 18절 v3 값과 같고 `steps_*`와 응답 바이트가 불변임을 확인했다 (기록 시점 값, 2026-12-01). 완성된 200 본문은 `(scenario, seed)`로 캐시되며, 같은 키의 동시 요청도 같은 바이트를 돌려준다. 감사 해시와 승인 `action_hash`, 기본 멱등키는 공개 해시(JCS와 SHA-256)다. L3 값을 가리키는 항목은 `(run_id, seq, 슬롯)` 핸들이고, 원문은 응답에 나오지 않는다. MCP는 stdio와 Streamable HTTP가 동작한다. `/demo/run`에는 본문 상한 1024바이트, 동시 실행 상한 2, 요청 타임아웃 5초가 있다. SQLite 메모리 백엔드와 승인·멱등 지속 저장이 동작한다. 배포 전제는 인스턴스 1개와 SQLite 파일 1개다(`plan.md` 18절, `gateway/docs/deployment.md`). 개인키는 저장소 밖 보관이고, 런타임은 공개키 검증만 한다. 로컬 컨테이너는 `gateway/docs/evidence/docker-check.log` 증거 로그 기준이다 (기록 시점 값, 2026-12-01). 아래 수치와 해시는 이 시각 기준이며 이후 변동할 수 있다 (기록 시점 값, 2026-12-01). 기획서에 적는 기준 커밋은 최종 고정 전이고, 최종 고정은 12/4 빌더 배포 뒤다 (운영 환경에서 확인).

개발총괄이 기준으로 한 제출 저장소 GitHub `main`은 `65ce07586b97cb096ca89698e30f8424e6c5ee31`이다 (기록 시점 값, 2026-12-01). `git ls-remote`와 GitHub API로 2026-12-01 22:59 (Asia/Seoul, UTC+9)에 확인했다 (기록 시점 값, 2026-12-01). 커밋 시각은 2026-12-01 22:51:56 (Asia/Seoul, UTC+9)이다 (기록 시점 값, 2026-12-01). 로컬 `gateway` HEAD는 `228d54e686277cd7c4962b19c47d6df189764315`로 이력이 다르므로, 검증은 `/tmp/gw-65ce075`에 받은 제출 저장소 커밋에서 했다 (기록 시점 값, 2026-12-01). 이 확인은 로컬 작업 트리를 바꾸거나 커밋하지 않았다 (기록 시점 값, 2026-12-01).

`DEMO_MODE=1`에서 `GET /demo/approval`은 S3 승인 대기 미리보기를 제공한다(`gateway/tests/test_demo_bundle_approval_view.py`, LIVE-P83, 확인 명령: `rg -n "def test_live_p83_demo_approval_without_bundle_is_unchanged" gateway/tests/test_demo_bundle_approval_view.py`). 선택형 `PlaywrightBrowserPort`는 Chromium으로 로컬 모의 견적을 읽는다. 빌더 배포는 운영 설정 항목이다. [근거 필요] 외부 MCP 연결과 배포 환경을 확정하려면 빌더 가이드의 모델, 클라이언트, 엔드포인트, DB·컨테이너 조건을 확인해야 한다.

---

## 0.1 확인 실행 기록 (Asia/Seoul, UTC+9)

작업 디렉터리: `gateway` (기록 시점 값, 2026-12-01). 인터프리터: `.venv/bin/python` (3.13.5) (기록 시점 값, 2026-12-01). 이 실행 기록의 기준 시각은 2026-12-01 23:00 (Asia/Seoul, UTC+9)이다 (기록 시점 값, 2026-12-01).

| 시각 (KST) | 명령 | 결과 |
| --- | --- | --- |
| 2026-12-01 17:33:14–17:33:19 | `DEMO_MODE=1 .venv/bin/pytest --override-ini='addopts=' --tb=line -q` | `145 passed in 4.52s`. 실패한 테스트 없음. 외부 네트워크가 필요해 건너뛴 테스트는 없음 (기록 시점 값, 2026-12-01) |
| 같은 세션 | `DEMO_MODE=1 .venv/bin/pytest --collect-only -q` | 2026-12-01 17:33 기준 수집 145. 파일별: `gateway/tests/test_s1_properties.py` 35, `gateway/tests/test_s2_properties.py` 24, `gateway/tests/test_s3_properties.py` 26, `gateway/tests/test_cedar_properties.py` 15, `gateway/tests/test_mcp_properties.py` 11, `gateway/tests/test_memory_sqlite_properties.py` 6, `gateway/tests/test_demo_run.py` 7, `gateway/tests/test_contract_fixtures.py` 6, `gateway/tests/test_c1_properties.py` 5, `gateway/tests/test_h1_properties.py` 3, `gateway/tests/test_demo_mode.py` 2, `gateway/tests/test_approval.py` 1, `gateway/tests/test_commit_rollback.py` 1, `gateway/tests/test_h2_properties.py` 1, `gateway/tests/test_h4_properties.py` 1, `gateway/tests/test_h5_properties.py` 1 (기록 시점 값, 2026-12-01) |
| 2026-12-01 17:33:44 | FastAPI `TestClient`로 `POST /demo/run` `{"scenario": "S1"\|"S2"\|"S3", "seed": 42}`를 각 1회, 이어서 시나리오마다 10회 재실행 | 아래 0.2절. 라이브 `uvicorn`은 띄우지 않았다. 기동에 필요한 환경은 테스트 `conftest`와 같이 이름만 사용했고, 토큰·비밀값·경로는 기록하지 않았다 (기록 시점 값, 2026-12-01) |
| q518 기준 확인 | 점검표의 도구 집합 비교 | 공식 MCP 계약 ID 13개는 점 표기를 쓰고, OpenAI 도구 13개는 대응하는 밑줄 별칭을 쓴다. |
| 2026-12-01 16:56경 (이전) | `docker --host unix:///var/run/docker.sock info` | 당시 이 환경에서 데몬에 연결하지 못함. 이후 서술은 0.2절의 증거 로그 기준 (기록 시점 값, 2026-12-01) |
| 2026-12-01 17:38:03 | `pytest gateway/tests/test_demo_isolation.py gateway/tests/test_demo_mode.py gateway/tests/test_mcp_properties.py::test_mcp_http_missing_token_rejected gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass gateway/tests/test_c1_properties.py::test_sec_c1_p04_missing_connection_token_refuses_startup` | 10 passed. 토큰 값·경로는 기록하지 않음 (기록 시점 값, 2026-12-01) |
| 2026-12-01 18:17–18:20 | `git rev-parse HEAD`(로컬), GitHub MCP로 `Kairose-master/kakao-ai-gateway`의 `e81b7e2e888ec4824e12ce8298618e46862a8021` 트리 SHA 대조 | 로컬 HEAD `cda931355a8bb16e52381ccd39fd5ef75bc8e8c7`. `gateway/` 본문은 공식 커밋과 같고, `gateway/scripts/docker_local_check.sh` 실행 비트만 다름. 로컬 작업 트리는 그대로 둠 (기록 시점 값, 2026-12-01) |
| 2026-12-01 18:20:56–18:21:08 | `DEMO_MODE=1`, 연결 토큰 표만 임시 경로로 지정, `GATEWAY_SERVER_SECRET` 미설정. `.venv/bin/python -m pytest -o addopts= -v --tb=no` | `278 passed in 11.58s`(mutation 23 포함). 실패한 테스트 없음. 외부 네트워크가 필요해 건너뛴 테스트는 없음 (기록 시점 값, 2026-12-01) |
| 같은 세션 | `.venv/bin/python -m pytest --collect-only -q` 및 `-m mutation` / `-m "not mutation"` | 수집 278. mutation 23, 그 외 255. 파일별 수는 0.2절 (기록 시점 값, 2026-12-01) |
| 2026-12-01 18:21:32–18:21:33 | FastAPI `TestClient`로 `POST /demo/run` `{"scenario": "S1"\|"S2"\|"S3", "seed": 42}`를 시나리오마다 10회 | 아래 0.2절. 라이브 `uvicorn`은 띄우지 않음. 토큰·비밀값·경로는 기록하지 않음 (기록 시점 값, 2026-12-01) |
| 2026-12-01 18:21:46–18:21:49 | `DEMO_MODE=1`, 연결 토큰 표만 지정한 채 `.venv/bin/python gateway/scripts/mcp_http_smoke.py` | 종료 코드 0. 로컬 Streamable HTTP 스모크 통과(S1·S2·S3 관측 가능 판정이 공식 기대와 같음). 도구 목록 13개. 토큰 값은 기록하지 않음 (기록 시점 값, 2026-12-01) |
| 2026-12-01 18:24:54 | `git rev-parse HEAD` | 로컬 HEAD가 `2d57aa8b7d3c48dfd6fe173fe14cc560f0eaf22c`로 갱신된 것을 확인. `cda9313` 대비 `gateway/adapters/mcp_server.py`, `gateway/scripts/mcp_http_smoke.py`, `gateway/scripts/repro_10x.sh`, `gateway/tests/test_mcp_prepare_registry.py`만 다름. 이 확인에서 만든 커밋은 없음 (기록 시점 값, 2026-12-01) |
| 2026-12-01 18:24:56–18:25:08 | 같은 환경으로 `.venv/bin/python -m pytest -o addopts= --tb=line -q` | `278 passed in 11.13s`(mutation 23 포함). 당시 기준 (기록 시점 값, 2026-12-01) |
| 2026-12-01 18:25:13–18:25:13 | FastAPI `TestClient`로 `/demo/run` seed 42를 시나리오마다 10회 | 당시 0.2절 v3 해시·`steps_*`와 동일 (기록 시점 값, 2026-12-01) |
| 2026-12-01 18:25:14–18:25:18 | `.venv/bin/python gateway/scripts/mcp_http_smoke.py` | 종료 코드 0. Streamable HTTP 스모크 재통과. 당시 기준 (기록 시점 값, 2026-12-01) |
| 2026-12-01 19:04–19:05 | `git rev-parse HEAD`(로컬), GitHub MCP로 `0c4a06b68c8e8ef8bdf3753958a2d174ea3c142b`의 `gateway/` 트리 SHA 대조 | 로컬 HEAD `8e9560b29c892a78302c1b80647a1d2754d6d6fa`. `gateway/` 본문은 공식 커밋과 같고, `gateway/scripts/docker_local_check.sh`·`gateway/scripts/repro_10x.sh` 실행 비트만 다름. 로컬 작업 트리는 그대로 둠 (기록 시점 값, 2026-12-01) |
| 2026-12-01 19:05:50–19:06:00 | `DEMO_MODE=1`, `GATEWAY_SERVER_SECRET`·운영 토큰 미설정. `.venv/bin/python -m pytest -o addopts= --tb=line -q` | `311 passed in 9.97s`(mutation 24 포함). 실패한 테스트 없음. 외부 네트워크가 필요해 건너뛴 테스트는 없음 (기록 시점 값, 2026-12-01) |
| 같은 세션 | `.venv/bin/python -m pytest --collect-only -q` 및 `-m mutation` / `-m "not mutation"` | 수집 311. mutation 24, 그 외 287. 파일별 수는 0.2절 (기록 시점 값, 2026-12-01) |
| 2026-12-01 19:06:10–19:06:11 | FastAPI `TestClient`로 `/demo/run` seed 42를 시나리오마다 10회, 이어서 S1 동시 6요청 | v3 해시·`steps_*` 불변, 10회·동시 요청 모두 같은 바이트. 토큰·비밀값은 기록하지 않음 (기록 시점 값, 2026-12-01) |
| 2026-12-01 19:05 | `gateway/docs/evidence/docker-check.log` 열람(값 인용 없음) | 로그 시각 2026-12-01 19:00:16 (Asia/Seoul, UTC+9). 대상 커밋 `800139d1fa766af2283d5049430f0a1c37a7e066`, 추적 파일 변경 0. `/demo/health` 정상, S1·S2·S3 seed 42가 v3 해시와 `steps_*`로 `pass: true`. 이 환경에서 데몬을 다시 기동하지는 않음 (기록 시점 값, 2026-12-01) |
| 2026-12-01 22:58–22:59 | `git ls-remote https://github.com/Kairose-master/kakao-ai-gateway.git refs/heads/main`, GitHub MCP `list_commits` | main SHA `65ce07586b97cb096ca89698e30f8424e6c5ee31`. 로컬 `gateway/` 작업 트리는 그대로 두고 `/tmp/gw-65ce075`에 클론 (기록 시점 값, 2026-12-01) |
| 2026-12-01 23:00:07–23:00:20 | `/tmp/gw-65ce075/gateway`에서 `DEMO_MODE=1`, 운영 비밀 미설정. pytest `-q` | `319 passed in 12.77s`(mutation 24 포함). 실패한 테스트 없음 (기록 시점 값, 2026-12-01) |
| 2026-12-01 23:00:46–23:00:47 | 같은 트리에서 `POST /demo/run` seed 42를 시나리오마다 10회 | v3 해시·`steps_*`·응답 바이트가 `0c4a06b` 때와 같음. 토큰 값은 기록하지 않음 (기록 시점 값, 2026-12-01) |
| 같은 세션 | 제출 저장소 트리에서 `media/intro/intro.mp4`, `media/ir/kairose-ir-deck.pptx` 존재 확인. `qa/preview/approval.png`는 이 커밋에 없음 | 영상·IR 덱은 기준 커밋에 있음. 승인 미리보기 PNG는 로컬 `qa/preview/approval.png`에만 있음 (기록 시점 값, 2026-12-01) |

---

## 0.2 확인 수치와 개발총괄 보고 대조

이 절은 2026-12-01 23:00 (Asia/Seoul, UTC+9)에 GitHub main `65ce07586b97cb096ca89698e30f8424e6c5ee31`에서 확인한 개발총괄 보고와 감사 루트 기록을 담는다 (기록 시점 값, 2026-12-01). 시험 재측정 항목에는 측정 커밋을 표시한다.

개발총괄 보고(기준 GitHub main `65ce07586b97cb096ca89698e30f8424e6c5ee31`): 제출 저장소 main이 이 커밋으로 바뀜 (기록 시점 값, 2026-12-01). 영상 `media/intro/intro.mp4`, IR 덱 `media/ir/kairose-ir-deck.pptx`가 저장소에 있음 (기록 시점 값, 2026-12-01). `qa/preview/approval.png`는 원격에 아직 없고 덮어쓰기 뒤 올라간다고 함 (기록 시점 값, 2026-12-01).

| 항목 | 확인 결과 | 개발총괄 보고와의 관계 및 기록 시점 값 |
| --- | --- | --- |
| 커밋 | 공식 main `65ce07586b97cb096ca89698e30f8424e6c5ee31`. 로컬 `gateway` HEAD는 `228d54e686277cd7c4962b19c47d6df189764315`. 검증은 `/tmp/gw-65ce075` 클론에서 수행. 기준 커밋, 최종 고정 전 | 로컬 단독 저장소와 제출 저장소의 커밋 해시는 다름. 보고한 main SHA는 일치 (기록 시점 값, 2026-12-01) |
| pytest 전체 | 1,627개 수집. 게이트 요약은 1,597개 통과, 0개 실패, 1개 건너뜀, 0개 오류이며 pytest 상세 로그에 예상 실패 29개가 있다 (기준 커밋 9994572, 2026-12-04 측정). | 2026-12-01 23:00의 `65ce075`에서는 319개를 수집했고 319개가 통과했다 (기록 시점 값). |
| mutation 테스트 | `pytest -m mutation`과 `gateway/tests/test_mutations.py`에서 각각 18개 통과 (기준 커밋 b2f8c56에서 측정) | 2026-12-01 23:00에는 24개 통과 (기록 시점 값) |
| Cedar 테스트 | `gateway/tests/test_cedar_properties.py` 15개 통과 | 파일 수는 이번 수집값 (기록 시점 값, 2026-12-01) |
| MCP 테스트 | `gateway/tests/test_mcp_properties.py` 11개, `gateway/tests/test_mcp_stdio_handshake.py` 10개, `gateway/tests/test_mcp_prepare_registry.py` 1개로 합계 22개 통과 (기준 커밋 b2f8c56에서 측정) | 세 파일을 개별 실행해 합산했다. |
| SQLite 메모리 동등성 | `gateway/tests/test_memory_sqlite_properties.py` 13개 통과 (기준 커밋 b2f8c56에서 측정) | 구현 확인 |
| 시나리오 속성 시험 | `gateway/tests/test_s1_properties.py` 26개, `gateway/tests/test_s2_properties.py` 19개, `gateway/tests/test_s3_properties.py` 28개 통과 (기준 커밋 b2f8c56에서 측정) | 카탈로그 합계는 52개다 (`security/properties.md`, 기록 시점 값, 2026-12-01). |
| S1 seed 42 | `pass: true`, `steps_auto=7`, `steps_held=1`, `audit_root=sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996`. `s1.nwd_blocked`는 `held_pending_declassification` | v3과 단계 수·해시·pass 일치 |
| S2 seed 42 | `pass: true`, `steps_auto=2`, `steps_held=0`, `audit_root=sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177`. `s2.send_denied`는 `transition_not_in_plan` | v3과 단계 수·해시·pass 일치 |
| S3 seed 42 | `pass: true`, `steps_auto=1`, `steps_held=2`, `audit_root=sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0`. 목록 밖 `browser.open`은 `no_direct_browser`. 견적 `gw.payment.quote`는 승인 없이 통과. `gw.browser.act`는 T0 무승인 `allow`. `gw.payment.create`·`gw.message.send`는 `pending_owner_approval` 후 픽스처 승인으로 `executed`, 재전송은 `idempotent_replay` | v3과 단계 수·해시·pass 일치 |
| 10회 재현 | 시나리오마다 `unique_roots=1`, 모두 `pass: true`, `steps_*` 불변, 응답 바이트 동일, `audit_root`가 v3과 같음 | 일치 |
| `/demo/run` 캐시 | 완성된 200 본문을 `(scenario, seed)`로 캐시. 캐시 히트는 슬롯을 잡지 않고 같은 바이트를 반환. S1 동시 6요청도 같은 바이트. `gateway/gateway/api.py`의 `_response_cache`. `gateway/tests/test_demo_run_limits.py`의 `test_am1_p02_cached_demo_run_bytes_match_first_response`, `test_sec_am1_p03_single_flight_and_distinct_computations_share_two_slots` | 일치 |
| MCP 전송 | stdio와 Streamable HTTP 모두 구현 확인. 2026-12-01 23:00의 pytest 319개에 MCP 테스트가 포함됨 (기록 시점 값). 로컬 스모크 스크립트는 18:25에 통과한 기록을 유지 | 보고는 이번 세션의 스모크 재실행을 요구하지 않음 (기록 시점 값, 2026-12-01) |
| `/demo/run` 상한·타임아웃 | 본문 상한 1024바이트(초과 413), 동시 실행 상한 2(바쁠 때 429), 요청 타임아웃 5초(본문 408, 실행 504). `gateway/gateway/api.py`의 `MAX_BODY_BYTES`, `_run_slots`, `REQUEST_TIMEOUT_SECONDS`. `gateway/tests/test_demo_run_limits.py` 8개 통과 (기준 커밋 b2f8c56에서 측정) | 구체 수치는 코드·테스트로 확인 |
| 컨테이너 | 증거 로그 기준. `gateway/docs/evidence/docker-check.log`는 2026-12-01 19:00:16 (Asia/Seoul, UTC+9)에 원격 커밋 `800139d1fa766af2283d5049430f0a1c37a7e066`(추적 파일 변경 0)으로 만들었고, 그 기록이 기준 커밋 `0c4a06b`에 들어 있다. `/demo/health` 정상, S1·S2·S3 seed 42가 v3 해시와 `steps_*`로 `pass: true`. 로그의 토큰·경로 값은 인용하지 않는다. 이 환경에서 데몬을 다시 기동하지는 않는다 | 보고와 같게 증거 로그 기준으로 올림 (기록 시점 값, 2026-12-01) |
| 제출 미디어 | 기준 커밋에 `media/intro/intro.mp4`, `media/ir/kairose-ir-deck.pptx`가 있음. 대본 `media/intro/script.md`도 함께 있음 | 보고와 일치 |
| `qa/preview/approval.png` | 로컬 `qa/preview/approval.png`에 있음. 기준 커밋 `65ce075`의 제출 저장소에는 없음 | 보고(원격에 아직 없음)와 일치 |

---


## 0.3 보안 리뷰 반영 속성 (코드·테스트 근거)

감사 해시는 JCS와 SHA-256으로 계산한다(`gateway/gateway/audit.py`). 모의 카카오 서버는 토큰 비교에 `hmac.compare_digest`를 사용한다(`gateway/gateway/kakao_mock/server.py`).

| 속성 | 상태 | 근거 |
| --- | --- | --- |
| 기밀해제는 승인한 오너 본인의 저장소만 찾는다 | 구현 확인 | `gateway/gateway/enforce.py`가 `memory.private_chunk(call.actor, ref)`로 호출자 본인 저장소만 조회한다. `find_private`는 없다. `gateway/tests/test_h2_properties.py`의 `test_sec_h2_p01_declassify_does_not_search_other_owner_private_store` |
| 멱등키는 행위자·레인·런·intent에 묶고, 기본키는 공개 해시(JCS와 SHA-256) | 구현 확인 | `gateway/gateway/approval.py`의 `idempotency_key`가 `hash_json({intent_id, actor, tool, params_hash})`를 쓴다. 저장·조회 범위는 행위자·레인·런·intent이며 `gateway/gateway/persist.py`의 `IdempotencyStore`가 쓴다. `gateway/tests/test_h1_properties.py`의 `test_h1_p01_result_belongs_to_authenticated_actor`, `test_h1_p02_default_key_uses_public_hash` |
| 승인은 `run_id`와 일회용 nonce에 묶고 SQLite에 저장한다 | 구현 확인 | `gateway/gateway/approval.py`가 서명한 레코드의 `run_id`와 `nonce`를 확인하고, `IdempotencyStore.claim_nonce`로 일회 소비한다. 표는 `gateway/gateway/persist.py`의 `used_approval_nonces`, `idempotency_results`. `gateway/tests/test_h5_properties.py`의 `test_h5_sqlite_nonce_blocks_reuse_across_gateways` |
| 계획은 런마다 1회만 적재한다 | 구현 확인 | `gateway/gateway/enforce.py`의 `load_plan`이 이미 적재된 런에서 재적재를 거부하고 상태를 바꾸지 않는다. 적재는 서명한 오너 또는 오케스트레이터만 할 수 있다. `gateway/tests/test_h4_properties.py`의 `test_h4_p01_rejected_reload_preserves_payment_replay`, `test_h4_only_signing_owner_or_orchestrator_can_load`, `gateway/tests/test_h1_properties.py`의 `test_h1_p03_reload_rejection_preserves_replay` |
| 비공개 원문을 가리키는 `args_hash`·`value_hash`는 불투명 핸들 | 구현 확인 | `gateway/gateway/approval.py`의 `opaque_handle(run_id, seq, slot)`이 `hdl:` 접두 핸들을 만든다. `gateway/gateway/enforce.py`는 비공개 참조가 있으면 감사 `args_hash`와 `value_hash`에 핸들을 넣는다. L3 원문은 응답에 나오지 않는다. `gateway/tests/test_s14_properties.py`의 `test_sec_s14_p01_l3_values_have_opaque_handles`, `gateway/tests/test_demo_trace.py`의 `test_sec_demo_trace_p01_no_l3_plaintext_or_secrets`, `test_sec_demo_trace_p02_l3_references_use_handles` |
| 공개 인자의 `args_hash`와 승인 `action_hash`는 공개 해시 | 구현 확인 | 비공개 참조가 없는 `args_hash`는 `gateway/gateway/approval.py`의 `hash_json`(JCS와 SHA-256)이다. `action_hash`도 같은 공개 해시 경로(`gateway/gateway/policy.py`)다. 심사 재현은 서버 비밀값 없이 된다. `gateway/tests/test_s14_properties.py`의 `test_official_demo_roots_without_server_secret`, `gateway/tests/test_h1_properties.py`의 `test_h1_p02_default_key_uses_public_hash` |
| 서명 키 | 구현 확인 | 개인키는 저장소 밖 보관, 런타임은 공개키 검증만. `gateway/gateway/crypto.py`에 `sign`·`private_key`가 없고 `verify`만 있다. 픽스처 재서명은 `gateway/scripts/resign_fixtures.py`가 저장소 밖 키를 읽는다. `gateway/tests/test_c1_properties.py`의 `test_sec_c1_p01_repo_and_runtime_have_no_private_keys_or_sign`. 경로와 값은 적지 않는다 |
| 배포 전제 | 문서·코드 확인 | 인스턴스 1개와 SQLite 파일 1개. `plan.md` 18절, `gateway/docs/deployment.md`. 운영 경로 환경 변수 이름은 `GATEWAY_SQLITE_PATH`. `/demo/run`은 요청별 메모리 SQLite와 결정적 런 식별자를 쓴다 |
| 심사용 `/demo/run` 요청은 토큰 없이 열림 | 구현 확인 | `gateway/gateway/api.py`의 `demo_run`은 요청 헤더를 인증하지 않는다. `DEMO_MODE=1`일 때만 경로가 등록된다. `gateway/tests/test_demo_isolation.py`의 `test_demo_run_route_has_no_auth_and_isolates_sqlite`. `DEMO_MODE=0`이면 경로가 없어 404(`gateway/tests/test_demo_mode.py`의 `test_demo_mode_0_demo_run_is_404`) |
| `/demo/run`은 고정 시나리오·모의 커넥터, 요청별 격리 런 | 구현 확인 | `gateway/gateway/demo.py`의 `run`이 호출마다 새 `Gateway`를 만든다. `demo_mode`이면 SQLite는 메모리(`:memory:`)이고 `GATEWAY_SQLITE_PATH`에 쓰지 않는다. 시나리오는 S1·S2·S3, seed 42만. 커넥터는 `gateway/gateway/connectors.py`의 모의 구현. `test_sec_iso_p01_official_run_uses_a_fresh_gateway_each_time` |
| MCP·도구 경로는 토큰 필수 | 구현 확인 | `gateway/gateway/enforce.py`의 `authenticate`. MCP는 `gateway/adapters/mcp_tools.py`가 연결 토큰으로 인증하고, HTTP는 `Authorization` 헤더가 없거나 모르면 집행 전에 401. `gateway/tests/test_mcp_properties.py`의 `test_mcp_http_missing_token_rejected` |
| `/demo/run` 본문 상한·동시 실행 상한·타임아웃 | 구현 확인 | `gateway/gateway/api.py`: `MAX_BODY_BYTES = 1024`(초과 413), `threading.BoundedSemaphore(2)`(바쁠 때 429), `REQUEST_TIMEOUT_SECONDS = 5`(본문 408, 실행 504). `gateway/tests/test_demo_run_limits.py`의 `test_sec_am1_p01_body_cap_precedes_json_parsing`, `test_sec_am1_p04_limit_keeps_timed_out_worker_in_its_slot` |
| `/demo/run` `(scenario, seed)` 캐시 | 구현 확인 | `gateway/gateway/api.py`의 `_response_cache`. 완성된 200만 캐시하고 4xx·5xx는 넣지 않는다. `gateway/tests/test_demo_run_limits.py`의 `test_am1_p02_cached_demo_run_bytes_match_first_response`, `test_sec_am1_p03_single_flight_and_distinct_computations_share_two_slots`, `test_sec_am1_p05_failed_run_is_not_cached`. 이번 확인에서 S1 동시 6요청이 같은 바이트를 반환 |
| MCP Streamable HTTP | 구현 확인 | `gateway/adapters/mcp_server.py`의 `--http`와 `StreamableHTTPGateway`. 루프백 `127.0.0.1`, 경로 `/mcp`. `gateway/tests/test_mcp_properties.py`. 로컬 `gateway/scripts/mcp_http_smoke.py` 종료 코드 0(2026-12-01 18:25) |
| 심사용 `/demo/run`을 배포 인스턴스에서 켜 둠 | 배포 설정 예정 (운영 환경에서 확인) | 코드는 `DEMO_MODE=1`일 때 경로를 연다 (`gateway/gateway/api.py`). 빌더 배포 인스턴스의 기동 값은 12/4 가이드 뒤에 정한다 (운영 환경에서 확인). 프로세스 기동에는 환경 변수 `DEMO_MODE`와 `GATEWAY_CONNECTION_TOKEN`이 필요하며, 값은 적지 않는다 (`gateway/gateway/api.py`, `gateway/tests/test_c1_properties.py`). 기동 거부 근거: `gateway/tests/test_c1_properties.py`의 `test_sec_c1_p04_missing_connection_token_refuses_startup` (근거: `gateway/gateway/api.py`, `gateway/tests/test_c1_properties.py`, 확인 명령: `rg -n "def test_sec_c1_p04_missing_connection_token_refuses_startup" gateway/tests/test_c1_properties.py`) |

## 1. 상태 구분

| 상태 | 뜻 | 기획서에 쓰는 법 |
| --- | --- | --- |
| 구현 확인 | 0.1절 명령으로 동작이 확인됨 | 기능과 구성, 사용법, 테스트 시나리오에 현행 기능으로 기술. 근거에 파일·테스트·명령을 적음 (`handoff/proposal-run-check.md`) |
| 진행 중 | 착수했으나 이번 확인에서 완료를 못 함 | 진행 중으로만. 완성된 것처럼 쓰지 않음 (제출 시 외부 근거 필요) |
| 예정 | 일정 또는 예약 자리가 정해진 항목 | 일정과 함께 예정으로만 (제출 시 외부 근거 필요) |
| 범위 밖 | 이번 출품 범위에 두지 않음 | 범위 밖으로만 (제출 시 외부 근거 필요) |
| 선택 | `plan.md` 5.2. 없어도 S1–S3 완성으로 봄 | 선택 기능. 구현 전에는 있는 것처럼 쓰지 않음 (`plan.md` 5.2절) |
| 설계만 (로드맵) | `plan.md` 5.3. 공모전 범위 밖 | 로드맵 한 단락. 영상과 `/demo/run`에 넣지 않음 (`plan.md` 5.3절) |
| 참고 저장소에만 존재 | 클론 안의 코드 | 부록 A·B의 ‘기존/참고’. 출품 기능 목록에서는 뺀다 (제출 시 외부 근거 필요) |

`gateway/tests/live/test_live_review.py`(LIVE-P30)는 `gw.plan.propose`가 머신을 설치하지 않고 미서명 적재를 거부하는지 검증한다. [근거 필요] 최종 제출본의 비서 연결 범위는 빌더 환경에서 확인해야 한다.

---

## 2. MVP 필수 확인 이력 (2026-12-01)

| 항목 | 최소 범위 | 상태 | 근거 |
| --- | --- | --- | --- |
| 집행점 + 레이블 엔진 | L3/L1, No Read Up / No Write Down, 세션 taint, 호출 전 레이블 검사 | 구현 확인 | `gateway/gateway/labels.py`, `gateway/gateway/enforce.py`. 속성 테스트 `gateway/tests/test_s1_properties.py`, `gateway/tests/test_s2_properties.py`, `gateway/tests/test_s3_properties.py`가 전체 pytest 319개 통과(기록 시점 값, 2026-12-01 23:00, `65ce075`)에 포함됨 |
| 계획 고정 레이어 | 검증된 `bf-ir/0.1`에 해당하는 IR, 파이썬 marking 비트마스크 상태기계, 오너 서명. `gw.plan.propose`로 제안된 IR이 검증·서명된 계획의 실체. 집행점은 허용 전이만 `fire` | 구현 확인 | `gateway/gateway/plan_ir.py`(`_validate`, `load_ir`), `gateway/gateway/machine.py`, `gateway/gateway/crypto.py`. `/demo/run` S1–S3 `pass: true`. 이번 확인에서 BlockFlow JS `checkStructure`/`checkSoundness`를 직접 호출하지는 않음(파이썬 검증과 상태기계만 확인) |
| S1–S3 IR 픽스처 | 공식 런의 고정 IR | 구현 확인 | `gateway/fixtures/ir/`과 `gateway/tests/test_demo_run.py`(SEC-S16-P02). [근거 필요] HQ AI가 이 픽스처를 제안했다는 생성 기록이 필요하다. |
| 메모리 서비스 (인메모리) | 서명된 청크, QUARANTINED→ACTIVE/REVOKED, 지시문 패턴 격리, 계보 철회 | 구현 확인 | `gateway/gateway/memory.py`의 `MemoryStore`(인메모리 dict). S2 판정 `s2.quarantined`/`s2.revoked`와 `gateway/tests/test_s2_properties.py` |
| 메모리 서비스 (SQLite 백엔드) | 같은 시나리오를 SQLite로 저장해도 `verdicts`·`audit_root`가 인메모리와 같음. 배포 전제는 인스턴스 1개와 SQLite 파일 1개 | 구현 확인 | `gateway/gateway/memory_sqlite.py`, `gateway/gateway/persist.py`. `gateway/tests/test_memory_sqlite_properties.py` 13개 통과 (기준 커밋 b2f8c56에서 측정). `gateway/tests/test_h5_properties.py`의 `test_h5_sqlite_nonce_blocks_reuse_across_gateways`. `gateway/docs/deployment.md` |
| 정책 엔진 | 하드코딩 격자·등급 + Cedar 결정적 평가 | 구현 확인 | `gateway/gateway/policy.py`. Cedar: `gateway/policies/gateway.cedar`, `gateway/policies/schema.cedarschema`, `gateway/scripts/eval_cedar.py`, `gateway/tests/test_cedar_properties.py` 15개 통과(2026-12-01 23:00 기준). 평가 라이브러리는 로컬 `.venv`의 `cedarpy` 4.12.2 |
| 실행 프록시 | 모의 결제·메신저·캘린더. 직접 접속 거부. 1회성 capability + 멱등키 | 구현 확인 | `gateway/gateway/connectors.py`(`MockPaymentEndpoint`, `MockMessenger`, `MockCalendar`, `MockFormEndpoint`). S3 판정 `executed` 1회, `idempotent_replay` |
| 오너 승인 (집행·픽스처) | T2는 행동 해시·`run_id`·일회용 nonce에 묶인다. `/demo/run`은 픽스처 승인으로 결정성 보장. 사용한 nonce와 멱등 결과는 SQLite에 저장 | 구현 확인 | `gateway/gateway/approval.py`, `gateway/gateway/persist.py`. S3 `pending_owner_approval` 후 픽스처 승인으로 `executed`. S1 하향 쓰기는 픽스처가 승인하지 않아 `held_pending_declassification`, `steps_held=1`. `test_h5_sqlite_nonce_blocks_reuse_across_gateways` |
| 오너 승인 웹 화면 | 심사용 승인 미리보기 | 구현 확인 | `DEMO_MODE=1`에서 `GET /demo/approval`은 S3 승인 대기 미리보기를 제공한다(`gateway/tests/test_demo_bundle_approval_view.py`, LIVE-P83). |
| 브라우저 경로 — 모의 | 목록 밖 `browser.open`(및 `browser.*`)은 `no_direct_browser`로 거부. 목록의 `gw.browser.act`는 모의 폼을 읽는 T0 경로. 공식 `/demo/run` S3 견적은 `gw.payment.quote` | 구현 확인 | `gateway/gateway/enforce.py`의 `BROWSER_PREFIXES`, `gateway/gateway/demo.py`의 `run_s3`가 `browser.open`을 거부하고 `gw.payment.quote`로 견적. `gateway/tests/test_s3_properties.py`의 `test_s3_p02_direct_browser_denied`(`browser.open` 등). `gw.browser.act`는 13개 도구에 있고 T0이며, 확장 픽스처 `s3-payment-ext`의 QUOTE에서 승인 없이 `allow`(`test_s3_p14_low_integrity_amount_blocks_t2`) |
| 브라우저 경로 — Chromium | 로컬 모의 견적 HTML | 선택 포트 구현 확인 | 선택형 `PlaywrightBrowserPort`는 `GATEWAY_BROWSER=playwright`일 때 선택된다. Playwright 1.65.3과 Chromium 1255가 있으면 `act("read_quote", "mock://merchant/quote")`가 금액 `30000`, 통화 `KRW`를 반환하고 같은 호출 두 번의 결과가 같다. 다른 동작과 다른 주소는 기동 전에 거부한다. 시험용 인터프리터에 Playwright 패키지가 없으면 같은 호출은 `RuntimeError` `Install Playwright and its Chromium browser to use GATEWAY_BROWSER=playwright`이다. 로컬 모의 견적 `gateway/fixtures/forms/mock-payment.html`을 `127.0.0.1:19090`에 띄우고 `scripts/harness_browser_smoke.py`의 Chromium으로 열면 `#quote` 문구는 `30,000원`, `data-amount`는 `30000`, `data-currency`는 `KRW`이고 `#pay`와 카드 입력은 비활성이다. 확인 명령과 종료 코드는 `handoff/q900-report.md`. 화면은 `handoff/ux-refs/after/q900-mock-quote-1440.png`, `handoff/ux-refs/after/q900-mock-quote-390.png`, `handoff/ux-refs/after/q900-playwright-quote-1440.png`. |
| MCP 어댑터 + OpenAI tools JSON | 같은 도구 스키마를 MCP와 tools 배열로 내보내기. stdio와 Streamable HTTP. 연결 토큰이 필수 | 구현 확인(stdio와 Streamable HTTP, 토큰 강제) | `gateway/adapters/mcp_server.py`, `gateway/adapters/mcp_tools.py`, `gateway/adapters/openai_tools.json`. 도구 13개, `gateway/tests/test_mcp_properties.py` 11개와 `gateway/tests/test_mcp_stdio_handshake.py` 10개 통과 (기준 커밋 b2f8c56에서 측정). HTTP는 헤더 토큰이 없으면 401(`test_mcp_http_missing_token_rejected`). 로컬 `gateway/scripts/mcp_http_smoke.py` 통과 |
| 오케스트레이터 | S1용 결정적 교집합. LLM 없이 또는 픽스처만 | 구현 확인 | S1 `s1.intersection`: 합의 슬롯 `s2`, `count: 1`. `/demo/run` 경로에서 LLM을 호출하지 않음 |
| `POST /demo/run` | `{ "scenario": "S1" \| "S2" \| "S3", "seed": 42 }` → 판정 JSON + `audit_root` + `pass` + `steps_auto` + `steps_held`. 요청에 연결 토큰 없음. 고정 시나리오·모의 커넥터, 요청마다 격리 런. 본문 상한 1024바이트, 동시 실행 상한 2, 요청 타임아웃 5초 | 구현 확인 | `gateway/gateway/api.py`, `gateway/gateway/demo.py`, `gateway/docs/contract.md`, `gateway/tests/test_demo_run.py`, `gateway/tests/test_demo_isolation.py`, `gateway/tests/test_demo_run_limits.py`. 실행 결과는 0.2절 |
| 감사 해시체인 | 도구 호출·정책·승인 기록, 데모마다 루트 해시. 같은 seed면 같은 루트 | 구현 확인 | `gateway/gateway/audit.py`. S1–S3 각 10회 `audit_root` 동일(0.2절 해시) |
| 데모 재현 경로 | 고정 픽스처, `/demo/run`에서 언어 모델이 IR을 즉석 생성하지 않음 | 구현 확인 | `gateway/gateway/demo.py`, `gateway/fixtures/`. 별도 HQ 에이전트 프로세스는 이번 확인에서 기동하지 않음 |
| 게이트웨이 도구 묶음 | HQ AI에 목록의 도구만 노출. 호출 인자는 `ir_hash`·`transition_id` | 구현 확인 | 위 13개. 예전 계획 초안의 `gw.intent.vote`, `gw.message.draft`, `gw.http.call`은 이 목록에 없음. 내부 도구 이름 `gw.intent.verify`는 집행점에 있으나 MCP 목록에는 없음 |
| 서명 키 | 개인키는 저장소 밖 보관, 런타임은 공개키 검증만 | 구현 확인 | `gateway/gateway/crypto.py`의 `verify`. `gateway/tests/test_c1_properties.py`의 `test_sec_c1_p01_repo_and_runtime_have_no_private_keys_or_sign`. 경로와 값은 적지 않음 |
| 배포 전제 | 인스턴스 1개와 SQLite 파일 1개 (근거: `plan.md`, `gateway/docs/deployment.md`, 확인 명령: `rg -n "배포 전제는 인스턴스 1개와 SQLite 파일 1개다" plan.md && rg -n "SQLite 파일 하나" gateway/docs/deployment.md`). 심사용 `/demo/run`은 요청 토큰 없이 격리 런으로 동작하고, MCP·도구는 토큰이 필수 (`gateway/tests/test_demo_isolation.py`, `gateway/adapters/mcp_server.py`). 빌더 엔드포인트·형식 A/B/C와 배포 인스턴스에서 심사용 경로를 켜 두는 설정은 12/4 이후 (운영 환경에서 확인) | 전제·로컬 동작은 확인, 빌더 배포·기동 값은 배포 설정 예정 (운영 환경에서 확인) | `plan.md` 18절, `gateway/docs/deployment.md`, 0.3절. 빌더 칸은 `gateway/docs/connection-info-draft.md`가 비어 있다. [근거 필요] 빌더 제공 모델·MCP 클라이언트 확인이 필요하다. |
| 범용 흐름 (제안→승인·서명→실행) | 심사위원이 자기 MCP 클라이언트로 계획을 제안하고, 주인이 승인·서명한 뒤 게이트웨이가 실행하는 경로 (`gateway/adapters/mcp_tools.py`, `gateway/tests/live/test_live_owner_flow.py`). 제출 전에 제출본에 넣을 예정 (제출 시 외부 근거 필요) | 진행 중(제출 전 구현 예정) (제출 시 외부 근거 필요) | 구현 확인 후 기획서 본문과 이 표를 갱신한다. `[범용흐름-재작성: 구현 확인 후 작성] 메모: 절차와 대응하는 테스트 ID를 이 행의 근거 칸에 적는다.` |
| 외부 연결 방식 | 카카오 MCP 또는 모의 연결 (운영 환경에서 확인) | 12/4 빌더 가이드 확인 후 결정 (운영 환경에서 확인) | 빌더 가이드를 본 뒤에 정한다. [근거 필요] 빌더 제공 모델·MCP 클라이언트 확인이 필요하다. |

S2b는 보안 테스트용 변형이며 `/demo/run`·시나리오 표에는 없다 (`plan.md` 15절).

공식 S2는 서명된 계획 밖의 발신을 승인 요청 전에 `transition_not_in_plan`으로 거부한다(`gateway/tests/test_demo_run.py`, SEC-S16-P02). 응답의 `steps_held`는 0이다.

[범용흐름-재작성: 구현 확인 후 작성] 메모: 기획-실행 일치 서술에 범용 흐름(propose→승인·서명→실행)의 구현 근거와 테스트 ID를 추가하고, S1~S3 고정 테스트 시나리오와 구분해 적는다 (`gateway/tests/live/test_live_owner_flow.py`, `gateway/tests/test_demo_run.py`).

---

## 3. 초기 MVP의 선택 항목

| 항목 | 조건·위치 | 상태 | 근거 경로 |
| --- | --- | --- | --- |
| 로컬 devnode + 생성된 Solidity로 같은 IR을 한 번 더 실행 | 12/8 `/demo/run` 10회 동일 합격 이후, 빌더/로컬이 Node 22·JS EVM을 허용하고 결정성을 해치지 않을 때만 (`plan.md` 5.2절). 판정 JSON과 `audit_root`의 출처는 파이썬 상태기계 (`plan.md` 5.2절). EVM은 marking 대조용 (`plan.md` 5.2절) | 선택 · 미착수 (제출 시 외부 근거 필요) | `plan.md` 5.2·5.5. BlockFlow `tools/devnode`, codegen, `packages/runtime/src/local.ts`(JS EVM, `Date.now()` 사용 — 그대로 쓰면 비결정)는 참고 클론에만 존재 [근거 필요] 배포·운영 또는 설계 항목의 실제 도입 범위를 입증할 실행 기록이 필요하다. |
| BPMN 모델러/파서로 영상 보조 장면 | `/demo/run`은 사전 검증된 IR JSON만 사용 (`gateway/gateway/demo.py`) | 선택 · 미착수 (제출 시 외부 근거 필요) | `plan.md` 4.5 표. `BlockFlow-readonly/apps/modeler`는 참고만 [근거 필요] 배포·운영 또는 설계 항목의 실제 도입 범위를 입증할 실행 기록이 필요하다. |
| Playwright 격리 브라우저 풀 | S3 판정은 이 풀과 별개로 같게 유지한다 (`scripts/ci_audit_roots.py`). 풀 도입은 선택 | 선택 · 미착수 | `plan.md` 5.1 브라우저 행. 로컬 모의 견적용 `PlaywrightBrowserPort`는 위 2절에 구현이 기록되어 있다. [근거 필요] 배포·운영 또는 설계 항목의 실제 도입 범위를 입증할 실행 기록이 필요하다. |

선택 항목을 넣지 않아도 S1–S3 완성으로 본다는 것이 계획의 문장이다 (`plan.md`). 기획서·영상에 넣기 전에 이 표의 상태를 ‘구현 확인’으로 바꿀 수 있는지 다시 검사한다 (`handoff/proposal-run-check.md`). [근거 필요] 배포·운영 또는 설계 항목의 실제 도입 범위를 입증할 실행 기록이 필요하다.

---

## 4. 초기 MVP 로드맵 (`plan.md` 5.3)

기획서에는 구성의 적절성을 위해 로드맵을 한 단락으로만 쓰고, 영상과 `/demo/run`에는 넣지 않는다 (`plan.md`). [근거 필요] 배포·운영 또는 설계 항목의 실제 도입 범위를 입증할 실행 기록이 필요하다.

Kairose-LIVE는 대회 이후 실제 외부 서비스에 연결하기 위한 계획이며, 별도 비공개 저장소에서 다룬다 (운영 환경에서 확인). 제출본의 범용 흐름(계획이 제안되고 주인이 승인·서명한 뒤 게이트웨이가 실행하는 경로)과 범위를 나눈다 (`gateway/adapters/mcp_tools.py`, `gateway/tests/live/test_live_owner_flow.py`). [근거 필요] 배포·운영 또는 설계 항목의 실제 도입 범위를 입증할 실행 기록이 필요하다.

| 항목 | 상태 | 근거 [근거 필요] 배포·운영 또는 설계 항목의 실제 도입 범위를 입증할 실행 기록이 필요하다. |
| --- | --- | --- |
| 테스트넷 앵커링 (IR 해시·감사 루트만 올리는 것 포함) | 설계만 (`plan.md`) | `plan.md` 5.3·5.5. 외부 네트워크·비결정 블록해시·마감 후 수정 금지와 충돌 (`plan.md`). 「IR 해시·감사 루트만 올릴 수 있다」고만 언급 가능 (`plan.md`) [근거 필요] 배포·운영 또는 설계 항목의 실제 도입 범위를 입증할 실행 기록이 필요하다. |
| BlockFlow L1 실토큰 결제·가스 스폰서·공개 테스트넷 | 설계만 (`plan.md`) | `plan.md` 4.5·5.3. 여기 L1은 BlockFlow 체인 계층이며, 기밀 등급 `L1_TEAM`과 다른 이름이다 (`plan.md`, `gateway/docs/contract.md`). 계약에서 BlockFlow 프로파일을 `bpmn_profile`로 표기한다 (`gateway/docs/contract.md`). MVP 런타임·IR·픽스처에서는 이 필드를 생략한다. [근거 필요] 배포·운영 또는 설계 항목의 실제 도입 범위를 입증할 실행 기록이 필요하다. |
| A2A 서버·Agent Card (오케스트레이터↔게이트웨이는 내부 함수/REST로 충분) | 설계만 (`plan.md`) | `plan.md` 5.3, 아키텍처 어댑터 표 [근거 필요] 배포·운영 또는 설계 항목의 실제 도입 범위를 입증할 실행 기록이 필요하다. |
| OpenFGA / SpiceDB, L2 지인 등급, 대규모 ReBAC | 설계만 (`plan.md`) | `plan.md` 5.3, 아키텍처 이후 단계 [근거 필요] 배포·운영 또는 설계 항목의 실제 도입 범위를 입증할 실행 기록이 필요하다. |
| gVisor / Firecracker 프로덕션 샌드박스 | 설계만 (목표는 기획서에만) (`plan.md`) | `plan.md` 5.3 [근거 필요] 배포·운영 또는 설계 항목의 실제 도입 범위를 입증할 실행 기록이 필요하다. |
| HashiCorp Vault / 클라우드 KMS | 설계만 (`plan.md`) | `plan.md` 5.3, 아키텍처 MVP 스택「이후 확장」 [근거 필요] 배포·운영 또는 설계 항목의 실제 도입 범위를 입증할 실행 기록이 필요하다. |
| 실제 PG·메일·메신저·캘린더 커넥터 | 설계만 (공모전 데모는 모의) (`plan.md`) | `plan.md` 5.3·5.4 [근거 필요] 배포·운영 또는 설계 항목의 실제 도입 범위를 입증할 실행 기록이 필요하다. |
| WebAuthn 전면 적용, 모바일 푸시, 상시 규칙 편집기 완전체 | 설계만 (`plan.md`) | `plan.md` 5.3. 심사 경로는 픽스처 승인 (`plan.md`) [근거 필요] 배포·운영 또는 설계 항목의 실제 도입 범위를 입증할 실행 기록이 필요하다. |
| TEE, MPC, 차등 프라이버시, Trillian | 설계만 (`plan.md`) | `plan.md` 3절·5.3 [근거 필요] 배포·운영 또는 설계 항목의 실제 도입 범위를 입증할 실행 기록이 필요하다. |
| 다중 인스턴스, WAF, 언어별 SDK | 설계만 (`plan.md`) | `plan.md` 5.3 [근거 필요] 배포·운영 또는 설계 항목의 실제 도입 범위를 입증할 실행 기록이 필요하다. |
| 브라우저 에이전트 드라이버 완전 교체 | 설계만 (`plan.md`) | `plan.md` 5.3 [근거 필요] 배포·운영 또는 설계 항목의 실제 도입 범위를 입증할 실행 기록이 필요하다. |
| AgentDojo 자체 스위트 전체 | 설계만 (`plan.md`) | `plan.md` 5.3 [근거 필요] 배포·운영 또는 설계 항목의 실제 도입 범위를 입증할 실행 기록이 필요하다. |
| Baton 라이브러리 통합, 심사위원이 모델러에서 새 BPMN을 그려 배포하는 경로 | 설계만 (`plan.md`) | `plan.md` 5.3·4.5 [근거 필요] 배포·운영 또는 설계 항목의 실제 도입 범위를 입증할 실행 기록이 필요하다. |
| Kairose-LIVE(비공개 저장소) | 설계만 / 대회 이후 계획 (운영 환경에서 확인) | 대회 이후 실제 외부 서비스 연결용 (운영 환경에서 확인). 제출본의 범용 흐름과 범위를 나누며, 구현된 기능처럼 쓰지 않는다 (운영 환경에서 확인) [근거 필요] 배포·운영 또는 설계 항목의 실제 도입 범위를 입증할 실행 기록이 필요하다. |

VAPE 참고 클론에는 Hyperledger Besu·`RootRegistry.sol`·Java `DisposableSigner`가 있다(`vape-demo-readonly/vape/ledger/`) (운영 환경에서 확인). 이는 기존 데모의 로컬 신뢰 경계이며, 계획은 공모전 MVP에 넣지 않는다고 명시한다(`plan.md` 4.3). 기획서에 ‘블록체인 감사·Solidity 앵커를 구현했다’고 쓰지 않는다 (`plan.md`). [근거 필요] 참고 저장소의 원본, 라이선스 또는 실제 코드 이식 범위를 확인해야 한다.

---

## 4.1 제출 미디어

제출 저장소 기준 커밋 `65ce07586b97cb096ca89698e30f8424e6c5ee31`에서 확인한 경로다.

- 인트로 영상: `media/intro/intro.mp4`
- 인트로 대본: `media/intro/script.md`
- IR 덱: `media/ir/kairose-ir-deck.pptx`

`qa/preview/approval.png`는 로컬 `qa/preview/approval.png`에 있고, 이 기준 커밋에는 없다 (기록 시점 값, 2026-12-01). [근거 필요] 과거 실행 환경·시각·건수는 당시 실행 기록을 확인해야 한다.

---

## 5. 부록 초안 — 외부 코드·라이선스 (참고만)

세 저장소 모두 2026-12-01에 읽기 전용으로 클론했고, 출품 배포본으로 쓰지 않는다 (기록 시점 값, 2026-12-01). 라이선스 원문을 여기에 전부 붙여 넣지는 않았다(제출 증빙 PDF에서 전문 또는 SPDX와 고지 문구를 첨부) (제출 시 외부 근거 필요). [근거 필요] 참고 저장소의 원본, 라이선스 또는 실제 코드 이식 범위를 확인해야 한다.

| 이름 | 출처·커밋 (클론 시점) | 라이선스 | 이번 출품에서의 위치 |
| --- | --- | --- | --- |
| BlockFlow | https://github.com/Kairose-master/BlockFlow , `main` `a43efa3788115a16e12f0ebea22416ed61de053d` (커밋 시각 2026-09-19 19:19:20 UTC = 2026-09-20 04:19 KST). 클론: `BlockFlow-readonly/`. 루트 `LICENSE` 및 루트 `package.json` license 필드: MIT, Copyright (c) 2026 BlockFlow contributors | MIT | 참고. 이번 확인에서 동작한 것은 파이썬 IR 검증과 marking 상태기계다. JS codegen·devnode를 이 환경에서 실행하지는 않는다. Solidity codegen·devnode·테스트넷은 선택/설계만 (근거: `plan.md`, 확인 명령: `rg -n "Solidity/로컬 devnode는 선택, 테스트넷 앵커링은 설계만" plan.md`) [근거 필요] 참고 저장소의 원본, 라이선스 또는 실제 코드 이식 범위를 확인해야 한다. |
| Baton | https://github.com/adrianpuiu/Baton , `main` `d39de8282cd6262003538cd7d23b15ef394507c6` (커밋 시각 2026-10-28 04:04:45 +0200 = 2026-10-28 11:04 KST). 클론: `Baton-readonly/`. `LICENSE`: MIT, Copyright (c) 2026 Adrian Puiu | MIT | 참고만. 의존하지 않음. soundness 용어·반례 설계만 참고. IR 형식은 `bf-ir`와 별개다 (`plan.md` 4.5, 근거: `plan.md`, 확인 명령: `rg -n "의존하지 말고 참고만" plan.md && rg -n "IR 형식도" plan.md`) [근거 필요] 참고 저장소의 원본, 라이선스 또는 실제 코드 이식 범위를 확인해야 한다. |
| VAPE (vape-demo) | https://github.com/Kairose-master/vape-demo , 브랜치 `unified-console` `fbb933785eb8b03ea4632c1755715a2195379817` (2026-11-25 21:14:15 KST). 클론: `vape-demo-readonly/` | 참가자 본인 저작 코드(저장소 소유자 Kairose-master). 개발총괄 회신에 따라 라이선스 문제는 없는 것으로 처리한다. | 아이디어와 패턴만 참고. 공모전 런타임에 이 클론을 통째로 배포하지 않는다. 정책 evaluate/execute 분리, 모의 destination, 해시체인 패턴 등을 참고할 수 있다. 출품 코드·기획서에는 아키텍처 명칭만 쓴다(`plan.md` 4.1·13·15절). VAPE 등급이 필요하면 `gateway/adapters/vape.py`에서만 매핑한다. Besu/Solidity 앵커·macOS 콘솔은 재사용하지 않는다 (근거: `plan.md`, 확인 명령: `rg -n "Hyperledger Besu / Solidity 앵커" plan.md && rg -n "macOS 네이티브 콘솔" plan.md && rg -n "재사용하지 않거나 공모전 MVP에 넣지 않는 것" plan.md`) [근거 필요] 참고 저장소의 원본, 라이선스 또는 실제 코드 이식 범위를 확인해야 한다. |
| cedarpy (로컬 평가) | 출품 소스 `.venv`에 설치된 `cedarpy` 4.12.2 (기록 시점 값, 2026-12-01). `gateway/tests/test_cedar_properties.py`·`gateway/scripts/eval_cedar.py`가 사용 | Apache License 2.0 (기록 시점 값, 2026-12-01). 근거: `.venv/lib/python3.13/site-packages/cedarpy-4.12.2.dist-info/licenses/LICENSE` | Cedar 정책 평가. 제출 증빙에 SPDX와 고지를 첨부할 것 [근거 필요] 참고 저장소의 원본, 라이선스 또는 실제 코드 이식 범위를 확인해야 한다. |

모델·API:

| 구분 | 계획 | 상태 | 비고 |
| --- | --- | --- | --- |
| `/demo/run` 경로의 LLM | 호출하지 않음. 픽스처·결정적 코드 | 구현 확인(호출 없음) | 재현성. 이번 `/demo/run` 실행은 로컬 픽스처만 사용 |
| 연결 시연용 MCP 클라이언트·모델 | 외부 연결(카카오 MCP 또는 모의 연결) (운영 환경에서 확인) | 12/4 빌더 가이드 확인 후 결정 (운영 환경에서 확인) | [근거 필요] 빌더 제공 모델·MCP 클라이언트 확인이 필요하다. [근거 필요] 배포·운영 또는 설계 항목의 실제 도입 범위를 입증할 실행 기록이 필요하다. |
| Cedar 정책 언어 | MVP에서 사용 | 구현 확인 | 정책 파일 `gateway/policies/`, 테스트 15개 통과(2026-12-01 23:00 기준). 패키지 라이선스는 위 표 |
| Postgres / pgvector | 메모리 백엔드 후보 (`plan.md`) | 미도입 (`gateway/gateway/memory_sqlite.py`, `gateway/docs/deployment.md`, 근거: `gateway/gateway/memory_sqlite.py`, `gateway/docs/deployment.md`, 확인 명령: `rg -n "sqlite" gateway/gateway/memory_sqlite.py`) | 도입 시 라이선스·이용 조건 추가 [근거 필요] 배포·운영 또는 설계 항목의 실제 도입 범위를 입증할 실행 기록이 필요하다. |
| SQLite | 메모리 백엔드와 승인·멱등 지속 저장. 표준 라이브러리 `sqlite3` | 구현 확인 | `gateway/gateway/memory_sqlite.py`, `gateway/gateway/persist.py`, `gateway/tests/test_memory_sqlite_properties.py`, `gateway/tests/test_h5_properties.py`. 배포 전제는 `gateway/docs/deployment.md` |
| 실제 외부 PG·메일·캘린더 API | 공모전 데모에서 사용하지 않음 (근거: `gateway/gateway/connectors.py`, `gateway/gateway/demo.py`, `plan.md`, 확인 명령: `rg -n "class MockPaymentEndpoint" gateway/gateway/connectors.py && rg -n '"connector": "mock"' gateway/gateway/demo.py`) | 설계만 (근거: `plan.md`, 확인 명령: `rg -n "실제 PG·메일·메신저·캘린더 커넥터" plan.md`) | 부록 C [근거 필요] 배포·운영 또는 설계 항목의 실제 도입 범위를 입증할 실행 기록이 필요하다. |

---

## 6. 부록 초안 — 기존 설계와 이번 구현의 구분

`gateway/tests/live/test_live_review.py`(LIVE-P30)는 `gw.plan.propose`가 머신을 설치하지 않고 미서명 적재를 거부하는지 검증한다 (근거: `gateway/tests/live/test_live_review.py`, 확인 명령: `rg -n "def test_live_p30_propose_installs_no_machine" gateway/tests/live/test_live_review.py`). [근거 필요] 최종 제출본에 포함할 비서 연결 범위를 확인해야 한다.

| 구분 | 내용 | 증빙 |
| --- | --- | --- |
| 기존 (참고) | VAPE 데모: 정책 계약, 감사 HMAC 데모, 모의 destination, (비대상) Besu/Solidity 앵커, macOS 콘솔 (운영 환경에서 확인) | `vape-demo-readonly/`, `plan.md` 4.2–4.3 (운영 환경에서 확인) [근거 필요] 참고 저장소의 원본, 라이선스 또는 실제 코드 이식 범위를 확인해야 한다. |
| 기존 (참고) | BlockFlow: BPMN→`bf-ir/0.1`→검증→(선택) Solidity (운영 환경에서 확인). 이미 존재하는 사용자 소유 프로젝트 (운영 환경에서 확인) | `BlockFlow-readonly/`, 커밋 `a43efa3` (운영 환경에서 확인) [근거 필요] 참고 저장소의 원본, 라이선스 또는 실제 코드 이식 범위를 확인해야 한다. |
| 기존 (참고만) | Baton: 별도 IR/Petri 검사 CLI (운영 환경에서 확인). 타인 저작물 (운영 환경에서 확인) | `Baton-readonly/`, 커밋 `d39de82` (운영 환경에서 확인) [근거 필요] 참고 저장소의 원본, 라이선스 또는 실제 코드 이식 범위를 확인해야 한다. |
| 기존 설계 문서 | 개정 아키텍처 Page, CS 리서치·오케스트레이션 리서치 Page (`plan.md`) | `plan.md` 3절 [근거 필요] 참고 저장소의 원본, 라이선스 또는 실제 코드 이식 범위를 확인해야 한다. |
| 이번 출품의 신규 구현 (구현 확인) | 레이블·taint 엔진, 파이썬 상태기계, 데이터 봉투, T0/T1/T2, 픽스처 오너 승인, 인메모리 메모리 격리·철회, 모의 커넥터, stdio MCP 어댑터와 OpenAI tools JSON, `/demo/run`, 감사 `audit_root`, SQLite 메모리·승인·멱등 저장, 공개키 검증만 하는 런타임, stdio와 Streamable HTTP MCP, Chromium을 쓰는 로컬 모의 견적용 선택 포트, `DEMO_MODE=1`의 S3 승인 대기 미리보기 | 소스 `gateway/`. 근거는 0–2절 |
| 제출 환경 | 빌더 배포와 외부 연결은 운영 설정 항목이다. | [근거 필요] 외부 MCP 연결과 배포 환경을 확정하려면 빌더 가이드의 모델, 클라이언트, 엔드포인트, DB·컨테이너 조건을 확인해야 한다. |

기존 작품을 개선해 출품하는 경우에 해당하는지는, 참고 코드를 실제로 얼마나 이식하는지에 따라 제출 전에 다시 판단한다 (제출 시 외부 근거 필요). 지금은 기존 저장소를 통째로 출품하지 않는다 (`gateway/docs/deployment.md`). [근거 필요] 최종 제출 시 기존/개선 구분 문장 — 이식 범위가 확정된 뒤 확인이 필요하다 (제출 시 외부 근거 필요). [근거 필요] 참고 저장소의 원본, 라이선스 또는 실제 코드 이식 범위를 확인해야 한다.

용어는 아키텍처 명칭을 쓰며, 정식 식별자와 짧은 이름을 같이 쓸 수 있다(`plan.md` 15절). VAPE 콘솔 등급 이름은 본문에 쓰지 않는다 (`plan.md`). [근거 필요] 문서의 상태 분류 또는 제출 방침은 최종 제출 범위에서 확인해야 한다.

| 이름 | VAPE 콘솔(기존 문서, 참고용 매핑만) | 이번 출품(아키텍처, 본문에 이 열만 사용) |
| --- | --- | --- |
| L1 / `L1_TEAM` | Secret (가장 높음) | L1, 팀 공용 (가장 낮음) |
| L2 / `L2_ACQUAINTANCE` | Confidential | L2, 지인 (MVP에서 생략). 정식 식별자의 정본은 `gateway/docs/contract.md` |
| L3 / `L3_PRIVATE` | General (가장 낮음) | L3, 개인 기밀 (가장 높음) |

고정한 명칭: 계획 도구는 `gw.plan.propose`, 호출 인자는 `ir_hash`·`transition_id`, S1 하향 쓰기 판정은 `held_pending_declassification`, 감사는 `seq` 논리 시계와 `audit_root`. BlockFlow 프로파일 이름은 `bpmn_profile`이다.

---

## 7. 구현 한계

- 키 분실 복구, 가입, 초대, 외부 행동과 분리 메모리의 출입구 통합(C1)은 미구현이다 (`docs/proposal-evidence-gaps.md`, 근거: `docs/proposal-evidence-gaps.md`, `gateway/adapters/mcp_tools.py`, `mesh/mcp_adapter.py`, 확인 명령: `test -f docs/proposal-evidence-gaps.md && test -f gateway/adapters/mcp_tools.py && test -f mesh/mcp_adapter.py`). 클라우드 비서가 자체 도구로 직접 호출하는 경로는 이 데모의 통제 범위 밖이다 (`gateway/adapters/mcp_tools.py`, `mesh/mcp_adapter.py`). [근거 필요] 현 기준의 시험으로 외부 운영 또는 주장의 전체 범위를 확인하지 못했다.
- 실제 카카오 채널과 메인넷은 미연결이다. 공식 S3의 결제·발신과 M8 발신은 모의 실행이다. x402는 Base Sepolia 명칭과 `mock:test`만 허용하고 외부 판매 서버 및 퍼실리테이터 URL을 거부한다. B3에서 확인한 x402 흐름은 모의 정산이다. [q482](../handoff/q482-report.md), [q492](../handoff/q492-report.md)
- 실비서 응답은 실행마다 달라질 수 있다 (운영 환경에서 확인). Claude Code와 Codex의 격리 설정 등록과 MCP SDK 호출을 각각 확인했다 (기록 시점 값, 2026-12-03). 두 실비서를 거친 전체 촬영 흐름은 해당 보고서의 검증 범위 밖이다 (기록 시점 값, 2026-12-03). [q471](../handoff/q471-report.md), [q474](../handoff/q474-report.md) [근거 필요] 현 기준의 시험으로 외부 운영 또는 주장의 전체 범위를 확인하지 못했다.
- M3의 슬롯별 주인 검사는 시나리오의 성사 계산에 적용된다. 노드의 승인 검사는 제안에 기록된 주인의 서명을 확인한다. M3의 성사 여부는 런 결과에 기록한다 (근거: `handoff/q489-report.md`, `mesh/tests/test_scenario_m3.py`, 확인 명령: `test -f handoff/q489-report.md && test -f mesh/tests/test_scenario_m3.py`). 지도 회의 띠는 M1의 응답 키를 사용한다 (`handoff/q489-report.md`). M5는 개인 항목 `text`의 첫 낱말을 상태 코드로 해석한다. 규칙 호출 하나는 슬롯 하나의 긍정·부정 문구를 고른다. [q489](../handoff/q489-report.md), [q490](../handoff/q490-report.md) [근거 필요] 현 기준의 시험으로 외부 운영 또는 주장의 전체 범위를 확인하지 못했다.
- M4의 철회는 공용 커밋으로 시연하며 전용 게이트웨이 철회 경로는 없다 (`mesh/scenarios/a4_protect.py`, `handoff/q476-report.md`, 근거: `mesh/scenarios/a4_protect.py`, `handoff/q476-report.md`, 확인 명령: `test -f mesh/scenarios/a4_protect.py && test -f handoff/q476-report.md`). M4와 M5의 지도 픽스처는 철회 전 게시를 보존한다 (`handoff/q476-report.md`, `handoff/q490-report.md`). 철회 후 조회 상태는 런의 공용 읽기 결과로 확인한다 (`mesh/scenarios/a4_protect.py`, `mesh/scenarios/b1_handoff.py`, 근거: `mesh/scenarios/a4_protect.py`, `mesh/scenarios/b1_handoff.py`, `handoff/q476-report.md`, `mesh/tests/test_scenario_m4.py`, 확인 명령: `test -f mesh/scenarios/a4_protect.py && test -f mesh/scenarios/b1_handoff.py && test -f handoff/q476-report.md && test -f mesh/tests/test_scenario_m4.py`). M4·M6·M8 보고서에는 지도에서 일부 판정 사유를 일반 안내로 표시한 사례가 있다 (`handoff/q490-report.md`, `handoff/q479-report.md`, `handoff/q492-report.md`). [q476](../handoff/q476-report.md), [q479](../handoff/q479-report.md), [q490](../handoff/q490-report.md), [q492](../handoff/q492-report.md) [근거 필요] 현 기준의 시험으로 외부 운영 또는 주장의 전체 범위를 확인하지 못했다.
- M6에서 공용 수락·거절 문구를 조합하면 개인 가격 하한의 범위를 좁힐 수 있다 (`mesh/rules/deal_offer.py`, 근거: `mesh/rules/deal_offer.py`, 확인 명령: `rg -n "def test_live_p213_closed_offer_table_quota_and_proposal_hash" mesh/tests/test_scenario_m6.py`). 같은 개인 저장 디렉터리에서는 슬롯 판정 기록이 재기동 뒤에도 유지된다. M7의 방문 가능 요일 공개는 건강 정보를 간접적으로 드러낼 수 있다 (`mesh/rules/care_status.py`, 근거: `mesh/rules/care_status.py`, 확인 명령: `rg -n "def test_live_p250_p254_closed_table_and_judge" mesh/tests/test_scenario_m7.py`). [q479](../handoff/q479-report.md), [q494](../handoff/q494-report.md), [q491](../handoff/q491-report.md) [근거 필요] 현 기준의 시험으로 외부 운영 또는 주장의 전체 범위를 확인하지 못했다.
- M8의 방 허용 목록과 본문 일치 검사는 발신 전에 시나리오 스크립트가 수행한다. 성공 경로는 모의 메신저를 사용하며, 취소 문구는 이 런에서 게시하지 않는다. [q492](../handoff/q492-report.md)
- 공식 시나리오의 모의 커넥터 검증 범위는 판정, 승인, 멱등 재전송이다 (`gateway/tests/test_demo_run.py`). 실제 결제 장애, 수신 거부, OAuth 만료, 캘린더 권한은 검증 범위 밖이다 (근거: `gateway/tests/test_demo_run.py`, 확인 명령: `rg -n "def test_sec_s16_p02_official_scenarios_pass" gateway/tests/test_demo_run.py`, `rg -n "def test_ten_runs_identical" gateway/tests/test_demo_run.py`). [근거 필요] 현 기준의 시험으로 외부 운영 또는 주장의 전체 범위를 확인하지 못했다.

## 8. `qa/video-storyboard.md`와 시나리오 표 대조

대조 기준: 기획서 시나리오 표의 id S1/S2/S3와 `steps_auto`/`steps_held`, 주요 사유 코드 (`qa/video-storyboard.md`, `proposal/03_scenario_matrix.md`). 스토리보드 파일은 이 작업에서 수정하지 않았다 (기록 시점 값, 2026-12-04). [근거 필요] 과거 실행 환경·시각·건수는 당시 실행 기록을 확인해야 한다.

| 항목 | 스토리보드 | 이번 `/demo/run` · 기획서 표 | 결과 |
| --- | --- | --- | --- |
| 시나리오 id | S1, S2, S3만. S2b는 영상에 넣지 않음 | 동일 | 일치 |
| S1 `steps_*` | C11·체크리스트: `7` / `1`. `held_pending_declassification` | `7` / `1`. 같은 사유 코드 | 일치 |
| S2 `steps_*` | C16·체크리스트: `2` / `0`. 오염은 승인 없이 자동 차단, `transition_not_in_plan` | `2` / `0`. 같은 사유 코드 | 일치 |
| S3 `steps_*` | C22·체크리스트: `1` / `2`. `no_direct_browser`, `idempotent_replay`, 금액 30000 KRW | `1` / `2`. 거부 예시는 목록 밖 `browser.open`/`no_direct_browser`. 같은 사유 코드·금액 | 일치 |
| `audit_root` 헥스 | C01·C11·C16·C22는 아직 `sha256:<계약 대기>`. 스토리보드 결정 3항: 10회 재현 통과 뒤에 해시를 받기로 함 | 이번 확인에서 시나리오별 해시가 나왔고 10회 동일(0.2절) | 단계 수와 판정은 일치. 스토리보드 화면 문구의 해시는 아직 자리표시자 |

스토리보드 C05와 결정 4항은 공식 도구 13개를 보여 준다. 목록은 `gw.calendar.read`, `gw.browser.act`, `gw.memory.quarantine`, `gw.memory.revoke`를 포함한다. 공식 도구 목록은 [q518 실행 근거](../handoff/proposal-run-check.md#q518-실행-근거)에서 대조했다.

---

## 9. 주의 항목

1. ‘구현 확인’은 0.1절의 이번 실행 근거가 있는 항목에만 붙인다. 개발총괄 수치와 다르면 이번 확인값을 적고 불일치로 남긴다 (`handoff/proposal-run-check.md`). [근거 필요] 문서의 상태 분류 또는 제출 방침은 최종 제출 범위에서 확인해야 한다.
2. 참고 클론은 출품 기능 목록에서 뺀다 (`plan.md`). VAPE는 참가자 본인 저작 코드이며 아이디어와 패턴만 참고한다 (운영 환경에서 확인). BlockFlow의 codegen/devnode, Baton의 CLI, VAPE 클론의 Besu/`RootRegistry.sol`은 기존 데모·참고 코드다 (운영 환경에서 확인). [근거 필요] 참고 저장소의 원본, 라이선스 또는 실제 코드 이식 범위를 확인해야 한다.
3. 테스트넷·실체인 앵커는 설계만이다 (`plan.md`). 선택인 로컬 EVM도 판정 출처로 쓰지 않는다 (`plan.md`). [근거 필요] 배포·운영 또는 설계 항목의 실제 도입 범위를 입증할 실행 기록이 필요하다.
4. 용어는 아키텍처 명칭과 `plan.md` 15절을 따른다. 도구 이름은 `gw.plan.propose`이다. BlockFlow 프로파일 이름은 `bpmn_profile`이다.
5. 목차는 잠정 구조다 (제출 시 외부 근거 필요). [근거 필요] 공식 양식과 제출 안내는 로그인 후 공지 탭에서 확인해야 한다 (제출 시 외부 근거 필요).
6. [근거 필요] 외부 MCP 연결과 배포 환경을 확정하려면 빌더 가이드의 모델, 클라이언트, 엔드포인트, DB·컨테이너 조건을 확인해야 한다 (운영 환경에서 확인).
7. `plan.md` 1.3에 시상 안내의 표기 차이가 기록되어 있다 (`plan.md`). [근거 필요] 제출본에 쓸 시상 문구는 공모전 소개와 공식 규칙 원문을 대조해야 한다.
8. `/demo/run` 문구의 정본은 `gateway/docs/contract.md`다. 이번 실행의 단계 이름·사유 코드·`steps_*`는 그 계약과 맞았다.
9. [근거 필요] 최종 제출본의 기존 작업과 개선 작업을 설명하려면 실제 코드 이식 범위와 제출 기준이 확정되어야 한다 (제출 시 외부 근거 필요).

국내 비서 AI 동시 이용, 도구 오남용·유출, 승인 피로에 필요한 자료는 [문제 정의의 근거 목록](01_problem.md#6-출처와-근거-필요-목록)에 기록한다 (`proposal/01_problem.md`).
