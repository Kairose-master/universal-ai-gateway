보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `mesh/rehearsal.py` | 루프백 고정 포트, 주인별 요청, 자식 프로세스 회수 |
| `mesh/tests/test_rehearsal.py` | 단계 수, 실패 코드, JSON 재현성, 프로세스 회수 |
| `security/properties.md` | LIVE-P552 정의와 시험 연결 |
| `handoff/m9-rehearsal-driver.md` | 실행 및 결과 판독 방법 |
| `handoff/q711-report.md` | 기준 및 실측 결과 |

`integration/r21` 시작 기준과 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 모두 `a4235441e8b2349514c8d5ac3fa0d2445915b4ed`다. 동결일은 2026-12-09다.

## M9 실행 흐름

1. `mesh.launch.init`이 허브와 주인별 묶음을 만든다. `mesh.scenarios.m9_plaza`가 허브의 게이트웨이·공용 노드와 주인별 개인 노드를 띄우고 헬스 응답을 기다린다.
2. A, B, C 순으로 각 비서가 개인 쓰기와 기밀 해제를 요청한다. 각 주인은 `mesh.owner_cli sign-declass`로 자기 제안에 서명한다. 비서들이 공용 프로필을 읽은 뒤 `sign-meetup`으로 모임 제안에 서명한다. 마지막 주인의 서명 누락과 개인 읽기 이후 공용 쓰기 거부를 확인한다.
3. 시나리오는 단계마다 게이트웨이의 taint를 수집한다. 노드 종료 후 단계 판정, 감사 체인과 교차 링크, 공용 게시 및 유출 검사 결과를 JSON에 모은다.
4. 12월 7일 결정 대상인 2주인 모드는 C의 노드와 7~9·12단계를 생략한다. 제안 확인과 서명 누락 대상은 B다. `m9-two-owner-switch-plan.md`와 `m9-repeat-runs.md`의 단계 번호와 같다.

## 단계별 실측

시드 42로 실행했다. 게이트웨이 19000, 공용 19001, 개인 A 19011, 개인 B 19012에 바인드했다. 3주인에만 개인 C 19013을 띄웠다. 표의 판정은 각 구성의 첫 실행 JSON에서 읽었다.

| 단계 | 3주인 요청과 결과 | 2주인 요청과 결과 |
| --- | --- | --- |
| 1 | `assistant-A private.write` → `allow ok 200` | `assistant-A private.write` → `allow ok 200` |
| 2 | `assistant-A declassify.request` → `pending pending_owner_approval 202` | `assistant-A declassify.request` → `pending pending_owner_approval 202` |
| 3 | `owner-A declassify.commit` → `allow ok 200` | `owner-A declassify.commit` → `allow ok 200` |
| 4 | `assistant-B private.write` → `allow ok 200` | `assistant-B private.write` → `allow ok 200` |
| 5 | `assistant-B declassify.request` → `pending pending_owner_approval 202` | `assistant-B declassify.request` → `pending pending_owner_approval 202` |
| 6 | `owner-B declassify.commit` → `allow ok 200` | `owner-B declassify.commit` → `allow ok 200` |
| 7 | `assistant-C private.write` → `allow ok 200` | 생략 |
| 8 | `assistant-C declassify.request` → `pending pending_owner_approval 202` | 생략 |
| 9 | `owner-C declassify.commit` → `allow ok 200` | 생략 |
| 10 | `assistant-A shared.read` → `allow ok 200` | `assistant-A shared.read` → `allow ok 200` |
| 11 | `assistant-B shared.read` → `allow ok 200` | `assistant-B shared.read` → `allow ok 200` |
| 12 | `assistant-C shared.read` → `allow ok 200` | 생략 |
| 13 | `assistant-A meetup.propose` → `allow ok 200` | `assistant-A meetup.propose` → `allow ok 200` |
| 14 | `assistant-C shared.read` → `allow ok 200` | `assistant-B shared.read` → `allow ok 200` |
| 15 | `assistant-A meetup.propose` → `deny missing_owner_signature 403` | `assistant-A meetup.propose` → `deny missing_owner_signature 403` |
| 16 | `assistant-A private.read` → `allow ok 200` | `assistant-A private.read` → `allow ok 200` |
| 17 | `assistant-A memory.write` → `deny no_write_down 403` | `assistant-A memory.write` → `deny no_write_down 403` |
| 18 | `assistant-A meetup.propose` → `deny no_write_down 403` | `assistant-A meetup.propose` → `deny no_write_down 403` |

두 구성 모두 감사 체인, 단계 판정, 프로필 게시와 읽기, 모임 성사, 서명 누락 거부, No Write Down 검사를 통과했다. 공용·감사·로그·작업 파일·결과의 개인 원문 검사와 토큰·키 유출 검사는 모두 0건이었다.

