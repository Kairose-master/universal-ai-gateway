# SDK 0.1이 gateway에 기대는 변경

SDK는 `gateway/` 아래 파일을 수정하지 않고 공개 API만 호출한다. 아래는 그 호출로 맞추지 못하는 동작이다. gateway에 해당 함수가 생기면 SDK는 그 함수로 옮긴다.

## 1. Intent 제출 한 진입점

SDK 0.1의 `LiveGatewayPort.submit`은 `Gateway.verify_intent`를 호출하고, 사유가 `ok`일 때만 `Gateway.call`을 호출한다. 두 호출은 잠금 구간이 나뉘고, `verify_intent`는 효과와 별도로 감사 레코드를 남긴다. `Gateway.call`의 인자는 `token`, `tool`, `args`, `intent_id` 문자열이다. 서명된 `Intent` 객체는 `verify_intent`만 받는다.

필요한 함수:

```text
Gateway.submit_intent(token, intent, *, args, approval=None, declassification=None) -> Outcome
```

한 잠금 안에서 서명 검증, 계획·레인, Cedar와 `policy.evaluate`, 등급, 오너 승인을 순서대로 판정한다. 서명이 어긋나면 `decision=deny`, `reason_code=bad_signature`를 반환한다. 그 경로에서는 전이를 fire하지 않고 커넥터 `prepare`와 `execute`를 호출하지 않는다. 감사 레코드는 이 판정 하나에 대응한다.

## 2. 직접 접속 사유

`browser.*`, `http.*`, `socket.*`, `fetch.*`, `net.*`의 계약 사유는 `Gateway.call`이 반환하는 `no_direct_browser`, `no_direct_http`다. 이 이름은 적재된 계획 노드의 도구와 다르다. `verify_intent`는 그때 `transition_not_in_plan` 또는 `bad_signature`를 반환하고, SDK는 그 결과에서 `call`로 넘어가지 않는다. 모델 메시지의 사유는 계약의 직접 접속 코드와 달라진다.

`submit_intent`가 서명 확인 뒤, fire 전에 `direct_access_reason`을 적용하면 모델 메시지의 `reason_code`가 계약 값과 같다. 그 경로에서도 fire와 커넥터 `execute`는 호출 대상에서 빠진다.

## 3. 세션 허가 범위로 결과 투영

`Outcome.record`에는 `session_taint`와 `labels`가 있고, `Outcome.data`는 행위자 등급으로 읽은 값을 담는다. 전사 허가 범위를 인자로 받는 공개 투영 함수는 없다. SDK는 `labels.flows_to`와 `labels.join_labels`로 모델 메시지를 만들고, `session_taint` 키를 메시지에서 뺀다.

필요한 함수:

```text
project_outcome(outcome, clearance: ConfLevel) -> dict
```

반환 필드는 `decision`, `reason_code`, `result`다. 허가 범위보다 높은 객체는 `{"withheld": true, "reason_code": "no_read_up"}`이다.

`Gateway._session_clearance`는 오너를 `L3_PRIVATE`, 오케스트레이터를 `L1_TEAM`으로 고정한다. 오너 토큰으로 연 세션의 모델 기록을 `L1_TEAM`으로 유지하려면 결과 투영의 허가 범위가 행위자 등급과 분리되어야 한다.

## 4. 계획 제안

`gw.plan.propose`의 공개 진입점은 `Gateway.propose_plan(token, ir_raw)`다. 인자는 토큰과 IR 본문이다. 이 함수는 미서명 제안을 저장하고 전이를 fire하지 않는다.

SDK의 라이브 포트는 도구가 `gw.plan.propose`이고 인자에 `ir` 객체가 있으면 `propose_plan`을 호출한다. `submit_intent`가 이 도구를 `propose_plan`으로 보내면 제안과 나머지 행동이 같은 진입점을 쓴다.

## 이미 쓰는 공개 API

- `gateway.intent.Intent`, `gateway.crypto.hash_json`, `gateway.jcs.dumps`
- `gateway.enforce.Gateway`의 `authenticate`, `verify_intent`, `call`, `propose_plan`, `Outcome`
- `gateway.types`의 `Decision`, `ReasonCode`, `ConfLevel`, `PLAN_PROPOSE_TOOL`
- `gateway.labels`의 `Label`, `flows_to`, `join_labels`
- `adapters.openai_names.to_contract_id`

런타임 `gateway.crypto`는 공개키 검증을 제공한다. 행동 서명은 호스트의 `Signer.sign_intent`가 `jcs.dumps(intent.payload())`에 대해 만든다.
