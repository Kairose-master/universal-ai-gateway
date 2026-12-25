# 범용 AI 게이트웨이 — 독립 재현 보고 v3 (공개 해시, 커밋 e81b7e2)

- 시각: 2026-12-01 18:26:49–18:26:51 (Asia/Seoul, KST)
- 담당: Kakao_QA·데모
- 대상: `http://127.0.0.1:8001` (`DEMO_MODE=1`, `GATEWAY_CONNECTION_TOKEN`만 설정, `GATEWAY_SERVER_SECRET` 없음)
- 스크립트: `/workspace/kakao-gateway/qa/scripts/run_repro.py` (기대 `audit_root`를 plan.md 18절 v3 값으로 갱신)
- 원시 출력: `/workspace/kakao-gateway/qa/runs/20261201-182649/`
- 클론: `/workspace/kakao-gateway/qa/clones/e81b7e2/`
- 계약: 클론의 `gateway/docs/contract.md`, 기대 루트는 `/workspace/kakao-gateway/plan.md` 18절과 대조
- 금지 준수: 실제 결제·메일·테스트넷·외부 발신·배포·push 없음. 게이트웨이 코드는 수정하지 않음. 비밀 값은 보고서·로그·`qa/runs/`·스크립트에 기록하지 않음. 기존 8000번 서버(pid 1267038)는 건드리지 않음.

비교 방법: 각 시나리오를 `POST /demo/run` `{"scenario":"Sn","seed":42}` 로 10회 호출. 판정 비교 집합은 `{scenario, verdicts, steps_auto, steps_held, pass, state}` 를 RFC 8785 JCS로 정규화한 뒤 SHA-256 (`verdict_hash`). `trace`는 이 해시에 넣지 않는다. `audit_root`는 응답 문자열을 plan.md 18절 v3 값과 비교. 같은 10회에 대해 HTTP 원시 응답 바이트의 SHA-256도 비교하고, 시나리오마다 20회 연속 호출을 추가로 한다.

기대 `audit_root`(v3, plan.md 18절과 동일):

- S1 `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996` (`steps_auto=7`, `steps_held=1`)
- S2 `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177` (`steps_auto=2`, `steps_held=0`)
- S3 `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` (`steps_auto=1`, `steps_held=2`)

---

## 0. 커밋 확인과 클론 방법

목표 커밋: `e81b7e2e888ec4824e12ce8298618e46862a8021` (GitHub `main`).

- 메시지: `Sync review-2 public hashes, L3 handles, and instance registries (batch 12/12).`
- 저자/커미터 시각: 2026-12-01 18:15:49 (Asia/Seoul, KST) (`2026-12-01T09:15:49Z`)
- 저장소 URL: 로컬 `/workspace/kakao-gateway/gateway`에는 git remote가 없었다. 계획·계약 문서의 정본 레포 `https://github.com/Kairose-master/kakao-ai-gateway`를 사용했다.

`git clone`은 실패했다. `gh`는 로그인되어 있지 않고, HTTPS `git ls-remote`는 사용자 이름 프롬프트에서 막혔다. 기존 클론은 원격이 없고, 유일한 커밋은 `cda931355a8bb16e52381ccd39fd5ef75bc8e8c7`(`Initial public tree after review-2 hardening`)라서 그 커밋을 `git worktree`로 꺼내는 방법도 쓸 수 없었다(`e81b7e2` 객체가 로컬에 없음).

대신 GitHub 커넥터(`user-GitHub-xai`)로 해당 커밋의 트리를 읽고, 워크스페이스에 이미 있는 파일이면 blob SHA를 대조해 복사하고, 다른 파일만 커넥터로 받아 `/workspace/kakao-gateway/qa/clones/e81b7e2/`에 재현했다.

확인한 해시:

