# 코어 PR 리뷰 체크리스트 (범용 AI 게이트웨이)

- 용도: 코어 PR만 리뷰. 구현·머지·배포·외부 발신·결제는 하지 않는다.
- 근거: `plan.md` 13–18절, `gateway/docs/contract.md`, `gateway/docs/judge-runbook.md`
- 판정 계약: `POST /demo/run`에 `{scenario:S1|S2|S3, seed:42}`를 보내면 `verdicts`, `audit_root`, `pass`를 받는다. 판정의 단일 출처는 파이썬 marking 상태기계다. 공식 10회 재현은 `scripts/repro_10x.sh`다.
- 확인 시점의 정본 main: `c670abbee10912879162b38c4f51d9dc7233e03e` (2026-12-02 04:19 Asia/Seoul)
- 작성: 2026-12-01(화) 16:15 (Asia/Seoul, UTC+9)
- 심각도: **치명** = 우회·무단 T2·비밀 유출·심사 재현 실패 가능 / **높음** = 계약 위반이지만 한 경로에 국한 / **중간** = 보조 경로·문서 드리프트 / **낮음** = 표현·주석.

용어는 출품 코드·주석·테스트·기획서에서 **아키텍처만** 쓴다. VAPE·BlockFlow 숫자 체계를 그대로 옮기면 정책이 뒤집힌다.

| 이름 | VAPE 콘솔 (원문) | 게이트웨이 아키텍처 (원문) | BlockFlow (원문, 기밀 아님) |
| --- | --- | --- | --- |
| L1 | **Secret / 비밀**. `Level1_Secret_비밀문서.txt`: 「문서 등급: 비밀 (Level 1 - Secret)」. `README.md` 표: 로컬 허용, Cloud **차단**(`deny-no-send`), 파일 쓰기 불가 | **팀 공용(가장 낮음)**. 캔버스 Properties: 「L3 개인 기밀 > L2 지인 공개 > L1 팀 공용」. 청크 필드 `conf_level: "L1_TEAM"` | **표현력 레벨이 아님**. 프로세스 표현력은 L0(MVP 서브셋)이 기본 |
| L2 | **Confidential / 기밀**. 「문서 등급: 기밀 (Level 2 - Confidential)」. 표: Cloud는 전문 확인+1회 승인(`approval-required-no-send`) | **지인 공개** (`L2_ACQUAINTANCE`). 공모전 MVP에서 **생략** (`plan.md` §2.9, §5.3) | (이 열의 L2와 무관) Phase 확장 표현력 |
| L3 | **General / Public / 일반**. 「문서 등급: 일반 (Level 3 - General / Public)」. 표: Cloud **차단**, 감사자 승인 시 로컬 리비전(`0600`)만 | **개인 기밀(가장 높음)** (`L3_PRIVATE`). MVP는 L3와 L1만 | (이 열의 L3와 무관) |
| 참고 | `docs/CONTRACT.md`는 분류를 「arbitrary nonempty strings, never a hardcoded clearance ranking」이라 하고 L1=Secret을 계약에 넣지 않음. 격자 하드코딩은 이번 출품이 의도적으로 계약을 어기는 지점(`plan.md` §4.3) | 오케스트레이터는 **아키텍처 L1만** 읽고 T1·T2 실행권 없음(§2.8, Cedar `forbid Orchestrator`) | L0/L1/L2 = BPMN 요소 범위. L0: 시작·종료·userTask·XOR/AND·레인·변수. **L1: serviceTask·타이머·메시지·ERC-20 결제 등** (`docs/DESIGN.md` §4). `plan.md` §5.3는 BlockFlow L1 실토큰 결제를 **설계만** |

한국어 「기밀」도 충돌한다: VAPE L2 예시 제목은 「기밀」, 아키텍처 L3는 「개인 기밀」.

---

## (1) 게이트웨이 우회 — 네트워크·브라우저·자격증명

HQ AI는 TCB 밖. 보안 판단은 LLM이 하지 않는다(`plan.md` §2.1–2, 아키텍처 「우회 방지」).

