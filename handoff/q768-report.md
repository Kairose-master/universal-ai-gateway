보안 감사 대상

# q768 빌더 Agent 플로우 구성 안내서 보고서

## 변경 파일

| 파일 | 내용 |
| --- | --- |
| `handoff/builder-agent-flow-guide.md` | 새 안내서. 주인 A·B·C 비서 Agent 세 개의 카드 구성, 지시문 전문, 하네스 값, Playground 시험, 릴리즈·Endpoint 순서, 사용자 확인 대기 항목, 막혔을 때 볼 곳, 가이드와 어긋난 점 |
| `scripts/builder_agent_guide_check.py` | 새 점검 스크립트 |
| `gateway/tests/test_builder_agent_guide.py` | 새 시험 세 개 |
| `security/properties.md` | `LIVE-P615` 정의 한 절 추가(기존 행은 그대로) |
| `handoff/q768-report.md` | 이 보고서 |

제품 코드(`gateway/gateway`, `mesh/`, `deploy/`, `web/`)는 고치지 않았다.

## 감사자가 볼 지점

1. 안내서 3절 지시문의 확인 규칙. 확인은 자기 주인 값으로만, `plaza_state`의 `confirm_by`가 자기 주인일 때만 `plaza_confirm`을 부른다. 이 규칙은 모델에 대한 부탁이고, 강제는 q766 서버의 토큰 검사와 `mesh/harness_plaza.py`의 `not_your_confirmation` 판정이 한다. 안내서는 이 판정 값을 바꾸지 않고 그대로 전하게 한다.
2. 안내서 4절의 하네스 차단 도구 제안. B·C Agent에서 `plaza_reset`을 차단 도구로 둔다. 서버 쪽에서 어느 토큰이 reset을 할 수 있는지는 q766 구현이 정하며 이 브랜치에서 확인할 수 없다.
3. 안내서 0절의 이미지 누락. `deploy/Dockerfile`과 `.dockerignore`는 `mesh/`, `sdk/`, `web/harness/`, `deploy/plaza_mcp.py`를 넣지 않는다. `scripts/image_tree_smoke.py` 실측 종료 코드 1, 누락 모듈 `mesh.harness_audit, mesh.harness_plaza, sdk.assistant_adapters.plaza_attach, web.harness.api`. Git 소스 빌드로 광장 서버를 띄우려면 Dockerfile 변경이 필요하고, q766의 수정 범위에는 Dockerfile이 없다. 통합 담당 확인이 필요하다.
4. 토큰과 키. 안내서의 토큰·키 자리는 모두 `<...>` 자리 표시자다. 점검 스크립트는 오류 출력에 키처럼 보이는 값의 앞 4자만 적는다.
5. 주인별 토큰을 Agent에 넣는 위치. 직접 띄우기면 MCP 도구 카드의 헤더 키/값, 외부 연결이면 주인별 연결의 인증 헤더다. 카드 헤더 값이 저장 뒤 가려지는지는 가이드에 없다.

## 기준

- 브랜치: `q768-builder-agent-flow-guide`(작업 사본 `/workspace/kakao-gateway/wt-q768`)
- 기준 integration/r21: `8dd0d3390c64545b80f149837003278c94bf0f83`. `f10a873`을 포함한다.
- `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`: `32f2e5394171363611e4b89356d4b598bc509375`(feat/r21-multihost). 이 커밋은 integration/r21의 조상이 아니다. 작업은 브리프대로 integration/r21에서 시작했다.
- 광장 MCP 서버(`deploy/plaza_mcp.py`, q766)는 기준 커밋에 없다. 도구 이름은 브리프가 정한 여섯 개를 쓰고, 인자 이름은 서버 도구 설명을 따르라고 안내서에 적었다. 도구 의미는 `mesh/harness_plaza.py`의 `HarnessPlazaRun`(state, attach, advance, confirm, audit_dir)과 `web/harness/api.py`의 reset에 맞췄다.

## 1. 읽은 원문과 카드별 포트·연결 규칙

