보안 감사 대상

- `sdk/examples/plaza_attach_example.py`에서 어댑터 선택, `attach_record`·`propose_for` 호출, 출력 네 줄, 종료 코드 2를 확인한다. `BaseAdapter.run` 래퍼는 원래 반환값을 그대로 돌려주고 `decision`과 `reason_code`만 출력에 남긴다.
- `sdk/examples/README-plaza.md`에서 로컬 실행 방법과 출력에 넣지 않는 항목을 확인한다.
- `sdk/tests/test_plaza_attach_example.py`에서 LIVE-P611 시험 노드를 확인한다. 기대 출력은 실행 중인 `attach_record`, `propose_for`, `verdict_body`와 맞춘다.
- `security/properties.md`에서 LIVE-P611 본문 정의와 시험 노드 연결을 확인한다. 표 행이 아니므로 `test_live_p502_properties_nodes_exist`의 경로 접두사 검사 밖에 둔다.
- `handoff/q764-report.md`에서 기준 SHA, 계약 정리, 실제 실행 표를 확인한다.

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `32f2e5394171363611e4b89356d4b598bc509375`이다. 작업 브랜치의 기준 `integration/r21`은 `8dd0d3390c64545b80f149837003278c94bf0f83`이다. `f10a873`은 그 조상이다. 동결은 2026-12-09이다. 작업 사본은 `/workspace/kakao-gateway/wt-q764`이고 브랜치는 `q764-plaza-attach-example`이다.

## 계약 정리

`sdk/assistant_adapters/plaza_attach.py`의 `ATTACHABLE`은 `anthropic`, `gemini`, `mcp`, `openai`를 정렬한 튜플이다. `attach_record(owner, adapter)`는 가짜 전송으로 어댑터를 만들고 `owner`, `adapter`, `adapter_class`, `attach_hash`를 반환한다. `attach_hash`는 앞의 세 필드를 키 정렬한 JSON의 SHA-256이다. `propose_for(owner, adapter, slot)`은 같은 가짜 전송으로 `mesh.meetup.propose` 의도를 만들고 `owner`, `adapter`, `slot`, `tool`, `intent_hash`를 반환한다. 등록 주인은 `owner-A`, `owner-B`, `owner-C`이다. 모르는 주인과 모르는 어댑터는 `ValueError` 한 문장이다. 슬롯은 소문자·숫자·하이픈이다. 웹훅은 레지스트리에 있고 `ATTACHABLE`에는 없다.

`sdk/examples`의 기존 예제는 `openai_fake.py`, `anthropic_fake.py`, `gemini_fake.py`, `mcp_fake.py`, `mcp_stdio_server.py`이다. `--help`의 첫 줄은 `Usage: python <파일명>`이고, 대역 예제의 인자 없는 실행은 표준 출력에 `"decision":"pending"`을 포함한다. 이 기대는 LIVE-P539이며 `sdk/tests/test_examples_help.py`가 `examples/*.py` 전부를 검사한다.

`web/harness/api.py`의 `POST /plaza/api/attach`는 JSON 객체의 문자열 필드 `owner`, `adapter`를 `RunStore.attach`에 넘긴다. `RunStore.attach`는 `HarnessPlazaRun.attach`를 호출하고, 그 경로는 `attach_record`의 반환값을 그대로 돌려준다. `ValueError`는 HTTP 400 `invalid_input`이다. 예제는 이 HTTP 경로를 열지 않고 같은 `attach_record`와 `propose_for`를 프로세스 안에서 호출한다.

예제의 주인과 슬롯은 `owner-A`, `sat-1500`으로 고정이다. 표준 출력은 네 줄이다. 네 번째 줄은 `propose_for`가 호출한 `run`의 반환값에서 읽은 대기 판정 본문이다. 그 본문은 `ScriptedGateway.pending`과 `ConfLevel.L1_TEAM`에 대한 기존 `verdict_body`와 같다. 인자 없는 실행이 LIVE-P539의 대기 판정 문자열을 포함하게 한다.

## 실행 결과

저장소 루트에서 `/home/box/gate-venv-t/bin/python`으로 실행했다. 네트워크 호출과 파일 생성은 없다.

`--help` 종료 코드 0.

```text
Usage: python plaza_attach_example.py
광장에 어시스턴트 어댑터를 꽂는 로컬 예제. 가짜 전송으로 연결 기록과 모임 제안을 만든다.
--adapter NAME은 연결 가능한 어댑터다. 생략하면 정렬된 첫 이름이다.
서버와 API 키 없이 어댑터, 연결 해시 앞 8자, 제안 키 목록, 대기 판정을 출력한다.
```

