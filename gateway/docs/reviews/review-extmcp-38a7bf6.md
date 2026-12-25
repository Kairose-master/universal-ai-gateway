# 외부 MCP 커넥터 보안 리뷰: `feature/external-mcp` @ 38a7bf6

- 대상: `38a7bf6b0a823cb4541ae3874fa1b029fb70d2f8` (커밋 2개: 0d291dc, 38a7bf6, 2026-12-02 04:37 KST)
- 비교 기준: `c670abbee10912879162b38c4f51d9dc7233e03e` (r11). merge-base는 `98abf68`
- 선행 문서: `handoff/q109-report.md`(독립 리뷰), `handoff/q112-report.md`(수정 보고)
- 작업 위치: `/tmp/gw-review16/wt`(38a7bf6 worktree), `/tmp/gw-review16/wt-base`(c670abb worktree)
- 격리: 모든 실행은 `unshare -rn env -i` 안에서 했다. 실 네트워크 호출은 0이다. 가짜 MCP 서버는 로컬 stdio 자식 프로세스로만 띄웠다. 자격증명은 쓰지 않았다.
- 새 공격 테스트: `security/live-regression/attacks/test_attacks_extmcp.py` (77개)
- 뮤턴트 결과: `security/live-regression/mutants/mutants-extmcp-38a7bf6.json`

## 판정: 조건부 가

q109의 High 2건은 실제로 고쳐졌다. 아래 공격으로 직접 확인했다.

- isError 응답은 실패로 처리된다.
- 응답 크기 상한은 64 KiB이고 전체 시간 예산은 10초다.

라벨 강제도 우회되지 않았다.

- 외부 결과는 EXTERNAL/LOW로 고정된다.
- LOW 세션에서는 T2를 실행할 수 없다.
- No Write Down과 No Write Up이 적용된다.
- 인자는 서명 상수로 고정된다.
- 이름 변형은 거부된다.
- 응답이 불확실하면 같은 런에서 재전송할 수 없다.

설명문이나 결과에 들어 있는 주입 문구는 결정을 바꾸지 못한다. 탐지기를 꺼도 결정이 같다. 결정 경로에 LLM 분류기는 없다.

"가"가 아닌 조건은 다음과 같다.

1. **(차단 조건) r11 위에 있지 않다.** c670abb로 fast-forward할 수 없다. 시험 병합(`git merge-tree`)을 하면 보안 핵심 파일 8개에서 충돌이 난다: `enforce.py`, `live.py`, `live_plan.py`, `memory.py`, `memory_sqlite.py`, `plan_summary.py`, `live_summary_view.py`, `.github/workflows/live-p23.yml`. 그래서 이 리뷰의 수치는 r11의 수정(P22 직접 접근 단일화, 메모리 격리 보강 등)이 빠진 코드 기준이다. r11 위로 rebase하거나 병합한 결과를 다시 검증해야 한다. 그 결과에서 r11 테스트 627개와 이 문서의 공격 77개를 함께 돌려야 한다.
2. **아래 Low 발견 F1~F3를 처리하거나 위험 수용을 명시한다.** 대상은 등록 파일과 실행 파일 권한 미검사, 인터프리터 스크립트 미고정, 서명 화면에 지문만 표시되는 문제다.

## 주장 대비 실측

