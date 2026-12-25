# 보고서 r22-msg-cli

## 할 일
- [x] mesh/assistant.py: message-send, message-inbox, message-ack, message-outbox
- [x] mesh/mcp_adapter.py: message_send, message_inbox, message_ack, message_outbox
- [x] mesh/scenarios/m10_message.py와 시나리오 목록 등록
- [x] mesh/tests/test_scenario_m10.py (LIVE-P755)
- [x] r22-msg-srv 합쳐서 시험 실행

## 커밋
- c2ef0b10 비서 CLI에 메시지 동작 네 개를 더한다
- 72b389c9 MCP 어댑터에 메시지 도구 네 개를 더한다
- e0711775 M10 메시지 시나리오와 LIVE-P755 시험을 더한다
- 73aede9f r22-msg-srv(87db433e) 병합
- c28eadaa M10 재전송 판정을 배달 건수로 확인한다
- 이 보고서 커밋

## 바꾼 파일
- `mesh/assistant.py`: 동작 네 개, `intent_request`·`message_send_request`·`message_ack_request`, 받은편지함 요약(`intent`·`intent_sig`·`args`를 빼고 `sig_ok`만 싣는다), 보낸편지함 요약. 기존 `shared_write_request`는 그대로 둔다.
- `mesh/mcp_adapter.py`: 도구 네 개와 경로. 기존 도구 동작은 그대로다.
- `mesh/tests/test_mcp_adapter.py`: 도구 목록 고정값에 새 도구 네 개를 더한다.
- `mesh/scenarios/m10_message.py`: 새 시나리오. 모든 요청은 `mesh.assistant` CLI를 거친다. 재전송과 변조 요청은 `--save-request` 파일을 `raw --body-file`로 보낸다.
- `mesh/scenarios/__main__.py`: 목록에 `m10_message`를 등록한다.
- `mesh/tests/test_scenario_m10.py`: `test_live_p755_m10_same_seed_same_roots_and_steps`.

## 시험 결과
r22-msg-srv 87db433e를 병합한 상태에서 실행했다.
```
PYTHONPATH=$PWD/gateway:$PWD $PY -m pytest -o addopts= -p no:cacheprovider -q mesh/tests/test_scenario_m10.py mesh/tests/test_mcp_adapter.py mesh/tests/test_scenarios_list.py
6 passed in 19.75s
```
따로 `invoke_tool`로 MCP 도구 네 개를 실제 노드에 보냈다. 네 개 모두 200 allow ok이고 inbox 응답에 `intent_sig`가 없다. 이 확인은 시험 파일로 남기지 않았다.

## M10 감사 루트 (시드 42, 런 ID m10)
단계 판정은 브리프 표와 같다(1 allow ok, 2 allow duplicate, 3 403 args_hash_mismatch, 4 allow ok 1건 sig_ok, 5 404 unknown_message, 6 allow ok, 7 allow ok acked, 8 403 no_write_down).

| 노드 | 감사 루트 | 레코드 |
| --- | --- | --- |
| private-A | sha256:f8ffada4b5596d00dd17e9569ee706d34aa826c33c4449b1b5cdb96df80ec01e | 3 |
| gateway | sha256:20255cd1da5f6e80180e71d017c88d4db054a7a3abdadbc46b4eb5d276d82eec | 19 |
| shared | sha256:0000000000000000000000000000000000000000000000000000000000000000 | 0 |
| private-B | sha256:0000000000000000000000000000000000000000000000000000000000000000 | 0 |

## 계약과 다르게 한 점, 남은 점
- `mesh.verify_audit.verify_dir`는 `peer_record_hash`가 다른 노드 레코드를 가리킬 때만 통과시킨다. 계약의 ack 레코드는 같은 게이트웨이 체인의 send 레코드를 가리키므로 `verify_dir`는 이것을 오류로 낸다. `verify_audit.py`는 고치지 않았다. M10의 `audit_check`가 그 오류 중 앞선 allow `message.send` 레코드를 가리키고 key·content_hash가 같은 ack만 걸러 내고, 그 연결을 `checks.inner_links`에 따로 싣는다. `verify_audit`에서 같은 노드 안 연결을 허용할지는 서버 쪽과 정해야 한다.
- MCP `message_inbox`는 항목에서 `intent_sig`를 빼지만 `sig_ok`는 싣지 않는다. 어댑터의 위상에는 `keys.intent`가 없어서 서명을 확인할 수 없다.
- CLI의 `sig_ok`는 브리프의 두 조건(보낸 주인 공개키 `verify`, `args_hash == content_hash(args)`)에 더해 `owner_id`가 보낸 행위자의 주인인지, 도구가 `mesh.message.send`인지, `intent_id == msg_id`인지, `text`·`thread`가 `args`와 같은지도 확인한다.
- 단계 2의 `raw` 요약에는 `msg_id`가 없다. 재전송이 배달 1건으로 끝났는지는 보낸편지함 1건과 게이트웨이 감사의 allow send 레코드(`ok`, `duplicate` 각 1건)로 판정한다.
- 단계 8 앞의 개인 메모 쓰기·읽기는 표의 단계로 세지 않는다. 그 레코드 해시는 단계 8의 `pre`에 싣는다.
- M10의 메시지는 무결성 HIGH라서 수신 주인 taint 무결성 LOW 전파(LIVE-P753 뒷부분)는 M10에서 다루지 않는다.
- 서버 브랜치는 87db433e 시점에 병합했다. 서버가 바뀌면 같은 명령으로 다시 돌려야 한다.
