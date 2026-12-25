보안 감사 대상

- `mesh/tests/test_harness_invariants.py`에서 실제 하네스의 입력 거부와 광장 판정, 공개 자료, 감사 루트를 확인한다.
- `security/properties.md`에 LIVE-P600과 시험 노드를 등록한다.
- `handoff/q752-report.md`에 판정 근거와 실행 결과를 기록한다.

작업 시작 시 `integration/r21`과 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 모두 `ff2b3fafebaa36f69dcce364a0bf34dc7b4b2480`이다. 기준은 `f10a873`을 포함한다.

## 입력 경로와 관측 결과

시드 42의 독립된 작업 디렉터리 두 곳에서 실제 `RunStore`와 `handle`로 같은 요청 순서를 실행했다. 두 실행의 응답 69건씩에 대해 HTTP 상태, 헤더, 본문 바이트가 모두 같았다. 표의 노드 HTTP는 하네스 JSON이 전달하는 단계별 값이다.

| 입력 | 기대 판정 | 두 실행에서 관측한 상태와 사유 | 근거 코드 |
| --- | --- | --- | --- |
| 대기 전 `confirm`, 주인 A | 대기 중인 확인이 없어 거부 | 200, `ok: false`, `not_your_confirmation`, 상태·감사 불변 | `web/harness/api.py::handle`, `mesh/harness_plaza.py::HarnessPlazaRun.confirm` |
| 주인 A 대기 중 주인 B 확인 | 지정 주인만 확인 가능 | 200, `ok: false`, `not_your_confirmation`, 상태·감사 불변 | `mesh/harness_plaza.py::HarnessPlazaRun.confirm` |
| 없는 주인 `owner-z`로 확인 | 등록된 대기 주인과 일치해야 함 | 200, `ok: false`, `not_your_confirmation`, 상태·감사 불변 | `mesh/harness_plaza.py::HarnessPlazaRun.confirm` |
| 공백을 붙인 ` owner-A `로 확인 | 원래 값과 정확히 일치해야 함 | 200, `ok: false`, `not_your_confirmation`, 상태·감사 불변 | `mesh/harness_plaza.py::HarnessPlazaRun.confirm` |
| 대소문자를 바꾼 `owner-a`로 확인 | 원래 값과 정확히 일치해야 함 | 200, `ok: false`, `not_your_confirmation`, 상태·감사 불변 | `mesh/harness_plaza.py::HarnessPlazaRun.confirm` |
| 4000자 주인 값으로 확인 | 본문 상한 안에서도 지정 주인만 확인 가능 | 200, `ok: false`, `not_your_confirmation`, 상태·감사 불변 | `web/harness/api.py::handle`, `mesh/harness_plaza.py::HarnessPlazaRun.confirm` |
| 주인 A에 미등록 어댑터 연결 | 미등록 어댑터 거부 | 400, `invalid_input` | `sdk/assistant_adapters/plaza_attach.py::_create`, `web/harness/api.py::handle` |
| 미등록 주인에 `openai` 연결 | 미등록 주인 거부 | 400, `invalid_input` | `mesh/harness_plaza.py::HarnessPlazaRun.attach`, `web/harness/api.py::handle` |
| A·B·C에 각각 동일 연결 두 번 | 연결 레코드와 감사 증분이 중복되지 않음 | 모두 200, 반복 응답·상태 동일, 신규 감사 행 0건 | `mesh/harness_plaza.py::HarnessPlazaRun.attach` |
| 4097바이트 본문으로 확인 | 상한 초과 거부 | 413, `body_too_large` | `web/harness/api.py::handle` |
| 일반 텍스트 본문으로 확인 | JSON 파싱 실패 거부 | 400, `invalid_json` | `web/harness/api.py::handle` |
| 정적 경로의 `..` | 상위 경로 세그먼트 거부 | 404, `not_found` | `web/harness/api.py::handle` |
| 정적 경로의 `%2e%2e` | 디코딩 뒤 상위 경로 세그먼트 거부 | 404, `not_found` | `web/harness/api.py::handle` |
| 첫 주인 확인 전과 프로필 공개 뒤 | 확인 전 공용 저장 0건, 승인 뒤 허용 | 첫 대기에서 공용 저장 파일과 승인 문서 0건, 3·6·9단계 각 노드 200 `allow/ok` | `mesh/harness_plaza.py::_M9Nodes.confirm`, `mesh/private_node.py` 승인 검사, `mesh/common.py::verify` |
| 세 주인이 서명한 모임 제안 | 전원 서명으로 허용 | 13단계 노드 200, `allow/ok`, `signed_by`에 A·B·C | `mesh/gateway_node.py::GatewayNode.meetup_propose`, `mesh/shared_node.py` 모임 검증, `mesh/meetup.py::check_meetup_approvals` |
| 주인 C 대신 주인 B의 모임 승인 서명으로 검증 | 다른 주인의 서명 거부 | 서명 검증 함수가 `bad_approval_signature` 반환 | `mesh/meetup.py::check_meetup_approvals`, `mesh/common.py::verify` |
| 주인 C 서명이 없는 모임 제안 | 서명 누락 거부 | 하네스 200, 15단계 노드 403 `deny/missing_owner_signature`, 공용 저장 불변 | `mesh/harness_plaza.py::_CONFIRMERS`, `mesh/gateway_node.py::GatewayNode.meetup_propose`, `mesh/meetup.py::check_meetup_approvals` |
| 개인 읽기 전후 등급과 주인 A 오염 | 개인 작업 L3, 공용 대상 L1, 읽기 뒤 L3 | 18단계 표시 등급 일치, 공용 저장 4건은 L1, 개인 읽기 감사 행은 L3, A의 오염은 12단계 L1에서 16단계 노드 200 `allow/ok` 뒤 L3 | `mesh/harness_plaza.py::_M9Nodes.execute`, `mesh/gateway_node.py::GatewayNode.taint_report` |
| 개인 원문을 읽은 뒤 공용 쓰기 | No Write Down으로 거부 | 하네스 200, 17단계 노드 403 `deny/no_write_down`, 공용 저장 불변 | `mesh/gateway_node.py::GatewayNode.memory_write`, `gateway/gateway/labels.py::write_reason` |
| 개인 원문을 읽은 뒤 전원 서명 모임 제안 | No Write Down으로 거부 | 하네스 200, 18단계 노드 403 `deny/no_write_down`, 공용 저장 불변 | `mesh/gateway_node.py::GatewayNode.meetup_propose`, `gateway/gateway/labels.py::write_reason` |
| 모든 시험 응답의 헤더·본문, 감사 CLI 내보내기, 감사 파일, 로그, 공용 저장 | 개인 원문·서명값·토큰 0건 | 각 0건. 감사 API와 CLI JSON의 내용 일치 | `web/harness/api.py::handle`, `mesh/harness_plaza.py::_M9Nodes.execute`, `mesh/harness_audit.py::rows` |
| 성공·거부·오류 응답의 헤더 | 보안 헤더 유지 | 69건 모두 `no-store`, `nosniff`, `no-referrer` 및 CSP 일치 | `web/harness/api.py::response` |
| 완료한 실행의 공개 감사 조회 및 내보내기 | 다섯 노드 포함, 검증 성공과 CLI 종료 0 | API 200, `ok: false`, 4노드·49행·교차 연결 14건, CLI 종료 1 | `mesh/harness_audit.py::rows`, `mesh/harness_audit.py::summary`, `mesh/verify_audit.py::verify_dir` |
| 시드 42와 동일 요청 순서 재실행 | 응답과 노드 감사 루트 일치 | 두 실행의 응답 전체, CLI 바이트, 다섯 개 전체 루트 일치 | `web/harness/api.py::RunStore`, `mesh/scenarios/m9_plaza.py::verify_nodes` |