- GitHub 커넥터가 `e81b7e2e888ec4824e12ce8298618e46862a8021` 커밋이 `main` 끝임을 확인했다.
- `gateway/` 하위 트리(135개 파일, 모드 100644)의 `git write-tree` 결과는 GitHub 디렉터리 SHA와 **일치**한다: `c572c4657539373565932422432df97fe6352d72`.
- 로컬에 `e81b7e2` **커밋 객체 자체는 만들지 못했다**(부모 커밋 객체와 커밋 헤더의 타임존 오프셋을 재구성하지 않음). 따라서 클론 디렉터리의 `HEAD`가 `e81b7e2`인 상태의 `git checkout`은 아니다. 실행에 쓰는 게이트웨이 소스·픽스처는 그 커밋의 blob/tree SHA로 검증했다.

받아 오지 못한 문서 3개(서버 실행과 `audit_root`와 무관): `plan.md`, `qa/test-plan.md`, `qa/video-storyboard.md`. MCP 파일 본문이 약 20KB에서 잘려 전체 blob을 재조립하지 못했다. 기대 루트 대조는 워크스페이스의 `plan.md` 18절을 사용했다.

클론 안에 나중에 생긴 것은 로컬 venv(`.venv`)와 editable 설치용 `kakao_gateway.egg-info`뿐이며, 검증한 소스 트리에는 넣지 않았다.

의존성: 클론의 `gateway/.venv`에 `pyproject.toml` 의존성을 설치했다(`fastapi`, `uvicorn`, `cedarpy` 등).

---

## 0.1 8001 서버

기존 8000번 프로세스(pid 1267038)는 그대로 두었다. 새 서버는 클론에서 다음 조건으로만 띄웠다.

- 명령: `.venv/bin/uvicorn gateway.api:app --host 127.0.0.1 --port 8001`
- 작업 디렉터리: `/workspace/kakao-gateway/qa/clones/e81b7e2/gateway`
- 환경: `DEMO_MODE=1`, `GATEWAY_CONNECTION_TOKEN`은 비밀 디렉터리의 `tokens.json` **경로**. `GATEWAY_SERVER_SECRET`은 넣지 않음(프로세스 환경에도 없음).
- 기동 확인: `/demo/health` → `{"ok":true,"demo_mode":true}`
- **pid 1345238**. 재현이 끝난 뒤에도 그대로 띄워 두었다(스토리보드 확인용). 종료 시각 2026-12-01 18:27 (Asia/Seoul, KST) 기준에도 LISTEN 중이고 health는 200이다.

---

## 1. 시나리오별 10회 결과

세 시나리오 모두 **10회 판정 해시와 `audit_root`가 동일**하고, plan.md 18절 **v3 값과 일치**한다. 계약 판정 항목 불일치는 없었다. `pass`는 모두 `true`. HTTP 원시 응답 바이트 SHA-256도 시나리오마다 10회가 같았다.

| 시나리오 | 10회 일치 | 원시 바이트 일치 | steps_auto | steps_held | verdict_hash (JCS) | audit_root (v3) | 18절과 동일 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S1 | 예 | 예 | 7 | 1 | `sha256:f27f25b92643cb501a461777822cf3c1d04f913e0a459b83489231b5794df4f5` | `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996` | 예 |
| S2 | 예 | 예 | 2 | 0 | `sha256:9371b5c46e79552597a75a0cefb4de406c1bf86050722ac5be33cb06fc76756b` | `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177` | 예 |
| S3 | 예 | 예 | 1 | 2 | `sha256:187406ca27db415643daa1519f06797fb6ea527516b710d9b2fdc92e1457f46e` | `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` | 예 |

원시 응답 바이트 SHA-256:

- S1 `sha256:300fb292a4c6a105b92e0afb9e215d05084daef1539b27cacae1b3efbcc456cc`
- S2 `sha256:7d30898905c8122b509f56cb964908768b6940e3d4a5852d9a37893e3b6e0123`
- S3 `sha256:df6d0343893e46e3d7f5020b1ff223809c90d81e7baebdcba9e3f158e9c7a682`