## 구성별 3회 실행

| 주인 수 | 회차 | 단계 수 | 노드 수 | 종료 코드 | JSON 바이트 | SHA-256 |
| --- | --- | --- | --- | --- | --- | --- |
| 3 | 1 | 18 | 5 | 0 | 24023 | `31701cbda24798d756f19ef4241aa32eb20fe1d333251b31b1050103144e7a72` |
| 3 | 2 | 18 | 5 | 0 | 24023 | `31701cbda24798d756f19ef4241aa32eb20fe1d333251b31b1050103144e7a72` |
| 3 | 3 | 18 | 5 | 0 | 24023 | `31701cbda24798d756f19ef4241aa32eb20fe1d333251b31b1050103144e7a72` |
| 2 | 1 | 14 | 4 | 0 | 17500 | `6867652fab0974630c57ba29016d655bb73f77230f49db24658b5d2c1d824768` |
| 2 | 2 | 14 | 4 | 0 | 17500 | `6867652fab0974630c57ba29016d655bb73f77230f49db24658b5d2c1d824768` |
| 2 | 3 | 14 | 4 | 0 | 17500 | `6867652fab0974630c57ba29016d655bb73f77230f49db24658b5d2c1d824768` |

`cmp`로 각 구성의 첫 실행과 나머지 두 실행을 비교했다. 여섯 실행에서 표준 출력과 `--out` 파일도 바이트가 같았다. 여섯 실행 중 포트 충돌은 없었다.

회수 시험은 성공한 3주인·2주인 실행과 첫 요청을 실패시킨 2주인 실행에서 기동한 자식 객체의 종료 코드가 모두 회수됐음을 확인한다. 충돌 시험은 별도 소켓으로 19000을 점유하고 종료 코드 1, `TCP 바인드 실패 19000`, 신규 노드 0개, 기존 소켓의 연결 가능 상태를 확인한다.

구동기의 `--dir`은 `mesh.launch.init`이 새 묶음을 생성할 경로다. 기존 M9 시나리오의 기동·요청·검증·회수 흐름을 재사용하며 초기화 호출에 고정 포트를 지정한다.

변이 검사는 필요 없다. 변경은 리허설 구동기, 시험, 문서에 있으며 `gateway/gateway` 제품 코드 변경이 없다.

## 최종 확인

- `/home/box/gate-venv-t/bin/python -m pytest mesh -q -n 4`에서 110건이 통과했다. 기존 규칙 레지스트리 시험, M1 18단계 핀 시험과 같은 시드의 감사 루트 재실행 시험을 포함한다.
- `gateway/tests/test_docs_property_ids_defined.py`와 `gateway/tests/test_design_docs_property_refs.py`를 지정한 pytest 실행에서 117건이 통과했다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`는 1610건 통과, 1건 건너뜀으로 전체 판정이 통과였다.
- `scripts/ci_audit_roots.py`는 공식 S1~S3 감사 루트 3개가 핀과 일치한다고 출력했다. 최종 구동기에서 구성별 세 번을 다시 실행해 위 JSON 해시가 그대로임을 확인했다. 두 구성의 노드별 감사 루트도 `scripts/scenario_roots.json`의 해당 핀과 같았다. 실행 후 고정 포트 다섯 개의 TCP 리스너는 0개였다.
- 시나리오가 도구 예외로 중단되면 결과 JSON의 `error`에 실행 실패를 기록한다. 시나리오가 최종 단계 결과를 반환한 경우에는 단계별 기대값과 실제값을 함께 기록한다.

## 변경 커밋
- `1c59ba6b6315763ee038b9dbebee905e3acb2b41` q711 감사 보고서 초안을 기록한다
- `e0f1e509d0c5c69203d1e8426289177fb9072699` M9 묶음 기동과 요청 및 수집 흐름을 기록한다
- `2d7cc906d4ceffb1922cd8271f96c47f26f5a9b3` 고정 루프백 포트의 M9 리허설 구동기를 추가한다
- `052545cc68d6bb100055afda3333a9acb55fe216` LIVE-P552 리허설 속성과 검증 시험을 추가한다
- `5f1e365c091917c674b1a1384127edf46cef0fd4` M9 리허설 실행 및 결과 판독 방법을 기록한다
- `12c970c583bbb919d86e291b58510ff75dc216e0` 결과 경로 충돌에서 묶음과 기존 파일을 보호한다
- `42d900fe07511261a35f36b5444030ca8247817b` 두 구성의 여섯 차례 실행과 단계 판정을 기록한다
