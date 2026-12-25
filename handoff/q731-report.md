보안 감사 대상

- `sdk/assistant_adapters/plaza_attach.py`에서 가짜 전송 생성, 주인 검증, 연결 및 의도 해시를 확인한다.
- `sdk/tests/test_plaza_attach.py`에서 12개 조합의 재현성과 환경 변수 독립성을 확인한다.
- `security/properties.md`에서 LIVE-P572와 시험 노드의 연결을 확인한다.
- `handoff/q731-report.md`에 호출 방법과 실행 결과를 기록한다.

작업 시작 시 `wt-r21` HEAD와 `integration/r21` 기준은 모두 `c9b104425034feba49280dba40ca22e459713a04`다. 기준은 `f10a873`을 포함한다.

## 어댑터 호출 경로

네 어댑터는 `AssistantSession`과 `FakeTransport(응답)`으로 생성하고 `run({})`을 호출한다. 세션에는 주인 ID, 빈 계획 해시를 가진 `ScriptedGateway.pending`, 기존 `ConfLevel.L1_TEAM`을 넘긴다. 각 응답은 고정 호출 ID `plaza-propose`, 도구 `mesh.meetup.propose`, 도구 인자 `{"args":{"slot": 슬롯}}`을 해당 어댑터 형식으로 담는다.

| 어댑터 | 가짜 전송 응답 또는 호출 방법 | 필요한 인자 |
| --- | --- | --- |
| anthropic | `content` 배열의 `tool_use` 블록 | `type`, 문자열 `id`, `name`, 객체 `input` |
| gemini | `parts` 배열의 `functionCall` 객체 | `name`, 객체 `args`, 선택 문자열 `id` |
| mcp | JSON-RPC `tools/call` | `jsonrpc`, `method`, `id`, `params.name`, 객체 `params.arguments` |
| openai | `tool_calls` 배열의 함수 호출 | 문자열 `id`, `function.name`, JSON 문자열 또는 객체인 `function.arguments` |
| webhook | 기존 적합성 시험은 `handle(body, headers)`로 서명된 원본 바이트를 전달한다. | 세션, 생성 시 서명 키, 원본 본문, HMAC-SHA256 및 본문 SHA-256 헤더가 필요하다. |

레지스트리는 웹훅도 제공한다. §3.1의 키 없는 가짜 전송 생성 조건과 4종 조합 수에 따라 `FakeTransport` 생성자를 지원하는 네 종을 공개한다.

## 12개 연결과 모임 제안 실행

M9의 `sat-1500`으로 조합마다 `attach_record`와 `propose_for`를 호출했다. `propose_for`는 `owner`, `adapter`, `slot`, `tool`, `intent_hash`를 반환한다. 비교 표의 의도 해시는 기존 `ProposedIntent.digest`의 `sha256:` 접두사를 뺀 앞 8자다.

| 어댑터 | 주인 | 연결 해시 앞 8자 | 의도 해시 앞 8자 |
| --- | --- | --- | --- |
| anthropic | owner-A | `529934ce` | `9c790e10` |
| anthropic | owner-B | `10a9e388` | `8fe7f9f2` |
| anthropic | owner-C | `b5f64a75` | `a060e1c0` |
| gemini | owner-A | `9b32bb3b` | `9c790e10` |
| gemini | owner-B | `6b609410` | `8fe7f9f2` |
| gemini | owner-C | `4f509094` | `a060e1c0` |
| mcp | owner-A | `5a6dc100` | `9c790e10` |
| mcp | owner-B | `25b8fbdc` | `8fe7f9f2` |
| mcp | owner-C | `92b500b1` | `a060e1c0` |
| openai | owner-A | `146977eb` | `9c790e10` |
| openai | owner-B | `fcfe356a` | `8fe7f9f2` |
| openai | owner-C | `b7d80428` | `a060e1c0` |

키 환경 변수를 제거한 별도 프로세스에서 두 번 실행하고, OpenAI·Anthropic·Gemini·Google 키와 게이트웨이 연결 토큰에 합성 값을 둔 별도 프로세스에서 두 번 실행했다. 네 실행은 `PYTHONHASHSEED=42`에서 정렬 JSON 전체가 바이트 단위로 같았다. 합성 값은 출력에 0건이었다. 연결과 의도 요약에는 시각·무작위 입력이 없다.

## 판정 경계와 시험

가짜 게이트웨이는 기존 SDK의 확인 대기 응답으로 호출을 받아 의도 요약을 산출한다. 모임 서명과 공용 쓰기 판정은 기존 M9 실행 경로의 책임이다. 슬롯은 소문자·숫자·하이픈으로 제한하고 `meetup-`을 붙인 키가 64자를 넘지 않게 한다. `sat-1500`, `sun-1400`과 57자 슬롯으로 만든 키가 `mesh.common.KEY_RE`를 통과했다.

- SDK 시험 124개가 직렬과 4개 워커 실행에서 각각 통과했다. `sdk`에서 저장소 루트를 모듈 경로에 넣어 실행했다(`PYTHONPATH=.. python -m pytest tests -q`). 경로 설정을 생략하면 기존 Gemini 예제 시험에서 `ModuleNotFoundError: No module named 'sdk'`가 발생하며, 시작 기준 `c9b1044`에서도 같은 수집 오류를 재현했다.
- `gateway/tests/test_docs_property_ids_defined.py`, `gateway/tests/test_design_docs_property_refs.py`, `sdk/tests/test_plaza_attach.py`, `sdk/conformance`를 4개 워커로 함께 실행해 통과했다.
- M1 감사 루트 및 공식 S1~S3 핀과 기존 시험 기대값 파일의 diff는 0건이다.
- 변이 검사 대상인 `gateway/gateway` 변경이 0건이므로 이번 브리프에 변이 검사가 필요하지 않다.

## 구현과 시험 커밋

- SDK 모듈 `77a831fba576094d62de8b16d642f0d38976c450`
- LIVE-P572 정의 및 시험 `29af9ce91d0b11dc88f40aaa3925c62e4971ec96`

속성 표에 SDK 노드를 넣은 첫 전체 게이트는 `test_live_p502_properties_nodes_exist`의 경로 목록 검사에서 실패했다. 기존 SDK 속성 LIVE-P539·LIVE-P546과 같은 본문 형식으로 옮기고 네 시험 노드 링크를 유지했다. 속성 표기 커밋은 `6ed34a0`이다.

M1 18단계 감사 루트 재현, S1 q94 루트 및 공식 S1~S3 감사 루트 시험 5개가 통과했다.

형식 변경 뒤 문서 검사 118개가 통과했다. `GATE_PYTHON=/home/box/gate-venv-t/bin/python bash scripts/ci_gate.sh --only pytest` 재실행 결과는 PASS이며 1624개 통과, 1개 건너뜀, 실패 0개다. 변이 검사 단계는 건너뛰었다. 전체 게이트 확인 시점의 작업 커밋은 `2746a5e`다.
