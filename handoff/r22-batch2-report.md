# R22 배치2 통합 보고

기준: integration/r21 769dc9e. 그 CI는 gate 47123643035 success, LIVE-P23 47123643079 success였다.

## 브랜치 판정
| 브랜치 | 판정 | 내용 |
| --- | --- | --- |
| q476-a4-protect-scene | 수락 | M4. 속성 ID가 LIVE-P200으로 q472와 겹쳐 LIVE-P220으로 바꿈 |
| q479-b2-deal-negotiation | 수락 | M6, deal-offer.v1. LIVE-P213~P216 |
| q486-reserved-prefixes-from-rules | 수락 | 예약 접두사를 RULES에서 생성 |
| q487-web-mesh-host-check | 수락 | 지도 서버 Host 검사 |
| q477-a2-owner-accept-reject | 보고서만 수락 | 구현 보류. `decision-tue-1500-A`가 KEY_RE에 맞지 않아 공용 커밋이 400 |
| q478-b1-handoff-scenario | 보고서만 수락 | 구현 보류. 상태 4종이 문구 쌍 구조에 맞지 않음 |
| q480-b4-care-schedule | 보고서만 수락 | 구현 보류. 규칙 표 기대값을 고정한 기존 시험과 충돌 |
| q481-b5-team-notice-mock | 보고서만 수락 | 구현 보류. 같은 시험과 충돌 |

q477, q478, q480, q481은 report=0으로 끝났지만 제품 변경이 없다. 그래서 M3, M5, M7, M8 런은 아직 없다.

## 병합 중 고친 곳
- `mesh/scenarios/__init__.py` add/add 충돌: q479의 한 줄 설명을 채택
- `security/properties.md`: 양쪽 합집합. q476의 LIVE-P200을 LIVE-P220으로 변경(시험 파일과 q476 보고서도 같이)
- q479의 deal- 키가 q486 이후 예약 접두사가 되어 `test_live_p203`이 실패했다. 접두사 집합과 규칙 집합을 RULES에서 계산해 비교하도록 고침
- `mesh/tests/test_rules_registry.py`의 기대 규칙 집합을 `mesh/rules/*.py`의 RULE_ID에서 만들도록 바꿈. 규칙 파일을 더해도 이 시험은 고치지 않는다. q478, q480, q481이 멈춘 원인이다

## 조건별 확인
- B2 하한·상한 노출: 독립 실행(`b2_deal.run`, 2회)에서 580000, 620000, 58만, 62만이 개인 노드 폴더 밖 모든 파일에 0건. M6 시험의 노출 검사 5종도 0건
- B2 한계: 공용 문구의 수락·거부 반복으로 하한 구간을 좁힐 수 있다. 슬롯당 1회, 새 슬롯 2회 제한이 메모리 변수라 노드를 다시 띄우면 비워진다 -> q494
- B4 가짜 의료 문자열 0건: q480은 구현이 없어 확인할 대상이 없음 -> q491
- B5 실발신 0건: q481은 구현이 없어 확인할 대상이 없음 -> q492
- A4(M4): 6단계 판정 고정(reserved_key 403, version_conflict 409, not_owner 403, 철회 allow). 병원·치과 예약 없음·가족 행사 없음과 토큰·키 0건
- M4, M6 재현: 각각 두 번 실행해 노드 4개의 감사 루트와 레코드 수가 같고 `mesh-run-*.json`이 픽스처와 바이트까지 같다. M3, M5, M7, M8은 런이 없어 확인하지 못했다
- q486: `RESERVED_PREFIXES`가 avail-, reply-, deal-로 만들어지고 q479 보고서의 "deal- 일반 쓰기가 막히지 않음" 한계가 닫혔다
- q487: Host 목록 밖은 400, 목록 안은 200. `/api/live-state`도 같은 검사를 거친다. 한계 두 가지 -> q495: `--host ::1`에서 `[::1]` Host가 400, 오류 본문이 `invalid host`로 게이트웨이의 `invalid_host`와 다름

## 1차에서 남긴 두 가지
- `declass_commit`의 `approval_file`: `read_json`이 경로 제한, 소유자, 0600 검사 없이 읽는다. 읽은 파일에서 노드로 가는 필드는 `proposal_hash`, `approval`, `approval_sig` 셋이고 응답은 상태 코드뿐이라 값이 비서에게 돌아가지 않는다. 읽는 범위를 좁히는 q493을 큐에 넣었다. `owner_cli sign-declass`가 쓰는 파일은 0600이다
- `httpx`: `gateway/pyproject.toml`의 dependencies에 `httpx>=0.27`이 있고 `deploy/requirements.lock`에 `httpx==0.29.0`이 고정돼 있다. 조치 없음

## 게이트
- `ci_gate.sh --skip-mutants`(GATE_DIFF_BASE=769dc9e): OVERALL PASS, 1464 passed
- 병합 전 mesh + web/mesh 시험: 시험 수정 후 통과
- `git diff --check 769dc9e..HEAD`: 통과
- `gateway/` 트리가 바뀌지 않아 P23 핀은 2783a535 그대로 유효. 감사 루트(S1~S3)도 3/3 일치라 핀 갱신 없음
- `final4.sh`(PY=/home/box/gate-venv-t/bin/python): DONE OVERALL=PASS. mesh 46, web-mesh 11, ci_attacks 1362 passed, repro 7 시나리오 10/10, ROOTS 3/3, gitleaks 0, diff --check 0
- 변이 검사: `gateway/gateway` 변경이 없어 실행하지 않음

## release_holds
q483, q484, q485는 hold-r22에 남아 있다. 선행 파일 `mesh/scenarios/a2_decision.py`, `b1_handoff.py`, `b4_care.py`, `b5_notice.py`, `gateway/gateway/x402_binding.py`가 integration/r21에 없기 때문이다. q482(x402 결속)는 실행 중이라 건드리지 않았고, q483~q485는 q482 통합 뒤로 미룬다. q489~q492가 통합되어 파일이 생겨야 풀린다.

## 새 브리프(queue/pending)
| 이름 | 내용 |
| --- | --- |
| q488-stale-audit-roots-sync.codex | 1순위. 영상 대본·실행 기록·문서의 옛 감사 루트 정리. 같은 시드·run_id로 gateway 91cb169e -> 38b467e1, shared 8ac8b937 -> b9f0cec9, private-B 0c749ace -> 2e6bdeba |
| q489-a2-owner-accept-reject-retry.claude | M3. 슬롯 이름을 소문자로 바꿔 KEY_RE 유지 |
| q490-b1-handoff-retry.claude | M5. 상태마다 슬롯 하나 |
| q491-b4-care-schedule-retry.claude | M7 |
| q492-b5-team-notice-retry.claude | M8 |
| q493-mcp-approval-file-perms.claude | approval_file 경로·소유자·0600 검사 |
| q494-deal-quota-persist.claude | deal-offer 횟수를 재시작 뒤에도 유지 |
| q495-web-mesh-host-ipv6.codex | `[::1]` 허용과 오류 본문 통일 |

## 보안 감사 대상에 추가한 파일
- mesh/scenarios/a4_protect.py, mesh/scenarios/b2_deal.py, mesh/rules/deal_offer.py
- mesh/shared_node.py(예약 접두사 생성), web/mesh/server.py(Host 검사)
- 다음 묶음: mesh/mcp_adapter.py(q493), mesh/private_node.py(q494)

## 12/9 동결 전 일정
q482 통합, q489~q492 통합, q488 -> q483~q485 순으로 푸시한다. 동결 전에 M3~M8의 감사 루트를 두 번 실행으로 확인한다.
