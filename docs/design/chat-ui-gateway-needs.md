# 채팅 화면이 gateway에 기대하는 공개 API

채팅 서버는 `gateway/` 파일을 바꾸지 않는다. 화면 데이터는 `gateway.demo.run`, `PlanIR`, `AuditLog.records`, `Gateway.taints`, `PendingStore.get`에서 읽는다. 아래 공개 함수가 생기면 같은 화면을 속성 조합 없이 만들 수 있다.

1. `demo.run` 응답의 `state`에는 marking, memory, counters가 있다. 세션 taint, BLP/Biba 등급, 열려 있는 승인 대기는 응답에 없다. 공개 함수 `session_view(scenario, seed)`가 `actors`, `pending_t2`, `audit`를 돌려주면 화면이 그 값만 쓰면 된다.

2. `PendingStore`의 공개 조회는 `get(action_hash)`와 `len`이다. 목록을 돌려주는 메서드는 없다. 화면은 감사 기록의 `approval_action_hash`로 `get`을 호출해 런이 끝난 뒤의 대기와 맞춘다. `pending_snapshot()`이 직렬화 가능한 목록을 돌려주면 그 호출로 충분하다.

3. 공식 `run()`은 S3의 T2 대기 뒤에 픽스처 `gw.approval.grant`까지 한 호출에서 끝낸다. 호출이 끝나면 PAY와 MSG에 대한 `pending.get`은 `None`이다. 대기 중 패널은 감사 기록을 seq 순서로 읽어 그 시점의 대기를 다시 만든다. 첫 `pending_owner_approval`에서 멈추는 공개 실행, 또는 응답 필드 `pending_t2`가 있으면 이 재구성이 빠진다.

4. `trace.records`에는 `actor_id`, `risk_tier`, `labels`, `session_taint`가 없다. 카드와 오른쪽 패널은 감사 원본 레코드에서 이 필드를 읽는다. trace에 이 네 필드를 넣어도 `audit_root` 입력 필드는 그대로다. 원문과 토큰은 넣지 않는다.

5. `demo.run`은 `GATEWAY_CONNECTION_TOKEN`이 있어야 동작한다. 토큰 값은 화면에 나가지 않는다. `demo_mode=True`인 공식 시나리오가 토큰 표 없이 실행되면 채팅 서버 기동에서 임시 표 생성을 뺄 수 있다.
