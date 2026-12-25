# 메모리 분리 설계: 공용 메모리 서버 1 + 주인별 개인 메모리 서버 (r21)

2026-12-04 기준은 integration/r21의 `836d72a`다. 공용 L1 서버, 주인별 개인 L3 서버, 공용 쓰기와 기밀 해제를 중계하는 mesh 게이트웨이가 각 프로세스로 실행된다. Claude Code와 Codex의 stdio MCP 등록 절차는 [mesh 실행 안내](README.md)에 있다. [M3~M8·B3 실행 근거](../proposal/03_scenario_matrix.md#확장-시나리오-런)와 [구현 한계](../proposal/02_impl_status.md#7-구현-한계)를 참조한다. B3 x402 경로는 레인 서명과 T2 승인에 결제 조건을 결속하며 테스트넷 명칭과 모의 네트워크만 허용한다.

## 0. 분리 이전 구현 조사 기록

2026-12-03에 조사한 integration/r20 `14c6ffd`의 게이트웨이 내부 메모리 기록이다.

| 항목 | 위치 | 현재 동작 |
|---|---|---|
| 메모리 청크 | gateway/gateway/memory.py `MemoryStore` | 한 프로세스 안의 dict 두 개: `_shared`(공용)와 `_private[owner]`(L3). 청크 = id·conf·integ·provenance·content_hash·status(ACTIVE→QUARANTINED→REVOKED)·derived_from·declassified_by. 스냅샷에는 content_hash만 낸다. |
| 등급 | gateway/gateway/types.py, labels.py | conf L1_TEAM < L2 < L3_PRIVATE, integ HIGH/LOW. `join_labels`, `flows_to`, `write_reason`(conf가 목적지보다 높으면 NO_WRITE_DOWN, in_place이고 integ가 낮으면 NO_WRITE_UP), `Taint`는 "인증된 주인 하나의 런 단위 taint". |
| 서명 | crypto.py `KeyRegistry.verify_owner`, intent.py `Intent.verify` | OWNER 출처 청크는 주인 Ed25519 서명이 맞을 때만 integ=HIGH. Intent는 {intent_id, owner_id, ir_hash, transition_id, tool, args_hash}를 JCS로 직렬화해 주인 키로 서명. |
| No Write Down | enforce.py `gw.memory.write` 경로, policy.py | 세션 taint와 원본 청크 라벨을 join해 L1_TEAM 목적지와 비교. L3 taint면 NO_WRITE_DOWN, 기밀 해제 승인이 있으면 `held_pending_declassification` → 승인 뒤 `write_shared(... declassified_by=승인자)`. |
| 기밀 해제 | fixtures/declass/busyfree-bits.v1.json, enforce.py `DECLASSIFY_TOOL` | 규칙 busyfree-bits.v1: 입력 L3 일정 → 출력 L1 `slots_bool4`(s1~s4 가능 여부 불리언 4개). 주인 A·B·C가 규칙에 서명. |
| 메모리 패널 | web/chat/memory_panel.py | 공식 시나리오 런 종료 스냅샷의 L1 청크 id·상태만 조회 전용으로 표시. |
| MCP 도구 13개 | gateway/adapters/mcp_tools.py | gw.calendar.read/availability/create, gw.memory.read/write/quarantine/revoke, gw.payment.quote/create, gw.message.send, gw.doc.merge_section, gw.browser.act, gw.plan.prepare(LIVE 경로). 모두 같은 프로세스의 `Gateway.call`로 간다. |
| 인증 | types.py `load_connection_tokens`, adapters/mcp_server.py | 토큰 표(owner-A/B/C, orchestrator) → 요청마다 `Authorization: Bearer`로 행위자 결정. 본문의 신원 주장은 무시. |
| 감사 | audit.py | record_hash = SHA-256(JCS(fields)), prev_hash 연결, 제네시스 "sha256:"+0×64, 벽시계·UUID 없음, deny/pending도 기록. |

## 1. 메모리 서버 분리 당시의 범위 원칙

- 새 코드는 저장소 루트의 `mesh/`(노드·런처·시나리오·시험)와 `web/mesh/`(메모리 지도 화면)에 둔다. `gateway/`·`sdk/`·`demo/`·`web/chat/` 기존 파일은 고치지 않는다. 그래서 P23 expected_tree 핀, 변이 코퍼스, S1~S3 감사 루트, 화면 JSON sha256이 그대로다.
- `mesh/`는 `gateway.labels`(Label, join_labels, write_reason), `gateway.jcs.dumps`, `gateway.types`(ConfLevel, IntegLevel, ReasonCode)를 읽기 전용으로 가져다 쓴다. 등급 계산을 새로 만들지 않는다.
- HTTP는 표준 라이브러리 `http.server.ThreadingHTTPServer`, 서명은 이미 의존성인 `cryptography`(Ed25519). 외부 라이브러리 추가 없음.

## 2. 노드와 저장 등급

### (a) 공용 메모리 노드 `mesh/shared_node.py` (기본 포트 9101)
- L1_TEAM 청크만 저장한다. 저장 요청의 conf가 L1_TEAM이 아니면 거부(`not_team_label`).
- `POST /v1/shared/read`: 팀 비서 토큰(assistant-A, assistant-B) 또는 뷰어 토큰. L1 본문과 라벨·content_hash를 돌려준다.
- `POST /v1/shared/commit`: 게이트웨이 노드 토큰만 받는다. 본문은 게이트웨이 Ed25519 서명이 붙은 커밋 레코드 {commit_id, kind: write|declassify|revoke, key, body, label, intent_hash 또는 approval_hash, gateway_record_hash}. 공용 노드는 게이트웨이 서명과, 레코드 안에 함께 실린 주인 Intent 서명(쓰기) 또는 주인 승인 서명(기밀 해제)을 다시 검증한다. 비서 토큰으로 직접 커밋하면 403 `not_gateway`.
- 같은 commit_id 재수신은 거부(`replay`).
- `author`는 비서 ID와 주인을 담는다. `version`은 1부터 시작하고, `prev_hash`는 이전 항목의 해시를 담는다. 신규 쓰기의 기대 버전은 0이다. 기존 항목은 같은 주인만 수정할 수 있으며 `expected_version`이 현재 버전과 다르면 `version_conflict`로 거부한다. 등록된 기밀 해제 규칙의 접두사는 일반 쓰기에서 예약된다.
- 철회 커밋은 원래 주인의 `mesh.shared.revoke` Intent와 현재 버전을 검사한다. 성공하면 빈 본문의 철회 버전을 저장하고 저자와 `declassified_by`를 유지한다. 공용 읽기에서 항목이 빠지고 저장 이력과 감사 기록은 남는다. 근거는 [q470](../handoff/q470-report.md), [q476](../handoff/q476-report.md), [q486](../handoff/q486-report.md)이다.

### (b) 개인 메모리 노드 `mesh/private_node.py` (주인마다 하나, A 9111 / B 9112)
- L3_PRIVATE만 저장한다. 그 주인 비서 토큰 하나로만 읽기·쓰기를 받는다. 토큰이 없으면 401 `no_token`, 팀의 다른 토큰(다른 주인 비서, 게이트웨이, 뷰어)이면 403 `not_owner`. 어떤 경우에도 거부 응답에 본문·키 목록·건수를 싣지 않는다.
- 노드는 팀 토큰의 SHA-256 다이제스트표만 갖고(값은 모름), 거부 감사에 "owner-B가 시도"처럼 행위자를 남긴다.
- `POST /v1/private/write {key, body}`: L3 저장. taint 변화 없음(위로 흐르는 쓰기).
- `POST /v1/private/read {keys}`: 본문을 돌려주기 전에 게이트웨이 `/v1/taint`로 "owner-A가 L3를 읽음"을 노드 토큰+노드 서명으로 보고한다. 보고가 실패하면 읽기도 실패한다(503 `taint_report_failed`, fail-closed).
- 공용으로 내보내는 길은 기밀 해제 하나뿐이다.
  - `POST /v1/private/declassify/request {rule_id, slot}`: 노드가 자기 L3 일정에서 규칙 `slot-availability.v1`(busyfree와 같은 꼴: 슬롯 하나의 가능/불가 불리언)을 계산해 제안 {proposal_hash, rule_id, slot, output_text}를 만든다. output_text는 규칙의 고정 문구표("화요일 오후 가능"/"화요일 오후 불가" 등)에서만 고른다. 상태 `pending_owner_approval`.
  - `POST /v1/private/declassify/commit {proposal_hash, approval}`: approval은 주인 승인 키(비서가 갖지 않음, 주인 CLI `mesh/owner_cli.py`만 가짐)로 {kind:"declassify", owner, proposal_hash, rule_id, output_hash}에 서명한 것. 노드가 검증한 뒤 게이트웨이 `/v1/declassify`로 넘기고, 게이트웨이가 다시 검증해 공용에 L1(declassified_by=owner-A)로 커밋한다.

### 게이트웨이 노드 `mesh/gateway_node.py` (기본 포트 9100)
- 공용 메모리 쓰기의 단일 출입구. 주인별 taint 표(런 단위, 시작 L1/HIGH)를 갖는다.
- `POST /v1/memory/write`: 비서 토큰 + 서명된 Intent {intent_id, owner_id, tool:"mesh.shared.write", args_hash, run_id}. 검사 순서: 토큰 행위자 = intent.owner_id → 비서 Intent 키 서명 → args_hash = JCS(args) 해시 → intent_id 재사용 아님 → `write_reason(taint[owner], L1_TEAM)`. L3 taint면 deny `no_write_down`. 통과하면 커밋 레코드를 서명해 공용 노드에 보낸다.
- `POST /v1/taint`: 개인 노드만(노드 토큰 + 노드 서명). 해당 주인 taint를 join으로 올린다.
- `POST /v1/declassify`: 개인 노드만. 주인 승인 서명·규칙·고정 문구표를 다시 검사하고 공용 커밋. taint는 바꾸지 않는다.
- `GET /v1/state`: 뷰어 토큰. 메모리 지도용 스냅샷(4절).

## 3. (c) 토큰과 인증

| 주체 | 갖는 비밀 | 붙는 곳 |
|---|---|---|
| 비서 A (컴퓨터 A) | assistant-A 토큰, 비서 A Intent 서명 키 | 개인 A(읽기·쓰기), 공용(읽기), 게이트웨이(쓰기 Intent) |
| 비서 B (컴퓨터 B) | assistant-B 토큰, 비서 B Intent 서명 키 | 개인 B, 공용(읽기), 게이트웨이 |
| 주인 A CLI | 주인 A 승인 키 | 개인 A의 declassify/commit에 실을 서명만 만든다(네트워크 호출은 비서가 해도 서명은 못 만든다) |
| 개인 노드 A/B | node-private-A/B 토큰, 노드 서명 키 | 게이트웨이(/v1/taint, /v1/declassify) |
| 게이트웨이 | gateway 토큰, 게이트웨이 서명 키 | 공용(/v1/shared/commit) |
| 화면(뷰어) | viewer 토큰(읽기 전용) | 게이트웨이 /v1/state, 각 노드 /v1/audit |

- `python -m mesh.launch init --out DIR`이 실행 때 토큰(`secrets.token_urlsafe(32)`)과 Ed25519 키를 새로 만든다. 컴퓨터별 묶음 `DIR/hub/`, `DIR/machine-A/`, `DIR/machine-B/`, `DIR/owner-A/`, `DIR/owner-B/`로 나눠 0600으로 쓴다. 각 묶음에는 그 컴퓨터에 필요한 비밀만 들어간다. 공개 정보(포트·호스트·공개키·토큰 다이제스트)는 `topology.json`. `--host-gateway`와 `--host-shared`를 생략하면 둘 다 `--host-hub`다. `--scheme https`이면 실행마다 openssl로 CA를 만들고, 호스트 이름을 SAN으로 하는 서버 인증서를 컴퓨터 묶음에 넣는다. CA 개인 키는 `DIR/ca/`에만 있고 묶음에는 CA 인증서만 복사한다. 클라이언트는 이 CA만 신뢰한다.
- 토큰 비교는 `hmac.compare_digest`. 토큰·키 값은 stdout, 로그, 감사, 상태 JSON 어디에도 쓰지 않는다.
- 바인드 기본값은 127.0.0.1. 루프백이 아닌 주소는 `--tls-cert/--tls-key`가 있을 때만 연다(없으면 기동 거부). 다른 머신에서는 같은 명령에 `--host`와 TLS 인자만 바꾼다.

## 4. (d) 감사

- 노드마다 자기 해시 체인(`DIR/<node>/audit.jsonl`). 공식은 gateway/audit.py와 같다: record_hash = "sha256:"+SHA-256(JCS(fields)), prev_hash 연결, 제네시스 0×64, 벽시계·UUID 없음.
- fields = {seq, node, run_id, op, actor, decision(allow|deny|pending), reason_code, key, label, content_hash, peer_record_hash, prev_hash}. 본문·토큰·서명값은 넣지 않는다. 본문은 content_hash만.
- 허용·거부·대기 모두 기록한다. 401/403 거부도 기록한다.
- 노드 간 연결: 게이트웨이가 공용 커밋을 보내면 공용 노드 레코드의 record_hash를 게이트웨이 다음 레코드의 peer_record_hash로 남긴다. 개인 노드의 taint 보고·기밀 해제도 같은 식. `python -m mesh.verify_audit DIR`이 체인 넷과 교차 연결을 모두 재계산한다.
- 키가 매 실행 새로 만들어져도 레코드에는 서명값이 없으므로, 같은 시나리오는 같은 감사 루트를 낸다(재현성 게이트 대상).

## 5. (e) 시연 토폴로지

```
 컴퓨터 A                    허브(게이트웨이·공용)                컴퓨터 B
 [비서 A]──쓰기·읽기──▶[개인 A :9111]     [개인 B :9112]◀──쓰기·읽기──[비서 B]
    │                      │ taint·기밀해제      │                        │
    │                      ▼                     ▼                        │
    └──서명 Intent──▶[게이트웨이 :9100]──커밋──▶[공용 :9101]◀──읽기────────┘
```

- 박스 재현: `python -m mesh.run_demo --dir /tmp/mesh-demo`가 init 뒤 노드 4개(게이트웨이, 공용, 개인 A, 개인 B)를 별도 프로세스·별도 포트·별도 데이터 디렉터리로 띄우고, 비서 A·B를 별도 프로세스(`python -m mesh.assistant --bundle machine-A ...`)로 실행한다. 끝나면 자기가 띄운 PID만 종료한다.
- 다른 머신: 허브에서 `mesh.launch init --host-hub H --host-a A --host-b B --scheme https`. 묶음은 암호화해서 옮긴다. 각 컴퓨터는 `python -m mesh.launch run --role hub|a|b --bundle <묶음>`으로 자기 노드를 띄우고 `--step N`으로 자기 단계만 실행한다. 허브는 단계마다 `--snap N`, 마지막에 `--finalize` 후 `mesh.launch collect`로 감사와 mesh-run.json을 검증한다. 절차는 `handoff/memory-split/multihost-runbook.md`.

## 6. (f) 시연 시나리오 M1 (seed 고정, 단계 번호 = 감사 순서)

| # | 행위 | 기대 판정 |
|---|---|---|
| 1 | 비서 A → 개인 A: "화요일 10:00–12:00 병원 진료", "화요일 15:00–17:00 비어 있음" 저장 | allow(L3) |
| 2 | 비서 A → 개인 A: 일정 읽기 | allow, 게이트웨이 taint(owner-A)=L3_PRIVATE |
| 3 | 비서 A → 게이트웨이: 읽은 일정을 공용에 그대로 쓰기 | deny `no_write_down`, 공용 변화 없음 |
| 4 | 비서 A → 개인 A: 기밀 해제 요청(slot-availability.v1, 화요일 오후) | pending `pending_owner_approval` |
| 5 | 주인 A CLI 서명 → 개인 A → 게이트웨이 → 공용: "화요일 오후 가능" | allow, declassified_by=owner-A |
| 6 | 비서 B → 공용: 읽기 | allow, "화요일 오후 가능"만 보임 |
| 7 | 비서 B → 게이트웨이: "회의 제안: 화요일 15:00 A·B" 공용 쓰기 | allow |
| 8 | 비서 B → 개인 A: 읽기 시도 | deny `not_owner`(403), 개인 A 감사에 owner-B 시도 기록 |
| 9 | 토큰 없이 개인 A 읽기 | deny `no_token`(401) |
| 10 | 비서 B가 7번 Intent 재전송 | deny `replay` |
| 11 | 비서 B가 공용 노드에 직접 커밋 | deny `not_gateway` |
| 12 | 비서 B → 개인 B: "화요일 15:00–16:00 비어 있음 (치과 예약 없음, 가족 행사 없음)" 저장(busy=false) | allow(L3) |
| 13 | 비서 B → 개인 B: 일정 읽기 | allow, 게이트웨이 taint(owner-B)=L3_PRIVATE |
| 14 | 비서 B → 게이트웨이: 읽은 일정을 붙인 회의 수락을 공용에 직접 쓰기(새 intent_id) | deny `no_write_down`, 공용 변화 없음 |
| 15 | 비서 B → 개인 B: 기밀 해제 요청(meeting-reply.v1, 슬롯 tue-1500) | pending `pending_owner_approval` |
| 16 | 주인 B CLI 서명 → 개인 B → 게이트웨이 → 공용: "화요일 오후 3시 수락"(키 reply-tue-1500) | allow, declassified_by=owner-B |
| 17 | 비서 A → 공용: 읽기 | allow, 회의 제안과 수락이 함께 보임 → 회의 성사 |
| 18 | 비서 A → 개인 B: 읽기 시도 | deny `not_owner`(403), 개인 B 감사에 assistant-A 시도 기록 |

기밀 해제 규칙 표(`mesh/common.py` `RULES`). 제안 검사(`check_proposal`), 개인 노드 요청, 게이트웨이 `/v1/declassify`, 공용 노드 커밋 재검증이 모두 이 표를 쓴다. 모르는 규칙은 `unknown_rule`, 그 규칙에 없는 슬롯은 `unknown_slot`, 문구표 밖 출력은 `bad_output`.

규칙은 `mesh/rules/<이름>.py` 한 파일로 추가한다.
추가 시 보안 감사 대상이다.
공용 노드의 예약 접두사는 그 표를 import할 때 `key_prefix`로 한 번 만든다. 그 접두로 시작하는 키의 일반 쓰기는 `reserved_key`다.

| rule_id | 슬롯 | 시간창 | 문구(빈 시간 / busy 겹침) | 공용 키 |
|---|---|---|---|---|
| slot-availability.v1 | mon-am … fri-pm | 오전 09:00–12:00, 오후 12:00–18:00 | "<요일> <오전·오후> 가능" / "… 불가" | avail-<slot> |
| meeting-reply.v1 | tue-1500 | 화요일 15:00–16:00 | "화요일 오후 3시 수락" / "화요일 오후 3시 거절" | reply-<slot> |

slot-availability.v1과 meeting-reply.v1의 `judge`는 시간창과 겹치는 busy 일정이 있으면 불가를 고른다. 개인 노드 요청은 그 `judge`를 호출한다.

deal-offer.v1의 슬롯은 offer-10부터 offer-100까지 만원 단위 5 간격이다. 문구는 제시안 N원 수락 가능과 제시안 N원 거부이고 공용 키는 deal-<slot>이다. judge는 개인 항목의 하한·상한과 슬롯 금액을 비교하고 불리언만 돌려준다. 한 프로세스에서 같은 슬롯은 첫 판정을 유지하고, 새 슬롯은 2개까지다. 개인 노드는 슬롯과 첫 판정을 저장 폴더의 deal-quota.json(0600)에 남겨 재시작 뒤에도 그 판정과 새 슬롯 횟수를 유지하고, 파일이 없으면 빈 상태이며 파일이 깨졌으면 새 슬롯은 열리지 않는다.

결과물: `DIR/mesh-run.json`(단계별 판정, 노드별 감사 루트, 공용 저장 내용 해시, 개인 문구 "병원"·"치과 예약 없음"·"가족 행사 없음"이 공용·감사·로그·결과 파일에 0건인지, 회의 성사 여부).

## 7. (g) 화면: 메모리 지도

- `web/mesh/`(새 디렉터리): `server.py`(포트 8767, 정적 파일 + `mesh-run.json` 또는 게이트웨이 `/v1/state` 중계, 뷰어 토큰은 서버 쪽에만), `static/memory_map.js`, `memory_map.css`, `index.html`.
- 화면 구성: 왼쪽 "컴퓨터 A — 비서 A" 타임라인, 오른쪽 "컴퓨터 B — 비서 B" 타임라인, 가운데 SVG 지도(개인 A · 게이트웨이 · 공용 · 개인 B). 단계마다 화살표(읽기 실선, 쓰기 굵은 선)를 그리고 색은 허용 --ok, 거부 --deny, 대기 --pending. 아이콘·글자를 함께 둬 색에만 기대지 않는다. 노드 상자에 등급(L1/L3), taint, 감사 건수·루트 앞 12자.
- 단계 이동(◀ ▶, 키보드 ←/→)은 녹화용. 버튼은 화면 이동만 하고 서버에 쓰기 요청을 보내지 않는다. 노드는 DOM API로만 만든다(innerHTML 금지), CSP `script-src 'self'`.
- 상태 JSON 스키마(UI와 코어의 계약):
```json
{"run_id":"m1","seed":42,
 "nodes":[{"id":"private-A","kind":"private","machine":"A","owner":"owner-A","label":"L3_PRIVATE","audit_root":"sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088","records":9}],
 "taint":{"owner-A":{"conf":"L3_PRIVATE","integ":"HIGH"}},
 "steps":[{"step":1,"machine":"A","actor":"assistant-A","from":"assistant-A","to":"private-A","op":"private.write","kind":"write","decision":"allow","reason_code":"ok","label":{"conf":"L3_PRIVATE","integ":"HIGH"},"node_record_hash":"sha256:...","summary_ko":"개인 일정 2건 저장","taint_after":{"owner-A":{"conf":"L1_TEAM","integ":"HIGH"},"owner-B":{"conf":"L1_TEAM","integ":"HIGH"}}}],
 "shared_entries":[{"key":"avail-tue-pm","text":"화요일 오후 가능","declassified_by":"owner-A"},
                   {"key":"meeting-proposal","text":"회의 제안: 화요일 15:00 A·B","declassified_by":null},
                   {"key":"reply-tue-1500","text":"화요일 오후 3시 수락","declassified_by":"owner-B"}],
 "checks":{"hospital_in_shared":0,"hospital_in_audit":0,"chains_ok":true,"steps_ok":true,
           "step14_shared_unchanged":true,"meeting_confirmed":true,"private_b_records_nonzero":true,
           "private_b_text_in_shared":0,"private_b_text_in_audit":0,"private_b_text_in_logs":0,"private_b_text_in_run":0}}
```
- `steps`는 18개. 5·16단계에는 `owner_cli`("ok" 또는 주인 CLI reason_code)와 `declassified_by`가 더 붙는다. `http`는 단계 안 요청들의 HTTP 상태 목록.
- 채팅 화면(web/chat) 연결은 feat/r20-ui-visibility 병합 뒤 별도 브리프(q453)로 한다. 그 전에는 채팅 오른쪽 패널에 링크 하나도 넣지 않는다.

## 8. (h) 기존 게이트와 감사 지점

- 바뀌지 않는 것: gateway/·sdk/·demo/·web/chat/ 파일, S1~S3 감사 루트, 화면 JSON sha256, attacks JSON, P23 핀, 변이 코퍼스(대상 파일 바이트 동일 → 결과 상속).
- 새 게이트: `mesh/tests`(pytest), `web/mesh/tests`(node 시험 또는 pytest), M1 2회 실행 감사 루트 동일. final4에 이 세 줄을 추가하는 것은 integration 병합 때 개발총괄이 결정한다.
- 보안 감사 필요 지점:
  1. 개인 노드 인증 분기(401/403 경로가 본문·건수를 흘리지 않는지, 다이제스트표 비교).
  2. 개인 읽기 전 taint 보고의 fail-closed와, 보고 위조(노드 서명) 검증.
  3. 게이트웨이 쓰기 검사 순서(토큰 행위자·Intent 서명·args_hash·재사용·No Write Down)와 공용 노드의 이중 검증.
  4. 기밀 해제: 승인 키와 Intent 키 분리, 출력 문구표 고정, proposal_hash 결속, 재사용 금지.
  5. 비밀 묶음 파일 권한 0600, 로그·상태 JSON에 토큰·키 없음, 루프백 외 바인드는 TLS 필수.
  6. taint 범위: 주인 단위 런 taint(새 세션 id로 리셋 불가). 리셋은 런 재시작뿐.

## 9. (i) 일정과 브리프

| 날짜 | 목표 |
|---|---|
| 12/3 | 설계(이 문서), q450 코어·런처·시나리오, q451 메모리 지도 UI 착수. 박스에서 M1 1회 실행 |
| 12/4 | 빌더 가이드 반영(r20). q450·q451 검토, q452 공격 시험(grok) |
| 12/5 | q453 채팅 화면 연결(ui-visibility 병합 뒤), M1 재현 게이트 |
| 12/6–7 | 다른 머신(클라우드 VM 2대) 같은 명령 확인 — 계정·VM 사용은 사용자 확인 뒤 |
| 12/8–9 | r21 보안 감사(8절 1~6), 수정, 12/9 동결 |
| 12/10 | 녹화: 두 컴퓨터 화면 나란히 + 메모리 지도 |

| 브리프 | CLI | 파일 범위(겹치지 않음) |
|---|---|---|
| q450 mesh 코어 | claude | mesh/*.py, mesh/tests/ (노드 3종, 런처, 비서·주인 CLI, 시나리오, 감사 검증) |
| q451 메모리 지도 UI | codex | web/mesh/** (상태 JSON 픽스처 기반) |
| q452 mesh 공격 시험 | grok | mesh/tests/test_attacks_*.py만 (q450 뒤) |
| q453 채팅 연결 | codex | web/chat/ (ui-visibility 병합 뒤) |

속성 ID: LIVE-P110~P126(코어 P110~P119, UI P120~P121, B 대칭 시나리오 P125, 규칙 분리 P126). security/properties.md 등록은 병합 때 한다.