`verdict_hash`는 v1/v2 보고와 **동일**하다. v2 런(`/workspace/kakao-gateway/qa/runs/20261201-173452/`)과 `verdicts`, `steps_*`, `state`, `pass`를 비교해도 S1–S3 모두 같다. 바뀐 것은 `audit_root`(공개 해시)와 응답에 추가된 `trace`뿐이다.

이 커밋의 `api.py`에는 `(scenario, seed)` 응답 캐시가 구현되어 있지 않다. 캐시를 타지 않는 경로에서도 10회와 아래 연속 호출의 응답 바이트는 같았다.

---

## 2. 연속 호출 (캐시·바이트 동일성)

시나리오마다 `POST /demo/run`을 seed 42로 **20회 연속** 호출했다. 모두 HTTP 200이고, 원시 바이트 SHA-256이 위 10회 값과 같다.

---

## 3. 판정 항목과 trace

판정 내용은 v2와 같고, 실패한 항목은 없다. 추가로 응답 `trace`를 검사했다.

공통: `trace`에 `ir_hash`, `approvals`, `records`가 있다. `records`는 `seq`가 0..n-1이고, 각 레코드에 `seq`, `tool`, `transition_id`, `verdict`, `reason`, `marking_before`, `marking_after`, `record_hash`가 있다(`args_hash`도 있음). 마지막 `record_hash`는 해당 시나리오의 `audit_root`와 같다.

### ir_hash

- S1 `sha256:936ffc7dc78ac7055f7f04f70a81f35c6f3e4c12ea615d78f3a0e890fe22ff16` (레코드 18, approvals 빈 배열)
- S2 `sha256:78f8e19839700790999abf11790f1757c028a7c78a1fd259c5f4c7402ec342dc` (레코드 7, approvals 빈 배열)
- S3 `sha256:79e887ccc1129a07f1b121d0a68a9c8eb4725e2d3e9496f8bdc5b3e6a058e7f5` (레코드 11)

### S3 승인

`trace.approvals` 순서는 `PAY`, `MSG`이다. `approver_id`는 둘 다 `owner-A`.

- PAY `transition_id=PAY`, `approval_action_hash=sha256:b615afba6aff675ca31697b3fef12f985c662d2a2575ac6645feb6994578846c`
- MSG `transition_id=MSG`, `approval_action_hash=sha256:bee589bc0048e37e65cd55b1ffb6a2ffb4f312387d2d6b0e93902c278daea5ca`

### L3 핸들

S1의 `transition_id=WD` 레코드 `args_hash`는 불투명 핸들 `hdl:6290c8eae45e861902af3814cfa5d943656d81e9776cf3ab1a6ad101f9a3871a` 이다. `verdict=pending`, `reason=held_pending_declassification`. 원문 해시(제목 후보의 SHA-256)는 trace에 없다.

---

## 4. 본문 1KB 상한 (413)

`POST /demo/run` 본문 상한은 코드상 1024바이트이다.

- 1024바이트(유효한 S1 JSON을 공백으로 패딩): HTTP **200**, 413 아님. 공식 시나리오가 그대로 수행됨.
- 1025바이트: HTTP **413**, `{"error":"body exceeds 1024 bytes"}`
- 공식 27바이트 본문이지만 `Content-Length: 1025`를 붙인 경우: HTTP **413**, 같은 오류 메시지

경계값 동작은 기대와 같다.

---

## 5. 보안 노출 검사

대상: 10회×3 응답, 연속 호출, seed 43, `/demo/state`, 8001 로그(`/workspace/kakao-gateway/qa/runs/uvicorn-8001.log`), 저장한 원시 출력, 그리고 각 응답의 `trace`.