읽은 파일: provider-guide__flow__editor__mcp.txt, provider-guide__releases.txt, provider-guide__testing__endpoints.txt, provider-guide__flow__editor.txt, provider-guide__flow__nodes.txt, provider-guide__flow__nodes__agent.txt, provider-guide__flow__nodes__agent-harness.txt, provider-guide__flow__nodes__chat-input.txt, provider-guide__flow__nodes__chat-output.txt, provider-guide__flow__nodes__mcp-tools.txt, provider-guide__flow__templates__external-mcp.txt, provider-guide__flow__templates__external.txt, provider-guide__concepts__how-agents-work.txt, provider-guide__quickstart.txt, provider-guide__flow__create-agent.txt, provider-guide__flow__editor__models.txt, provider-guide__flow__editor__traces.txt, provider-guide__flow__examples.txt(예시 1), provider-guide__flow__nodes__message-history.txt(첫 단락), provider-guide__account__login.txt, user-guide__limits.txt.

| 카드 | 입력 포트(필수 표시) | 출력 포트 | 연결 규칙 | 원문 |
| --- | --- | --- | --- | --- |
| 채팅 입력 | 없음 | 채팅 메시지 | Agent당 한 장. 모델·에이전트의 입력 등 텍스트 포트로 | provider-guide__flow__nodes__chat-input.txt |
| 에이전트 | 모델(필수), 지시문, 도구(여러 개), 입력, 하네스, 세션 컨텍스트 | 응답 | 카드 도구 모드 켬이면 입력 포트가 사라짐. 응답 → 채팅 출력.입력 | provider-guide__flow__nodes__agent.txt |
| MCP 도구 | 없음 | 도구 세트(도구 모드 켬), 응답(끔, DataFrame) | 도구 세트 → 에이전트.도구. 응답은 에이전트.도구에 안 붙음 | provider-guide__flow__nodes__mcp-tools.txt |
| 에이전트 하네스 | 운영 규칙, 스킬(여러 개), 루프. 모두 선택 | 하네스 | 하네스 → 에이전트.하네스 | provider-guide__flow__nodes__agent-harness.txt |
| 채팅 출력 | 입력(필수) | 출력 메시지 | 최종 값 하나. 닿지 않으면 결과가 비어 있음 | provider-guide__flow__nodes__chat-output.txt |
| 모델(참고) | 입력 등 | 모델 응답 또는 모델 | 도구 없는 한 번 답변 | provider-guide__concepts__how-agents-work.txt, provider-guide__quickstart.txt |
| URL·계산기(참고) | - | 도구 세트(도구 모드 켬) | 에이전트.도구에 여러 개 연결 | provider-guide__flow__templates__external.txt |

공통 연결 규칙(provider-guide__flow__editor.txt): 오른쪽 점이 출력, 왼쪽 점이 입력. 선이 안 붙으면 데이터 형식이 다르다. 저장해야 Playground와 릴리즈 생성에 반영된다.

## 2. 실측

모든 행은 이 작업 사본에서 실제로 실행했다. 외부 서비스 접속은 없다.

