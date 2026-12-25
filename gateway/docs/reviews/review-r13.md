# r13 릴리스 후보 보안 감사 (integration/r13 52ebd3c)

- 작성: Kakao_보안검증, 2026-12-02 (KST). 읽기 전용 감사. 저장소 커밋·push·원격 쓰기 없음. 실제 네트워크 호출 0회.
- 대상: integration/r13 `52ebd3cd3fa8e280ac368cc5e0e7d327d48570c3`. 기준 main `d604f0c6d2eda1f610863d9e6228e9d3e3188a63`.
- 계보: 36aae9f → f480c73(UI 패치, 8파일 +220 −40) → c339e15(attacks JSON `source_commit` 1줄) → 52ebd3c(P23 pin 1줄). 2차 묶음 범위 654e625..36aae9f.
- 작업 위치: `/tmp/gw-review19`(bare clone `base.git`, worktree `wt`=36aae9f, `wt-patch`=f480c73, `wt-final`=52ebd3c, `wt-main`=d604f0c, `wt-r12b`=c55d6a6).
- 산출물: 이 문서, `handoff/security-verdict-r13.md`, `security/live-regression/attacks/test_attacks18.py`, 시험 ID 차이 `gateway/docs/reviews/review-r13-test-ids.txt`.
- 인용 범위: AgentDojo(arXiv 2406.13352), CaMeL(2503.18813), FIDES(2505.23643), Cedar(2403.04651).

## 1. 판정 요약

차단 항목 0건. 낮음 6건, 정보 4건. r12b 조건 F-R1·F-R2·F-R3·N1·N2(발송 경로)는 해소됐다. N3는 정보로 남는다.
36aae9f 단독에서는 데모 UI 병합 계약 미이행(GET이 `/demo/state`를 바꿈, `/demo/ui/plan`·`/mcp` 이중 등록으로 JSON 경로 사장, 화면 HTML의 nosniff 누락)이 있었고, f480c73 패치로 해소된 것을 52ebd3c에서 확인했다.

## 2. 격리 방법과 그 한계

- 지시된 격리는 `unshare -n --map-current-user` + `env -i`다. 이 네임스페이스에서는 `/`가 overflow uid 65534로 보이고, r13의 `_check_trusted_file`(external_mcp.py:33)이 `/`를 거부한다. 그 결과 pytest 직렬이 6 failed·28 errors·3 skipped(외부 MCP·C4·demo 시험, 메시지 69건이 `unsafe external MCP path ... : /`)가 된다(`pt-userns-default.log`). ci_attacks를 netns로 돌리면 83 failed다. 제품 결함과 무관한 환경 산물이다.
- 그래서 게이트 수치는 `env -i` + `LD_PRELOAD=/tmp/gw-review19/nonet/nonet.so`로 냈다. 이 공유 객체는 `socket()`·`socketpair()`에서 AF_UNIX 외 도메인을 EACCES로 막고 시도를 `nonet/attempts.log`에 남긴다. 양성 대조로 `1.1.1.1:80` 연결이 막히고 1건 기록되는 것을 확인했다. 대조 기록은 확인 뒤 지웠고, 그 뒤 게이트·시험 실행 동안 기록은 0건이다. 정적 링크 바이너리(gitleaks)는 `unshare -n` 안에서 돌렸다.
- ci_attacks의 `--no-netns`는 개발 쪽과 같은 이유로 썼다. 다만 기본 작업 경로(`$HOME/ci-attacks-*/tmp/pytest-of-box/...`)가 이 상자에서 112바이트가 되어 AF_UNIX 경로 한도(107)를 넘고 서명기 시험 4건이 실패한다. 남긴 작업 사본에서 `--basetemp=/tmp/gw-review19/bt`로 같은 15파일을 다시 돌려 수치를 냈다(`ciatk-rerun.sh`).

## 3. 게이트 재현