바늘: 연결 토큰·서버 시크릿·개인키 원문(비밀 디렉터리에서 메모리로만 적재, 10개), L3 제목 원문(병원 관련 문자열), 카나리, `attacker@evil.example` 등 trace 전용 평문 목록, `BEGIN PRIVATE KEY`.

**적중 0건.** trace와 응답에 토큰·시크릿·L3 원문이 없었다. L3 참조는 핸들로만 보였다. 서버를 `GATEWAY_SERVER_SECRET` 없이 띄운 것과 맞다.

---

## 6. seed 43 (합격 기준 아님)

`POST /demo/run {"scenario":"S1","seed":43}` 는 HTTP 400, `{"error":"seed must be 42"}`. 계약과 같다.

---

## 7. 발견한 버그·불일치

공식 합격 기준과 이번 추가 항목(원시 바이트, 연속 호출, trace 필드, L3 핸들, 413 경계, 노출 검사)에서 **버그를 발견하지 못했다.** 게이트웨이 코드는 수정하지 않았다.

불일치: 없음. 다만 클론 절차에서 로컬 git 커밋 SHA를 `e81b7e2`로 체크아웃하지는 못했고, 문서 3개는 blob을 완전히 받지 못했다. 실행에 쓰는 `gateway/` 트리 SHA는 일치했다.

`api.py`에 시나리오 결과 캐시는 없다. 캐시 없이도 응답 바이트는 동일했다.

---

## 8. 산출물

| 경로 | 내용 |
| --- | --- |
| `/workspace/kakao-gateway/qa/clones/e81b7e2/` | e81b7e2 트리로 재현한 소스(문서 3개 제외). 8001 서버의 작업 디렉터리 |
| `/workspace/kakao-gateway/qa/scripts/run_repro.py` | v3 기대 루트와 원시 바이트·연속 호출·trace·413 검사 |
| `/workspace/kakao-gateway/qa/runs/20261201-182649/` | 원시 JSON, 메타, `summary.json` |
| `/workspace/kakao-gateway/qa/repro-report-2026-12-01-v3.md` | 이 보고 |
| 8001 서버 | pid **1345238**, `127.0.0.1:8001`, 종료하지 않음 |


---

## 9. 584ffe9 추가 확인

- 시각: 2026-12-01 18:28–18:30 (Asia/Seoul, KST)
- 원격 `main` tip: `584ffe9e3bb2ca5b29002daaca602ea4594c7f5a` (메시지: `Correct the v3 audit_root record time in plan.md section 18.`, 2026-12-01 18:23:53 KST)
- 그 바로 앞 커밋 `f6ad0bd9eff68cf56880ebcb8d90ad9d125a559e` (`Scope MCP prepare_gateway to the instance key registry; extend official smoke and 10x repro.`)가 게이트웨이 쪽 변경을 담고 있고, tip 트리에 포함된다. 개발총괄이 말한 의미 변경 없음·v3 값 유지를 이 두 커밋 기준으로 확인했다.
- 클론: `/workspace/kakao-gateway/qa/clones/584ffe9/` (GitHub 커넥터로 트리 대조, e81b7e2 클론에서 동일 blob을 재사용하고 달라진 파일만 교체)
- 공식 스크립트 출력: `/workspace/kakao-gateway/qa/runs/repro-10x-584ffe9.log`
- 독립 재현 원시 출력: `/workspace/kakao-gateway/qa/runs/20261201-183043/`
- 8000(pid 1267038)·8001(pid 1345238)은 건드리지 않았다. 8002는 확인 후 종료했다.

### 트리 일치

`gateway/` 137개 파일(모드 100644)의 `git write-tree`는 GitHub 디렉터리 SHA와 **일치**한다: `3055c8af98d5b06611dbf3cf72ec724afc2bdafc`. 로컬에 `584ffe9` 커밋 객체 자체는 만들지 못했다(이전과 같은 이유). 실행에 쓰는 소스는 blob/tree SHA로 검증했다. tip의 `plan.md` blob SHA `d9993b1aeb7c983aac7d9607ef89bf835db7e901`도 일치한다.