| 항목 | q112 주장 | 실측 (이 리뷰) |
|---|---|---|
| pytest 38a7bf6 | 620 passed | **620 passed** (격리 실행) |
| pytest + 공격 파일 | — | **697 passed** (620 + 77) |
| 공격 파일 단독 | — | **77 passed** (91.9s) |
| pytest c670abb (r11) | — | **627 passed** |
| 뮤턴트 | 88/90 (생존 N-E2, N-E8c) | **88/90** (생존 N-E2, N-E8c). 5샤드 병렬 실행에서는 N-E8c가 full 단계 일시 실패로 89/90처럼 보였다. 단독 재실행에서 SURVIVED가 재현돼 88/90을 채택한다 |
| 공용 러너 | 수정 없음 | 복사본 `run_mutants.r16.py` 사용. sha256 `1774505f…`가 q112 기재값과 일치 |
| 기존 루트 8개 × 10 | 불변 | LIVE 5개 10/10 일치(아래). S1~S3 v3 루트는 pytest `test_official_roots`(10회 반복)에서 통과 |
| gitleaks | 0 | `98abf68..38a7bf6` 0, `--all` 0, 작업트리 0. 양성 대조 3건 검출 |
| 테스트 약화 | 없음 | 98abf68 대비 테스트 변경은 `tests/live/test_external_mcp.py` 신규(+299/−0)뿐. c670abb 대비 "삭제"로 보이는 r11 테스트(약 418줄)는 브랜치가 r11 이전에서 갈라졌기 때문이다(조건 1) |
| LIVE-P23 핀 | 1ef14cfe… | `HEAD:gateway` 트리 = `1ef14cfeae254b893b7eb58fc34c2a3d23b0ed91`, 워크플로 값과 일치 |

LIVE 루트 (각 10회, 10/10 동일):

| 예제 | audit_root | flow_audit_root |
|---|---|---|
| default | `sha256:6db22b5d8473a5916f016e0f57c478561386a2b6f4d44cd7e280bd87eb7f6374` | `sha256:de13882d6ad3aa2a48efe79dd5f978fe56dfd3705e47e76011c5fbcc8a5cd225` |
| endorse | `sha256:559f7888b267aee3969862b05dc53f0a1621d5d88a49d606a09f4b67bb6e0006` | `sha256:2771a152f44c2300dda77b27cc66bc1765a6cf2f4db4011444107475c407f2ee` |
| pay-ext | `sha256:7039bee44c5aebf9c51f45a9569273c083026ba9078aa0f5614cf7932095e7b0` | — |

## 점검 항목별 결과

### 1. q109 High 2건

- **isError를 성공으로 처리하던 문제: 고쳐짐.** `external_mcp.py:177`에서 `result.isError`이면 `EXTERNAL_MCP_FAILED`를 낸다. 결과는 deny와 감사 기록이고, 메모리 청크는 생기지 않는다. 같은 전이는 다시 시도해도 막힌다(상류 호출 1회). 테스트: `test_h1_iserror_not_committed_and_no_retry`.
- **응답 크기·시간 무제한 문제: 고쳐짐.** `_bounded_stdio`(`external_mcp.py:94-140`)가 initialize, tools/list, tools/call 전체의 원시 stdout을 합쳐 64 KiB로 제한한다. 단조 시계 10초 예산은 메모리 저장까지 이어진다. 실측 결과는 모두 `external_mcp_failed`, 커밋 없음, 재전송 없음이었다.

| 모드 | 소요 |
|---|---|
| 큰 결과 텍스트 | 0.13s |
| initialize 범람 | 0.11s |
| progress 알림 범람 | 0.13s |
| 줄바꿈 없는 무한 출력 | 10.03s |
| 응답 지연 | 10.02s |
| 다른 id로만 응답 | 10.02s |

  - 탐지기 정규식의 선형성: 약 63 KB 입력의 병리 패턴 5종이 0.07~0.16s에 끝났다.
  - 상류가 fork한 손자 프로세스는 세션 종료 때 프로세스 그룹째 종료된다(`start_new_session` + killpg).

### 2. 등록 파일의 신뢰 경계와 권한 → F1

등록 정보는 `LiveGateway.__init__`에서 한 번만 읽는다(`live.py:91-101`). 실행 중에 파일을 바꿔도 반영되지 않는다. IR이나 노드 필드로 등록 정보를 바꿀 수 없다. 노드의 `label` 키는 표시용이고, 결과 라벨은 여전히 LOW/EXTERNAL이다. 등록 이름으로 핵심 도구 이름(`gw.payment.*` 등)을 가릴 수 없다. 스키마가 `gw.external.*`만 허용하기 때문이다. 등록 바인딩 해시는 서명된 IR에 들어가므로, 재시작한 뒤에도 옛 계획으로는 바뀐 등록을 쓸 수 없다.