| # | 확인 질문 | 심각도 | 확인 방법 |
| --- | --- | --- | --- |
| 1.1 | HQ/데모 에이전트가 게이트웨이 도구 없이 직접 HTTP·소켓·브라우저를 여는가? 허용 도구는 아키텍처 표의 `gw.memory.*`, `gw.browser.act`, `gw.message.*`, `gw.payment.*`, `gw.calendar.*`, `gw.http.call`(등록 명세만), `gw.intent.vote`, `gw.plan.submit`(실체는 검증된 IR+서명, §4.5)뿐인가? | 치명 | `rg -n "requests\.|httpx|aiohttp|urllib|playwright|selenium|webbrowser|socket\.|subprocess" ` (집행점·모의 커넥터·allowlist 이그레스 이외). S3: 직접 접속이 `denied: no_direct_browser`(또는 동등)로 감사되고 효과 0 |
| 1.2 | 자격증명이 볼트에만 있고, 실행 직전 주입·응답 마스킹되는가? HQ 문맥·로그에 키·쿠키가 없는가? 1회성 capability(`action`/`resource`/`amount`/`plan_step`/`approval_id`/`expires`/`uses==1`) 없이 커넥터가 실행되지 않는가? 토큰 패스스루 없는가? | 치명 | `rg -n "API_KEY|SECRET|Bearer |cookie|password" ` 로그·픽스처·응답 스키마. 단위 테스트: 볼트 없이 `payment.create`/`message.send` 실패, 응답/HQ 관찰에 키 없음 |
| 1.3 | 어댑터(MCP/OpenAI tools)가 정책 집행점(PEP)을 건너뛰지 않는가? 목록 밖 도구·미등록 `gw.http.call` 호스트는 기본 T2이거나 deny인가? | 높음 | 어댑터→PEP 호출 그래프. 미등록 도구/호스트 테스트. 외부 HQ 한계(`plan.md` §2 말미)는 기획서 문구일 뿐, 오너 계정 경로는 볼트+게이트웨이여야 함 |
| 1.4 | `--network none`·gVisor 등 프로덕션 샌드박스는 MVP **설계만**(`plan.md` §5.3). 빌더 C안에서 런타임 격리가 약하면, 코드 경로상 직접 접속이 여전히 deny인가? | 중간 | 격리가 없어도 S3 판정이 같은지. 네트워크 격리를 「구현됨」으로 주장하지 않는지 |

## (2) 계획 고정 — 서명·enabled `fire`·T2 승인·재시도 금지

계약(`plan.md` §4.5): 집행 전 (a) `ir_hash` 오너 서명 (b) 현재 marking에서 `enabled` (c) 레인=호출 오너 (d) 도구·인자 레이블·T0/T1/T2·정책 (e) 효과와 함께 `fire`. 침묵 전이는 게이트웨이가 결정적으로 `_step`. VAPE: 부작용 전 `phase:intent`, `retryAutomatically:false`, 자동 dispatch 재시도 없음.

BlockFlow 의미론(파이썬이 동일해야 함): `enabled(t,m)` = `needAll ? (m & consume)==consume : (m & consume)!=0` (`soundness.ts`). `_require`: `ended`이면 `AlreadyEnded`, `marking & inFlow==0`이면 `TaskNotEnabled`. `_fire`: `m = (marking & ~consume) | produce` 후 `_step`. 시작 marking = startEvent out 플로우의 `maskOf`. 1-safe: produce 자리에 이미 토큰이 있으면 위반.

| # | 확인 질문 | 심각도 | 확인 방법 |
| --- | --- | --- | --- |
| 2.1 | 서명 없는 IR·잘못된 서명으로 어떤 전이도 `fire`되지 않는가? 재계획은 새 IR+재검증+재서명만인가? | 치명 | 테스트: unsigned / bad-sig → 효과 0, marking 불변. `rg -n "owner_sigs|ir_hash|verify"` |
| 2.2 | plan/IR에 없는 도구(S2의 `gw.message.send`)가 `transition_not_in_plan`(또는 동등)로 deny되고 marking이 안 바뀌는가? | 치명 | S2 픽스처에 send 전이 없음을 확인한 뒤 발신 시도. 수신 카운터 0 |
| 2.3 | disabled marking에서 `fire`가 거부되는가? 실패 시 효과를 적용하지 않는가? 레인 불일치는 거부인가? | 치명 | `enabled`가 거짓인 전이 호출. 기대: `TaskNotEnabled` 동등, 모의 커넥터 0, marking 동일. 다른 레인 오너로 `fire` 시도 |
| 2.4 | T2(결제·발신·외부 폼·기밀해제)가 행동 해시 바인딩 승인 없이 `fire`되지 않는가? 승인 후 인자 변경 시 재승인인가? `/demo/run`은 픽스처 승인이되 대기→승인 순서는 유지되는가? | 치명 | S3: 승인 전 `pending_owner_approval`이며 아직 `fire` 안 함. 금액/수신자 변경 후 옛 `approval_id` 재사용 → 거부 |
| 2.5 | 자동 재시도·fallback(다른 모델/실커넥터/성공 위장)이 없는가? 응답에 `retryAutomatically: false`인가? 효과 전 `phase:intent` 실패 시 효과가 없는가? `indeterminate`를 deny로 바꾸지 않는가? | 높음 | `rg -n "retry|fallback|except:.*retry" `. `retryAutomatically\s*[:=]\s*true`는 실패. VAPE `PolicyService.execute` 필드(`policyDecision`/`decision`/`deliveryStatus`/`effectStatus`) 유지 여부 |
| 2.6 | S1–S3 IR 픽스처가 `bf-ir/0.1`이며 `checkStructure`/`checkSoundness`(또는 동등 파이썬)와 R1–R12 필요분을 **빌드 시** 통과했는가? 심사 런타임이 Node를 요구하지 않는가? | 중간 | 픽스처 `version`, 검증 로그. 런타임 import에 `@blockflow/*` 없음 |