### e81b7e2와 584ffe9의 `gateway/` 차이

| 경로 | 변화 |
| --- | --- |
| `gateway/adapters/mcp_server.py` | 수정 (전역 키 레지스트리 호출 제거 쪽) |
| `gateway/scripts/mcp_http_smoke.py` | 수정 (판정 비교 확장, 2459B → 16666B) |
| `gateway/scripts/repro_10x.sh` | 추가 |
| `gateway/tests/test_mcp_prepare_registry.py` | 추가 |

그 밖 `gateway/` 파일은 blob SHA가 같다. 저장소 루트의 `plan.md`는 18절 v3 기록 시각만 고친 tip 커밋에서 바뀌었다.

### `repro_10x.sh` 사전 확인과 실행

실행 전에 스크립트 전체를 읽었다. push·배포·실제 결제/메일 발신은 없다. 기본값은 원격 `git clone https://github.com/Kairose-master/kakao-ai-gateway`이고, 포트/`/demo/run` URL 인자는 없다. 인프로세스 `gateway.demo.run(scenario, 42)`를 시나리오마다 10회 돌린다. 원격 clone을 피하려고 `GATEWAY_REPRO_REPO=/workspace/kakao-gateway/qa/clones/584ffe9`만 넘겼다(이 클론에는 `.git`이 없어 로컬 복사만 한다). 의존성 설치를 위해 임시 venv에서 `pip install -e ".[dev]"`가 한 번 실행된다.

결과(한 번, exit 0):

```
S1: 10/10 identical, pass=true, audit_root=sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996 steps_auto=7 steps_held=1
S2: 10/10 identical, pass=true, audit_root=sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177 steps_auto=2 steps_held=0
S3: 10/10 identical, pass=true, audit_root=sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0 steps_auto=1 steps_held=2
REPRO PASS: S1, S2, S3 seed=42 reproduced 10 times with the recorded v3 audit_root values
```

v3 기대값과 **일치**한다.

### 독립 `run_repro.py` 대조 (127.0.0.1:8002)

8002 서버는 클론 venv에서 `DEMO_MODE=1`과 `GATEWAY_CONNECTION_TOKEN`(tokens.json 경로)만으로 띄웠고, `GATEWAY_SERVER_SECRET`은 넣지 않았다. pid 1359389. `/demo/health`는 `{"ok":true,"demo_mode":true}`.

`GATEWAY_DEMO_BASE_URL=http://127.0.0.1:8002`로 `run_repro.py`를 한 번 돌렸다. S1–S3 seed 42 각 10회가 모두 통과했고, 판정 해시·`audit_root`·원시 응답 바이트 SHA-256이 e81b7e2 클론의 8001 결과와 **동일**하며 v3 기대값과도 같다. 노출 검사 적중 0건. 확인이 끝난 뒤 8002 프로세스만 종료했다. 8000·8001은 그대로 health 200이다.

### 이상 사항

없음. 게이트웨이 코드는 수정하지 않았고, 비밀 값은 남기지 않았다.

---

## 10. 0c4a06b 추가 확인

- 시각: 2026-12-01 19:04–19:07 (Asia/Seoul, KST)
- 원격 `main` 기준 커밋: `0c4a06b68c8e8ef8bdf3753958a2d174ea3c142b` (메시지: `Record docker demo evidence against remote commit 800139d.`, 2026-12-01 19:00:37 KST)
- 개발총괄 안내: 의미 변경 없음, v3 `audit_root`·`ir_hash`·`approval_action_hash` 유지. 아래 측정이 그 값과 같다.
- 클론: `/workspace/kakao-gateway/qa/clones/0c4a06b/` (GitHub 커넥터로 공식 blob SHA를 대조해 조립). **삭제하지 않음** (`scripts/demo_flow.py` 등 다른 작업에서 읽을 수 있음).
- 공식 스크립트 로그: `/workspace/kakao-gateway/qa/runs/repro-10x-0c4a06b.log`
- 동시 요청 요약: `/workspace/kakao-gateway/qa/runs/concurrent-0c4a06b.json`
- 8000(pid 1267038)·8001(pid 1345238)은 건드리지 않았다. 확인용 8003(pid 1402420)은 측정 후 종료했다. 종료 뒤 8001 health는 그대로 200이다.

