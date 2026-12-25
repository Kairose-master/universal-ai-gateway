보안 감사 대상

- `mesh/rules/plaza_profile.py`: 규칙 `plaza-profile.v1`, 접두사 `plaza-`. 슬롯은 `board-game`, `hiking`, `coffee`뿐이다. 창은 `("interest", "보드게임"|"산책"|"커피", "00:00", "24:00")`이다. 문구는 `보드게임 관심 있음`/`보드게임 관심 없음`, `산책 관심 있음`/`산책 관심 없음`, `커피 관심 있음`/`커피 관심 없음`이다. `judge`는 개인 항목의 키가 그 슬롯이고 값이 매핑일 때 True다. 본문 필드는 읽지 않고 반환은 불리언이다.
- `mesh/rules/meetup_propose.py`: 규칙 `meetup-propose.v1`, 접두사 `meetup-`. 슬롯은 `sat-1500`=`("sat", "토요일 오후 3시", "15:00", "16:00")`, `sun-1400`=`("sun", "일요일 오후 2시", "14:00", "15:00")`이다. 문구는 `토요일 오후 3시 모임 제안`/`토요일 오후 3시 모임 사양`, `일요일 오후 2시 모임 제안`/`일요일 오후 2시 모임 사양`이다. `judge`는 `meeting-reply.v1`과 같다. 같은 `day`의 `busy` 항목이 창과 겹치면 False다. 경계가 맞닿기만 하면 True다. `start`·`end`가 문자열이 아니면 False다.
- `mesh/tests/test_rules_plaza.py`: LIVE-P310 표 등록·문구 유일·접두사 파생·`KEY_RE`, LIVE-P311 일반 쓰기 403 `reserved_key`, LIVE-P312 `unknown_slot`, LIVE-P313 불리언 판정과 본문 미포함, LIVE-P314 seed 42·run_id `p314` 두 실행의 감사 루트 일치와 개인 원문 0건.
- `security/properties.md`: LIVE-P310~LIVE-P314 정의.
- `handoff/q496-report.md`: 이 보고서.

감사자는 아래를 본다.

`RESERVED_PREFIXES`는 `mesh/shared_node.py`를 고치지 않았다. import 때 `RULES`의 `key_prefix`로 만든 튜플이고 현재 값은 `("deal-", "reply-", "meetup-", "plaza-", "avail-")`다. `plaza-`와 `meetup-`로 시작하는 키의 일반 쓰기는 403 `reserved_key`이고 공용 항목은 생기지 않는다. 키 `plaza`와 `note-p311`은 그 접두사로 시작하지 않아 일반 쓰기가 된다. 완성 키 `plaza-board-game`, `plaza-hiking`, `plaza-coffee`, `meetup-sat-1500`, `meetup-sun-1400`은 `mesh.common.KEY_RE`를 통과한다. 등록된 접두사 쌍에서 같은 문자열과 접두 포함은 0건이다. 문구 문자열은 규칙 표 전체에서 한 번씩만 나온다.

관심 항목의 선택 신호는 키다. 개인 쓰기 본문의 허용 필드는 기존과 같이 `text`, `day`, `start`, `end`, `busy`다. 본문에 `note`를 넣으면 400 `bad_request`이고 저장되지 않는다. 이 검사는 `mesh/private_node.py`에 있고 이번 작업에서 바꾸지 않았다. 기밀 해제 출력은 문구표의 두 문장 중 하나다. `proposal_hash`의 입력 필드는 기존 일곱 개다.

모임 `judge`는 본문의 `day`·`start`·`end`·`busy`로 시간창 겹침을 계산한다. 관심 항목에 그 필드가 있으면 모임 판정에 그 일정이 들어간다. LIVE-P314는 관심 항목을 `text`만 두고, 토요일 15:00–16:00 busy 일정은 키 `cal-sat`에 둔다. 그 결과 공용 문구는 `보드게임 관심 있음`, `토요일 오후 3시 모임 사양`, `산책 관심 없음`이고 `declassified_by`는 `owner-A`다. `plaza-coffee` 일반 쓰기는 거절된다.

개인 원문 `비밀원문7f3a`, 부가 필드 `부가필드9c2b`, 일정 원문 `비밀일정7f3a`는 응답, 공용 저장, 감사, 로그, 작업 JSON에서 0건이다. 개인 A 저장소에는 `비밀원문7f3a`와 `비밀일정7f3a`가 있다.

`mesh/rules/__init__.py`, `mesh/shared_node.py`, `mesh/common.py`, `mesh/private_node.py`, `mesh/tests/test_rules_registry.py`는 수정하지 않았다. M1 18단계 감사 루트 핀과 공식 S1~S3 핀은 그대로다.

| 노드 | M1 감사 루트 |
| --- | --- |
| gateway | `sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849` |
| shared | `sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3` |
| private-A | `sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088` |
| private-B | `sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa` |

## 시험

| 명령 | 결과 |
| --- | --- |
| `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_rules_plaza.py -q -n 4` | 5 passed, 종료 코드 0 |
| 같은 실행기로 `mesh/tests/test_rules_registry.py` `test_shared_write_rules.py` `test_symmetric.py` `test_conductor.py` `test_demo.py` `test_scenario_m4.py` `test_scenario_m6.py` `test_flow.py`와 문서 속성 시험 둘 | 종료 코드 0. LIVE-P131~P133, LIVE-P200~P203, M1 18단계 판정, 전도기 루트 핀이 들어 있다 |
| 같은 실행기로 `mesh/tests`의 나머지 파일과 `test_rules_plaza.py` | 33 passed, 종료 코드 0 |
| `mesh/tests` collect-only | 51 tests collected |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` | `1464 passed, 0 failed, 1 skipped, 0 errors` |

`gateway/gateway` 제품 코드는 변경이 없다. 변이 검사 `handoff/hr/mutlock2.sh`는 돌리지 않았다.

## 커밋

기준은 integration/r21 `716bcf87af874d5d11192bd011215510dfc3f6b6`이다. 브랜치는 `q496-plaza-profile-rules`다. push하지 않았다.

구현 커밋: `29a12f84936b9b1cbbbb51e9543f7177def0c92e`