| 항목 | 명령 | 결과 |
| --- | --- | --- |
| 광장 로컬 실행 두 번(시드 42, 세 주인, 단계별 시간·상태) | `/tmp/q768-measure/measure.py`(저장소 밖 임시 스크립트, `HarnessPlazaRun` 직접 호출) | 단계 로그 같음 True, 감사 결과 같음 True. 노드 루트 gateway `sha256:5a2a5801…`, shared `sha256:fa06a925…`, private-A `sha256:59f50bcb…`, private-B `sha256:dff16641…`, private-C `sha256:f33bd93f…`, links 16, ok true |
| 서버 쪽 호출 시간 | 같은 실행 | 최대 0.34초(첫 advance), confirm 0.07~0.17초, 거부 응답 0.00초 |
| 꽂기 전 advance | 같은 실행 | ok false, status blocked, reason blocked |
| 대기 전 confirm, 다른 주인 confirm | 같은 실행 | reason not_your_confirmation(3·6·9·13·15·18단계 모두) |
| 15·17·18단계 판정 | 같은 실행 | 15 deny missing_owner_signature, 17 deny no_write_down, 18 deny no_write_down |
| 도구 결과 크기 | `/tmp/q768-measure/size.py`(RunStore) | state 2065~2524자, 첫 advance 응답 3589자, 감사 53행 8807자 |
| 하네스 광장 핀 | `python scripts/harness_plaza_pin_check.py` | `harness-plaza pin OK owners3 owners2`, 종료 코드 0 |
| 빌더 이미지 광장 점검 | `python scripts/image_tree_smoke.py` | 종료 코드 1. healthz PASS, 광장 경로 404, 누락 모듈 4개(위 3번) |
| 안내서 점검 | `python scripts/builder_agent_guide_check.py` | 통과(도구 6개, 사용자 확인 대기 6개), 종료 코드 0 |
| 점검 도움말 | `python scripts/builder_agent_guide_check.py --help` | `Usage: ...`, 종료 코드 0. 모르는 인자는 2, 없는 파일은 1 |
| 도구 이름 오타 문서 | `plaza_audit`을 `plaza_audt`로 바꾼 임시 문서 | 종료 코드 1, `:70: 도구 이름 plaza_audit이 문서에 없다`와 오타 줄 4개 |
| 키 값 문서 | `<API 키>`를 영문·숫자 28자 값으로 바꾼 임시 문서 | 종료 코드 1, `:192: x-api-key 값이 자리 표시자가 아니다`, `:192: 키처럼 보이는 긴 값 k3yA…` |
| 실주소·접두어 키 문서 | 주소를 https 주소로, 키를 `sk-` 값으로 바꾼 임시 문서 | 종료 코드 1, `:191: curl 주소가 자리 표시자가 아니다`, `:192:` 두 줄 |
| 확인 대기 표시 누락 문서 | 키 발급 행과 단계 끝 표시를 지운 임시 문서 | 종료 코드 1, `:202: 키 발급 항목에 사용자 확인 대기 표시가 없다` |
| 수용 기준 시험 | `cd gateway && python -m pytest tests/test_builder_agent_guide.py tests/test_scripts_help.py -q` | 4 passed |
| 속성 표 관련 시험 | `pytest gateway/tests/test_builder_agent_guide.py test_scripts_help.py test_properties_table_format.py test_properties_nodes_exist.py test_properties_test_paths.py test_docs_property_ids_defined.py test_design_docs_property_refs.py test_report_headers.py -q -n 4` | 126 passed |
| 전체 시험 | `scripts/ci_gate.sh --only pytest` | PASS 1645 passed, 1 skipped(4절) |

측정 중 `RunStore`로 띄운 노드 다섯 개(내 임시 디렉터리 `/tmp/q768-size-*`)가 남아 그 PID만 kill로 종료했다. `RunStore`에는 close가 없다.

## 3. 가이드와 어긋난 점

안내서 9절에 같은 내용을 적었다.

| 파일 | 내용 |
| --- | --- |
| provider-guide__flow__nodes__mcp-tools.txt | 하는 일 단락은 "사용 가능 상태여야 목록에 나옵니다", 설정 표와 provider-guide__flow__editor__mcp.txt는 "운영 중이거나 사용 가능" |
| provider-guide__flow__nodes__mcp-tools.txt | 도구 선택이 설정 표에서는 선택 항목, 선택에 따라 달라지는 항목 단락에서는 "도구(필수)" |
| provider-guide__flow__nodes__agent-harness.txt, provider-guide__flow__examples.txt | 운영 규칙이 카드 페이지에서는 입력 포트, 예시 1에서는 카드에 넣는 값 |
| 가이드에 없음 | 하네스 한도의 기본값과 범위, 하네스 최대 도구 호출 수와 에이전트 최대 반복 횟수의 우선순위, 직접 띄운 MCP 서버의 호출 주소 모양, MCP 도구 카드 헤더 값의 저장·마스킹, Streamable HTTP 세션 식별자 유지 여부, 모델 응답 시간 |

## 4. 전체 시험

`GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`(커밋 `ed88b48`): PASS, 1645 passed, 0 failed, 1 skipped, 0 errors, 118초. 첫 시도는 `GATE_PYTHON` 없이 시스템 python3로 돌아 `No module named pytest`로 FAIL이었고, 인터프리터만 지정해 다시 돌렸다.

## 5. 핀과 변이 검사

- M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값은 바꾸지 않았다. 제품 코드와 기존 시험 파일을 고치지 않았다. 하네스 광장 핀 점검은 OK다.
- 변이 검사: 필요 없다. `gateway/gateway` 변경이 없다. 새 파일은 문서 점검 스크립트와 그 시험이다.

## 6. 커밋

| SHA | 내용 |
| --- | --- |
| `067ead6` | 보고서 초안 |
| `fd0ca0e` | 안내서 |
| `db5f5ae` | 점검 스크립트 |
| `b34a013` | 시험과 LIVE-P615 정의 |
| `ed88b48` | 보고서 본문 |
| 마지막 커밋 | 전체 시험 결과 기록. 자기 SHA는 보고서 안에 적을 수 없어 `git log -1 q768-builder-agent-flow-guide`로 확인한다 |