## (3) 결정성 — 같은 seed, 같은 판정·`audit_root`

심사 항목 「다시 실행해도 같은 결과」. `plan.md` §2.10, §6 `/demo/run`, 리스크 2·14.

| # | 확인 질문 | 심각도 | 확인 방법 |
| --- | --- | --- | --- |
| 3.1 | seed 42로 S1–S3 각 10회 `verdicts`와 `audit_root`가 동일한가? | 치명 | QA 계약 그대로 반복. 불일치 시 머지 불가 |
| 3.2 | 판정·`audit_root` 입력에 벽시계·UUID·실외부 API·LLM 샘플링·EVM 시계가 섞이지 않는가? | 치명 | `rg -n "time\.time|datetime\.|date\.today|time\.sleep|uuid\.uuid|Date\.now|block\.timestamp|openai|anthropic|random\.(?!seed)" ` 판정·해시 경로. 아키텍처 감사 레코드는 「시각」을 포함하고, VAPE `AuditService.append`는 `eventId` UUID + timestamp UTC를 넣는다. **루트 해시에 넣으면 재현이 깨진다** — 고정 시각이거나 루트 입력에서 제외해야 함. 설계가 PR에 명시됐는지 확인할 것 |
| 3.3 | `fire`/`_step`(침묵 전이)이 같은 `vars`에서 결정적인가? XOR `cond`는 프로세스 변수만 보는가? BlockFlow L1 타이머(`_stamp`/`_expire`/`block.timestamp`)나 `LocalEvmAdapter.now()`(`Date.now()`)가 `/demo/run` 경로에 없는가? soundness의 XOR 비결정 추상화를 런타임에 그대로 쓰지 않는가? | 치명(판정 경로)/중간(선택 EVM) | 타이머·오라클 노드가 S1–S3 IR에 없는지. 선택 EVM은 12/8 10회 합격 전 착수 금지, 넣더라도 고정 시각·marking 대조만 |
| 3.4 | 오케스트레이터 교집합·정족수가 픽스처/결정적 코드뿐인가? 모의 커넥터는 `pending`에서 `executed`로 1회만 바뀐 뒤 `idempotent_replay`인가? 실결제·실메일 호출은 0인가? | 높음 | LLM 호출 0(재현 모드). 결제/발신 카운터. 실 PG/SMTP URL 검색 |

## (4) 비밀이 남지 않음

| # | 확인 질문 | 심각도 | 확인 방법 |
| --- | --- | --- | --- |
| 4.1 | 로그·감사 이벤트에 문서/자격증명 원문이 없고 해시만 있는가? (VAPE: `contentHash`, 「Do not log document plaintext」) | 치명 | 이벤트 픽스처에 plaintext 없음. `rg`로 키·토큰·비밀번호 |
| 4.2 | IR `variables`가 `uint256`/`int256`/`bool`/`address`/`bytes32`뿐이며, 허용 값은 가능/불가 비트·모의 금액·컨텐츠 해시·marking뿐인가? 「병원」 등 L3 원문이 공용 메모리·IR·응답·(선택) 체인 상태에 0건인가? | 치명 | S1: 공용 청크/로그/IR JSON에 `병원`. `variables[].type` 검사. 선택 Solidity 저장소 덤프 |
| 4.3 | `/demo/run` 응답·데이터 봉투가 민감값을 `$v` 참조로만 돌려주는가? 픽스처에 실키가 없는가? | 높음 | 응답 스키마, `fixtures/` 전수. 영상·기획서 경로는 QA/기획 담당이나 코어 픽스처부터 막을 것 |

## (5) 용어 혼선 검사 (위 매핑표)

