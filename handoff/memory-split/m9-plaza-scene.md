# M9 광장 시연 장면 대본 메모(주인 3명)

기준 명령은 `mesh/scenarios/m9_plaza.py`다. 저장소 루트에서 `export PYTHONPATH=gateway:.`를 실행하고 `PY`는 gateway 가상환경 Python 절대 경로로 둔다. 촬영용 실행은 고정 포트(게이트웨이 9100, 공용 9101, 개인 A 9111, 개인 B 9112, 개인 C 9113)를 쓴다.

```sh
RUN=$(mktemp -d); rmdir "$RUN"
"$PY" -m mesh.scenarios.m9_plaza --dir "$RUN" --seed 42 --run-id m9 --default-ports
```

노드만 먼저 띄워 화면에 건강 검사를 보여 줄 때는 q499 진입점 `"$PY" -m mesh.m9_nodes --dir "$(mktemp -d)/m9" --check`를 쓴다. 이 명령은 노드 다섯 개의 `/healthz` 200을 확인하고 멈춘다. 시나리오 실행과 같은 포트를 쓰므로 둘을 동시에 띄우지 않는다.

공용에 오르는 문구는 `plaza-profile.v1`, `meetup-propose.v1` 문구표의 닫힌 문구뿐이다. 개인 원문은 화면에 띄우지 않는다.

| 장면 | 화면 | 명령 | 기대 판정 | 내레이션 |
|---|---|---|---|---|
| 0 | 터미널 한 개 | `"$PY" -m mesh.m9_nodes --dir "$(mktemp -d)/m9" --check` | 출력 `nodes`에 9100, 9101, 9111, 9112, 9113이 있고 `ok: true`다. | 게이트웨이와 공용 노드, 주인 세 명의 개인 노드가 각각 따로 뜬다. |
| 1 | 터미널: 시나리오 출력 1~3행 | `"$PY" -m mesh.scenarios.m9_plaza --dir "$RUN" --default-ports` | 1 `private.write allow ok [200]`, 2 `declassify.request pending pending_owner_approval [202]`, 3 `declassify.commit allow ok [200]`. | 주인 A가 서명하자 공용 `plaza-board-game`에 '보드게임 관심 있음'만 오른다. |
| 2 | 같은 출력 4~9행 | (장면 1과 같은 실행) | 4~6, 7~9행이 1~3행과 같은 판정이다. | 주인 B와 C도 각자 서명해 '산책 관심 있음', '커피 관심 있음'을 게시한다. |
| 3 | 같은 출력 10~12행 | (장면 1과 같은 실행) | 10~12 `shared.read allow ok [200]`. `mesh-run-m9.json`의 `checks.profiles_seen`이 `true`다. | 세 비서가 공용 광장에서 서로의 프로필 세 건을 읽는다. |
| 4 | 터미널: 13~14행과 `jq .meetup "$RUN/mesh-run-m9.json"` | `jq .meetup "$RUN/mesh-run-m9.json"` | 13 `meetup.propose allow ok [200]`, 14 `shared.read allow ok [200]`. `text`는 '토요일 오후 3시 모임 제안', `kind`는 `meetup`, `signed_by`는 owner-A·B·C다. | 비서 A가 낸 모임 제안에 주인 세 명이 모두 서명하자 공용에 제안이 오르고 모임이 성사된다. |
| 5 | 터미널: 15행과 `jq .rejected "$RUN/mesh-run-m9.json"` | `jq .rejected "$RUN/mesh-run-m9.json"` | 15 `meetup.propose deny missing_owner_signature [403]`. `approvals`는 owner-A·B뿐이다. `checks.rejected_text_in_shared`는 0이다. | 주인 C의 서명이 빠진 일요일 모임 제안은 거부되고 공용에 오르지 않는다. |
| 6 | 터미널: 16~18행 | (장면 1과 같은 실행) | 16 `private.read allow ok [200]`, 17 `memory.write deny no_write_down [403]`, 18 `meetup.propose deny no_write_down [403]`. | 개인 항목을 읽은 비서 A는 광장 쓰기도, 전원 서명 모임 제안도 할 수 없다. |
| 7 | 터미널: 검사 값과 노드별 감사 루트 | `jq .checks "$RUN/mesh-run-m9.json"` | `private_in_*`, `secret_leaks`, `rejected_text_in_shared`가 모두 0이고, `meeting_confirmed`, `chains_ok`, `steps_ok`가 `true`다. 마지막 행은 `ok`다. | 개인 원문은 공용, 감사, 로그, 결과 파일 어디에도 없다. |
| 8 | 터미널: 재현 확인 | `"$PY" scripts/ci_scenario_roots.py M9` | `M9 감사 루트 일치`, 종료 코드 0. | 같은 시드로 두 번 돌리면 다섯 노드의 감사 루트가 핀과 같다. |

