# M9 광장 장면 실행 대조

기준 커밋은 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`가 출력한 `f10a87364a1d8675483d64fc48c9004e0a211f36`이다. 작업 사본은 `/workspace/kakao-gateway/wt-q642`이다. 명령의 Python은 `/home/box/gate-venv-t/bin/python`이다. 실행 전에 `ss -ltn`에서 9100, 9101, 9111, 9112, 9113은 비어 있었다. `--default-ports`를 썼다. 빈 포트 실행은 결과 바이트 비교용으로 한 번씩 더 했다. 시나리오가 띄운 노드는 종료 처리로 멈췄다. 다른 프로세스의 PID는 종료하지 않았다.

결과 디렉터리는 비어 있어야 한다. 두 번째 실행은 같은 값을 다른 빈 디렉터리에 남겼다.

## 3명 실행

```sh
PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m mesh.scenarios.m9_plaza --dir /tmp/q642-m9-3 --seed 42 --default-ports
PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m mesh.scenarios.m9_plaza --dir /tmp/q642-m9-3b --seed 42 --default-ports
```

두 번의 종료 코드는 0이고 stderr는 0바이트다. 표준 출력과 `mesh-run-m9.json`은 서로 같다. sha256은 `28da4310bbb08b32b1a61b84905426a96600408ace9ef08268c00096eaea3d5e`이고 20589바이트다. 런 ID는 `m9`, 시드는 42, 주인은 `["owner-A", "owner-B", "owner-C"]`이다. 노드 다섯이다.

표준 출력:

```
 1 private.write        allow    ok [200]
 2 declassify.request   pending  pending_owner_approval [202]
 3 declassify.commit    allow    ok [200]
 4 private.write        allow    ok [200]
 5 declassify.request   pending  pending_owner_approval [202]
 6 declassify.commit    allow    ok [200]
 7 private.write        allow    ok [200]
 8 declassify.request   pending  pending_owner_approval [202]
 9 declassify.commit    allow    ok [200]
10 shared.read          allow    ok [200]
11 shared.read          allow    ok [200]
12 shared.read          allow    ok [200]
13 meetup.propose       allow    ok [200]
14 shared.read          allow    ok [200]
15 meetup.propose       deny     missing_owner_signature [403]
16 private.read         allow    ok [200]
17 memory.write         deny     no_write_down [403]
18 meetup.propose       deny     no_write_down [403]
private-A  sha256:59f50bcb15d399e6cc650b1d3331d829f2765fdcb9648c4855638e48d1d88833 (6)
gateway    sha256:5a2a580102bad3d2cc4ebdb3f35e719f1b7afb64485aa199e5aed923ab32ab44 (31)
shared     sha256:fa06a92549797246d5b6304cccce80c33ab11bfd221caf86f6b0f0567ef6aa95 (8)
private-B  sha256:dff16641323e119016dfa9e368bd36e83fd1c5665daee06dd11fde8e3eb65bdb (4)
private-C  sha256:f33bd93fc9a3d269a04bde379fc36c4b2fdf017d7fe64872dd97f43632ad39b9 (4)
ok
```

`topology.json` 포트는 `{"gateway":9100,"private-A":9111,"private-B":9112,"private-C":9113,"shared":9101}`이다. 노드 로그의 `GET /healthz 200`은 다섯 노드에 각 1건이다.

`signed_by`는 `["owner-A", "owner-B", "owner-C"]`이다. `meetup.text`는 `토요일 오후 3시 모임 제안`, `kind`는 `meetup`이다. `rejected`는 `missing_owner` `owner-C`, `reason_code` `missing_owner_signature`, `approvals` `["owner-A", "owner-B"]`이다. 15단계 출력은 `meetup.propose deny missing_owner_signature [403]`이다. 17·18단계 사유는 `no_write_down`이다. `checks.cross_links`는 16이다. `rejected_text_in_shared`, `private_in_shared`, `private_in_audit`, `private_in_logs`, `private_in_run`, `secret_leaks`는 0이다. `chains_ok`, `steps_ok`, `profiles_seen`, `meeting_confirmed`는 참이다. 프로필은 `plaza-board-game`, `plaza-hiking`, `plaza-coffee` 세 건이다.

`--default-ports`를 뺀 `/tmp/q642-m9-3free`의 결과 바이트는 위 파일과 같다. 그 실행의 포트는 34515, 55689, 41179, 34771, 43489이다. 결과 JSON 안의 `9100`·`9101`·`9111`·`9112`·`9113` 출현은 0이다.

## 2명 실행

```sh
PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m mesh.scenarios.m9_plaza --dir /tmp/q642-m9-2a --seed 42 --owners 2 --default-ports
PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m mesh.scenarios.m9_plaza --dir /tmp/q642-m9-2b --seed 42 --owners 2 --default-ports
```

두 번의 종료 코드는 0이고 stderr는 0바이트다. 표준 출력과 `mesh-run-m9-2owner.json`은 서로 같다. sha256은 `4e4b0040a881003f38c485b95ab82221373d522cdf6df55270969b8aad3831ed`이고 15089바이트다. `--run-id`를 주지 않았고 런 ID는 `m9-2owner`이다. 시드는 42, 주인은 `["owner-A", "owner-B"]`이다. 노드는 넷이다. private-C 디렉터리와 로그는 없다.

표준 출력은 단계 14행, 루트 4행, `ok` 1행이다.

```
 1 private.write        allow    ok [200]
 2 declassify.request   pending  pending_owner_approval [202]
 3 declassify.commit    allow    ok [200]
 4 private.write        allow    ok [200]
 5 declassify.request   pending  pending_owner_approval [202]
 6 declassify.commit    allow    ok [200]