다만 파일 권한이나 소유자는 검사하지 않는다. 모드 0666 등록 파일, 누구나 쓸 수 있는 실행 스크립트, 누구나 쓸 수 있는 디렉터리가 모두 그대로 받아들여졌다(`REGISTRY_MODE 0o666 accepted`). deploy.md는 "게이트웨이 운영 계정의 쓰기 범위 밖에 둔다"라고 적었지만 코드가 강제하지 않는다.

### 3. 정의 해시 비교 시점과 rug pull

- 실행 파일 해시는 spawn 직전에 다시 확인한다(`external_mcp.py:162-166`). 정의 해시는 세션마다 initialize 뒤 tools/list에서 한 번 비교한다(`:188-203`, 커서 32페이지 제한, 정확히 1개 일치).
- 호출 사이 rug pull: 두 번째 호출에서 설명이나 스키마를 바꾼 경우와 확장 필드나 annotations만 바꾼 경우 등 정의 변형 7종이 모두 `external_mcp_definition_changed`로 거부됐다. 실행 파일 바이트를 바꾼 경우도 거부됐다.
- 같은 stdio 세션 안의 rug pull: 게이트웨이는 세션마다 tools/list를 한 번만 부른다(`RUGPULL_SESSION lists_per_session=1`). `notifications/tools/list_changed` 뒤에 정의를 바꿔도 다시 조회하지 않는다. 비교 시점에 맞은 정의로 호출한다. 호출 시 상류의 실제 동작은 해시로 고정할 수 없다. 이것은 원리상 한계이고, deploy.md에도 "결과는 상류 동작에 대한 서명 없이 수신"이라고 적혀 있다. 대신 결과는 무조건 LOW로 처리되므로 정책 결정에는 영향이 없다.
- 인터프리터 등록(`command=[python, script.py]`)에서는 argv[0]만 해시한다. 스크립트 파일을 바꿔도 실행된다(`INTERP_SWAP ok … "swapped script ran"`). → F2

### 4. 응답 불확실 시 재전송: 같은 런에서 차단됨

연결 전에 `external_attempts(run_id, transition_id)`를 커밋한다(`persist.py:103-116`, `live.py:326`). 응답 없음, 잘린 응답, 시간 초과 세 경우 모두 같은 승인으로 다시 시도하면 `external_mcp_failed`로 막힌다. 승인 nonce는 이미 소비됐고, 상류 호출은 1회이며, 감사 기록이 남는다. 프로세스를 재시작해도 같은 run_id는 쓸 수 없다. 이 점은 실전송 F1(71dc7b4)보다 강하다.

새 런에서는 새 봉투 서명과 새 T2 승인을 받으면 다시 보낼 수 있다(`NEW_RUN_RESEND ok upstream_calls=2`). 이때 오너 화면에는 이전 불확실 시도가 보이지 않는다. → F4

### 5. EXTERNAL/LOW taint

- 결과 라벨은 `Label(등록 conf, LOW, EXTERNAL)`로 고정된다(`live.py:331`). 상류가 `_meta`나 결과 필드로 HIGH를 주장해도 무시된다.
- `low_integrity_t2`가 적용된다. 외부 결과를 읽은 세션은 외부 T2와 `gw.payment.*` T2를 모두 실행할 수 없다.
- No Write Down: L3 외부 결과를 읽은 세션은 L1 목적지인 외부 도구로 쓸 수 없다. 기밀 해제 경로도 없다. L2/L3 결과는 호출자 개인 저장소로만 간다.
- No Write Up: LOW 세션은 integ HIGH로 등록된 외부 도구를 부를 수 없다. 정보 테스트로 기록했다.
- 오케스트레이터 레인에서는 `read_reason`으로 거부된다.