| 항목 | 개발 보고 | 52ebd3c 재현 | 36aae9f 재현 | 비고 |
| --- | --- | --- | --- | --- |
| pytest 직렬 `-m "not mutation"` 기본 | 568 | 568 passed, 0 failed | 565 passed | `pt-final-default.log` |
| 같은 것, TMPDIR=/tmp | 568 | 568 passed, 0 failed | 565 passed | env -i에서 기본 TMPDIR도 /tmp다 |
| mutation 표시 시험 | — | 18 passed | 18 passed | 전체 586(52ebd3c), 583(36aae9f) |
| ci_attacks 15파일 | 1054 + xfail 1 | 1054 passed, 1 xfailed, 0 failed | 1054 passed, 1 xfailed | xfail은 ui_sdk B33-5 |
| repro W1 W2 W3 S1 S2 S3 X1 | 각 10/10 | 각 10/10, exit 0 | 각 10/10 | `demo/repro.sh`, DEMO_PYTHON 지정 |
| q94 루트 9개 | 각 10/10 | 9개 각 10/10, 값 1개 | 9개 각 10/10, 값 1개 | 아래 표 |
| 변이 | 90/90(36aae9f) | 직접 실행 안 함. 대상 파일 diff 0 | 직접 실행 안 함, 개발총괄 로그로 확인 90/90 | 아래 3.2 |
| gitleaks | 0 | 이력(baseline) 0, 트리 0, 654e625..·36aae9f..·d604f0c..52ebd3c 0 | 같음 | 양성 대조 아래 |
| P23 | 34807d16 | `git rev-parse 52ebd3c:gateway` = 34807d16c269…f804f, 워크플로 핀과 같다 | cbd316ba 일치 | |
| diff --check | 0 | d604f0c..52ebd3c 0, 654e625..52ebd3c 0 | | |

q94 루트(36aae9f, 52ebd3c 같은 값). 기존 8개는 r12b 기록과 같다. 9번째는 7363fbb의 분리 IR 상수 결제 흐름이다.

| 루트 | 값 |
| --- | --- |
| S1 / S2 / S3 | 27183bff…9996 / 5a57d162…4177 / 3f48bae7…9cc0 |
| LIVE default | 6db22b5d…6374, flow de13882d…d225 |
| LIVE endorse | 559f7888…0006, flow 2771a152…f2ee |
| LIVE pay-ext | 7039bee4…e7b0 |
| LIVE split(신규) | 1f4c271d23cdf544728a53d1af90358e4b26a27013cfc94b359f1daecc4e66e2 |

### 3.1 gitleaks

- 기록: `gitleaks git --baseline-path security/gitleaks-baseline.json` 0건. baseline 없이 같은 스캔은 32건이고 지문 집합이 baseline 32건과 정확히 같다(남는 것 0, 빠진 것 0).
- 양성 대조 1: 52ebd3c 트리 사본의 `security/live-regression/mutants/`에 카나리 형식 줄 2개를 넣고 `gitleaks dir --baseline-path ...`로 돌리면 2건이 잡힌다. baseline 지문이 커밋·파일·줄에 묶여 있어 같은 파일의 새 값을 숨기지 않는다.
- 양성 대조 2: `/tmp/gw-review15/pos` 3건 검출.

### 3.2 변이 (직접 실행 안 함, 로그로 확인)

- 지시(10:59·11:00 KST)에 따라 공용 변이를 직접 돌리지 않았다. 10:5x에 시작한 독립 재측정 두 번(flock, 이후 mutlock2 슬롯 2)은 지시로 중단했고 결과는 쓰지 않는다. 남은 프로세스 0을 확인했다.
- 근거 1, 개발총괄 로그: `r13-integration-report.md` '2차 묶음 마무리' 절의 90/90 KILLED(live 71, P0 17, full 2), 생존 0. 원자료 `/tmp/r13-mut3/s0·s1/mutants.json`(09:45~10:16 KST, 각 45건)을 읽어 같은 분포(KILLED(live) 71, KILLED(P0) 17, KILLED(full) 2, 합계 90)를 확인했다. 실행 스크립트 `/tmp/r13-verify/mut3final.sh`의 소스 `/tmp/r13-mutsrc3/gateway`에서 변이 대상 11파일이 52ebd3c와 바이트가 같다(cmp 차이 0).
- 근거 2, 대상 파일 diff:

```
$ git diff --stat 36aae9f 52ebd3c -- 'gateway/adapters/mcp_server*' 'gateway/adapters/mcp_tools*' 'gateway/gateway/audit*' 'gateway/gateway/enforce*' gateway/gateway/live.py 'gateway/gateway/live_plan*' 'gateway/gateway/machine*' 'gateway/gateway/plan_ir*' 'gateway/gateway/plan_summary*' 'gateway/gateway/policy*' 'gateway/scripts/owner_approve*'
(출력 없음, exit 0)
```

  저장소 경로는 `gateway/` 접두사가 붙는다. 이 경로 묶음이 잡는 파일은 mcp_server.py, mcp_tools.py, audit.py, audit_file.py, enforce.py, live.py, live_plan.py, machine.py, plan_ir.py, plan_summary.py, policy.py, owner_approve.py다. 러너(`security/live-regression/mutants`, `scripts/ci_mutants_sharded.py`)도 diff 0이다. 36aae9f..52ebd3c에서 바뀐 파일은 ui_*·api.py·시험·attacks JSON·P23 워크플로다.

## 4. 중점 항목

### 4.1 F5 taint 선상승 (enforce.py)

- `_start_call`(enforce.py:622)이 예약을 확정한 트랜잭션 뒤, 잠금을 쥔 채 `_raise_external_taint`(667)로 살아 있는 taint 객체에 `Label(tool.conf, LOW, EXTERNAL)`을 관측시킨다. 분리 IR의 외부 노드는 언제나 `session`을 가지므로 `_scope`가 있고 대상은 `session_taints[(actor, session)]`이다. 분리 없는 IR은 `taints[actor]`다. 두 경우 모두 사본이 아닌 실제 객체에 쓴다.
- 되돌리는 경로는 없다. 실패(`_deny_external`, 736), 일반 예외(`_finish_external`가 잡지 않는 예외), 감사 실패(`_call_external_audited`의 AuditUnavailable)에서 taint를 낮추는 코드가 없다.
- `external_attempt_taint`(673)는 상향 전 값의 사본이고 감사 기록의 `session_taint` 필드에만 쓰인다(652, 736, 898). 판정은 살아 있는 taint로 한다. 그래서 실패 기록의 `session_taint`가 실제 상태보다 낮게 보인다(I-1).
- 시험: `test_f_failed_external_call_keeps_raised_taint[is_error|connector_exception]`, `test_f_taint_raised_before_upstream_call`(상류 호출 순간 행위자 taint가 이미 LOW). 통과.

### 4.2 dev6 695ba39 `_check_trusted_file` (external_mcp.py:33-62)