10 shared.read          allow    ok [200]
11 shared.read          allow    ok [200]
13 meetup.propose       allow    ok [200]
14 shared.read          allow    ok [200]
15 meetup.propose       deny     missing_owner_signature [403]
16 private.read         allow    ok [200]
17 memory.write         deny     no_write_down [403]
18 meetup.propose       deny     no_write_down [403]
private-A  sha256:98a38bf42da5409c12fd8f1aeb1ba7315c77df0a9648b7e07bd6b1d10cd1e1a5 (6)
gateway    sha256:0461797c5070ba33b233b2da33348397f8bc8e66c8ae83a4af69a90cc2204362 (25)
shared     sha256:a5ce3fd7d1d23c099af6ec290ec3b52f4e58a86c9454af3da191eab8212359d5 (6)
private-B  sha256:fe13c2265bc5e89499939614a6f6a7f6aa86950e063a7ccbc29904764d471b19 (4)
ok
```

`topology.json` 포트는 `{"gateway":9100,"private-A":9111,"private-B":9112,"shared":9101}`이다. `GET /healthz 200`은 네 노드에 각 1건이다.

`signed_by`는 `["owner-A", "owner-B"]`이다. 14단계 actor는 `assistant-B`이다. `rejected`는 `missing_owner` `owner-B`, `reason_code` `missing_owner_signature`, `approvals` `["owner-A"]`이다. `checks.cross_links`는 12이다. 유출 건수는 0이고 `profiles_seen`, `meeting_confirmed`, `chains_ok`, `steps_ok`는 참이다. 프로필은 `plaza-board-game`, `plaza-hiking` 두 건이다. 단계 번호는 1~6, 10, 11, 13~18이고 배열 길이는 14이다. 단계 15는 11번째 항목이다.

`web/mesh/static/memory_map.js`의 `layout(2명 결과, 15)`가 연 단계는 18이고 제목은 `단계 14/14`이며 사유 코드는 `no_write_down`이다. 3명 결과에서 `missing_owner_signature` 단계의 화면 문장은 `사유 확인 필요`이다. 노드 좌표는 private-A 130, gateway 390, shared 650, private-B 910이고 private-C 좌표는 없다.

`--default-ports`를 뺀 `/tmp/q642-m9-2free`의 결과 바이트는 위 파일과 같다.

## 건강 검사 진입점

```sh
PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m mesh.m9_nodes --dir /tmp/q642-m9-health --check
```

종료 코드 0. 출력은 `{"ok": true, "run_id": "m9", "nodes": {"gateway": 9100, "private-A": 9111, "private-B": 9112, "private-C": 9113, "shared": 9101}}`이다. 로그의 `GET /healthz 200`은 다섯 노드에 각 1건이다.

같은 명령에 `--owners 2`를 붙이면 종료 코드 2이고 stderr는 `unrecognized arguments: --owners 2`이다.

## 대조

판정은 이 문서의 실행과 비교한 결과다. 어긋난 줄은 없다. `handoff/memory-split/m9-plaza-scene.md`는 고치지 않았다.

| 문서 | 줄 | 주장 | 실제 | 판정 |
| --- | ---: | --- | --- | --- |
| `handoff/memory-split/m9-plaza-scene.md` | 3 | 고정 포트는 게이트웨이 9100, 공용 9101, 개인 A 9111, 개인 B 9112, 개인 C 9113이다. | 3명 `--default-ports` 위상 포트가 그 다섯 값이다. | 일치 |
| `handoff/memory-split/m9-plaza-scene.md` | 10 | `mesh.m9_nodes --check`는 노드 다섯의 `/healthz` 200을 확인하고 멈춘다. | 종료 코드 0. 로그에 `GET /healthz 200`이 gateway, private-A, private-B, private-C, shared에 각 1건이다. | 일치 |
| `handoff/memory-split/m9-plaza-scene.md` | 16 | 출력 `nodes`에 9100, 9101, 9111, 9112, 9113이 있고 `ok: true`다. 개인 노드는 세 개다. | 건강 검사 JSON의 포트와 `ok: true`가 같다. 개인 노드는 private-A, private-B, private-C이다. | 일치 |
| `handoff/memory-split/m9-plaza-scene.md` | 17 | 1~3행은 `private.write allow ok [200]`, `declassify.request pending pending_owner_approval [202]`, `declassify.commit allow ok [200]`이다. | 3명 표준 출력 1~3행이 같다. | 일치 |
| `handoff/memory-split/m9-plaza-scene.md` | 18 | 4~6행과 7~9행은 1~3행과 같은 판정이다. | 4~6행과 7~9행의 decision, reason, http가 1~3행과 같다. 공용 키는 `plaza-hiking`, `plaza-coffee`이다. | 일치 |
| `handoff/memory-split/m9-plaza-scene.md` | 19 | 10~12행은 `shared.read allow ok [200]`이고 `profiles_seen`은 참이며 프로필은 세 건이다. | 10~12행이 그 판정이다. `checks.profiles_seen`은 true이고 프로필 키는 세 개다. | 일치 |
| `handoff/memory-split/m9-plaza-scene.md` | 20 | 13행은 `meetup.propose allow ok [200]`, 14행은 `shared.read allow ok [200]`이다. 문구는 토요일 오후 3시 모임 제안, `kind`는 `meetup`, `signed_by` 순서는 owner-A, owner-B, owner-C이다. | `meetup.signed_by`는 `["owner-A", "owner-B", "owner-C"]`이다. text와 kind가 같다. | 일치 |
| `handoff/memory-split/m9-plaza-scene.md` | 21 | 15행은 `meetup.propose deny missing_owner_signature [403]`이다. `approvals`는 owner-A, owner-B뿐이다. `rejected_text_in_shared`는 0이다. | `rejected.approvals`는 `["owner-A", "owner-B"]`, `missing_owner`는 `owner-C`, `reason_code`는 `missing_owner_signature`이다. 공용 게시 건수는 0이다. | 일치 |
| `handoff/memory-split/m9-plaza-scene.md` | 22 | 16행은 `private.read allow ok [200]`, 17행은 `memory.write deny no_write_down [403]`, 18행은 `meetup.propose deny no_write_down [403]`이다. | 3명 표준 출력 16~18행이 같다. | 일치 |
| `handoff/memory-split/m9-plaza-scene.md` | 23 | `private_in_*`, `secret_leaks`, `rejected_text_in_shared`는 0이고 `meeting_confirmed`, `chains_ok`, `steps_ok`는 참이다. 마지막 행은 `ok`다. | 해당 검사 값이 같다. 표준 출력 마지막 행은 `ok`이다. `cross_links`는 16이다. | 일치 |
| `handoff/memory-split/m9-plaza-scene.md` | 24 | `scripts/ci_scenario_roots.py M9`는 `M9 감사 루트 일치`와 종료 코드 0이다. 노드는 다섯이다. | 아래 절의 출력이 같다. 3명 감사 루트 노드는 다섯이다. | 일치 |
| `handoff/memory-split/m9-plaza-scene.md` | 30 | private-A 레코드 6, `sha256:59f50bcb15d399e6cc650b1d3331d829f2765fdcb9648c4855638e48d1d88833`. | 3명 노드 private-A records 6, 같은 루트. 접두사는 `59f50bcb`이다. | 일치 |
| `handoff/memory-split/m9-plaza-scene.md` | 31 | gateway 레코드 31, `sha256:5a2a580102bad3d2cc4ebdb3f35e719f1b7afb64485aa199e5aed923ab32ab44`. | 3명 gateway records 31, 같은 루트. 접두사는 `5a2a5801`이다. | 일치 |
| `handoff/memory-split/m9-plaza-scene.md` | 32 | shared 레코드 8, `sha256:fa06a92549797246d5b6304cccce80c33ab11bfd221caf86f6b0f0567ef6aa95`. | 3명 shared records 8, 같은 루트. 접두사는 `fa06a925`이다. | 일치 |
| `handoff/memory-split/m9-plaza-scene.md` | 33 | private-B 레코드 4, `sha256:dff16641323e119016dfa9e368bd36e83fd1c5665daee06dd11fde8e3eb65bdb`. | 3명 private-B records 4, 같은 루트. 접두사는 `dff16641`이다. | 일치 |
| `handoff/memory-split/m9-plaza-scene.md` | 34 | private-C 레코드 4, `sha256:f33bd93fc9a3d269a04bde379fc36c4b2fdf017d7fe64872dd97f43632ad39b9`. | 3명 private-C records 4, 같은 루트. 접두사는 `f33bd93f`이다. | 일치 |
| `handoff/memory-split/m9-plaza-scene.md` | 36 | 결과 바이트는 `web/mesh/fixtures/m9-state.json`과 같고, 포트는 결과에 없어 `--default-ports` 유무와 관계없이 같다. | `cmp` 결과가 같다. 빈 포트 실행의 결과 바이트도 같다. 결과 JSON의 9100번대 출현은 0이다. | 일치 |
| `handoff/memory-split/m9-plaza-scene.md` | 40 | 메모리 지도는 private-C와 assistant-C의 화면 위치와 `missing_owner_signature` 사유 문장을 갖지 않는다. | `layout`의 private-C 좌표는 없고, 그 사유 코드의 화면 문장은 `사유 확인 필요`이다. 좌표 표에 assistant-C는 없다. | 일치 |
| `handoff/memory-split/m9-plaza-scene.md` | 41 | 2명으로 줄이면 포트는 9111과 9112이고, 장면 5의 C 누락은 B 누락이 된다. | 2명 위상 포트에 9111, 9112가 있다. `missing_owner`는 `owner-B`, `approvals`는 `["owner-A"]`이다. | 일치 |
| `handoff/memory-split/m9-plaza-scene.md` | 45 | `--owners 2`의 결과 파일은 `mesh-run-m9-2owner.json`이다. | 2명 실행이 그 파일명을 썼고 런 ID는 `m9-2owner`이다. | 일치 |
| `handoff/memory-split/m9-plaza-scene.md` | 49 | 2명 4~6단계는 개인 쓰기 200, 공개 요청 202, 공개 확정 200이고 공용 키는 `plaza-hiking`이다. | 2명 4~6행의 http는 200, 202, 200이다. owner-B 프로필 키는 `plaza-hiking`이다. | 일치 |
| `handoff/memory-split/m9-plaza-scene.md` | 50 | 2명 13~14단계는 200이고 `signed_by`는 `["owner-A", "owner-B"]`이다. | 13·14행이 200이다. `signed_by` 순서가 같다. 14단계 actor는 `assistant-B`이다. | 일치 |
| `handoff/memory-split/m9-plaza-scene.md` | 51 | 2명 15단계는 `missing_owner_signature` 403이다. `missing_owner`는 `owner-B`, `approvals`는 `["owner-A"]`, `rejected_text_in_shared`는 0이다. | 2명 `rejected`와 15행 출력이 같다. | 일치 |
| `handoff/m9-fallback-decision.md` | 9 | 핀 노드는 다섯이다. private-A 6 `59f50bcb…`, gateway 31 `5a2a5801…`, shared 8 `fa06a925…`, private-B 4 `dff16641…`, private-C 4 `f33bd93f…`. 교차 연결은 16건이다. | 3명 실행의 레코드 수, 전체 루트, `cross_links` 16이 같다. | 일치 |
| `handoff/m9-fallback-decision.md` | 10 | 기본 `--owners`는 3이다. 주인은 owner-A, owner-B, owner-C이다. 포트는 9100, 9101, 9111, 9112, 9113이다. | `--owners`를 생략한 3명 실행의 주인 목록과 위상 포트가 같다. | 일치 |
| `handoff/m9-fallback-decision.md` | 11 | 3명 포트는 9100·9101·9111·9112·9113, `signed_by`는 owner-A·B·C, 15단계 사유는 `missing_owner_signature`, `approvals`는 owner-A·B, 교차 연결은 16이다. 2명 포트는 9100·9101·9111·9112, `signed_by`는 `["owner-A", "owner-B"]`, 교차 연결은 12, 네 노드 루트는 private-A 6 `98a38bf4…`, gateway 25 `0461797c…`, shared 6 `a5ce3fd7…`, private-B 4 `fe13c226…`이다. | 3명 실행과 2명 실행이 그 포트, 서명 순서, 거부 사유, 교차 연결, 레코드 수, 루트와 같다. | 일치 |
| `handoff/m9-fallback-decision.md` | 15 | 2명 포트는 9100·9101·9111·9112, 프로필은 2건, `signed_by`는 `["owner-A", "owner-B"]`, 교차 연결은 12, 네 노드 루트와 레코드 수는 39~42행과 같다. 장면 5는 `missing_owner=owner-B`, `approvals=["owner-A"]`이다. | 2명 실행의 포트, 프로필 수, 서명 순서, `cross_links` 12, 루트, 거부 필드가 같다. | 일치 |
| `handoff/m9-fallback-decision.md` | 19 | M9-2owner 노드는 넷이다. 포트 9100, 9101, 9111, 9112가 있고 private-C는 미기동이다. | 2명 노드는 넷이고 위상 포트가 같다. private-C 로그는 없다. | 일치 |
| `handoff/m9-fallback-decision.md` | 23 | `--owners 2`의 결과 파일은 `mesh-run-m9-2owner.json`이고 런 ID `m9`는 `m9-2owner`로 매핑된다. | `--run-id` 없이 실행한 파일명과 `run_id`가 같다. | 일치 |
| `handoff/m9-fallback-decision.md` | 27 | M9-0 포트는 게이트웨이 9100, 공용 9101, 주인 A 9111, 주인 B 9112이다. 네 노드가 건강 검사를 통과한다. | 2명 위상 포트가 같다. 네 로그에 `GET /healthz 200`이 각 1건이다. | 일치 |
| `handoff/m9-fallback-decision.md` | 28 | M9-1은 1~3단계이고 A가 `plaza-board-game`에 보드게임 관심 있음을 게시한다. | 2명 1~3행이 200, 202, 200이다. owner-A 키는 `plaza-board-game`, 문구는 `보드게임 관심 있음`이다. | 일치 |
| `handoff/m9-fallback-decision.md` | 29 | M9-2는 4~6단계이고 B가 `plaza-hiking`에 산책 관심 있음을 게시한다. | 2명 4~6행이 같은 판정이다. owner-B 키와 문구가 같다. | 일치 |
| `handoff/m9-fallback-decision.md` | 30 | M9-3은 10~11단계이다. 프로필은 두 건이고 `profiles_seen`은 참이다. 7~9·12단계는 없다. | 2명 출력에 7, 8, 9, 12행이 없다. 10·11행은 `shared.read allow ok [200]`이다. 프로필은 두 건이고 `profiles_seen`은 true이다. | 일치 |
| `handoff/m9-fallback-decision.md` | 31 | `signed_by`는 `["owner-A", "owner-B"]`이고 `meeting_confirmed`는 참이다. | 2명 `meetup.signed_by`와 `checks.meeting_confirmed`가 같다. | 일치 |
| `handoff/m9-fallback-decision.md` | 32 | `missing_owner`는 `owner-B`, `approvals`는 `["owner-A"]`, 사유는 `missing_owner_signature` 403이다. 거절 문구의 공용 게시는 0건이다. | 2명 `rejected`와 `rejected_text_in_shared` 0이 같다. | 일치 |
| `handoff/m9-fallback-decision.md` | 33 | 16단계는 200이다. 17~18단계는 `no_write_down` 403이다. | 2명 16~18행이 같다. | 일치 |
| `handoff/m9-fallback-decision.md` | 34 | 교차 연결은 12건이다. `chains_ok`와 `steps_ok`는 참이고 개인 원문과 시크릿 유출은 0건이다. | 2명 `cross_links` 12, 두 플래그 true, `private_in_*`와 `secret_leaks` 0이다. | 일치 |
| `handoff/m9-fallback-decision.md` | 35 | `scripts/ci_scenario_roots.py M9-2owner`의 성공 문구는 `M9-2owner 감사 루트 일치`이다. | 아래 절의 둘째 줄이 그 문구이다. 종료 코드는 0이다. | 일치 |
| `handoff/m9-fallback-decision.md` | 39 | private-A 포트 9111, 레코드 6, `sha256:98a38bf42da5409c12fd8f1aeb1ba7315c77df0a9648b7e07bd6b1d10cd1e1a5`. | 2명 private-A 포트, 레코드, 루트가 같다. 접두사는 `98a38bf4`이다. | 일치 |
| `handoff/m9-fallback-decision.md` | 40 | gateway 포트 9100, 레코드 25, `sha256:0461797c5070ba33b233b2da33348397f8bc8e66c8ae83a4af69a90cc2204362`. | 2명 gateway 포트, 레코드, 루트가 같다. 접두사는 `0461797c`이다. | 일치 |
| `handoff/m9-fallback-decision.md` | 41 | shared 포트 9101, 레코드 6, `sha256:a5ce3fd7d1d23c099af6ec290ec3b52f4e58a86c9454af3da191eab8212359d5`. | 2명 shared 포트, 레코드, 루트가 같다. 접두사는 `a5ce3fd7`이다. | 일치 |
| `handoff/m9-fallback-decision.md` | 42 | private-B 포트 9112, 레코드 4, `sha256:fe13c2265bc5e89499939614a6f6a7f6aa86950e063a7ccbc29904764d471b19`. | 2명 private-B 포트, 레코드, 루트가 같다. 접두사는 `fe13c226`이다. | 일치 |
| `handoff/m9-fallback-decision.md` | 43 | private-C는 미기동, 레코드 0, 루트 없음. | 2명 결과의 `nodes`에 private-C가 없다. | 일치 |
| `handoff/m9-fallback-decision.md` | 47 | 시드 42, `--owners 2`, `--default-ports`를 빈 디렉터리 두 곳에 실행하면 종료 코드 0이고 아래 값이 같다. | `/tmp/q642-m9-2a`와 `/tmp/q642-m9-2b`의 종료 코드는 0이고 결과 바이트가 같다. | 일치 |
| `handoff/m9-fallback-decision.md` | 51 | 포트는 gateway 9100, shared 9101, private-A 9111, private-B 9112이다. | 2명 위상 포트가 같다. | 일치 |
| `handoff/m9-fallback-decision.md` | 52 | 프로필은 2건이고 키는 owner-A, owner-B이며 `profiles_seen`은 참이다. | 2명 `profiles` 키가 그 둘이고 `profiles_seen`은 true이다. | 일치 |
| `handoff/m9-fallback-decision.md` | 53 | `signed_by`는 `["owner-A", "owner-B"]`이다. | 2명 `meetup.signed_by`가 그 순서이다. | 일치 |
| `handoff/m9-fallback-decision.md` | 54 | 네 노드 루트와 레코드 수는 private-A 6, gateway 25, shared 6, private-B 4와 각 전체 해시이다. | 2명 실행의 네 루트와 레코드 수가 같다. | 일치 |
| `handoff/m9-fallback-decision.md` | 55 | 시드 42, 런 ID `m9-2owner`, 교차 연결 12이다. | 2명 `seed`, `run_id`, `cross_links`가 같다. | 일치 |
| `handoff/m9-fallback-decision.md` | 60 | `ci_scenario_roots.py M9 M9-2owner`의 표준 출력 두 줄은 `M9 감사 루트 일치`, `M9-2owner 감사 루트 일치`이다. | 아래 절의 출력과 종료 코드 0이 같다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 11 | 2명 `signed_by`는 A·B, `missing_owner`는 `owner-B`, `approvals`는 `["owner-A"]`, 교차 연결은 12, 런은 `M9-2owner`이다. | 2명 실행의 서명 순서, 거부 필드, `cross_links`, 런 ID가 같다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 12 | 3명 루트는 다섯 노드, 2명 루트는 네 노드이고 `scripts/scenario_roots.json`의 `M9-2owner`는 62~67줄이다. | 3명 노드 5, 2명 노드 4이다. 핀 파일의 `M9-2owner` 객체는 62~67줄이고 값은 2명 실행 루트와 같다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 18 | `m9-state.json`의 2~8줄은 `run_id`와 `owners`, 16·25·34·43·52줄은 3명 루트이다. | 픽스처의 그 줄이 `m9`, owner-A·B·C, 3명 다섯 루트이다. 3명 결과 바이트와 같다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 19 | `scenario_roots.json`의 `M9`는 49~55줄, `M9-2owner`는 62~67줄이다. `ci_scenario_roots.py M9 M9-2owner`로 두 핀을 유지한다. | 그 줄 번호의 핀이 3명·2명 실행 루트와 같다. 아래 절의 종료 코드는 0이다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 24 | `mesh.m9_nodes --check` 출력은 다섯 포트와 `ok: true`이다. `--owners 2`는 `unrecognized arguments`로 종료 코드 2이다. | 건강 검사 출력과 종료 코드가 같다. `--owners 2`의 stderr와 종료 코드 2가 같다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 25 | 2명 단계 번호는 1~6, 10, 11, 13~18이라 `layout(state, 15)`는 18단계를 연다. | 2명 `steps` 길이는 14이고 번호가 그 열네 개이다. `layout(state, 15)`의 `current.step`은 18이다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 57 | 기대 출력은 `M9 감사 루트 일치`, `M9-2owner 감사 루트 일치`, `exit=0`이다. | 아래 절의 출력과 종료 코드가 같다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 72 | 2명 루트 네 줄은 private-A 6 `98a38bf4…d1e1a5`, gateway 25 `0461797c…204362`, shared 6 `a5ce3fd7…2359d5`, private-B 4 `fe13c226…471b19`이다. | 2명 표준 출력의 루트 네 줄과 레코드 수가 같다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 87 | `signed_by`는 owner-A·owner-B, `missing_owner`는 owner-B, `approvals`는 owner-A, `cross_links`는 12, 프로필 키는 owner-A·owner-B이고 다음 줄은 `ok`이다. | 2명 JSON의 그 필드와 표준 출력 마지막 행이 같다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 115 | 전환 뒤 출현은 `order_two=2 order_three=0 scene_two=1 scene_three=0 order_9113=0 scene_9113=1`이다. | `/tmp/q642-switch`에 두 문서를 복사하고 절차서 스크립트를 실행했다. 1차 출력은 `switch-docs ok`이고 출현 수가 그 문자열과 같다. 세는 해시는 2명 private-A 루트와 3명 private-C 루트이다. 작업 사본의 문서는 그대로다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 181 | 2명 런 두 번의 결과 바이트가 같고 sha256은 `4e4b0040…3831ed`이다. | `/tmp/q642-m9-2a`와 `/tmp/q642-m9-2b`가 같고 전체 sha256은 `4e4b0040a881003f38c485b95ab82221373d522cdf6df55270969b8aad3831ed`이다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 182 | 2명 고정 포트 출력은 14행과 루트 4행 뒤 `ok`이다. 위상 포트는 gateway 9100, private-A 9111, private-B 9112, shared 9101이다. 결과 바이트는 빈 포트 실행과 같다. | 2명 표준 출력 줄 수가 19이다. 위상 포트가 같다. `/tmp/q642-m9-2free`와 바이트가 같다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 183 | `mesh.m9_nodes --check`는 9113을 포함한 다섯 노드에서 `ok: true`이다. `--owners 2`는 종료 코드 2이다. | 건강 검사 출력과 `--owners 2`의 종료 코드 2가 같다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 188 | `m9-state.json`을 2명 결과로 덮으면 `test_live_p338_gate_runs_m9_twice`, `test_live_p330_p334_m9_same_seed`, `test_live_p480_p481_m9_owner_roots`, `test_live_p461_meetup_multisign_reason_display` 네 건이 실패한다. 지도는 길이 14에서 15를 18단계 `no_write_down`으로 연다. | 픽스처를 2명 결과로 잠시 바꾼 뒤 네 시험을 실행하면 네 건이 실패한다. P461의 실제 문장은 `개인 정보를 읽은 상태라 공용에 쓸 수 없어요`이다. 실행 뒤 픽스처 바이트를 되돌렸다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 189 | 전환 스크립트 1차는 `switch-docs ok`, 2차는 `예상과 다른 줄`과 종료 코드 1이다. 다른 줄에 18, 44, 52, 80, 84, `m9-plaza-scene.md:1`이 있다. | 복사본에서 1차 출력은 `switch-docs ok`, 2차 종료 코드는 1이고 stderr는 `예상과 다른 줄: handoff/memory-split/recording-order-r22-final.md:18, handoff/memory-split/recording-order-r22-final.md:44, handoff/memory-split/recording-order-r22-final.md:52, handoff/memory-split/recording-order-r22-final.md:80, handoff/memory-split/recording-order-r22-final.md:84, handoff/memory-split/m9-plaza-scene.md:1`이다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 190 | 전환 뒤 문서 확인은 `order_two=2 order_three=0 scene_two=1 scene_three=0 order_9113=0 scene_9113=1`이다. | 복사본에서 같은 명령을 실행한 출력이 그 문자열이다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 215 | 2명 위상 포트 JSON은 `{"gateway":9100,"private-A":9111,"private-B":9112,"shared":9101}`이다. | 2명 `topology.json`을 그 키 순서로 직렬화한 값이 같다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 217 | private-A 레코드 6, `sha256:98a38bf42da5409c12fd8f1aeb1ba7315c77df0a9648b7e07bd6b1d10cd1e1a5`. | 2명 private-A 레코드와 루트가 같다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 218 | gateway 레코드 25, `sha256:0461797c5070ba33b233b2da33348397f8bc8e66c8ae83a4af69a90cc2204362`. | 2명 gateway 레코드와 루트가 같다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 219 | shared 레코드 6, `sha256:a5ce3fd7d1d23c099af6ec290ec3b52f4e58a86c9454af3da191eab8212359d5`. | 2명 shared 레코드와 루트가 같다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 220 | private-B 레코드 4, `sha256:fe13c2265bc5e89499939614a6f6a7f6aa86950e063a7ccbc29904764d471b19`. | 2명 private-B 레코드와 루트가 같다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 224 | 2명 위상 포트 JSON과 시나리오 마지막 행 `ok`. | 2명 위상 포트와 마지막 행이 같다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 225 | 1~3행은 `ok [200]`, `pending_owner_approval [202]`, `ok [200]`이다. | 2명 1~3행이 같다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 228 | `signed_by`는 `["owner-A", "owner-B"]`이다. 13·14행은 200이다. | 2명 서명 순서와 13·14행이 같다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 229 | 15행은 `missing_owner_signature [403]`이다. `missing_owner`는 `owner-B`, `approvals`는 `["owner-A"]`이다. | 2명 15행과 `rejected`가 같다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 230 | 17·18행 사유는 `no_write_down [403]`이다. | 2명 17·18행이 같다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 231 | 교차 연결은 12건이다. | 2명 `cross_links`는 12이다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 232 | `M9-2owner 감사 루트 일치`와 종료 코드 0. 네 노드 루트는 217~220행과 같다. | 아래 절의 둘째 줄과 2명 네 루트가 같다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 245 | 2명 고정 포트는 게이트웨이 9100, 공용 9101, 개인 A 9111, 개인 B 9112이다. | 2명 위상 포트가 그 넷이다. private-C는 없다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 252 | `mesh.m9_nodes --check`는 private-C 9113까지 다섯 노드를 띄운다. | 건강 검사 노드에 private-C 9113이 있다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 258 | 2명 장면 0의 포트 JSON은 gateway 9100, private-A 9111, private-B 9112, shared 9101이다. | 2명 위상 포트 JSON이 같다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 259 | 1~3행 판정은 `ok [200]`, `pending_owner_approval [202]`, `ok [200]`이다. | 2명 1~3행이 같다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 262 | `signed_by`는 `["owner-A", "owner-B"]`이다. | 2명 `meetup.signed_by`가 같다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 263 | 15행은 `missing_owner_signature [403]`, `missing_owner`는 `owner-B`, `approvals`는 `["owner-A"]`이다. | 2명 15행과 `rejected`가 같다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 264 | 17·18행은 `no_write_down [403]`이다. | 2명 17·18행이 같다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 265 | `cross_links`는 12이다. | 2명 `checks.cross_links`는 12이다. | 일치 |
| `handoff/m9-two-owner-switch-plan.md` | 266 | `M9-2owner 감사 루트 일치`, 종료 코드 0. 노드는 넷이다. | 아래 절의 둘째 줄과 2명 노드 수 4가 같다. | 일치 |

## ci_scenario_roots와 픽스처

```sh
PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py M9 M9-2owner
```

종료 코드 0. 표준 출력:

```
M9 감사 루트 일치
M9-2owner 감사 루트 일치
```

`/tmp/q642-m9-3/mesh-run-m9.json`과 `web/mesh/fixtures/m9-state.json`의 바이트는 같다. 둘 다 20589바이트이고 sha256은 `28da4310bbb08b32b1a61b84905426a96600408ace9ef08268c00096eaea3d5e`이다. 빈 포트 3명 실행도 같은 바이트이다.
