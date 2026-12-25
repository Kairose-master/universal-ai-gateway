보안 감사 대상

변경 파일은 `sdk/tests/test_plaza_attach_matrix.py`, `security/properties.md`, `handoff/q759-report.md`이다.

감사자가 볼 지점:

- 시험은 `sdk.assistant_adapters.plaza_attach.ATTACHABLE`을 읽어 어댑터를 고른다.
- 오류 코드는 `attach_record`와 `propose_for`가 내는 `ValueError` 인자를 그대로 쓴다.
- 반환 기록의 키는 연결 쪽 `owner`, `adapter`, `adapter_class`, `attach_hash`와 제안 쪽 `owner`, `adapter`, `slot`, `tool`, `intent_hash`이다.
- 네이티브 제출의 `signature_hex` 길이는 0이다. 반환 기록에 `signature`, `signature_hex`, `approval_sig` 표기가 없다.
- `webhook`은 `ATTACHABLE` 밖이다. 광장 함수는 미등록 이름과 같은 `ValueError`를 낸다. 네이티브 생성은 비어 있지 않은 `secret` 바이트가 필요하고, 헤더가 없으면 `WebhookVerificationError`다.
- 이번 실행에서 어긋난 조합은 0건이다. `xfail` 행은 없다.
- `gateway/gateway`와 기존 시험의 기대값은 그대로다. M1 18단계 감사 루트와 공식 S1~S3 핀 파일도 그대로다.

기준은 작업 시작 시점의 `integration/r21` `c3ca77112b3c73e4a6104cef6a1326e24adbe532`이다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `59f4c0554854aaaf0fa8914bca57aa7d6930f938`이다. 두 커밋 모두 `f10a873`의 후손이다. 동결은 2026-12-09이다. 작업 브랜치는 `q759-plaza-attach-adapter-matrix`이다.

## 꽂기 결과와 제안

실행은 `PYTHONPATH=sdk:gateway:. /home/box/gate-venv-t/bin/python`으로 `attach_record`와 `propose_for`를 주인 세 명, `ATTACHABLE` 네 어댑터, 슬롯 `sat-1500`에 두 번씩 호출했다. 12조합 모두 두 번째 결과가 첫 번째와 같다. 개인 원문 세 건의 출현은 0건이다. 서명 표기의 출현은 0건이다.

개인 원문은 `mesh/scenarios/m9_plaza.py`의 `PRIVATE_TEXTS`이다. `보드게임 동호회 원문-A7f3 목요일 저녁 모임`, `산책 코스 원문-B9c2 한강 북단 5km`, `커피 취향 원문-C4d1 산미 강한 원두`.

| 어댑터 | 클래스 | 주인 | 연결 해시 앞 8자 | 의도 해시 앞 8자 | 두 번 일치 | 개인 원문 | 서명 표기 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| anthropic | AnthropicAdapter | owner-A | `529934ce` | `9c790e10` | 일치 | 0 | 0 |
| anthropic | AnthropicAdapter | owner-B | `10a9e388` | `8fe7f9f2` | 일치 | 0 | 0 |
| anthropic | AnthropicAdapter | owner-C | `b5f64a75` | `a060e1c0` | 일치 | 0 | 0 |
| gemini | GeminiAdapter | owner-A | `9b32bb3b` | `9c790e10` | 일치 | 0 | 0 |
| gemini | GeminiAdapter | owner-B | `6b609410` | `8fe7f9f2` | 일치 | 0 | 0 |
| gemini | GeminiAdapter | owner-C | `4f509094` | `a060e1c0` | 일치 | 0 | 0 |
| mcp | McpAdapter | owner-A | `5a6dc100` | `9c790e10` | 일치 | 0 | 0 |
| mcp | McpAdapter | owner-B | `25b8fbdc` | `8fe7f9f2` | 일치 | 0 | 0 |
| mcp | McpAdapter | owner-C | `92b500b1` | `a060e1c0` | 일치 | 0 | 0 |
| openai | OpenAIAdapter | owner-A | `146977eb` | `9c790e10` | 일치 | 0 | 0 |
| openai | OpenAIAdapter | owner-B | `fcfe356a` | `8fe7f9f2` | 일치 | 0 | 0 |
| openai | OpenAIAdapter | owner-C | `b7d80428` | `a060e1c0` | 일치 | 0 | 0 |

제안 키 집합은 12조합 모두 `adapter`, `intent_hash`, `owner`, `slot`, `tool`이다. 도구는 `mesh.meetup.propose`이고 슬롯은 `sat-1500`이다. 같은 주인의 의도 해시는 어댑터 네 종이 같다.

## 서명 요구

광장 꽂기는 네 어댑터를 `AssistantSession`과 `FakeTransport`로 만든다. 확인 서명을 받지 않는다. 같은 가짜 응답으로 `run({})`한 제출의 `signature_hex` 길이는 네 어댑터 모두 0이다.