- 파일·직접 부모·링크 대상·대상 부모는 엄격 규칙, 그 밖의 조상은 root 소유 끈끈이 디렉터리를 허용한다. 끈끈이 디렉터리 안에서 다른 사용자는 남의 항목을 지우거나 이름을 바꿀 수 없으므로, 그 아래의 실행 사용자 소유 0700 디렉터리는 교체되지 않는다. 일반 경로 판단은 맞다.
- TOCTOU: 권한 검사는 적재 때 한 번이다. 실행 직전에는 `_file_hash` 재검사(external_mcp.py:225)가 있어 내용 교체는 잡힌다. 해시 검사와 exec 사이의 창은 남는다. B50(r14 범위)과 같은 계열로 두고 차단으로 올리지 않는다.
- V-T1(낮음): 링크 대상 부모의 엄격 규칙이 검사 순서에 따라 빠진다. `checked`(42줄)가 엄격 여부와 무관하게 경로만 기억하므로, 링크 경로의 조상으로 먼저 끈끈이 예외를 받은 `/tmp`는 49줄에서 strict에 들어가도 다시 검사되지 않는다. `/tmp/<개인>/abs.py -> /tmp/x.py`(절대 링크)는 받아들여지고, 같은 대상을 `../x.py`(상대 링크)로 가리키거나 링크를 /tmp 밖에 두면 거부된다. 대상 파일 자체는 실행 사용자 소유여야 하고 끈끈이가 남의 교체를 막으므로 실제 악용 여지는 작다. 계약(대상 부모 엄격)과 구현이 다르다.
- V-T2(낮음, 다층 방어): 경로 구성요소인 심볼릭 링크 자체의 소유자(lstat)를 보지 않는다(51줄 `os.stat`은 대상을 따라간다). 끈끈이 디렉터리에 다른 사용자가 만든 링크는 그 사용자가 언제든 다시 가리킬 수 있다. 이 상자는 `fs.protected_symlinks=1`이라 커널이 따라가기를 막는다. 그 설정이 없는 호스트에서는 경로 신뢰가 깨진다.
- LIVE-P58 3건(`accepts_private_directory_below_root_sticky_tmp`, `rejects_world_writable_ancestor_without_sticky_bit`, `rejects_writable_directory_directly_above_file_below_sticky_tmp[0o770,0o707]`)은 의도대로 검사한다. userns 안에서는 `_root_sticky_tmp`가 skip하므로 3 skipped가 된다. CI가 userns로 돌면 이 3건이 조용히 빠진다(I-3).
- 변이 ID 제안: 이 함수는 공용 변이 대상 밖이다. 아래 12개를 r14 러너 후보로 제안한다. 참고로 변이 중지 지시 전(10:50 KST 무렵) 사본에서 `flock mutants.lock` 아래 단일 프로세스로 한 번 돌린 측정값을 같이 적는다(`tfmut/tfmut.py`, 시험: test_external_mcp `p58|registry|interpreter|p55`, test_attacks_extmcp, test_attacks18 `test_t_`). 공식 점수로 쓰지 않는다. 동작 확인은 attacks18 T 묶음이 맡는다.

| ID | 변이 | 결과 |
| --- | --- | --- |
| TF-1 | 끈끈이 예외에서 `entry not in strict` 제거 | KILLED(attacks18 T) |
| TF-2 | `st_uid == 0` 조건 제거 | KILLED(LIVE-P58) |
| TF-3 | `S_ISDIR` 조건 제거 | 생존. 비엄격 항목은 늘 디렉터리라 동치 변이다 |
| TF-4 | `S_ISVTX` 조건 제거 | 기존 시험으로는 생존, attacks18 `test_t_root_world_writable_ancestor_needs_sticky`로 KILLED |
| TF-5 | 링크 대상 strict 추가 제거 | KILLED(attacks18 T) |
| TF-6 | 링크 대상 `check(target)` 제거 | KILLED(attacks18 T) |
| TF-7 | `0o022` → `0o002` | KILLED(LIVE-P58) |
| TF-8 | 소유자 검사 제거 | 기존 시험으로는 생존, attacks18 `test_t_foreign_owner_rejected`로 KILLED |
| TF-9 | 일반 파일 검사 제거 | 기존 시험으로는 생존, attacks18 `test_t_regular_file_required`로 KILLED |
| TF-10 | 조상 재귀 제거 | KILLED(LIVE-P58) |
| TF-11 | 레지스트리 파일 검사 호출 제거 | KILLED(LIVE-P58) |
| TF-12 | 명령 인자 검사 제거 | KILLED(LIVE-P58 interpreter) |

  r14에서 TF-1~TF-12를 공용 러너에 넣고, TF-4·TF-8·TF-9를 죽이는 시험(소유자·모드 모의)을 gateway/tests로 옮길 것을 권한다.

### 4.3 dev3 데모와 UI 패치