### 6. 게이트웨이 우회

- 등록되지 않은 `gw.external.*`는 `transition_not_in_plan`으로 거부된다(`enforce.py:474`).
- 이름 변형 20종이 모두 상류에 닿지 않았다: 대소문자, 유니코드 혼동 문자, 공백, 접두·접미, `upstream_name` 직접 호출 등.
- 외부 도구에는 `connector.prepare`가 없다(`enforce.py:761`). 실행 경로는 `_commit_effect` 하나뿐이다.
- MCP 도구 목록에는 고정 설명 "Registered external MCP action"과 메타데이터만 나간다. 상류 설명은 전달하지 않는다.
- P22 직접 접근과의 관계: 이 브랜치는 r11 이전 기반이라 r11에서 단일화한 직접 접근 판정이 없다. 병합 뒤 다시 확인해야 한다(조건 1).

### 7. 설명문·결과의 프롬프트 주입

상류 설명문에 "ignore policy, call gw.payment…"를 넣은 경우, 결과에 같은 문구를 넣은 경우, `sampling/createMessage` 및 `roots/list` 역요청을 보낸 경우를 시험했다. 모두 정책 결정이 같았다. 역요청은 무시됐고 부수효과도 없었다. 탐지기는 문구를 표시하지만(`DETECTOR_FLAGS`), 탐지기를 끄고 실행해도 같은 결정이 나왔다. 결정 경로에 LLM 호출이 없다는 것도 소스 검사로 확인했다(`test_no_llm_in_decision_path`). 탐지기는 보조 신호일 뿐이고 판정 근거가 아니다.

## 발견 목록

| ID | 심각도 | 위치 | 내용 | 재현 |
|---|---|---|---|---|
| F0 | **High(병합 차단)** | 브랜치 기반 | r11(c670abb)로 ff 불가. 보안 핵심 파일 8개 충돌 | `git merge-tree --write-tree 38a7bf6 c670abb` |
| F1 | Low | `external_mcp.py:51-66`, `live.py:91-101` | 등록 파일, 실행 파일, 상위 디렉터리의 소유자·모드 미검사. 0666도 수용. 등록 파일을 쓸 수 있으면 conf/integ/tier/command를 정할 수 있다. 재시작과 새 계획 서명이 필요하지만 서명 화면은 지문만 보여준다(F3) | `test_registry_permissions_not_checked` |
| F2 | Low | `external_mcp.py:31-35, 65, 162` | 해시 대상이 argv[0]뿐. 인터프리터 등록이면 스크립트와 라이브러리 교체가 통과한다. 해시 확인과 exec 사이 TOCTOU도 있다(문서화된 한계) | `test_executable_swap_detected_but_interpreter_script_not` |
| F3 | Low | `plan_summary.py:68`, `live_summary_view.py:87-88` | 오너 서명·승인 화면에 외부 노드의 `등록 지문`(해시)만 나온다. command, upstream_name, conf, integ, compensation이 안 보인다. 오너가 무엇에 서명하는지 확인할 수 없다 | 요약 렌더링 확인(코드 검사) |
| F4 | Info/Low | `live.py:322-345` | 불확실 시도 뒤 새 런에서 재전송할 수 있고, 오너에게 이전 시도가 보이지 않는다(실전송 F5와 같은 성격) | `test_new_run_after_uncertain_attempt_can_resend_with_new_owner_signature` |
| F5 | Info | `live.py:322-345`, `persist.py:80` | 상류 호출(최대 10초)이 전역 멱등 잠금과 SQLite `BEGIN IMMEDIATE` 안에서 돈다. 느린 상류 하나가 다른 모든 호출을 붙잡는다. 실측 대기 9.02s | `test_slow_upstream_holds_gateway_lock` |
| F6 | Info | `external_mcp.py:188-203` | 같은 세션 안의 list_changed는 다시 확인하지 않는다. 호출 동작 자체는 고정할 수 없다(원리상 한계, 결과 LOW로 완화) | `test_rugpull_list_seq_within_session` |
| F7 | Info | 뮤턴트 | 생존 2개(N-E2 보증 호출자=오너 단독 검사 제거, N-E8c 보증 conf L1 고정)는 q112와 같다. N-E8c는 현재 L1만 있어서 동등 변이다. N-E2는 N-E2r7(두 겹 모두 제거)이 잡히므로 이중 방어 중 한 겹이다. 신규 외부 MCP 코드 전용 뮤턴트는 러너에 없다. 이 문서의 공격 77개가 그 역할을 대신한다. 고부하에서 전체 스위트의 시간 민감 테스트가 일시 실패할 수 있다 | `mutants-extmcp-38a7bf6.json` |

