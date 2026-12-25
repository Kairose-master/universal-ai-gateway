보안 감사 대상

# q508 12/7 보안 감사 요청서 초안

변경 파일

- `handoff/security-audit-r22-request.md`
- `handoff/q508-report.md`

감사자가 볼 지점

요청서는 영역 아홉 개의 표이다. 열은 영역, 파일, 바뀐 커밋, 속성 ID, 확인 명령, 감사자가 볼 지점이다. 감사 지점은 출처 보고서의 문장을 겹낫표로 옮기고 보고서 이름을 붙였다. 맨 끝의 열린 항목은 한계 절 문장이다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD`는 `01c106b22a286ce7468aa23ea50fb05c5d60d570`이었다. 작업 사본을 만들 때의 `integration/r21`은 그 자식 `9b32a437b9da2ce6450e7529129c4b832c0de5e9`이다. 그 커밋은 LIVE-P23 게이트웨이 트리 핀 한 줄이다. 브랜치는 `q508-security-audit-request`이다. push하지 않았다.

`handoff/r22-batch3-report.md`는 없다. `handoff/q484-report.md`는 첫 줄이 보안 감사 대상이 아니다. 시나리오 루트 게이트 절은 그 본문과 `01c106b`의 LIVE-P204 정의에서 가져왔다.

## 표에서 뺀 항목

파일 경로와 속성 ID는 `rg`로 확인했다. 요청서 표의 경로 35개는 기준 트리에 있다. pytest 노드 이름은 해당 시험 파일의 `def`와 맞다.

뺀 속성 ID:

- LIVE-P327, LIVE-P328, LIVE-P329, LIVE-P341, LIVE-P348, LIVE-P349는 `rg` 결과가 0건이다.
- LIVE-P326은 `handoff/q499-report.md`에만 있고, 그 보고서는 LIVE-P326~P329를 쓰지 않았다고 적는다.
- LIVE-P340은 `handoff/q501-report.md`에만 있다. q501은 모의 카카오 채널을 제품 파일로 넣지 않았다. 채널 행의 파일은 배치1이 수락한 `gateway/gateway/kakao_mock/server.py`이다.

A3-P1, A3-P2, A3-P3는 `security/properties.md` 표에 없다. A3-P1은 `web/mesh/tests/test_live_map.py`와 `handoff/r22-batch1-report.md`에 있다. A3-P2와 A3-P3는 `handoff/cloud/a3-live-map-report.md`에 있다. 배치1 수락 문장이 A3-P1~P3이라 표에 남겼다. A3-P4는 같은 클라우드 보고서와 시험 함수 `test_A3_P4_draw_items_follow_state`에 있고, 배치1 수락 문장에는 없다. 표의 속성 ID에는 넣지 않았다.

q477, q478, q480, q481은 구현을 보류한 보고서이고 그 시점의 트리에 규칙 파일이 없었다. 기준 트리의 같은 주제 파일은 q489~q492 커밋에 있다. 보류 보고서가 없다고 적은 경로를 표의 파일로 두지 않았다.

`gateway/gateway/api.py`는 Host 서빙 진입점이다. 지정 보고서의 보안 감사 대상 절이 그 경로를 적지 않아 표에는 `gateway/gateway/host_check.py`를 두었다. q487이 가리킨 모듈이 그 파일이다.

채팅 서버의 Host 거절 본문은 `{"error": "invalid host"}`이다. 게이트웨이 `INVALID_HOST_BODY`와 q495 이후의 지도 서버는 `{"error":"invalid_host"}`이다. 채팅 Host 분기를 단독으로 보는 시험 파일은 `web/chat/tests`에 없다. 확인 명령은 공유 검사기 시험 `gateway/tests/test_host_check.py`이다.

## 열린 항목 대조

한계 절 문장은 요청서에 그대로 두었다. 기준 트리에서 확인한 뒤는 아래다.

- q479의 `deal-` 일반 쓰기 문장: `handoff/r22-batch2-report.md`는 이 한계가 q486으로 닫혔다고 적는다. `RESERVED_PREFIXES`는 `mesh/rules`의 `key_prefix`로 만들어진다.
- q479의 재시작 뒤 횟수가 비는 문장: q494가 판정을 `deal-quota.json`에 남긴다. 반복 제시로 구간을 좁히는 문장과 본문에 하한·상한 필드를 넣지 못하는 문장은 그 뒤에 닫히지 않았다.
- q479의 `unknown_slot` 사유 표 문장: `web/mesh/static/memory_map.js`에 `unknown_slot` 문장이 있다. q502가 사유 문장을 추가했다.
- q480의 규칙이 없다는 문장: `mesh/rules/care_status.py`가 있다. 방문 요일 공개의 간접 노출 문장은 q491 한계 절과 같다.
- q490의 `reserved_key` 사유 표 문장: `memory_map.js`에 `reserved_key` 문장이 있다. 첫 낱말 판정과 자유 서술 문장은 그대로다.
- q491의 세 문단은 그대로다.
- q492의 사유 표 문장: `reserved_key`는 표에 있다. `args_not_in_plan`과 `body_mismatch`는 표에 없다. q502는 그 둘에 표 밖 표시를 적용한다고 적는다. 스크립트 선차단, `judge`, `node_record_hash` 문장은 그대로다.
- q499의 알려진 한계는 `## 한계` 제목이 아니다. 감사 지점이 그렇게 부르고, `mesh/common.py`의 `OWNERS`는 owner-A, owner-B이며 `mesh/launch.py`의 `--role`은 hub, a, b이다. 요청서 열린 항목에 그 문단을 넣었다.

`handoff/r22-batch2-report.md`의 httpx 의존성 문장은 한계 절이 아니라 요청서 열린 항목에 넣지 않았다.

## 시험

제품 코드와 시험을 수정하지 않았다. 새 속성 ID를 만들지 않아 `security/properties.md`에 정의를 추가하지 않았다. 시나리오 시험을 새로 두지 않았다. M1 18단계 감사 루트와 공식 S1~S3 핀의 기대값은 바꾸지 않았다.

`GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t GATE_OUT=/tmp/q508-ci scripts/ci_gate.sh --only pytest`는 pytest PASS, 1472 passed, 0 failed, 1 skipped, 0 errors이다. 로그 요약은 `1472 passed, 1 skipped, 29 xfailed in 32.43s`이다. 이 게이트에 `gateway/tests/test_docs_property_ids_defined.py`와 `gateway/tests/test_design_docs_property_refs.py`가 들어 있다.

`gateway/gateway` 제품 코드를 바꾸지 않았다. 변이 검사 `handoff/hr/mutlock2.sh`는 필요 없어 돌리지 않았다.

## 커밋

요청서와 보고서 본문 커밋은 `a0033a25846267809e75f95a2cb7a9024271b161`이다. 이 절의 SHA 기록은 그 다음 커밋이다. push하지 않았다.
