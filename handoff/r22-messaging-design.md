# r22 에이전트 메시징 설계

기준: `feat/r21-multihost` e9bd3353. mesh 게이트웨이 노드(`mesh/gateway_node.py`)에 비서 간 직접 메시지 경로를 더한다. 기존 경로(`/v1/memory/write`, `/v1/taint`, `/v1/declassify`, `/v1/meetup/propose`)와 기존 시나리오 감사 루트는 바꾸지 않는다.

## 현재 흐름과 빈 곳

비서 A가 비서 B에게 전할 내용은 공용 메모리 쓰기(`/v1/memory/write`)나 모임 제안으로만 갈 수 있다. 수신자 지정, 수신 확인, 같은 요청 재시도의 안전한 처리, 수신자 쪽 무결성 전파가 없다.

## 강화 항목

1. 서명된 비서 간 메시지: `POST /v1/message/send`. Intent 도구 `mesh.message.send`, 수신자는 위상의 다른 비서만 허용한다.
2. 멱등 재전송: 같은 `intent_id`와 같은 `args_hash`로 다시 보내면 200 `duplicate`, 배달은 1건이다. 같은 `intent_id`에 다른 인자면 409 `replay`. 공용 쓰기·모임 제안에 쓴 `intent_id`도 409 `replay`.
3. 등급 전파: 보내는 주인의 taint가 L1보다 높으면 403 `no_write_down`. 메시지 라벨은 `join(taint, L1)`이다. 수신 비서가 받은편지함을 읽으면 수신 주인 taint에 메시지 라벨을 join한다(무결성 LOW 전파).
4. 수신 확인 영수증과 감사 연결: `POST /v1/message/ack`(도구 `mesh.message.ack`, 수신 비서의 Intent 키로 서명한 Intent). ack 감사 레코드의 `peer_record_hash`는 send 감사 레코드 해시다. 보낸 비서는 `POST /v1/message/outbox`로 ack 여부와 `ack_record_hash`를 본다.
5. 노출과 재현: `mesh.assistant` CLI 동작, mesh MCP 어댑터 도구, M10 시나리오 런(`python -m mesh.scenarios.m10_message`). 시드 42로 두 번 돌리면 노드별 감사 루트가 같다.

## HTTP 계약 (게이트웨이 노드)

공통: 연결 토큰 인증은 `MeshNode.dispatch` 그대로다. 행위자 kind가 `assistant`가 아니면 403 `not_assistant`. 모양이 틀리면 400 `bad_request`. 모든 판정은 게이트웨이 감사 체인에 남고, 감사 레코드에는 본문 대신 `content_hash`만 둔다.

### POST /v1/message/send (op `message.send`)

본문 `{"intent", "intent_sig", "args"}`. `intent` 필드는 `{"intent_id","owner_id","tool","args_hash","run_id"}`. `args`는 정확히 `{"to","text","thread"}`. `to`는 문자열, `thread`는 `KEY_RE`, `text`는 1~2000자 문자열.

검사 순서와 이유 코드:
1. 행위자 kind → 403 `not_assistant`
2. 모양 → 400 `bad_request`
3. `intent.owner_id` ≠ 행위자 주인 → 403 `actor_mismatch`
4. `topo.keys.intent[owner]` 서명 → 403 `bad_signature`
5. `tool` ≠ `mesh.message.send` 또는 `run_id` 불일치 → 403 `intent_mismatch`
6. `args_hash` ≠ `content_hash(args)` → 403 `args_hash_mismatch`
7. `to`가 위상의 kind `assistant`가 아니거나 자기 자신 → 403 `bad_recipient`
8. `intent_id`가 이미 메시지 ID이고 보낸 행위자와 `args_hash`가 같으면 200 `duplicate`(원래 `msg_id`, `seq`, `label`을 돌려주고 배달하지 않는다). 그 밖에 이미 쓴 `intent_id`(메시지·공용 쓰기·모임 제안)는 409 `replay`
9. `write_reason(taint[owner], L1)` ≠ OK → 403 그 이유 코드(`no_write_down`), 라벨은 taint
10. 허용: `label = join(taint, L1)`, `seq`는 게이트웨이 전체 메시지 순번(0부터). 감사 `op=message.send, key=thread, content_hash=text_hash(text), label`. 응답 `{"decision":"allow","reason_code":"ok","record_hash","msg_id","seq","label"}`. `msg_id`는 `intent_id`.