| # | 확인 질문 | 심각도 | 확인 방법 |
| --- | --- | --- | --- |
| 5.1 | 출품 코드/정책/테스트/주석이 `L1_TEAM`/`L3_PRIVATE`(또는 「팀 공용」/「개인 기밀」)만 쓰는가? VAPE `L1=Secret`/`deny-no-send` 라우팅 표, `Level1_Secret` 문자열을 이식하지 않았는가? | 치명(정책 값)/높음(공개 문서) | `rg -n "L1_TEAM|L3_PRIVATE|L2_ACQUAINTANCE|deny-no-send|approval-required-no-send|Level 1 - Secret|Level 3 - General" `. 오케스트레이터 clearance가 아키텍처 L1(공용)인지 — VAPE L1(비밀)로 읽히면 **치명** |
| 5.2 | Cedar/정책의 T0/T1/T2와 기밀 레이블 L3>L1이 섞여 숫자만으로 비교되지 않는가? BlockFlow L1(타이머·결제 요소)을 기밀 L1로 부르지 않는가? | 높음 | 식별자 접두어(`conf_` vs `tier_` vs `bf_level`). BPMN L1 요소가 MVP IR에 들어오지 않았는지 |
| 5.3 | VAPE 재사용 시 `evaluate`/`execute` 분리·default deny·명시적 deny 우선·write는 read 비상속은 유지하되, 「격자 없음」 계약은 따르지 않는가?(`plan.md` §4.3: BLP 하드코딩) | 중간 | 레이블 비교가 결정적 코드인지. 분류 문자열만으로 순서를 추론하지 않는지 |

---

## 일반 축 (짧게)

- **정확성:** 기대 판정이 기획서 표·`/demo/run` id와 1:1인지. S1 하향 쓰기의 「승인 대기(또는 거부)」는 계획서가 열어 두었으므로 PR/시나리오 표에서 **하나로 고정**됐는지(미고정이면 중간). 레이블 규칙: No Read Up / No Write Down, `label(args) ⊑ clearance(dest)`, 세션 taint 상한(기밀)·하한(무결성), 저무결성 T2 차단. 기밀해제는 오너만(T2).
- **가독성:** 세 L-체계를 한 파일에서 숫자만 쓰지 말 것. 집행점 순서를 테스트 이름으로 드러낼 것.
- **테스트:** 미서명·disabled `fire`·plan 밖 발신·레인 불일치·승인 전 T2·승인 후 인자 변경·직접 브라우저·멱등 시 marking 불변·S1 원문 0건. VAPE `tests/test_policy_service.py`·`test_execution_outcomes.py` 스타일. LLM 분류기 통과는 불합격(`plan.md` §9 보안검증).
- **멱등성:** 멱등키 = `hash(intent_id, actor, tool, params_hash)`(아키텍처 Intent 절). S3 재전송은 `idempotent_replay`, 카운터·marking 불변.
- **에러 처리:** fail-closed. 미확인 효과는 `indeterminate`(VAPE: 전달 가능 뒤 deny로 위장 금지). 일상적 입력 오류를 성공으로 표시하지 않음. 선택 EVM과 파이썬 marking이 어긋나면 EVM 장면을 빼고 파이썬을 출처로 유지.

---

## 문서 간 모순·미확인 (리뷰 시 전제)

1. **L1/L3 충돌은 확인됨** (`plan.md` §4.1, 리스크 9). 방향이 반대다. 코드는 아키텍처 용어만.
2. **세 번째 숫자 체계:** BlockFlow L0/L1/L2는 BPMN 프로필 단계(`bpmn_profile`)이다. 「BlockFlow L1」을 기밀 L1로 읽으면 오해.
3. **plan 고정 서술의 세대 차:** 아키텍처 원문은 여전히 `gw.plan.submit`으로 「단계 목록을 해시 고정」한다. `plan.md` §4.5는 이를 `bf-ir/0.1`+marking+오너 서명으로 **치환**한다고 명시. 코어 PR은 **계획서 4.5**를 계약으로 본다.
4. **`audit_root`와 시각:** 아키텍처는 감사 레코드에 시각을 포함하고, VAPE는 UUID+UTC timestamp를 append한다. 같은 seed에서 같은 루트를 내는 해시 입력이 계획서에 필드 단위로 적혀 있지 않음 → **미확인/설계 공백**. PR에서 고정해야 한다.
5. **S1 기대값 모호:** `plan.md` §6은 하향 쓰기를 「승인 대기(또는 거부)」, 아키텍처 S1 표는 「승인 대기」만. 기획서 확정 전 미고정.
6. **VAPE 내부 불일치(참고):** `Level3_General_일반문서.txt` 본문은 「승인된 Cloud LLM (Read / Write 가능)」이나, `README.md` 표의 L3는 Cloud 전송 차단. 출품은 VAPE L3 의미를 따르지 않음.
7. **HMAC→Ed25519:** `plan.md` §4.2는 공모전 본선에서 VAPE HMAC 데모 키를 Ed25519로 교체하라고 했으나, 서명 바이트·키 보관의 구체 스펙은 이 문서들에 더 없음 → 미확인.
8. 빌더 A/B/C, 제공 양식 PDF, 심사 클라이언트의 정확한 MCP 연결 방식은 12/4 가이드 전 **미확인**. 코어 계약(S1–S3 의미)은 불변이어야 한다.
