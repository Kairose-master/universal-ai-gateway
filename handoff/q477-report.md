보안 감사 대상

변경 파일은 `handoff/q477-report.md` 하나다. 규칙 모듈, 시나리오, 시험, `web/mesh/fixtures/m3-state.json`은 이 브랜치에 없다.

감사 지점:

- 작업 기준은 `integration/r21`의 `b00ac2dafc495acacf8bea98f224e28f133032d3`다. `70d0f1e`는 그 조상이다. 시작 전 `git -C /workspace/kakao-gateway/wt-int21 cat-file -e integration/r21:mesh/rules/__init__.py`는 성공했다. 작업 사본은 `/workspace/kakao-gateway/wt-q477`, 브랜치는 `q477-a2-owner-accept-reject`다. push하지 않았다.
- 지정 슬롯은 `tue-1500-A`, `tue-1500-B`다. 공용 키 접두사는 `decision-`다. `mesh/common.py`의 `rule_key`는 `f"{key_prefix}{slot}"`이라 공용 키는 `decision-tue-1500-A`, `decision-tue-1500-B`다. 같은 파일 39행 `KEY_RE`는 `^[a-z0-9][a-z0-9-]{0,63}$`다. 이 세션에서 그 식에 `decision-tue-1500-A`와 `decision-tue-1500-B`는 맞지 않고, 기존 키 `reply-tue-1500`와 `avail-tue-pm`은 맞는다.
- `mesh/shared_node.py` `commit`은 서명 검사와 `_check_inner`보다 앞에서 키가 `KEY_RE`에 맞지 않으면 `400 bad_request`를 반환한다. `mesh/gateway_node.py` `_commit`은 공용의 400을 상태와 `reason_code` 그대로 돌려준다. `mesh/private_node.py` `declass_commit`은 그 상태를 호출자에게 전달한다. 세 파일은 수정하지 않았다. 이 식을 바꾸거나 슬롯 식별자를 바꾸지 않으면 기밀 해제 결과가 공용에 남지 않는다. 슬롯 식별자를 바꾸면 지정 슬롯이 아니다. 그래서 구현을 올리지 않았다.
- 확인은 두 갈래다. 첫째, 위 식과 `commit`의 키 검사를 코드에서 읽었다. 둘째, 작업 사본에 규칙 `meeting-decision.v1`과 시나리오를 잠시 두고 시드 42로 `/tmp/m3-smoke`에 한 번 실행했다. 노드는 기준 코드 그대로다. 수락 반복과 거절 반복 모두 6단계·11단계(`declassify.commit`)가 `decision=deny`, `reason_code=bad_request`, `http=[400]`, `owner_cli=ok`, `declassified_by=null`이다. 4단계·9단계 직접 쓰기는 키 `direct-a`, `direct-b`라 식은 통과하고 `403 no_write_down`이다. 5단계·10단계는 `202 pending_owner_approval`이다. 공용 항목은 `meeting-proposal`뿐이다. `checks.outcome`은 `불성사`, `steps_ok`는 거짓, `chains_ok`는 참, `cross_links`는 12다. 주인 CLI가 `ok`인 것은 그 제안이 `check_proposal`을 통과했다는 뜻이다. 게이트웨이가 `403`과 `bad_output`을 주지 않고 공용의 `400 bad_request`를 전달한 것은 `/v1/declassify`가 제안 검사 뒤에 공용 커밋까지 갔다는 뜻이다. 공용 `_check_inner`의 `check_proposal`·승인 키·`rule_key` 재검증은 키 식 거절 뒤에 있어 이 실행에서는 도달하지 않았다. 실행 중 만든 규칙·시나리오·시험·픽스처는 실패 기록이라 커밋하지 않고 지웠다. 결과 JSON은 `/tmp/m3-smoke/mesh-run-m3.json`에 남아 있다.
- 슬롯과 주인의 결속도 기존 검사만으로 지정대로 닫히지 않는다. `mesh/rules/__init__.py` `_read_module`은 `RULES`에 `rule_id`, `key_prefix`, `phrases`, `slots`, `judge`만 복사한다. `check_proposal`은 문구표와 제안 해시를 보고 슬롯 접미와 지정 주인을 비교하지 않는다. 개인 노드 `declass_request`는 `proposal.owner`를 그 노드의 주인으로 찍는다. 주인 CLI는 `proposal.owner`와 묶음 주인이 다르면 `not_owner`다. 개인 커밋, `/v1/declassify`, 공용 `_check_inner`는 그 `proposal.owner`의 승인 키로 서명을 본다. 주인 A가 만든 `tue-1500-A` 제안에 주인 B가 서명하면 이 경로가 거절한다. 주인 B의 개인 노드가 슬롯 `tue-1500-A`로 요청하면 제안의 주인은 `owner-B`가 되고, B의 키가 맞으면 키가 식만 통과할 때 `decision-tue-1500-A`에 `declassified_by=owner-B`로 남는다. 슬롯마다 지정 주인만 성립하게 하려면 `check_proposal`이나 `declass_request`나 `_check_inner`를 고쳐야 한다. 그 파일들은 수정 금지다.
- `mesh/shared_node.py`의 `RESERVED_PREFIXES`는 `avail-`, `reply-`뿐이다. `decision-`은 그 목록에 없다. 공용 쓰기 선점은 q486 범위다. `shared_node.py`는 고치지 않았다.
- `web/mesh/live.py` 30행 `_KEY_RE`는 같은 식이다. `_entry`는 식에 맞지 않는 키를 버린다. `web/mesh/static/memory_map.js`의 성사 표시는 `meeting-proposal`과 `reply-tue-1500`을 본다. 두 파일은 수정 범위 밖이라 고치지 않았다.
- 규칙 파일을 올리면 `mesh/tests/test_rules_registry.py`의 LIVE-P200 개수와 LIVE-P200·LIVE-P202 규칙 집합 기대값이 바뀐다. 그 기대값, M1 18단계 감사 루트, 공식 S1~S3 핀은 기준 커밋 그대로다. 정리 뒤 `RULES` 키는 `meeting-reply.v1`, `slot-availability.v1`이다.
- `gateway/gateway` 변경이 없다. `handoff/hr/mutlock2.sh`는 실행하지 않았다. 제품·시험 diff가 없어 `scripts/ci_gate.sh --only pytest`와 mesh pytest도 실행하지 않았다.

커밋: e4a0262a87b12a6da4aaaec3c48ba995c272d7bf