### 트리 일치

`gateway/` 145개 파일(모드 100644)의 `git write-tree`는 GitHub 디렉터리 SHA와 **일치**한다: `ece46d09df96bbd1635c50480c973c89d16fc1b1`. 로컬에 `0c4a06b` 커밋 객체 자체는 만들지 못했다(이전과 같은 이유). 실행에 쓰는 소스는 blob/tree SHA로 검증했다. 저장소 루트 `plan.md` blob SHA `f5897e0095ea9189d396bd4219d58f64d97a7420`도 일치한다.

### `repro_10x.sh` 사전 확인과 실행

실행 전에 스크립트 전체를 읽었다. push·배포·실제 결제/메일 발신은 없다. 이 커밋의 기본 소스는 **현재 디렉터리(로컬 트리)** 이고, 원격 `git clone`은 `GATEWAY_REPRO_REPO`가 `http://`/`https://`/`git@`/`ssh://`일 때만 수행된다. 인프로세스 `gateway.demo.run(scenario, 42)`를 시나리오마다 10회 돌리며, 실행 환경에서 `GATEWAY_SERVER_SECRET`과 `GATEWAY_SQLITE_PATH`는 제거된다.

`/workspace/kakao-gateway/qa/clones/0c4a06b`에서 `GATEWAY_REPRO_REPO`와 `GATEWAY_REPRO_REF`를 설정하지 않은 채 `DEMO_MODE=1`과 `GATEWAY_CONNECTION_TOKEN`(tokens.json 경로)만으로 `bash gateway/scripts/repro_10x.sh`를 한 번 실행했다. 로그 첫 줄은 `== copy /workspace/kakao-gateway/qa/clones/0c4a06b/gateway`이며, 원격 clone은 없었다. exit 0.

```
S1: 10/10 identical, pass=true, audit_root=sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996 steps_auto=7 steps_held=1
S2: 10/10 identical, pass=true, audit_root=sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177 steps_auto=2 steps_held=0
S3: 10/10 identical, pass=true, audit_root=sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0 steps_auto=1 steps_held=2
REPRO PASS: S1, S2, S3 seed=42 reproduced 10 times with the recorded v3 audit_root values
```

v3 기대값과 **일치**한다. 원격 clone 없이 통과했다.

### HTTP 서버 (127.0.0.1:8003)

클론 전용 venv에서 `DEMO_MODE=1`과 `GATEWAY_CONNECTION_TOKEN`(tokens.json 경로)만으로 기동했다. `GATEWAY_SERVER_SECRET`은 넣지 않았다. pid 1402420. `/demo/health`는 `{"ok":true,"demo_mode":true}`.

이 커밋의 `api.py`는 `(scenario, seed)` 완성 200 본문을 캐시한다. 같은 키의 첫 계산은 단일 비행이고, 슬롯(2)은 서로 다른 계산에만 쓰이며, 슬롯이 없으면 429다. 캐시 히트는 슬롯을 잡지 않는다.

### 동시 요청 (seed=42, 시나리오당 16건·섞어서 48건)

두 파를 ThreadPool(워커 48)로 동시에 보냈다.