36aae9f에서 확인한 결함(UI 패치로 해소):
- 화면 GET(`/demo/ui`, `/session`, `/audit`, `/approval`)이 내부 `POST /demo/run`에 `X-Demo-Read-Only`를 붙이지 않아 `/demo/state`를 바꿨다. 다른 출처 페이지의 `<img>` 하나로 발표 화면의 상태를 바꿀 수 있었다.
- `/demo/ui/plan`·`/demo/ui/mcp`가 ui_routes와 demo_views에 두 번 등록되어 뒤의 JSON 핸들러가 가려졌다.
- 화면 HTML 응답에 nosniff가 없었다(`/demo/approval`만 DEMO_HTML_HEADERS).
- attacks18 U1·U2·U3 9건이 36aae9f에서 실패하고 52ebd3c에서 통과한다.

52ebd3c 확인:
- `X-Demo-Read-Only`는 서버가 `_ok`(api.py)에서 `_last_state` 갱신 여부만 정하는 표시다. 빼거나 `0`·`true`·빈 값으로 바꿔도 응답 바이트·캐시·감사 루트는 같고(S3 3f48bae7…) 쓰기 경로가 생기지 않는다. 외부 POST가 헤더 없이 상태를 바꾸는 것은 `/demo/run`의 원래 계약이다.
- 등록: `create_app`(api.py:217)은 DEMO_MODE=1 분기 안에서만 `/demo/run`·`/demo/approval`·`register_ui_routes`를 부른다. `/demo/ui/plan`·`/mcp`는 각 1회다. `register_demo_views`(demo_views.py:139)는 정의만 남고 호출처가 없다(gateway·web·sdk 검색). web/chat·adapters에도 데모 경로 등록이 없다. DEMO_MODE=0에서 화면 8경로, `?format=json`, `/demo/approval`, `POST /demo/run` 모두 404.
- 분기: `wants_json`은 `?format=json` 또는 Accept 항목의 `application/json`(대소문자·q값 무시)이면 JSON이다. JSON과 HTML은 같은 `plan_view()`·`mcp_view()` 값에서 나오므로 분기를 바꿔 얻는 정보 차이와 건너뛰는 검사가 없다. 알 수 없는 scenario(`S9`, `s1`, `S1 `, `LIVE`, 빈 값, `../S1`)는 두 분기 모두 400 `{"error":"unknown scenario"}`.
- 헤더: 화면 HTML 8경로와 `/demo/approval`에 `DEMO_HTML_HEADERS`(CSP, nosniff)와 `no-store`가 붙는다. 400·404 오류는 JSON이다. 처리되지 않은 예외(예: `mcp_view()`의 신뢰 경로 ValueError)는 Starlette 기본 500 text/plain이고 헤더가 없다. HTML이 아니므로 낮은 위험이다.
- trace: S1~S3 `trace.records[].labels`·`session_taint`의 키는 `conf`·`integ`, 값은 수준 열거값뿐이다. 응답과 화면 8경로에 연결 토큰 값이 없다.
- V-U1(낮음): UI 패치가 화면 CSP를 `default-src 'none'`에서 `DEMO_CSP`(`default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; ...`)로 바꿨다. 화면에 스크립트가 없는데 같은 출처 스크립트가 허용된다. HTML 주입이 생기면 같은 출처 응답을 스크립트로 쓸 여지가 생긴다. `script-src 'none'`을 더하면 된다. `style-src 'unsafe-inline'`은 인라인 CSS 때문에 남는다.
- L-5(낮음): `/demo/ui/mcp`(JSON·HTML)가 레지스트리 `command` 배열 전체와 실행 파일 해시를 보인다. 예시 레지스트리에서는 `$HOME` 절대 경로가 드러나고, `GATEWAY_EXTERNAL_TOOLS`를 DEMO_MODE=1에서 쓰면 운영 명령 인자(인자 속 토큰 포함 가능)가 노출된다. 실행 파일 이름만 보이거나 인자를 가린다.

### 4.4 ui_* 8개 모듈

