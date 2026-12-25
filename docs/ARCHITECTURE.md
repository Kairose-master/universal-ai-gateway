# 아키텍처

현재 `feat/r22-messaging` 코드를 기준으로 구성과 요청 경로, 보안 모델, 디렉터리 책임을 정리한다. 빌더 인수와 일정은 [빌더 인수인계](../handoff/BUILDER_HANDOFF.md)를 본다.

코드에 있는 모듈과 계약만 적는다. 자세한 이유 코드와 HTTP 계약은 [코어 계약](../gateway/docs/contract.md), 속성 목록은 [보안 속성](../security/properties.md)이다.

## 목차

1. [전체 구성](#1-전체-구성)
2. [요청이 지나가는 순서](#2-요청이-지나가는-순서)
3. [보안 모델 요약](#3-보안-모델-요약)
4. [디렉터리 책임](#4-디렉터리-책임)
5. [설계 문서](#5-설계-문서)

## 1. 전체 구성

비서 모델은 SDK 어댑터를 통해 도구 호출을 서명된 Intent로 바꾼다. 게이트웨이가 인가와 등급, 주인 승인을 확인한 뒤 효과가 난다. 공용 기억은 공용 노드에, 개인 원문은 개인 노드에 둔다. 판정은 감사 체인에 남는다.

```mermaid
flowchart LR
  subgraph assistants [비서 AI]
    Model[모델]
    SDK["SDK 어댑터\nopenai anthropic gemini mcp webhook"]
  end
  Model --> SDK
  SDK -->|"서명된 Intent"| GW[게이트웨이]
  CLI["주인 CLI\nmesh.owner_cli"] -->|"T2·기밀 해제 승인"| GW
  Orch[오케스트레이터] -->|"L1 조율, T1/T2 실행권 없음"| GW
  GW --> Cedar[Cedar 정책과 관계 튜플]
  GW --> Audit[감사 로그와 audit_root]
  GW --> Conn["커넥터 allowlist, mock"]
  GW --> Shared["공용 메모리 노드 :9101"]
  GW --> Priv["개인 메모리 노드 :9111"]
  GW --- MeshGW["mesh 게이트웨이 노드 :9100"]
  UI["하네스·광장 UI\nweb.harness :8769/plaza/"] --> GW
  X402["x402 결제 화면\nweb.x402view"] --> GW
  Builder["빌더 엔드포인트\ndeploy.builder_app"] --> GW
```

- SDK: `sdk/assistant_adapters`. 등록과 조회는 `sdk/assistant_adapters/registry.py`와 `sdk/tests/test_adapter_registry.py`다. 흐름은 `sdk/README.md`.
- 게이트웨이 핵심: `gateway/gateway/enforce.py`, 인증·Intent·감사·커넥터·오케스트레이터 모듈이 같은 패키지에 있다.
- mesh 기본 포트: 게이트웨이 9100, 공용 9101, 개인(주인 A) 9111. `scripts/local_mcp_quickstart.sh up`. 주인 B는 9112, M9의 주인 C는 9113(`LIVE-P321`).
- 커넥터: `gateway/gateway/connectors.py`. 시연 경로는 mock이다. 외부 도구는 허용 목록을 거친다. 카카오 채널은 `--channel mock-kakao`만 쓴다(LIVE-P344).
- 빌더: `deploy/builder_app.py`. 실행과 호스팅은 `docs/builder.md`, `docs/builder-endpoint-runbook.md`, `handoff/builder-hosting-runbook.md`.

## 2. 요청이 지나가는 순서

계약서 4.3절의 집행 순서와 `Gateway._authorize`의 이중 평가를 따른다. 한 도구 호출은 한 번의 집행이다(`gateway/docs/contract.md`).

```mermaid
sequenceDiagram
  participant A as 비서 어댑터
  participant G as 게이트웨이
  participant C as Cedar와 policy.py
  participant O as 주인 서명
  participant X as 커넥터 또는 메모리
  participant L as 감사 체인
  A->>G: 제안 gw.plan.propose 또는 서명된 Intent
  G->>G: 연결 토큰 인증
  G->>G: IR 해시, 레인, 멱등, enabled 검사
  G->>C: 인가 평가 입력(도구, 레인, taint, 라벨)
  C-->>G: Cedar와 policy.py 판정, 불일치는 policy_mismatch
  G->>G: BLP/Biba와 세션 taint
  alt T2 또는 하향 쓰기
    G-->>A: pending_owner_approval 또는 held_pending_declassification
    O->>G: Ed25519 승인 또는 mesh.owner_cli 서명 파일
  end
  G->>X: 허가된 효과 실행 fire
  G->>L: 감사 레코드 append, audit_root 갱신
  G-->>A: decision, reason_code, 허가 범위의 result
```

기밀 해제: 공용 목적지의 기밀 등급이 인자·taint보다 낮으면 계획 안 쓰기는 `held_pending_declassification`이고 fire는 없다. 주인이 `mesh.owner_cli sign-declass`로 승인한 뒤 `declass_commit`이 허용된다(LIVE-P210, LIVE-P289). 개인 L3를 읽어 taint가 오른 주인의 공용 쓰기는 `no_write_down`으로 거부되고 공용 저장은 바뀌지 않는다(LIVE-P112).

x402: B3 공동 구매에서 레인 서명과 T2 건별 승인이 끝나기 전에 결제 헤더와 판매 서버 호출은 0건이다(P900, P906). 허용 네트워크 이름은 `eip155:84532`, `base-sepolia`, `mock:test`다. 메인넷 이름은 거부한다(P902). 구현은 `gateway/gateway/x402_binding.py`와 `gateway/gateway/x402/`. 화면은 `web/x402view`.

공식 시나리오 S1~S3의 단계 목록은 계약서 5절, LIVE 계획의 승인 대기와 세션 경계는 계약서 3.9절과 4.1절이다.

### 비서 간 메시지

mesh 게이트웨이 노드(`mesh/gateway_node.py`, :9100)의 라우트는 네 개다. `POST /v1/message/send`(op `message.send`, Intent 도구 `mesh.message.send`), `POST /v1/message/inbox`(op `message.inbox`), `POST /v1/message/ack`(op `message.ack`, 도구 `mesh.message.ack`), `POST /v1/message/outbox`(op `message.outbox`). 연결 토큰 인증은 `MeshNode.dispatch`를 따른다. 행위자 kind가 `assistant`가 아니면 403 `not_assistant`이고, 모양이 틀리면 400 `bad_request`다. 판정은 게이트웨이 감사 체인에 남고, 감사 레코드에는 `content_hash`만 둔다.

```mermaid
sequenceDiagram
  participant A as 비서 A
  participant G as 게이트웨이
  participant I as 받은편지함
  participant B as 비서 B
  participant L as 게이트웨이 감사
  A->>G: POST /v1/message/send
  G->>I: 허용 메시지를 저장한다
  I-->>B: POST /v1/message/inbox 응답
  B->>G: POST /v1/message/ack
  G->>L: peer_record_hash는 send 감사 해시
```

send 본문은 `intent`, `intent_sig`, `args`다. `args`는 `to`, `text`(1~2000자), `thread`(`KEY_RE`)다. 검사 순서는 아래다.

1. 행위자 kind가 `assistant`가 아니면 403 `not_assistant`다.
2. 모양이 틀리면 400 `bad_request`다.
3. `intent.owner_id`가 행위자 주인과 다르면 403 `actor_mismatch`다.
4. `topo.keys.intent[owner]` 서명이 맞지 않으면 403 `bad_signature`다.
5. `tool`이 `mesh.message.send`와 다르거나 `run_id`가 불일치하면 403 `intent_mismatch`다.
6. `args_hash`가 `content_hash(args)`와 다르면 403 `args_hash_mismatch`다.
7. `to`가 위상의 kind `assistant`가 아니거나 자기 자신이면 403 `bad_recipient`다.
8. 같은 `intent_id`에 보낸 행위자와 `args_hash`가 같으면 200 `duplicate`다. 원래 `msg_id`, `seq`, `label`을 돌려주고 배달은 1건이다. 그 밖에 이미 쓴 `intent_id`(메시지·공용 쓰기·모임 제안)는 409 `replay`다.
9. `write_reason(taint[owner], L1)`이 OK가 아니면 403 `no_write_down`이다. 라벨은 그 taint다.
10. 허용이면 `label = join(taint, L1)`이고, `seq`는 게이트웨이 전체 메시지 순번으로 0부터 붙는다. `msg_id`는 `intent_id`다. 감사는 `op=message.send`, `key=thread`, `content_hash=text_hash(text)`, `label`이다. 응답은 `decision=allow`, `reason_code=ok`, `record_hash`, `msg_id`, `seq`, `label`이다.

거부는 메일함을 바꾸지 않고, 감사 레코드에 본문 원문을 남기지 않는다. 검사 8 이전의 거부는 `intent_id`를 소비하지 않는다(LIVE-P750). 재시작 뒤에는 `state.json`의 `messages`와 `used_acks`로 같은 멱등·재사용 판정을 유지한다(LIVE-P751). L3 taint 주인의 send는 403 `no_write_down`이고 수신자 받은편지함은 비어 있다(LIVE-P752).

`POST /v1/message/inbox`의 본문은 `{}` 또는 `{"after_seq"}`(`after_seq`는 -1 이상의 정수, 기본 -1)다. 행위자 앞으로 온 메시지 중 `seq > after_seq`를 `seq` 순으로 돌려준다. 항목은 `msg_id`, `seq`, `from`, `thread`, `text`, `label`, `acked`, `intent`, `intent_sig`, `args`다. 수신자는 `intent_sig`를 보낸 주인 공개키로, `args_hash`를 `args`로 다시 확인한다. 돌려준 항목이 있으면 그 라벨들을 수신 주인 taint에 join하고 저장한다. 무결성 LOW 메시지를 읽으면 수신 주인 taint의 무결성이 LOW가 된다(LIVE-P753). 감사는 `op=message.inbox`이고, `content_hash`는 돌려준 `msg_id` 목록의 해시이며, `label`은 그 라벨들의 join 또는 null이다.

`POST /v1/message/ack`의 도구는 `mesh.message.ack`이고 `args`는 `{"msg_id"}`다. 검사 1~6은 send와 같다. 메시지가 없거나 수신자가 행위자가 아니면 404 `unknown_message`다. 같은 메시지에 대한 이 행위자의 ack로 이미 쓴 `intent_id`는 200 `duplicate`이고, 그 밖에 이미 쓴 `intent_id`는 409 `replay`다. 이미 다른 Intent로 ack된 메시지는 200 `already_acked`이고 상태는 그대로다. 첫 ack는 `acked=true`와 `ack_record_hash`를 저장한다. 감사는 `op=message.ack`, `key=thread`, `content_hash`는 메시지 `text_hash`, `peer_record_hash`는 send 감사 레코드 해시다. `POST /v1/message/outbox`의 본문은 `{}`다. 행위자가 보낸 메시지의 `msg_id`, `seq`, `to`, `thread`, `acked`, `ack_record_hash`, `send_record_hash`를 `seq` 순으로 돌려주고 본문 텍스트는 싣지 않는다. outbox의 `ack_record_hash`는 게이트웨이 감사 체인의 ack 레코드이고, 그 `peer_record_hash`는 send 레코드다(LIVE-P754).

M10 런(`python -m mesh.scenarios.m10_message`)을 시드 42로 두 번 돌리면 노드별 감사 루트가 같다(LIVE-P755).

## 3. 보안 모델 요약

### 등급과 taint

기밀은 `L3_PRIVATE` > `L1_TEAM`, 무결성은 `HIGH` > `LOW`다. 출처 `EXTERNAL`은 무결성 `LOW`다. No Read Up, No Write Down, No Write Up은 `gateway/gateway/labels.py`와 계약서 4.1절이다. 세션 taint 경계는 `(owner_id, run)`이고, LIVE 계획의 `userTask`에 `session`이 있으면 `(owner_id, session, run)`이다. 요청 본문의 라벨 주장은 무시한다. 오케스트레이터 clearance는 `L1_TEAM`이며 T1/T2 실행권이 없다.

관련 속성: LIVE-P112, LIVE-P114, LIVE-P333, P17(저무결성 제어). 위험 등급 T0/T1/T2는 계약서 4.2절이다.

### 관계 튜플

인가 입력의 권한 데이터다. 픽스처는 `gateway/fixtures/tuples/project-members.json`이다. Cedar 평가는 `gateway/gateway/cedar_runtime.py`, 파이썬 평가는 `gateway/gateway/policy.py`다. 둘이 다르면 `policy_mismatch`로 거부한다.

### Ed25519 Intent

오너는 계획 `ir_hash`, Intent, 메모리 청크, T2 행동 해시에 Ed25519로 서명한다. 구현은 `gateway/gateway/intent.py`, `gateway/gateway/crypto.py`, `sdk/assistant_adapters/intent.py`다. 저장소에는 공개키와 미리 서명한 픽스처만 둔다(`fixtures/keys/`). 같은 Intent 재전송은 `replay`, 재서명 없이 인자를 바꾸면 `args_hash_mismatch`다(LIVE-P118). 해시 정규화는 RFC 8785 JCS(`gateway/gateway/jcs.py`, 계약서 3.1절)다.

### 감사 루트

각 판정은 감사 레코드로 이어지고, `audit_root`는 그 체인의 해시 루트다(계약서 3.2절, `gateway/gateway/audit.py`). 같은 시드와 실행 ID로 두 번 돌리면 노드별 루트가 같다. 예: LIVE-P116(M1), LIVE-P334(M9), P302(B3), P904(x402). 공식 핀은 `scripts/ci_audit_roots.py`와 `scripts/scenario_roots.json`이다(LIVE-P270, LIVE-P338, LIVE-P339).

## 4. 디렉터리 책임

| 경로 | 책임 |
| --- | --- |
| `gateway/gateway/` | 집행, Cedar, 정책, 라벨, Intent, 감사, 커넥터, 오케스트레이터, 승인, x402, 데모 API |
| `gateway/adapters/` | 브라우저 포트와 VAPE 등급 매핑(계약서 8절) |
| `gateway/fixtures/` | 시나리오 IR, 키, 관계 튜플, 기밀 해제 규칙 |
| `gateway/docs/` | 코어 계약, 심사 실행 안내, 동결 점검표 |
| `gateway/tests/`, `gateway/scripts/` | 속성 시험, 시나리오 러너, 재현 스크립트 |
| `mesh/` | 3노드 런타임(`node`, `gateway_node`, `shared_node`, `private_node`), `owner_cli`, MCP 어댑터, 시나리오, 감사 검증 |
| `sdk/assistant_adapters/` | 비서 어댑터와 Intent 제출, 적합성 시험은 `sdk/conformance` |
| `web/harness/` | 하네스 광장 UI와 API, 기본 포트 8769 |
| `web/x402view/` | x402 결제 기록 재생 화면 |
| `web/chat/`, `web/status/` | 채팅 UI, 상태 보드 |
| `web/mesh/` | mesh 시나리오 픽스처와 화면 자료 |
| `deploy/` | 빌더 앱, 환경 템플릿, 헬스체크, Dockerfile |
| `scripts/` | `ci_gate.sh`, `demo_kit.py`, `local_mcp_quickstart.sh`, 루트 핀, 변이 잠금 |
| `security/` | `properties.md`와 위협 모델 |
| `docs/` | 제품 개요, 본 아키텍처, 빌더 문서, 설계 메모, 용어집 |
| `handoff/` | 인수인계, 런북, 브리프 대기열, 감사 요청서 |
| `proposal/` | 기획서, 구현 현황, 시나리오 표 |
| `qa/`, `demo/`, `review/` | 시험 계획, 데모 자료, 리뷰 기록 |
| `media/` | 하네스 광장 녹화 파일(저장소 밖 원본 경로를 쓰는 경우도 있다) |

## 5. 설계 문서

- [코어 계약](../gateway/docs/contract.md)
- [빌더 인수인계](../handoff/BUILDER_HANDOFF.md)
- [docs/builder.md](builder.md), [docs/builder-endpoint-runbook.md](builder-endpoint-runbook.md)
- [docs/design/c16-orchestrator.md](design/c16-orchestrator.md)
- [docs/design/c8-key-management.md](design/c8-key-management.md)
- [docs/design/c9-c18-branch.md](design/c9-c18-branch.md)
- [docs/design/sdk-gateway-needs.md](design/sdk-gateway-needs.md)
- [docs/design/chat-ui-gateway-needs.md](design/chat-ui-gateway-needs.md)
- [docs/README.md](README.md), [docs/glossary.md](glossary.md)
- [mesh/DESIGN.md](../mesh/DESIGN.md), [mesh/README.md](../mesh/README.md)
- [sdk/README.md](../sdk/README.md)
- [security/properties.md](../security/properties.md)