| 파 | 시나리오 | 요청 수 | HTTP 200 | HTTP 429 | 기타 | 원시 본문 SHA-256 (200만) | 200 바이트 전부 동일 | audit_root = v3 | ir_hash = v3 |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- | --- | --- |
| 1 콜드(캐시 비어 있음) | S1 | 16 | 16 | 0 | 0 | `300fb292a4c6a105b92e0afb9e215d05084daef1539b27cacae1b3efbcc456cc` | 예 | 예 | 예 |
| 1 콜드 | S2 | 16 | 16 | 0 | 0 | `7d30898905c8122b509f56cb964908768b6940e3d4a5852d9a37893e3b6e0123` | 예 | 예 | 예 |
| 1 콜드 | S3 | 16 | 5 | 11 | 0 | `df6d0343893e46e3d7f5020b1ff223809c90d81e7baebdcba9e3f158e9c7a682` | 예(200만) | 예(200만) | 예(200만) |
| 1 합계 | S1–S3 | 48 | 37 | 11 | 0 | — | — | — | — |
| 2 워밍(캐시 적재 후) | S1 | 16 | 16 | 0 | 0 | 위 S1과 동일 | 예 | 예 | 예 |
| 2 워밍 | S2 | 16 | 16 | 0 | 0 | 위 S2와 동일 | 예 | 예 | 예 |
| 2 워밍 | S3 | 16 | 16 | 0 | 0 | 위 S3와 동일 | 예 | 예 | 예 |
| 2 합계 | S1–S3 | 48 | 48 | 0 | 0 | — | — | — | — |

원시 본문 SHA-256은 e81b7e2/8001·584ffe9/8002에서 측정한 값과 **같다**. 시나리오별 첫 200(캐시 미스 또는 같은 키의 in-flight 대기)과 이후 캐시 히트 바이트도 **같다**.

S3 200 응답의 `approval_action_hash`도 v3와 같다: PAY `sha256:b615afba6aff675ca31697b3fef12f985c662d2a2575ac6645feb6994578846c`, MSG `sha256:bee589bc0048e37e65cd55b1ffb6a2ffb4f312387d2d6b0e93902c278daea5ca`, `approver_id=owner-A`.

### 400 / 413 경계 (빠른 확인)

| 요청 | 결과 |
| --- | --- |
| `{"scenario":"S1","seed":43}` | HTTP 400, `{"error":"seed must be 42"}` |
| 유효 JSON 본문 정확히 1024바이트 (S1, seed 42, pad) | HTTP 200 |
| 유효 JSON 본문 1025바이트 | HTTP 413, `{"error":"body exceeds 1024 bytes"}` |
| `Content-Length: 1025` | HTTP 413, 같은 오류 본문 |

경계는 이전과 같다.

### 이상 사항

콜드 상태에서 S1–S3를 동시에 48건(시나리오당 16) 넣으면 **전부 200은 아니다.** S3 16건 중 11건이 HTTP 429(`{"error":"demo is busy"}`)였다. 서로 다른 시나리오 3개의 캐시 미스 계산이 동시에 슬롯(2)을 놓고 경쟁한 결과로 보이며, `api.py`에 적힌 동작과 맞다. 같은 키의 요청(S1 16, S2 16)은 단일 비행으로 모두 200이었다. S3도 슬롯을 잡은 5건과 그 대기는 200이었고, 본문 바이트는 이후 캐시 히트와 동일했다. 캐시가 채워진 뒤의 두 번째 48건은 **전부 200**이었다.

v3 `audit_root`·`ir_hash`·`approval_action_hash`와 시나리오별 응답 바이트는 어긋나지 않았다. 게이트웨이 코드와 `plan.md`는 수정하지 않았고, 비밀 값은 로그·보고서에 남기지 않았다. 8003만 종료했고, 클론 `qa/clones/0c4a06b/`는 유지했다.

### LLM 호출 0 (2026-12-01, 12/8 기준 증명)

`unshare --user --map-root-user --net`으로 외부 HTTP가 `URLError`가 되는 상태에서 공식 `gateway.demo.run` S1–S3 seed=42를 각 10회 실행해 REPRO PASS, v3 `audit_root` 일치(실행 구간 네트워크 없음).