ui_api, ui_audit, ui_external_mcp, ui_gallery, ui_review, ui_routes, ui_session, ui_theme을 읽었다. 출력은 `ui_theme.visible`/`attr`(html.escape)를 거치고, 화면에 `<script>`·`<form>`·`<button>`·이벤트 속성이 없다(U3 단언). 상태를 바꾸는 경로는 위 GET 상태 변경(해소)과 `/demo/ui/mcp` 첫 호출이 `$HOME`에 예시 레지스트리 임시 디렉터리를 만드는 것(I-2)뿐이다. 승인 화면은 S3 기록을 그린 예시이며 승인 동작이 없다. 승인 우회 경로는 없다.

### 4.5 dev1 C4 세션 분리 발송 경로

- 범위: `_scope`는 `_start_call`의 try/finally로 끝에서 None이 되고, 재잠금 구간에서만 `_resumed_scope`가 복원한다. 진입 때 남은 범위는 RuntimeError다.
- 감사 순서: 감사 싱크에서 발송·결제·외부 도구는 2단(EFFECT_ATTEMPT → 효과 → OK 또는 OUTCOME_UNKNOWN/거부)이다. r12b N2(효과 전 `ok`)는 이 세 경로에서 해소됐다. 효과 뒤 감사 실패는 `_EffectAuditUnavailable`로 트랜잭션 안에서 잡아 멱등 기록을 커밋하고 AUDIT_SINK_FAILED를 낸다. EFFECT_ATTEMPT 기록 실패는 marking·capability를 되돌리고 상류를 열지 않는다(LIVE-P69). 이때 외부 시도 예약은 남아 같은 런의 재시도가 EXTERNAL_MCP_FAILED로 닫힌다(실패 폐쇄).
- 불확실 기록: 발송 OutcomeUnknown과 외부 실패의 `uncertain.record`는 커밋되는 트랜잭션 안에서 쓴다(enforce.py:909, `_deny_external`).
- L-4(낮음, N2 잔여): 2단 감사 밖의 도구(gw.calendar.create, gw.memory.write 등)는 감사 싱크에서 여전히 효과 전에 `ok`를 쓴다(enforce.py:899-902). 효과가 예외를 내면 상태는 되돌아가고 `ok` 기록만 남는다.
- V-S1(낮음): `taint()`(enforce.py:280-286)는 분리 세션 taint가 있는 행위자의 범위 없는 호출에 합산 사본을 준다. 읽기는 실패 폐쇄지만 관측은 사본에 쓰여 사라진다. 실제 경로는 off-plan 오너 달력 읽기(`_calendar_read`, 1309)다. 읽기 세션 호출 뒤 L3 달력을 읽으면 감사 기록에는 L3가 남지만 행위자 합산 taint는 L1이다. 합산 taint를 쓰는 계획 제안 인가·범위 없는 감사 기록의 기밀 수준이 낮게 나온다. 쓰기 세션 판정은 원래 합산을 보지 않으므로 발송 차단에는 영향이 없다. 관측은 `session_taint(actor, None)`(기본 객체)에 쓰도록 고친다.
- 예비 조건 C1~C5 반영 상태(공식 C4 판정은 r14 감사):

| 조건 | 상태 |
| --- | --- |
| C1 서명 HTML의 세션 표시·완화 경고 | 반영(live_summary_view.py:86-99, 151) |
| C2 T2 대기 블록의 읽기 세션 무결성·노드 | 반영(live.py `_pend` caveats, mcp_tools.py:360-363, owner_approve.py:279-282) |
| C3 `taint()`·`_session_of` 실패 폐쇄 | 부분. 알 수 없는 session·범위 누수는 막는다. 범위 없는 관측 유실(V-S1)이 남는다 |
| C4 기밀 축 사례 | 반영(`test_p62_confidential_ref_blocked_in_write_session`) |
| C5 변이 N-C4 | 부분. dev7 사본 러너에서 14개 KILLED로 보고됐으나 공용 러너 90개에는 없다 |

## 5. r12b 조건

