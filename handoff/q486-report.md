보안 감사 대상

# q486 공용 노드의 예약 접두사를 규칙 표에서 가져오기

기준은 `origin/integration/r21`의 `769dc9ec2f915c384abb31f0e40a9ee624052cab`다. 작업 브랜치는 `q486-reserved-prefixes-from-rules`다. push하지 않았다.

## 고친 구멍

q472b 감사 지점이다. `mesh/rules/`에 규칙 파일을 더하면 그 `key_prefix`는 `mesh.common.RULES`에 들어가 기밀 해제 검사에 쓰인다. 공용 노드의 일반 쓰기 거절은 `RESERVED_PREFIXES = ("avail-", "reply-")` 고정 튜플이라, 새 접두사는 `reserved_key`에 들어가지 않았다. q477 이후 규칙이 늘면 다른 비서가 그 키를 일반 쓰기로 만들거나 덮을 수 있었다.

## 변경

`mesh/shared_node.py`의 `RESERVED_PREFIXES`는 import 때 `mesh.common.RULES`의 모든 `key_prefix`로 만든 튜플이다. 다시 계산하는 함수나 실행 중 수정 경로는 없다. 순서는 규칙 모듈 이름 정렬과 같다. 지금 값은 `("reply-", "avail-")`다.

`str.startswith`는 튜플 원소의 순서를 보지 않는다. `avail-`와 `reply-`로 시작하는 키의 일반 쓰기는 그대로 403 `reserved_key`다. 기밀 해제(`kind=declassify`)는 이 튜플을 쓰지 않는다.

`mesh/DESIGN.md` 규칙 표 절에, 규칙 파일을 추가하면 그 `key_prefix`가 예약 접두사가 된다고 적었다.

## 시험

| 시험 | 속성 ID | 판정 |
| --- | --- | --- |
| `test_live_p203_added_rule_prefix_rejects_general_write` | LIVE-P203 | 임시 트리에 `key_prefix`가 `note-`인 규칙을 두면 `note-sat-am`의 일반 쓰기(`kind=write`)는 403 `reserved_key`이고 공용 항목은 생기지 않는다. 그 프로세스의 예약 접두사는 `RULES`의 `key_prefix` 튜플과 같다. 시험을 돌린 프로세스의 접두사는 `("reply-", "avail-")`로 남는다. |

정의는 `security/properties.md`의 LIVE-P202 다음에 두었다. LIVE-P131~P133, LIVE-P200~P202의 시험 본문은 바꾸지 않았다.

`PYTHONPATH=gateway:.`로 `mesh/tests` 43건이 통과했다. 여기에는 LIVE-P131~P133, LIVE-P200~P203, 18단계 판정(LIVE-P125), 재현(LIVE-P116), 전도기 루트 핀이 들어 있다. `gateway/tests/test_docs_property_ids_defined.py`와 `gateway/tests/test_design_docs_property_refs.py`는 114건이 통과했다.

## M1 감사 루트

감사 루트는 바뀌지 않았다. 접두사 계산은 거절되는 키 집합을 바꾸지 않고, 감사 레코드에 접두사 목록을 넣지 않는다. `avail-`와 `reply-`의 `startswith` 결과는 튜플 순서가 달라도 같다. 18단계 판정과 노드별 감사 루트는 기존 핀과 같다. 핀(`mesh/tests/test_conductor.py`의 `_ROOTS`)과 기록(`mesh/fixtures/m1-state.sample.json`)은 갱신하지 않았다.

| 노드 | 감사 루트 |
| --- | --- |
| private-A | `sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088` |
| gateway | `sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849` |
| shared | `sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3` |
| private-B | `sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa` |

## 커밋

구현 커밋: `2c6878dac1478daf3429fc54f8e0ab289c579e12`
