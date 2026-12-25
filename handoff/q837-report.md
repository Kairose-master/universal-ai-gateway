보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/harness/api.py` | 실제 AI 시도 요약의 공개 투영과 재현 모드 응답 |
| `web/harness/tests/test_plaza_game_live_bubbles.py` | 진행 응답, 상태, 연출 데이터의 일치 |
| `handoff/plaza-api-contract.md` | 실제 AI 실행의 응답 키와 공개 범위 |
| `security/properties.md` | LIVE-P684 정의와 시험 연결 |
| `handoff/q837-report.md` | 기준과 시험 결과 |

작업 시작 기준 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `986bdd8f37527c54197c475876c04da151aee494`다.

## 수정 전 재현

`/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_plaza_game_live_bubbles.py::test_live_p676_public_attempts -q -rx -n 2`에서 엄격한 예상 실패 1건을 확인했다. 제공자의 도구 제안이 불일치한 단계에서 공개 연출의 횟수 표기가 누락됐다.

## 변경과 공개 범위

`RunStore`는 완료 단계에서 기존 실제 AI 시도 횟수와 오류 코드 배열을 가져와 공개 판정에 저장한다. 실제 AI의 진행 응답 최상위 `steps`, 중첩 `state.steps`, 연출의 `decisions`가 같은 요약을 공개한다. `GET /plaza/api/state`와 실제 AI 내보내기도 공개 상태를 쓴다. 불일치는 기존 `invalid_ai_proposal` 코드로 표시한다. 시도 기록이 없는 단계에서는 필드를 생략한다. 공개 요약에서 제공자 응답 본문, 모델 프롬프트, 인증 값을 제외한다. 도구 제안과 서명 확인, 게이트웨이 판정은 기준 구현을 사용한다.

LIVE-P684는 `test_live_p676_public_attempts`에 연결했다. 시험은 루프백 제공자에 실제 전송 경로를 연결하고 `RunStore`, `handle`, 시나리오의 메시 노드와 연출 투영을 실행했다. 외부 OmniRoute 실호출과 화면 13건 수정은 이 시험 범위에 포함되지 않았다.

## 실행 결과

아래 Python 명령은 `/home/box/gate-venv-t/bin/python`으로 실행했다.

| 검증 | 실행 대상 | 결과 |
| --- | --- | --- |
| 실제 AI 시도 요약 회귀 | `-m pytest web/harness/tests/test_plaza_game_live_bubbles.py -q -n 2` | 3건 통과. 확인 전, 확인 완료, 제안 불일치, 상태 조회와 연출 표기를 확인했다. |
| 하네스 전체 | `-m pytest web/harness -q -n 2` | 132건 통과, 기준 브랜치의 예상 실패 6건. |
| API 응답 계약과 속성 참조 | `-m pytest web/harness/tests/test_plaza_api_contract.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_doc_roots_are_pinned.py gateway/tests/live/test_official_roots.py -q -n 2` | 종료 코드 0. 계약 본시험과 두 속성 검사, 시드 42의 M1 재실행과 공식 S1~S3 감사 루트 핀 검사를 통과했다. 공용 프로필 키 노출의 기존 예상 실패 1건을 확인했다. |
| 광장 감사 핀 | `PYTHONPATH=. /home/box/gate-venv-t/bin/python scripts/harness_plaza_pin_check.py` | `harness-plaza pin OK owners3 owners2`. |
| 기준 대비 재현 응답 바이트 | 기준과 변경판에서 두 주인 및 세 주인 실행을 각각 완료했다. 연결과 진행·확인의 응답 및 상태, 상세 상태, 연출, 감사, 내보내기, 검증 조회의 원시 본문을 순서대로 해시했다. | 두 주인과 세 주인 모두 변경 전후 SHA-256이 일치했다. |
| 잔류 프로세스 | `ps -eo pid,ppid,args`에서 `mesh.node`를 찾아 작업 사본 경로를 확인했다. | 작업 사본의 메시 노드 0개. |

하네스의 기준 예상 실패는 아래 시험 노드로 재현한다. 명령은 `/home/box/gate-venv-t/bin/python -m pytest <시험 노드> -q -rx -n 2`다.

| 시험 노드 | 사유 |
| --- | --- |
| `web/harness/tests/test_api_robust.py::test_live_p604_str_body_contained` | 문자열 본문이 `AttributeError`를 전달한다. |
| `web/harness/tests/test_api_robust.py::test_live_p604_none_body_contained` | `None` 본문이 `TypeError`를 전달한다. |
| `web/harness/tests/test_audit_view.py::test_live_p598_node_roots_hex16` | 감사 루트의 접두사 때문에 화면의 16진수 형식 검사에서 제외된다. |
| `web/harness/tests/test_guide.py::test_live_p597_done_points_to_visible_roots` | 감사 루트 형식의 불일치로 완료 안내가 가리키는 루트가 표시되지 않는다. |
| `web/harness/tests/test_plaza_api_contract.py::test_live_p657_step_text_excludes_profile_keys` | 2·5·8단계의 공개 설명에 공용 프로필 키가 포함된다. |
| `web/harness/tests/test_plaza_game_polish.py::test_live_p650_step_19_public_actor` | 19단계의 공개 감사 행이 철회 요청자의 비서 ID 대신 게이트웨이를 기록한다. |

제품 코드 `gateway/gateway` 변경이 없어 변이 검사가 필요하지 않다. 전체 게이트와 변이 검사는 실행하지 않았다.

## 변경 커밋

| SHA | 내용 |
| --- | --- |
| `685d28aae3b797acda0a1e1b1c9cc18c7c60280c` | 수정 전 결함 재현 기록 |
| `9ad1e98ff20b0b9440c2a736bb47f45ca56e0f1a` | 공개 상태와 연출에 시도 요약 연결 |
| `73507d6a68dc600eed5fd86bc8a8cb04bc9a18ce` | 회귀 시험의 예상 실패 해제와 세 응답 위치 검사 |
| `6afa0d36409360ae1d211fc173aab1113f8beff7` | API 응답 계약과 LIVE-P684 정의 |
| `6a0ec36557853db5c28c84a773b5e0b05dd4b0bd` | 제안 검증에서 거부된 단계의 응답 형식 명시 |