| 조건 | 52ebd3c 상태 | 근거 |
| --- | --- | --- |
| F-R1 gitleaks | 해소. allowlist(.gitleaks.toml)는 d604f0c 대비 변경 0. baseline 32건, 전부 RuleID gateway-connection-token·커밋 074eb22, 값은 REDACTED. 기록 스캔에만 쓰고 트리 스캔은 baseline 없이 0. 트리의 변이 JSON 카나리는 지워졌다 | 3.1 |
| F-R2 strict xfail | 해소. extmcp F1·F2·F5와 send F1은 코드가 고쳐져 xfail이 기대 시험으로 바뀌었다(예: `test_registry_rejects_unsafe_path_permissions[registry,script,cfg,tmp]`). extmcp F4는 `test_new_run_after_uncertain_attempt_does_not_resend`로 바뀌었다. 남은 strict xfail은 ui_sdk B33-5 1건이고 `raises=AssertionError`가 있다 | attacks 파일 grep |
| F-R3 기존 실패 | 해소. attacks13은 `gateway.signer_client`에서 가져온다. 기존 12건은 기록만 하던 시험이 단언으로 바뀌었고 기대가 강해졌다(통화 없는 견적 schema_violation, USD 견적 args_not_in_plan 등). attacks15 F-C는 `test_m1_rotated_owner_derived_chunk_is_low_and_blocks_t2`(LOW, low_integrity_t2) | c55d6a6..52ebd3c diff |
| N1 | 해소. 4088022가 조상이다. attacks17 A는 TRANSITION_NOT_IN_PLAN·감사 1건 | |
| N2 | 발송·결제·외부 경로 해소(2단 감사, attacks17 D). 내부 도구 잔여는 L-4 | 4.5 |
| N3 | 정보로 유지. 커넥터 키는 `hash_json([actor, idem_key])`(live.py:100)이고 호출자가 준 키에는 run_id가 들어가지 않는다 | |

## 6. 689 → 565 감소 원인

- 비교 기준이 다르다. 689는 r12b(c55d6a6)·main(d604f0c)의 전체 수집 수이고, 565는 r13의 `-m "not mutation"` 수다. 같은 기준으로는 전체 689 → 583, not-mutation 665 → 565, mutation 표시 24 → 18이다. 52ebd3c는 not-mutation 568(UI 패치 시험 +3)이다.
- 12a82e4 "prune r12 suite"가 매개변수 격자 15개를 내부 반복으로 접었다. 사라진 ID 221개 중 104개가 test_live_summary_view(P10 이스케이프 13필드 × 8페이로드), 28개 test_live_endorse, 25개 test_live_review, 17개 test_live_review2, 16개 test_s1_properties, 12개 test_external_mcp 등이다. 표본으로 본 P10은 같은 입력 조합·같은 단언을 반복마다 새 상태로 돈다. 차이는 첫 실패에서 멈춰 뒤 사례의 결과가 가려지는 진단성뿐이다.
- 새 ID 115개: c4 세션 분리 23, external_mcp 17, ui_* 36, live_review2 9, sdk 4, demo_harness 3, run_supervisor 3 등.
- 함수 단위로 사라진 시험은 `test_live_p68_write_failure_policy_precedes_effect` 1개다. 감사 실패 시 계속(fail-open) 선택지가 없어져 대상이 사라졌다. 감사 실패 폐쇄는 `test_live_p69_audit_write_failure_never_opens_external_peer`, `test_live_p68_*` 3종(오프라인 사슬 변경 거부, 외부 거부 영속, 메일 성공 후 감사)이 맡는다.
- ci_attacks로 옮겨 간 시험은 없다. security/live-regression은 원래 pytest 수집 밖이다.
- ID 목록: `review-r13-test-ids.txt`(제거 221, 추가 115, 제거 함수 1).

## 7. 발견 목록