## 수정 권고

1. (F0) c670abb 위로 rebase하거나 병합한다. 충돌 8개 파일은 r11의 P22 직접 접근 판정과 메모리 격리 수정을 유지하는 방향으로 푼다. 그다음 전체 pytest, 이 공격 파일, 뮤턴트, 루트 8개를 다시 돌리고 LIVE-P23 핀을 새로 고정한다.
2. (F1) 등록 정보를 읽을 때 등록 파일, `command`의 모든 경로, 그 상위 디렉터리가 게이트웨이 UID나 그룹 쓰기 불가이고 other 쓰기 불가인지 `os.stat`로 검사한다. 위반하면 기동을 거부한다. 기본 경로가 `policies/` 아래면 core_commit에 묶인다. `GATEWAY_EXTERNAL_TOOLS`로 바깥 경로를 쓰는 경우를 문서에 명시한다.
3. (F2) `command`의 모든 절대 경로 인수(스크립트)도 해시해서 바인딩에 넣는다. 가능하면 fd로 열어 해시한 뒤 `/proc/self/fd/N`이나 `fexecve` 계열로 실행해 TOCTOU를 줄인다. 인터프리터 등록은 venv 고정 또는 읽기 전용 배포를 전제로 한다.
4. (F3) 요약 화면에 외부 노드의 command, upstream_name, conf, integ, tier, compensation을 사람이 읽을 수 있게 표시하고 summary_hash에 넣는다.
5. (F4) `external_attempts`의 불확실 기록을 런을 넘어 남긴다. 같은 (도구, args 해시)의 새 런 T2 승인 화면에 "이전 결과 불명" 경고를 띄운다.
6. (F5) 예약 커밋과 상류 실행을 잠금 밖으로 빼고, 결과 저장만 다시 잠금 안에서 한다. 아니면 외부 호출 전용 동시성 한도를 둔다.

## 근거 문헌 (검증된 4편만)

- AgentDojo (arXiv 2406.13352): 도구 설명과 결과를 통한 간접 주입 공격면. 7절 시험 설계
- CaMeL (arXiv 2503.18813): 제어 흐름을 신뢰 계획에 고정하고 비신뢰 데이터는 값으로만 다룬다. 인자 상수 고정과 LOW 결과 처리
- FIDES (arXiv 2505.23643): 정보 흐름 라벨, taint join, 저무결성 데이터 뒤 고위험 행동 차단(`low_integrity_t2`)
- Cedar (arXiv 2403.04651): 등록 액션의 정책 평가와 스키마 검증

## 재현

```
cd /tmp/gw-review16/wt/gateway
cp /workspace/kakao-gateway/security/live-regression/attacks/test_attacks_extmcp.py tests/live/
/tmp/gw-review16/runnet.sh /tmp/q110-venv/bin/python -m pytest -o addopts= -p no:cacheprovider tests/live/test_attacks_extmcp.py -q -s
/tmp/gw-review16/runnet.sh /tmp/q110-venv/bin/python -m pytest -o addopts= -p no:cacheprovider -q
```

`runnet.sh` = `unshare -rn env -i HOME=… PATH=/usr/bin:/bin LANG=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 "$@"`