| 어댑터 | 광장 꽂기 서명 | 네이티브 서명과 생성 조건 | 형식 오류 코드 |
| --- | --- | --- | --- |
| anthropic | 없음. `signature_hex` 길이 0 | `FakeTransport`의 `content` 안 `tool_use` | `schema_violation` |
| gemini | 없음. `signature_hex` 길이 0 | `FakeTransport`의 `parts` 안 `functionCall` | `schema_violation` |
| mcp | 없음. `signature_hex` 길이 0 | `FakeTransport`의 JSON-RPC `tools/call` | `schema_violation` |
| openai | 없음. `signature_hex` 길이 0 | `FakeTransport`의 `tool_calls` 함수 호출 | `schema_violation` |
| webhook | `ATTACHABLE` 밖. 미등록과 같은 `ValueError` | 비어 있지 않은 `secret` 바이트, `X-Webhook-Signature`, `X-Webhook-Body-SHA256` | 헤더 불일치는 `WebhookVerificationError` `webhook verification failed` |

형식 오류 코드는 각 어댑터 `handle`에 깨진 도구 호출을 직접 넣어 확인했다. 제출 건수는 0이고 `reason_code`는 `schema_violation`이다.

## 오류 코드

주인 `owner-A`, 슬롯 `sat-1500`에서 아래 이름은 꽂기와 제안이 같은 인자로 거부된다. 이름은 `missing`, `webhook`, `gemini-x`, 빈 문자열, `OpenAI`, `openai `, `None`, `1`, `mcp-extra`, `synthetic`이다.

오류 코드는 `ValueError` 인자 `광장에 연결할 수 없는 어댑터다.` 하나이다.

주인 `owner-D`는 네 어댑터와 `webhook`, `missing`에서 꽂기와 제안이 같은 인자 `광장에 등록된 주인이 아니다.`로 거부된다. 주인 검사가 어댑터 검사보다 먼저다.

슬롯 `""`, `SAT-1500`, `sat_1500`, `sat-1500\n`, 58자 `a`, `None`, `-sat`, `Sat`는 `propose_for`가 `ValueError` 인자 `모임 슬롯의 형식이 올바르지 않다.`로 거부한다. 이 검사는 어댑터 이름 검사보다 먼저다. `sat-1500`, `sun-1400`, 57자 `a`는 통과하고 `meetup-`을 붙인 키가 `mesh.common.KEY_RE`를 통과한다.

## 어긋남

어긋난 어댑터는 0건이다. `xfail` 행은 없다.

재현:

```
cd /workspace/kakao-gateway/wt-q759
PYTHONPATH=sdk:gateway:. /home/box/gate-venv-t/bin/python -c 'from assistant_adapters.plaza_attach import ATTACHABLE, attach_record, propose_for
print(ATTACHABLE)
for name in ATTACHABLE:
    print(name, attach_record("owner-A", name)["attach_hash"][:8], propose_for("owner-A", name, "sat-1500")["intent_hash"][:15])
for name in ("missing", "webhook", None):
    try:
        attach_record("owner-A", name)
    except ValueError as exc:
        print(repr(name), exc.args)'
```

## 변이 검사

`gateway/gateway` 변경은 0건이다. 변이 검사 단계는 이 브리프에서 실행하지 않는다. 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 실행한다.

## 시험 결과

`/home/box/gate-venv-t/bin/python -m pytest sdk/tests/test_plaza_attach_matrix.py -q`는 34건 통과, 실패 0건이다. 같은 파일에 `-n 4`를 붙인 실행도 34건 통과, 실패 0건이다.

`GATE_PYTHON=/home/box/gate-venv-t/bin/python bash scripts/ci_gate.sh --only pytest`는 pytest 단계가 실패했다. 1639건 통과, 1건 실패, 1건 건너뜀, 29건 xfail이다. 실패 시험은 `gateway/tests/test_rec_day_check.py::test_live_p554_occupied_port`이다. `bind_port`가 `127.0.0.1`의 19171번부터 19190번까지를 모두 점유 중으로 보고 `RuntimeError: 점검에 쓸 빈 포트를 열지 못했다`를 냈다. 이 브리프의 변경 파일과 무관하다. 변이 검사 단계는 `--only pytest`로 빠졌다.

## 커밋

- 보고서 초안 `505fd8f64addd78c28321071689ee3f9c8b77dce`
- 시험과 LIVE-P607 `d551e7221da7dd731cb7bfb0f4bec6945356cee1`
- 결과 기록 `74afc060323221a8179f971a534132ba3b5fb99e`
- SHA 기록 `eed50fdcec42a261bd90f175b0e0ccc5ba3ccc26`
- 게이트 결과 기록 `3952777bcbdcdcf2f03fe4b119bcd4ed13604520`