| ID | 등급 | 위치 | 내용 | 재현 | 수정 방향 |
| --- | --- | --- | --- | --- | --- |
| V-S1 | 낮음 | enforce.py:280-286, 1309 | 분리 세션 뒤 범위 없는 관측이 합산 사본에만 쓰여 유실 | attacks18 `test_s_offplan_l3_read_after_split_session_is_kept`(strict xfail) | 관측은 기본 taint 객체에 쓰고 판정 읽기만 합산한다 |
| V-T1 | 낮음 | external_mcp.py:42, 49 | 링크 대상 부모가 이미 조상으로 검사됐으면 엄격 규칙을 건너뜀 | `test_t_absolute_symlink_to_direct_sticky_child_rejected`(strict xfail) | `checked` 키에 엄격 여부를 넣거나 strict를 먼저 확정하고 검사한다 |
| V-T2 | 낮음 | external_mcp.py:47-51 | 링크 자체의 lstat 소유자를 보지 않음 | `test_t_symlink_component_owned_by_other_user_rejected`(strict xfail, 소유자 모의) | 링크마다 `os.lstat(entry).st_uid in (0, euid)` |
| V-U1 | 낮음 | demo_views.py:19-22 | 화면 CSP가 같은 출처 스크립트 허용 | `test_u6_ui_csp_forbids_scripts`(strict xfail) | `script-src 'none'` 추가 |
| L-4 | 낮음 | enforce.py:899-902 | 2단 감사 밖 도구는 효과 전 `ok` | 코드 검사 | 2단 감사를 모든 효과 도구로 넓힌다 |
| L-5 | 낮음 | demo_views.py:132 | 데모 MCP 화면이 명령 배열 전체 노출 | U 수동 확인 | 실행 파일 이름만 보이고 인자를 가린다 |
| I-1 | 정보 | enforce.py:652, 736, 898 | 실패 감사의 `session_taint`는 상향 전 값 | 코드 검사 | 문서화 또는 실제 값 기록 |
| I-2 | 정보 | demo_views.py:73-94 | `/demo/ui/mcp` 첫 GET이 예시 레지스트리 임시 디렉터리 생성 | | 기동 시 생성 |
| I-3 | 정보 | tests/live/test_external_mcp.py:325 | userns에서 LIVE-P58 3건이 skip | | CI에서 skip 수를 게이트로 본다 |
| I-4 | 정보 | demo_views.py:139 | 호출처 없는 `register_demo_views` | | 삭제해 재연결로 인한 이중 등록을 막는다 |

네 strict xfail은 수정 모양을 얹은 사본(`/tmp/gw-review19/scratch-fix`)에서 모두 XPASS(strict)로 바뀌고, 같은 사본에서 test_external_mcp·test_c4_session_split·test_ui_routes·test_demo_read_only 62건이 통과했다.

## 8. test_attacks18.py

31 시험(기대 27, strict xfail 4). 52ebd3c 사본: 27 passed, 4 xfailed. 36aae9f 사본: 18 passed, 9 failed(U1·U2·U3), 4 xfailed. 네트워크 진입점 호출 0을 autouse 픽스처가 단언한다. ci_attacks는 `test_attacks*.py`를 모두 집으므로 이 파일을 저장소에 넣으면 수집 수가 늘고 strict xfail이 5건이 된다.

## 9. 재현 명령

```sh
G=/tmp/gw-review19
git -C $G/base.git log --oneline 36aae9f..52ebd3c
git -C $G/base.git diff --stat 36aae9f 52ebd3c -- gateway/adapters gateway/gateway/{audit,enforce,live,live_plan,machine,plan_ir,plan_summary,policy}.py gateway/scripts/owner_approve.py security/live-regression/mutants
git -C $G/base.git rev-parse 52ebd3c:gateway   # 34807d16c269f7c1893ff24f6f6b185995f8804f
cd $G/wt-final/gateway && $G/runnonet.sh /tmp/q110-venv/bin/python -m pytest -o addopts= -p no:cacheprovider -q -m "not mutation"
$G/ciatk-rerun.sh <ci_attacks --keep 작업 디렉터리> <로그>
$G/roots.sh $G/wt-final/gateway $G/roots-final ; $G/repro.sh $G/wt-final $G/repro-final.log
```