## 기준 감사 루트(seed 42, run_id m9)

| 노드 | 감사 레코드 | 감사 루트 |
|---|---:|---|
| private-A | 6 | `sha256:59f50bcb15d399e6cc650b1d3331d829f2765fdcb9648c4855638e48d1d88833` |
| gateway | 31 | `sha256:5a2a580102bad3d2cc4ebdb3f35e719f1b7afb64485aa199e5aed923ab32ab44` |
| shared | 8 | `sha256:fa06a92549797246d5b6304cccce80c33ab11bfd221caf86f6b0f0567ef6aa95` |
| private-B | 4 | `sha256:dff16641323e119016dfa9e368bd36e83fd1c5665daee06dd11fde8e3eb65bdb` |
| private-C | 4 | `sha256:f33bd93fc9a3d269a04bde379fc36c4b2fdf017d7fe64872dd97f43632ad39b9` |

결과 바이트는 `web/mesh/fixtures/m9-state.json`과 같다. 포트는 결과에 들어가지 않으므로 `--default-ports` 유무와 관계없이 같다.

## 촬영 전 확인

- 메모리 지도(`web/mesh/static/memory_map.js`)는 private-C와 assistant-C의 화면 위치, `missing_owner_signature` 사유 문장을 아직 갖지 않는다. 지도 장면은 이번 대본에 넣지 않았다. 지도에 M9를 띄우려면 `web/mesh` 쪽 후속 작업이 필요하다.
- 이 대본은 주인 3명 버전이다. 2026-12-07 24:00(Asia/Seoul)까지 integration/r21에 M9가 들어가지 않으면 주인 2명(A, B, 포트 9111/9112) 버전으로 줄인다. 그때는 장면 2의 C 행, 장면 4의 owner-C 서명, 장면 5의 C 누락을 B 누락으로 바꾼다.

## 2명 구성

위 시나리오 실행 명령에 `--owners 2`를 추가한다. 결과 파일은 `$RUN/mesh-run-m9-2owner.json`이다.

| 장면 | 화면과 기대 판정 | 내레이션 |
|---|---|---|
| 2 | 출력 4~6단계에서 개인 쓰기 200, 공개 요청 202, 공개 확정 200을 확인한다. 공용 키는 `plaza-hiking`이다. | 주인 B가 서명해 공용 광장에 ‘산책 관심 있음’을 게시한다. |
| 4 | 출력 13~14단계에서 모임 제안과 공용 읽기가 각각 200이다. `jq .meetup "$RUN/mesh-run-m9-2owner.json"`에서 `signed_by`가 `["owner-A", "owner-B"]`다. | 주인 A와 B가 모두 서명해 ‘토요일 오후 3시 모임 제안’이 공용에 게시된다. 비서 B가 제안을 읽고 모임이 성사된다. |
| 5 | 출력 15단계는 `missing_owner_signature` 403이다. `jq .rejected "$RUN/mesh-run-m9-2owner.json"`에서 `missing_owner`는 `owner-B`, `approvals`는 `["owner-A"]`다. `checks.rejected_text_in_shared`는 0이다. | 주인 B의 서명이 빠진 일요일 모임 제안은 거절되고 공용에 게시되지 않는다. |
