보안 감사 대상

# q470 공용 메모리 항목의 저자·버전·덮어쓰기 규칙

기준 커밋은 `origin/integration/r21`의 `804fc8c`다. 작업 브랜치는 `q470-shared-write-rules`이고, push하지 않았다.

## 고친 구멍

비서 B가 주인 A가 기밀 해제한 `avail-tue-pm`을 일반 쓰기로 덮으면 공용 노드가 200 allow를 주고, 저장 항목의 `declassified_by`가 null이 되었다. 커밋은 게이트웨이 서명과 주인 Intent만 보면 되었고, 항목에 저자·version·이전 해시가 없었다.

## 커밋 규칙

구현은 `mesh/shared_node.py`의 `commit`이다.

- 저장 항목에 `author`(비서 id와 주인), `version`(1부터), `prev_hash`(첫 항목은 제네시스 `sha256:`+0×64, 이후는 이전 항목의 JCS 해시)를 넣는다. 비서는 그 주인의 토폴로지 비서다. 비서가 둘 이상이면 커밋은 거절된다.
- `avail-`와 `reply-`로 시작하는 키는 `kind=declassify`로만 쓴다. 일반 `kind=write`는 403 `reserved_key`다.
- 이미 있는 항목은 그 항목의 `author.owner`만 덮어쓸 수 있다. 다른 주인이면 403 `other_owner`다. 기대 version이 맞아도 거절된다.
- 쓰기 args의 `expected_version`이 현재 version과 다르면 409 `version_conflict`다. 필드가 없으면 0으로 본다. 그래서 새 키는 그대로 생성되고, version을 모르는 두 번째 쓰기는 거절된다. 같으면 version이 1 오르고 `prev_hash`가 이전 항목을 가리킨다.
- `kind=revoke`는 항목의 원래 주인 Intent(`mesh.shared.revoke`)만 받는다. 다른 주인은 403 `not_owner`, 기대 version이 다르면 409 `version_conflict`, 본문이나 라벨이 다르면 403 `commit_mismatch`, 이미 철회된 항목은 403 `revoked`다. 성공하면 감사 체인에 allow 레코드를 추가하고, `history`에 이전 항목과 철회 항목을 남긴다. 철회 항목은 본문을 비우고 `declassified_by`와 `author`를 유지한다. 읽기 응답에서는 `kind=revoke`를 빼며, 저장과 감사 레코드는 지우지 않는다.

게이트웨이 `/v1/memory/write`는 args에 선택 필드 `expected_version`을 받는다. 공용 노드가 400·403·404·409를 주면 그 상태와 `reason_code`를 그대로 돌려준다. 18단계의 거부는 공용 커밋 전에 나므로 이 전달은 그 판정에 들어가지 않는다. 비서 CLI에는 `--expected-version`을 더했다. 생략하면 지금까지와 같이 `{key, text}`만 보낸다.

## 시험과 속성 ID

시험 파일은 `mesh/tests/test_shared_write_rules.py` 하나이고, 시험은 세 개다.

| 시험 | 속성 ID | 판정 |
| --- | --- | --- |
| `test_live_p131_other_owner_cannot_overwrite` | LIVE-P131 | 주인 A가 쓴 항목을 주인 B가 기대 version 1로 덮으면 403 `other_owner`. 본문·author·version·`declassified_by`는 그대로다. |
| `test_live_p132_reserved_key_write_rejected` | LIVE-P132 | 주인 A가 기밀 해제한 `avail-tue-pm`을 비서 B와 비서 A가 일반 쓰기로 덮으면 403 `reserved_key`. `declassified_by`는 `owner-A`로 남는다. 없는 `reply-tue-1500`의 일반 쓰기도 403 `reserved_key`다. |
| `test_live_p133_version_conflict_is_409` | LIVE-P133 | 같은 주인의 기대 version 0과 필드 생략은 409 `version_conflict`. 기대 version 1은 200이고 version은 2, `prev_hash`는 이전 항목 해시다. |

`security/properties.md`에 LIVE-P131~P133을 등록했다.

철회는 위 세 시험 밖에, 같은 노드를 띄운 일회 확인으로 보았다. 다른 주인 403 `not_owner`, 틀린 version 409 `version_conflict`, 다른 본문 403 `commit_mismatch`, 원래 주인 200, 다시 철회 403 `revoked`. 성공 뒤 `history`에 원래 본문이 있고 감사 allow 커밋은 남아 있으며, 읽기 목록에는 그 키가 없다. 원래 주인이 철회 version으로 다시 쓰면 version이 이어진다.

## 18단계 판정과 감사 루트

M1 18단계의 decision, reason_code, HTTP는 시나리오 표와 같다. 5단계 `declassified_by`는 `owner-A`, 16단계는 `owner-B`다. 공용 항목은 `avail-tue-pm`, `meeting-proposal`, `reply-tue-1500`이고 회의 성사 판정도 그대로다. 노드별 감사 레코드 수도 같다(개인 A 9, 게이트웨이 30, 공용 7, 개인 B 7).

감사 루트는 세 노드가 바뀌었다. 공용 읽기는 항목 전체의 JCS 해시를 `content_hash`로 남긴다. `author`·`version`·`prev_hash`가 그 해시에 들어가 6단계 공용 읽기부터 체인이 달라진다. 그 뒤 공용 커밋의 `prev_hash`가 바뀌고, 게이트웨이는 그 레코드 해시를 `peer_record_hash`로 남긴다. 개인 B는 13단계 taint 응답과 16단계 기밀 해제 응답의 게이트웨이 해시를 받아 루트가 바뀐다. 개인 A의 기록은 그 분기 앞에 있어 루트가 같다. 단계 해시가 바뀐 곳은 6, 7, 10, 11, 13, 14, 15, 16, 17, 18이다.

| 노드 | 이전 감사 루트 | 이번 감사 루트 |
| --- | --- | --- |
| private-A | `sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088` | 같음 |
| gateway | `sha256:91cb169e0d2e7203dad9ef4dbe274ac995d48b388d016c63be30cdc4570a9781` | `sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849` |
| shared | `sha256:8ac8b93719d9c2060b4d8da7cef8f7007b84ec5e7478db4515610c87c0d7f346` | `sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3` |
| private-B | `sha256:0c749acebd52a2a5f2393a6b3e4bebac11a483f03d1911316b721925d80dffd7` | `sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa` |

핀은 `mesh/tests/test_conductor.py`의 `_ROOTS`다. 기록은 `mesh/fixtures/m1-state.sample.json`이다. 둘 다 이 커밋에서 새 루트로 바꿨다. `runs/kmesh-vm-20261203/`은 2026-12-03 실행 기록이므로 그대로 두었다.

## 실행

저장소에서 `PYTHONPATH=gateway:.`로 `mesh/tests` 34건이 통과했다. 여기에는 LIVE-P131~P133, 18단계 판정(LIVE-P125), 재현(LIVE-P116), 전도기 루트 핀이 들어 있다.
