# 에이전트 메시징 아키텍처 연계 (Agent Messaging Architecture Link)

> **English summary:** This document maps the security concepts in the companion monograph [*Agent Messaging Architecture*](https://kairose-master.github.io/agent-messaging-architecture/en/) (and its [case-study wiki entry](https://kairose-master.github.io/agent-messaging-architecture/en/wiki/universal-ai-gateway/)) to exact modules, symbols, and tests in `universal-ai-gateway`. It records what is implemented, what is partial or different, and what is absent—followed by a clearly labeled design proposal (not yet implemented) for routing incoming agent-to-agent messages through this gateway.

이 문서는 동반 기술서·위키인 [에이전트 메시징 아키텍처(한국어)](https://kairose-master.github.io/agent-messaging-architecture/ko/) ([영문판](https://kairose-master.github.io/agent-messaging-architecture/en/))의 핵심 개념을 이 저장소(`universal-ai-gateway`)의 실제 코드와 테스트에 1:1로 대응시킨다. 반대로 위키 쪽에서 이 저장소를 다룬 사례 연구는 [범용 AI 게이트웨이 사례 연구(KO)](https://kairose-master.github.io/agent-messaging-architecture/ko/wiki/universal-ai-gateway/) / [EN](https://kairose-master.github.io/agent-messaging-architecture/en/wiki/universal-ai-gateway/)에서 볼 수 있다.

코드와 테스트에서 직접 확인한 사실만 적으며, 아직 구현되지 않은 연계 경로는 마지막 절에 **제안(미구현)**으로 분리해 표기한다.

---

## 1. 개념–구현–테스트 대조표

| 아키텍처 위키 개념 | 이 저장소의 동작 | 파일·심볼 | 확인 테스트 | 상태 |
|---|---|---|---|---|
| [Bell–LaPadula](https://kairose-master.github.io/agent-messaging-architecture/ko/wiki/bell-lapadula/) · [★-속성(No Write Down)](https://kairose-master.github.io/agent-messaging-architecture/ko/wiki/star-property/) · [격자 모델](https://kairose-master.github.io/agent-messaging-architecture/ko/wiki/lattice-model/) | 기밀 등급 격자(`L1_TEAM < L2_ACQUAINTANCE < L3_PRIVATE`, 실행 기본은 `L1_TEAM`·`L3_PRIVATE`) 위에서 `join_labels`로 상한을 계산하고 `NO_READ_UP`·`NO_WRITE_DOWN`을 거부한다. | `gateway/gateway/types.py` (`ConfLevel`), `gateway/gateway/labels.py` (`Label`, `join_labels`, `flows_to`, `read_reason`, `require_readable`, `merge_label`, `write_reason`) | `gateway/tests/test_s14_blp_properties.py`, `gateway/tests/test_s1_properties.py`, `gateway/tests/test_s2_properties.py` | 구현됨 |
| [Biba 무결성](https://kairose-master.github.io/agent-messaging-architecture/ko/wiki/biba/) · [출처(Provenance)](https://kairose-master.github.io/agent-messaging-architecture/ko/wiki/provenance/) | `Provenance.EXTERNAL` 입력은 자동으로 `IntegLevel.LOW`로 강등되고, 저무결성 상태의 제자리 덮어쓰기(`NO_WRITE_UP`)와 고위험 실행(`LOW_INTEGRITY_T2`, `LOW_INTEGRITY_CONTROL`)을 차단한다. | `gateway/gateway/labels.py` (`Label.__post_init__`, `write_reason`), `gateway/gateway/policy.py` (`evaluate`), `gateway/gateway/enforce.py` (`Gateway._raise_external_taint`, `Gateway._external_label`) | `gateway/tests/test_s2_properties.py`, `gateway/tests/test_s3_properties.py`, `gateway/tests/test_s14_blp_properties.py` | 구현됨 |
| [오염 추적(Taint Tracking)](https://kairose-master.github.io/agent-messaging-architecture/ko/wiki/taint-tracking/) | 행위자별(및 세션별) 실행 오염 상태를 누적해 읽은 자료의 기밀 상한과 무결성 하한을 유지하고, 외부 쓰기·메시지 송신 전에 검사한다. | `gateway/gateway/labels.py` (`Taint.observe`, `Taint.read`), `gateway/gateway/enforce.py` (`Gateway.taint`, `Gateway.session_taint`, `Gateway.actor_taint`), `mesh/gateway_node.py` (`GatewayNode.taint_report`) | `gateway/tests/test_s1_properties.py`, `gateway/tests/test_s2_properties.py`, `gateway/tests/live/test_c4_session_split.py` | 구현됨 |
| [읽기·쓰기 세션 분리](https://kairose-master.github.io/agent-messaging-architecture/ko/wiki/read-write-session-separation/) | `LiveGateway`는 서명된 계획 노드의 `session`(`read`/`write`)별로 별도 오염 상태를 유지하고, 쓰기 세션 T2 보류 시 읽기 세션 무결성을 caveat으로 남긴다. (공식 데모 기본 `Gateway._session_of`는 세션을 나누지 않는다.) | `gateway/gateway/live.py` (`LiveGateway._session_of`), `gateway/gateway/enforce.py` (`Gateway.session_taint`, `Gateway._joined_actor_taint`) | `gateway/tests/live/test_c4_session_split.py`, `gateway/tests/live/test_c4_owner_review_session.py` | 구현됨 |
| [명시적 기밀 해제](https://kairose-master.github.io/agent-messaging-architecture/ko/wiki/declassification/) | 결정론적 규칙(`busyfree-bits.v1`)으로 가용 시간 비트만 추출하거나, 보류(`HELD_PENDING_DECLASSIFICATION`) 후 소유자 Ed25519 서명으로 기밀 해제를 허가한다. | `gateway/gateway/policy.py` (`BUSYFREE_RULE`, `busyfree_bits`, `declassification_payload`, `declassification_reason`), `mesh/gateway_node.py` (`GatewayNode.declassify`) | `gateway/tests/test_s1_properties.py`, `gateway/tests/test_c11_leak_bits.py`, `mesh/tests/test_flow.py` | 구현됨 |
| [T2 승인 게이트](https://kairose-master.github.io/agent-messaging-architecture/ko/wiki/t2-approval-gate/) · [소유자 승인 게이트](https://kairose-master.github.io/agent-messaging-architecture/ko/wiki/owner-approval-gate/) | 고위험 도구 호출은 `PENDING_OWNER_APPROVAL`로 멈추고, `action_hash`와 소유자 Ed25519 서명·만료 시퀀스·보류 상한·속도 제한을 검증한 뒤에만 실행한다. | `gateway/gateway/approval.py` (`action_hash`, `verify_approval`, `PendingStore`, `ApprovalService`), `gateway/gateway/policy.py` (`approval_reason`), `gateway/gateway/enforce.py` (`Gateway.grant`), `gateway/gateway/owner_keys.py` (`OwnerKeyManager`) | `gateway/tests/test_approval.py`, `gateway/tests/test_s3_properties.py`, `gateway/tests/live/test_c8_owner_keys.py` | 구현됨 |
| [능력 제어(CaMeL)와 서명된 계획 IR](https://kairose-master.github.io/agent-messaging-architecture/ko/wiki/camel/) | 일회용 `Capability`(`uses=1`, 만료, 리소스·금액·해시 caveat)와 서명된 `PlanIR` 전이 기계로 실행을 제한하고, Cedar와 `policy.py`를 이중 평가해 불일치 시 `POLICY_MISMATCH`로 차단한다. 오케스트레이터는 실행권이 없다(`ORCHESTRATOR_NO_EXEC`). | `gateway/gateway/approval.py` (`Capability`, `CapabilityStore`), `gateway/gateway/plan_ir.py` (`PlanIR`, `Transition`), `gateway/gateway/cedar_runtime.py` (`authorize`), `gateway/gateway/orchestrator.py` (`OrchestratedLiveGateway`) | `gateway/tests/test_approval.py`, `gateway/tests/test_cedar_properties.py`, `gateway/tests/test_c1_properties.py`, `gateway/tests/live/test_c16_orchestrator.py` | 구현됨 |
| [봉쇄 문제](https://kairose-master.github.io/agent-messaging-architecture/ko/wiki/confinement-problem/) · [간접 프롬프트 인젝션](https://kairose-master.github.io/agent-messaging-architecture/ko/wiki/indirect-prompt-injection/) | 직접 브라우저·HTTP 호출(`NO_DIRECT_BROWSER`, `NO_DIRECT_HTTP`)을 금지하고 허용된 커넥터·외부 MCP 정의 해시 고정(`EXTERNAL_MCP_DEFINITION_CHANGED`)과 메모리 격리(`quarantine_and_revoke`)를 강제한다. (타이밍 등 부채널 봉쇄는 범위 밖이다.) | `gateway/gateway/types.py` (`direct_access_reason`), `gateway/gateway/connectors.py` (`Connectors`, `mask_secrets`), `gateway/gateway/external_mcp.py`, `gateway/gateway/enforce.py` (`Gateway.quarantine_and_revoke`) | `gateway/tests/test_s2_properties.py`, `gateway/tests/test_mcp_properties.py`, `gateway/tests/test_host_check.py` | 구현됨 |
| 결제 결속 (x402 + T2 승인) | 테스트넷·모의 네트워크만 허용하고 메인넷을 거부하며, T2 승인의 금액·수취인·네트워크 조건 해시(`approval_terms_hash`)를 x402 결제 논스에 결속한다. | `gateway/gateway/x402_binding.py` (`network_decision`, `approval_terms_hash`, `payment_nonce`, `X402Session`, `effect`) | `gateway/tests/test_x402_binding.py`, `gateway/tests/test_scenario_b3.py`, `gateway/tests/x402/test_properties.py` | 구현됨 |
| [감사 가능한 인과 로그](https://kairose-master.github.io/agent-messaging-architecture/ko/wiki/causal-log/) | 선형 SHA-256 해시 체인(`audit_root`), 비밀값·원문 키 금지(`FORBIDDEN_KEYS`), 파일 기록 실패 시 fail-closed, 그리고 mesh의 send↔ack 1-hop `peer_record_hash` 연결은 구현했다. 다만 책 6장이 요구하는 다중 부모(multi-parent) 컨텍스트 윈도우 Provenance DAG는 없다. | `gateway/gateway/audit.py` (`AuditLog`, `chain_hash`, `verify_chain`, `FORBIDDEN_KEYS`), `gateway/gateway/audit_file.py`, `mesh/gateway_node.py` (`message_ack`) | `gateway/tests/live/test_audit_persist.py`, `mesh/tests/test_message_props.py` | 다르게 구현 |
| [에이전틱 메시징](https://kairose-master.github.io/agent-messaging-architecture/ko/wiki/agentic-messaging/) · 재전송 방지 | 단일 mesh 게이트웨이 노드(`:9100`)가 서명된 Intent(`mesh.message.send`, `mesh.message.ack`)를 검증하고 `used_intents`로 재생을 거부(`409 replay`)하며 송신측 `write_reason(taint, L1)`을 검사한다. 수신측 자동 오염 전파나 분산 피어 간 직접 교환은 없다. | `mesh/messaging.py` (`valid_message_intent`, `new_message`), `mesh/gateway_node.py` (`GatewayNode.message_send`, `message_inbox`, `message_ack`) | `mesh/tests/test_message_props.py`, `mesh/tests/test_scenario_m10.py` | 일부 |
| [Noise XX](https://kairose-master.github.io/agent-messaging-architecture/ko/wiki/noise-xx/) · [Double Ratchet](https://kairose-master.github.io/agent-messaging-architecture/ko/wiki/double-ratchet/) · [MLS](https://kairose-master.github.io/agent-messaging-architecture/ko/wiki/mls/) | 로컬 HTTP, 정적 연결 토큰(`GATEWAY_CONNECTION_TOKEN`), 페이로드 단위 Ed25519 서명만 사용한다. 종단 간 암호화 전송 계층(Noise XX 핸드셰이크, 전방 비밀성 세션 키)은 없다. | — | — | 없음 |
| [소유자 서명 로스터](https://kairose-master.github.io/agent-messaging-architecture/ko/wiki/owner-signed-roster/) · [봇 인증서](https://kairose-master.github.io/agent-messaging-architecture/ko/wiki/bot-cert/) · [피어 방 격리](https://kairose-master.github.io/agent-messaging-architecture/ko/wiki/peer-room-isolation/) · [봇 루프 방지](https://kairose-master.github.io/agent-messaging-architecture/ko/wiki/bot-loop-prevention/) | 고정된 행위자(`owner-A`, `owner-B`, `owner-C`, `orchestrator`)와 정적 토폴로지 키 표(`topo["keys"]`)를 쓴다. 동적 로스터·`BotCert` 위임 체인·기본값 무맥락 피어 방 격리·봇 핑퐁 루프 방지 상태머신은 없다. | — | — | 없음 |
| [분산 레이블 모델(DLM)](https://kairose-master.github.io/agent-messaging-architecture/ko/wiki/decentralized-label-model/) · 공동 관찰(Joint Observation) · 교차 홉 취소 | 공용 노드의 원저자 철회(`mesh/shared_node.py`의 `REVOKE_TOOL`)는 있으나, 여러 메시지의 결합 노출을 계산하는 공동 관찰 원장이나 분산 피어 간 다중 홉 취소 전파는 없다. | `mesh/shared_node.py` (`SharedNode`, `REVOKE_TOOL`) | `mesh/tests/test_shared_commit.py` | 없음 |

요약하면, 14개 항목 가운데 **9개 구현됨**, **1개 일부**, **1개 다르게 구현**, **3개 없음**이다.

---

## 2. 설계와 구현 사이의 핵심 격차

이 저장소는 한 사람의 비서 AI(또는 로컬 시연용 고정 3인 소유자)가 도구·기억·결제를 호출할 때 지켜야 할 **단일 게이트웨이 집행 경계**에 집중한다. 반면 *에이전트 메시징 아키텍처*가 다루는 대상은 서로 다른 소유자의 에이전트가 네트워크를 넘어 협업하는 **다중 주체 메시징**이다. 그 차이에서 세 가지 중요한 공백이 생긴다.

1. **전송 계층과 동적 신원의 공백:** 현재 통신은 로컬 루프백 HTTP와 정적 토큰 표, 정적 토폴로지 키에 의존한다. 조직이나 계정이 다른 피어가 동적으로 합류·탈퇴할 때 필요한 Noise XX 상호 인증, 소유자 서명 로스터, 봇 인증서(`BotCert`) 검증이 없다.
2. **선형 감사 체인 vs 다중 부모 인과 로그·방 격리:** `AuditLog`는 순차 해시 체인이라 "특정 외부 발화가 어떤 수신 메시지들과 어떤 로컬 기억 읽기를 거쳐 생성되었는지"를 인과 그래프로 추적하기 어렵다. 또한 다중 소유자 대화방에서 기본값 무맥락 세션을 강제하거나 봇 간 자동 응답 루프를 끊는 상태머신도 빠져 있다.
3. **공동 관찰(Joint Observation)과 분산 취소 부재:** 현재 기밀 해제는 개별 항목의 `busyfree-bits.v1` 규칙이나 소유자 서명 1건 단위로 판정한다. 여러 비서가 주고받은 조각 메시지가 합쳐져 비밀이 드러나는 공동 관찰 문제나, 이미 전달된 권한·기억을 여러 홉에 걸쳐 회수하는 프로토콜은 다루지 않는다.

---

## 3. [설계 제안 · 미구현] 수신 에이전트 메시지의 게이트웨이 통과 경로

> **주의:** 아래 절은 향후 두 아키텍처를 결합할 때의 **설계 제안**이며, 현재 `universal-ai-gateway` 코드에는 구현되어 있지 않다.

외부 에이전트(예: BotArk PeerSync 피어)에서 들어오는 메시지를 이 게이트웨이의 정책·승인·감사 파이프라인으로 통과시키려면 다음 6단계를 거치도록 연결할 수 있다.

```text
[외부 피어 메시지]
  1. 신원·전송 검증 (Noise XX 정적 키 + 소유자 서명 로스터 / BotCert + 루프 홉 한도)
        ↓
  2. 초기 라벨 부여 (ConfLevel = 방/피어 등급, IntegLevel = LOW, Provenance = EXTERNAL)
        ↓
  3. 세션 오염 전파 (수신 전용 read 세션 taint 갱신; 로컬 쓰기 세션과 격리)
        ↓
  4. 이중 정책 판정 (Cedar + policy.py: No Write Down / LOW_INTEGRITY_T2 / 기밀 해제 규칙)
        ↓
  5. 소유자 승인 게이트 (외부 답장·결제·기밀 하향 시 T2 보류 → action_hash 결속 Ed25519 승인 → 1회용 Capability)
        ↓
  6. 영수증 환류 (실행 결과 해시와 부모 이벤트 해시 parents[]를 인과 로그 DAG에 기록하고 피어 ack로 반환)
```

### 이미 있는 구성 요소 (재사용 가능)
- **라벨·오염·읽기/쓰기 세션 분리:** `Label(Provenance.EXTERNAL)`의 자동 `IntegLevel.LOW` 강등(`labels.py`), `LiveGateway._session_of`의 `read`/`write` 세션 오염 분리(`live.py`).
- **이중 정책 평가와 T2 승인·능력 토큰:** Cedar + `policy.py` 이중 판정(`enforce.py`), `action_hash` 기반 Ed25519 소유자 승인(`approval.py`, `owner_keys.py`), 일회용 `Capability`.
- **서명된 메시지 Intent와 재생 방지:** `mesh/gateway_node.py`의 `message_send`·`message_ack` 서명 검증, `used_intents` 재생 거부, `peer_record_hash` 1-hop 영수증 연결.

### 새로 추가해야 할 구성 요소 (미구현)
- **전송·신원 어댑터:** Noise XX 세션 종단과 소유자 서명 로스터·`BotCert` 검증기, 그리고 메시지 헤더의 `hop_count`/`turn_budget` 기반 루프 차단기.
- **수신측 자동 오염 연결:** `mesh/gateway_node.py`의 `message_inbox`가 메시지를 반환할 때 수신 소유자의 `read` 세션 taint에 `EXTERNAL` 라벨을 자동 `observe()`하도록 연결하는 훅.
- **다중 부모 인과 로그 확장:** `AuditLog` 레코드에 선택적 `parents: list[str]` 필드를 추가해 `send_record_hash`·로컬 읽기 해시·T2 승인 해시·외부 전송 영수증을 하나의 Provenance DAG로 묶는 스키마와 검증기.

---

## 관련 페이지

- [에이전트 메시징 아키텍처 홈 (KO)](https://kairose-master.github.io/agent-messaging-architecture/ko/) · [EN](https://kairose-master.github.io/agent-messaging-architecture/en/)
- [사례 연구: 범용 AI 게이트웨이 (KO)](https://kairose-master.github.io/agent-messaging-architecture/ko/wiki/universal-ai-gateway/) · [EN](https://kairose-master.github.io/agent-messaging-architecture/en/wiki/universal-ai-gateway/)
- [8장. 사례 연구: BotArk PeerSync와 범용 AI 게이트웨이 패턴 (KO)](https://kairose-master.github.io/agent-messaging-architecture/ko/chapters/ch08-case-study-peersync/) · [EN](https://kairose-master.github.io/agent-messaging-architecture/en/chapters/ch08-case-study-peersync/)
- [6장. 기밀 해제와 감사 가능한 인과 로그 (KO)](https://kairose-master.github.io/agent-messaging-architecture/ko/chapters/ch06-declassification-and-causal-logs/) · [EN](https://kairose-master.github.io/agent-messaging-architecture/en/chapters/ch06-declassification-and-causal-logs/)
