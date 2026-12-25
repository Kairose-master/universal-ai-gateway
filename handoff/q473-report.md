보안 감사 대상

변경 파일: `mesh/mcp_adapter.py`, `mesh/tests/test_mcp_adapter.py`, `mesh/README.md`, `security/properties.md`, `handoff/q473-report.md`.

기준은 `integration/r21`의 `70d0f1e`다. 작업 브랜치는 `q473-a1-mcp-declass-tool`이다. push하지 않았다.

## 감사 지점

`declass_request`는 `rule_id`와 `slot`을 개인 노드 `POST /v1/private/declassify/request`로 보낸다. 성공 응답 필드는 `http`, `decision`, `reason_code`, `proposal_hash`다. 제안 객체의 `output_text`와 그 밖 필드는 응답에 없다.

`declass_commit`은 `proposal_hash`와 `approval_file`, 또는 `proposal_hash`와 `approval`·`approval_sig`를 받는다. 승인 파일이 있으면 비서 CLI `declass-commit`과 같이 그 파일에서 `approval`과 `approval_sig`를 읽어 개인 노드 `POST /v1/private/declassify/commit`으로 보낸다. 요청의 `proposal_hash`는 도구 인자의 값을 쓴다. 서명 인자가 없으면 본문은 `proposal_hash`이고, 노드가 400 `bad_request`로 거부한다. 허용 응답은 `mesh.assistant.SHOW`에 있는 필드와 `http`다. 그 외 판정은 `http`, `decision`, `reason_code`다.

승인 키는 `owner-A`·`owner-B` 묶음에 있다. 서명은 `mesh.owner_cli sign-declass`가 만들고, 어댑터는 그 결과의 `approval`과 `approval_sig`를 노드 요청에 싣는다. 어댑터 기동 입력은 `MESH_*_URL`, `MESH_RUN_ID`, `MESH_ASSISTANT_KEY_FILE`이다. 자격 증명 파일의 필드는 `owner`, `token`, `intent_key`다.

기존 네 도구는 노드 응답에 `http`를 붙여 그대로 돌려준다. `private_read` 성공 응답에는 항목 본문이 있다. 그 본문은 호출한 비서의 도구 응답에 남고, 감사 JSONL·공용 `store.json`·노드 로그·어댑터 stderr에는 본문과 토큰·키가 없다. LIVE-P211이 이 경로를 확인한다.

거부 `not_owner`, `no_token`, `bad_output`, `replay`의 기밀 해제 도구 응답은 `http`, `decision`, `reason_code`다. 개인 본문·토큰·키·승인 서명 문자열은 0건이다. 스키마에 없는 인자(토큰 포함)는 `invalid_tool_input`이고, 검증 오류 문구는 응답에 넣지 않는다. stdio 프로세스는 토큰이 있는 자격 증명이 있을 때 기동한다. `no_token`은 그 프로세스가 쓰는 `invoke_tool`에 토큰 없이 넣어 노드 401을 받는다.

판정은 노드가 한다. `bad_output`과 `replay`를 어댑터에서 새로 계산하지 않는다. `mesh/shared_node.py`, `mesh/common.py`, `gateway/`는 수정하지 않았다. 제품 코드 `gateway/gateway`가 그대로라 `handoff/hr/mutlock2.sh`는 실행하지 않았다.

M1 18단계 감사 루트와 공식 S1~S3 핀의 기대값은 바꾸지 않았다. 기존 `test_mcp_matches_http_decisions_and_audit`의 판정·감사 비교는 유지했고, 도구 이름 집합만 여섯 개로 맞췄다.

## 시험

| 시험 | 속성 | 확인 |
|---|---|---|
| `test_live_p210_declass_request_matches_http_and_repeats` | LIVE-P210 | 어댑터 `declass_request`와 직접 HTTP의 판정·감사 항목이 같다. 응답 키는 `http`, `decision`, `reason_code`, `proposal_hash`다. 시드 42로 두 번 실행하면 감사 루트가 같다. |
| `test_live_p211_denial_responses_omit_private_body_token_and_keys` | LIVE-P211 | `not_owner`, `no_token`, `bad_output`, `replay` 응답에 개인 본문·토큰·키가 0건이다. 개인 읽기 본문은 도구 응답에 있고 감사·공용 저장소·노드 로그·stderr에는 없다. |
| `test_live_p212_unsigned_declass_commit_does_not_grow_shared` | LIVE-P212 | 서명 없는 `declass_commit`은 400 `bad_request`다. 공용 항목은 요청 전과 같다. |

정의는 `security/properties.md`의 LIVE-P210, LIVE-P211, LIVE-P212다.

`PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests -q -n 4`는 38건 통과다. `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`는 pytest 1434 passed다.

커밋: 03d644a3c2055dc1f5b1c5c8d04d13889df935a7