거부는 상태를 바꾸지 않는다. 검사 8 이전 거부는 `intent_id`를 소비하지 않는다.

### POST /v1/message/inbox (op `message.inbox`)

본문 `{}` 또는 `{"after_seq": int ≥ -1}`. 행위자 앞으로 온 메시지 중 `seq > after_seq`(기본 -1)를 `seq` 순으로 돌려준다. 항목: `{"msg_id","seq","from","thread","text","label","acked","intent","intent_sig","args"}`. 수신자는 `intent_sig`를 보낸 주인 공개키로, `args_hash`를 `args`로 다시 확인할 수 있다. 돌려준 항목이 있으면 수신 주인 taint에 그 라벨들을 join하고 저장한다. 감사 `op=message.inbox, content_hash=content_hash([msg_id...]), label=join(라벨들) 또는 null`. 응답 `{"decision":"allow","reason_code":"ok","record_hash","messages","taint"}`.

### POST /v1/message/ack (op `message.ack`)

본문 `{"intent","intent_sig","args"}`, `args`는 정확히 `{"msg_id"}`, 도구 `mesh.message.ack`. 검사 1~6은 send와 같다. 메시지가 없거나 수신자가 행위자가 아니면 404 `unknown_message`(두 경우 응답이 같다). `intent_id`가 같은 메시지에 대한 이 행위자의 ack로 이미 쓰였으면 200 `duplicate`, 그 밖에 이미 쓴 `intent_id`는 409 `replay`. 이미 다른 Intent로 ack된 메시지는 200 `already_acked`이고 상태는 그대로다. 첫 ack: `acked=true`, `ack_record_hash` 저장. 감사 `op=message.ack, key=thread, content_hash=메시지 text_hash, peer_record_hash=send 감사 해시`. 응답 `{"decision":"allow","reason_code","record_hash","msg_id","acked":true,"ack_record_hash"}`.

### POST /v1/message/outbox (op `message.outbox`)

본문 `{}`. 행위자가 보낸 메시지의 `{"msg_id","seq","to","thread","acked","ack_record_hash","send_record_hash"}`를 `seq` 순으로 돌려준다. 본문 텍스트는 싣지 않는다.

### 상태 저장

`state.json`에 `messages`(목록)와 `used_acks`(ack `intent_id` → `msg_id`)를 더한다. 이전 상태 파일에 키가 없으면 빈 값으로 읽는다. 재시작 뒤에도 멱등·재사용 판정이 같다.

## 속성 ID

| ID | 내용 |
| --- | --- |
| LIVE-P750 | send 서명·도구·인자 해시·수신자 검사. 거부는 메일함을 바꾸지 않고 감사에 본문이 없다. |
| LIVE-P751 | 같은 서명 요청 재전송은 200 `duplicate`와 배달 1건. 다른 인자는 409 `replay`. 공용 쓰기에 쓴 ID도 409. 재시작 뒤에도 같다. |
| LIVE-P752 | L3 taint 주인의 send는 403 `no_write_down`, 수신자 받은편지함은 비어 있다. |
| LIVE-P753 | 받은편지함은 수신 비서에게만 본문을 준다. 항목 서명은 보낸 주인 공개키로 검증된다. 무결성 LOW 메시지를 읽으면 수신 주인 taint 무결성이 LOW가 된다. |
| LIVE-P754 | ack는 수신 비서만 한다(다른 행위자는 없는 메시지와 같은 404). 재 ack는 상태를 바꾸지 않는다. outbox의 `ack_record_hash`는 게이트웨이 감사 체인의 ack 레코드이고 그 `peer_record_hash`는 send 레코드다. |
| LIVE-P755 | M10 런을 시드 42로 두 번 돌리면 노드별 감사 루트가 같다. |