인자 없는 실행은 `--adapter anthropic`과 표준 출력이 같다. 각 어댑터를 두 번 실행해 `cmp`로 표준 출력을 비교했다. `PYTHONHASHSEED` 0과 1의 gemini 출력도 같다.

| 어댑터 | 종료 코드 | 표준 출력 | 두 실행 |
| --- | --- | --- | --- |
| anthropic | 0 | `adapter anthropic` / `attach_hash8 529934ce` / `proposal_keys owner,adapter,slot,tool,intent_hash` / `verdict {"decision":"pending","reason_code":"pending_owner_approval"}` | 같음 |
| gemini | 0 | `adapter gemini` / `attach_hash8 9b32bb3b` / `proposal_keys owner,adapter,slot,tool,intent_hash` / `verdict {"decision":"pending","reason_code":"pending_owner_approval"}` | 같음 |
| mcp | 0 | `adapter mcp` / `attach_hash8 5a6dc100` / `proposal_keys owner,adapter,slot,tool,intent_hash` / `verdict {"decision":"pending","reason_code":"pending_owner_approval"}` | 같음 |
| openai | 0 | `adapter openai` / `attach_hash8 146977eb` / `proposal_keys owner,adapter,slot,tool,intent_hash` / `verdict {"decision":"pending","reason_code":"pending_owner_approval"}` | 같음 |

`--adapter webhook`의 표준 출력은 0바이트이고 종료 코드는 2이다. 표준 오류는 두 줄이다.

```text
광장에 연결할 수 없는 어댑터다.
조치로 --adapter에 연결 가능한 이름을 지정한다.
```

`--nope`도 종료 코드 2이다. 표준 오류는 `인자를 읽지 못했다.`와 `조치로 --help로 사용법을 확인한다.`이다. 오류 문장은 입력 문자열을 다시 찍지 않는다.

연결 해시 앞 8자는 주인 A에 대한 기존 `attach_record` 값과 같다. 출력에 시각, 경로, 개인 원문, 서명값, 연결 해시 전체, 의도 해시 전체는 없다. 모듈 결함은 0건이고 xfail은 없다.

## 시험과 게이트

LIVE-P611은 `security/properties.md`의 본문 정의이다. 시험 노드는 `test_live_p611_help`, `test_live_p611_every_adapter_repeats`, `test_live_p611_unknown_adapter`, `test_live_p611_output_omits_forbidden`이다.

이 예제는 감사 루트를 만들지 않는다. 재현 시험은 같은 인자의 표준 출력 일치이다.

- `/home/box/gate-venv-t/bin/python -m pytest sdk/tests/test_plaza_attach_example.py -q -n 4`는 4개 통과이다.
- 같은 해석기로 `sdk/tests/test_examples_help.py`, `sdk/tests/test_plaza_attach.py`, `gateway/tests/test_docs_property_ids_defined.py`, `gateway/tests/test_design_docs_property_refs.py`, `gateway/tests/test_properties_nodes_exist.py`, `gateway/tests/test_properties_table_format.py`, `gateway/tests/test_properties_test_paths.py`, `gateway/tests/test_docs_whitespace.py`를 함께 실행해 통과했다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_OUT=/tmp/q764-ci bash scripts/ci_gate.sh --only pytest`는 OVERALL PASS이다. pytest 1642 passed, 0 failed, 1 skipped, 0 errors. 111초. mutants 단계는 SKIP이다. 로그는 `/tmp/q764-ci`이다.
- 기준 `8dd0d33` 이후 변경은 예제, 설명, 시험, `security/properties.md`, 이 보고서뿐이다. M1 18단계 감사 루트와 공식 S1~S3 핀 파일의 기대값은 바꾸지 않았다.
- `gateway/gateway` 변경이 0건이므로 변이 검사는 필요하지 않다. `run_mutants.py`와 `ci_mutants_sharded.py`는 실행하지 않았다. 통합 담당의 `handoff/hr/mutlock2.sh --shards 3` 대상이 아니다.

## 커밋

| 내용 | SHA |
| --- | --- |
| 보고서 초안 | `666bb598dfdba1c502bde9b2165c3eeef20c4aa7` |
| 예제와 사용 설명 | `e738210153595eb7f1973f239fb0ba856f613aad` |
| LIVE-P611 정의와 시험 | `18ad508444715f052f012afb8fff30b8ccf788f2` |
| 실행 결과 보고서 | `5c3c7828e68b0f832b652ff334149ac6d9ae9f43` |