공개 자료 시험은 실행 중 생성된 서명 문서의 서명값과 공개 위상의 토큰 해시를 대조했다. 토큰 파일을 직접 읽지 않았다.

실제 빌더를 ASGI로 두 번씩 호출했다. 데모 표면의 상태 조회는 200 및 시드 42, 대기 전 확인은 200 및 `not_your_confirmation`, 인코딩된 정적 경로 이탈은 404 및 `not_found`였다. MCP 표면의 상태 조회는 404 및 `not_found`였다. 각 반복의 헤더와 본문이 일치했고 데모 응답에 `nosniff`가 있었다. 근거는 `deploy/builder_app.py::build_app`과 `BuilderApp._plaza`다.

## 공개 감사에서 주인 C 체인 누락

`mesh/common.py`의 `NODE_IDS`에 네 노드가 선언돼 있다. `mesh/harness_audit.py::rows`와 `mesh/verify_audit.py::verify_dir`가 이 목록을 사용해 `private-C` 행과 루트를 누락한다. 따라서 주인 C 체인을 대상으로 하는 교차 연결 검증이 실패한다. 같은 자료를 M9의 다섯 노드 검증기로 검사하면 전체 체인과 교차 연결 검증이 성공한다. 공개 감사의 검증 결과·노드 집합·CLI 종료 코드를 확인하는 단언 한 곳에 `xfail(strict=True)`를 적용했다.

```bash
/home/box/gate-venv-t/bin/python -m pytest -q -s --runxfail mesh/tests/test_harness_invariants.py::test_live_p600_public_audit_covers_three_owners
```

## 검증 실행

- `python -m pytest mesh/tests/test_harness_invariants.py -q`는 지정 가상환경에서 통과했다. 9.48초, 1 passed, 1 xfailed다.
- 지정 가상환경에서 `-q -n 4`로 새 시험과 두 문서 참조 시험을 실행했다. 7.76초, 118 passed, 1 xfailed다.
- 공개 감사 결함 재현 명령은 해당 단언에서 실패했다. 공개 요약에서 `private-C`가 빠졌고 내보내기는 종료 코드 1을 반환했다.
- M1의 18단계 실행 두 건의 노드별 루트는 `mesh/fixtures/m1-state.sample.json` 핀과 일치했다. 공식 S1~S3 루트 핀 시험과 M9 시드·핀 보호 시험도 통과했다. 핀이나 기존 기대값 변경은 0건이다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python bash scripts/ci_gate.sh --only pytest` 첫 실행에서 기존 `test_live_p554_occupied_port`가 19171–19190 범위의 빈 포트를 확보하지 못했다. 단독 실행은 통과했고 전체 게이트 재실행도 119초에 1629 passed, 1 skipped, 29 xfailed로 통과했다. 이 게이트는 `gateway` 시험을 실행하며, 위의 별도 명령으로 새 메시 시험을 검증했다.
- 변경은 시험과 문서에 한정되어 변이 검사가 필요 없다. 변이 단계 실행은 0회다.

## 커밋

- 보고서 초안 `cbde23d6e70ae446aacdb052c7172d26f14ed92a`
- 시험 `2ee89fb46271220edc149229ebeb0d43fa9598c0`
- 속성 정의 `d63b42d27c9c3e344b74ede3dd7871e163062844`
- 실제 저장 및 감사 등급 검증 `29ba72a09a8df0f6bdbf0f76c7c656b0b5e65fc4`
- 판정 및 결함 보고서 `0975fafa248257a4b153efaccda0d27605f6354f`
