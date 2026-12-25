# M9 반복 실행

기준 커밋은 `716fe5086901c61e695a9e92286536cc2083f235`이다. 작업 사본은 `/workspace/kakao-gateway/wt-q662`이다. 실행 디렉터리는 `/tmp/q662-runs`이다. 바인드 주소는 `127.0.0.1`이고 포트는 19000–19999이다. 관측된 포트는 19000–19066이다. 각 명령은 새 세션에서 실행했다. 시나리오가 노드를 닫은 뒤 그 세션에 남은 PID는 0개였다.

## 명령

주인 3명 ci는 `scripts/ci_scenario_roots.py M9`이다. 주인 2명 ci는 `scripts/ci_scenario_roots.py M9-2owner`이다. 스크립트는 시드 42로 시나리오를 두 번 실행하고, 두 결과와 `scripts/scenario_roots.json`의 핀이 같으면 `감사 루트 일치`를 출력한다. ci 행의 소요 초는 그 호출 전체이다.

mesh 명령은 [M9 주인 2명 전환 절차서](m9-two-owner-switch-plan.md) 2단계의 `python -m mesh.scenarios.m9_plaza`이다. 주인 3명은 `--owners 3 --run-id m9`이다. 주인 2명은 `--owners 2 --run-id m9-2owner`이다. 같은 시드는 `--seed 42`이고 다른 시드는 `--seed 7`이다. `--default-ports`는 쓰지 않았다.

감사 루트 앞 16자는 `sha256:` 뒤를 노드 순 private-A, gateway, shared, private-B, private-C로 둔다. 주인 2명의 노드 순은 private-A, gateway, shared, private-B이다.

## 표

| 구성 | 시드 | 회차 | 소요 초 | 감사 루트 앞 16자 | 단계 수 |
| --- | --- | --- | --- | --- | --- |
| ci M9 주인 3명 | 42 | 1 | 15.157 | 59f50bcb15d399e6 5a2a580102bad3d2 fa06a92549797246 dff16641323e1190 f33bd93fc9a3d269 | 18 |
| ci M9 주인 3명 | 42 | 2 | 17.537 | 59f50bcb15d399e6 5a2a580102bad3d2 fa06a92549797246 dff16641323e1190 f33bd93fc9a3d269 | 18 |
| ci M9 주인 3명 | 42 | 3 | 7.932 | 59f50bcb15d399e6 5a2a580102bad3d2 fa06a92549797246 dff16641323e1190 f33bd93fc9a3d269 | 18 |
| ci M9-2owner 주인 2명 | 42 | 1 | 13.773 | 98a38bf42da5409c 0461797c5070ba33 a5ce3fd7d1d23c09 fe13c2265bc5e894 | 14 |
| ci M9-2owner 주인 2명 | 42 | 2 | 11.575 | 98a38bf42da5409c 0461797c5070ba33 a5ce3fd7d1d23c09 fe13c2265bc5e894 | 14 |
| ci M9-2owner 주인 2명 | 42 | 3 | 5.546 | 98a38bf42da5409c 0461797c5070ba33 a5ce3fd7d1d23c09 fe13c2265bc5e894 | 14 |
| mesh m9_plaza 주인 3명 | 42 | 1 | 8.297 | 59f50bcb15d399e6 5a2a580102bad3d2 fa06a92549797246 dff16641323e1190 f33bd93fc9a3d269 | 18 |
| mesh m9_plaza 주인 3명 | 42 | 2 | 5.677 | 59f50bcb15d399e6 5a2a580102bad3d2 fa06a92549797246 dff16641323e1190 f33bd93fc9a3d269 | 18 |
| mesh m9_plaza 주인 3명 | 42 | 3 | 3.455 | 59f50bcb15d399e6 5a2a580102bad3d2 fa06a92549797246 dff16641323e1190 f33bd93fc9a3d269 | 18 |
| mesh m9_plaza 주인 2명 | 42 | 1 | 7.948 | 98a38bf42da5409c 0461797c5070ba33 a5ce3fd7d1d23c09 fe13c2265bc5e894 | 14 |
| mesh m9_plaza 주인 2명 | 42 | 2 | 4.208 | 98a38bf42da5409c 0461797c5070ba33 a5ce3fd7d1d23c09 fe13c2265bc5e894 | 14 |
| mesh m9_plaza 주인 2명 | 42 | 3 | 2.555 | 98a38bf42da5409c 0461797c5070ba33 a5ce3fd7d1d23c09 fe13c2265bc5e894 | 14 |
| mesh m9_plaza 주인 3명 | 7 | 1 | 9.755 | 59f50bcb15d399e6 5a2a580102bad3d2 fa06a92549797246 dff16641323e1190 f33bd93fc9a3d269 | 18 |
| mesh m9_plaza 주인 3명 | 7 | 2 | 5.812 | 59f50bcb15d399e6 5a2a580102bad3d2 fa06a92549797246 dff16641323e1190 f33bd93fc9a3d269 | 18 |
| mesh m9_plaza 주인 3명 | 7 | 3 | 3.206 | 59f50bcb15d399e6 5a2a580102bad3d2 fa06a92549797246 dff16641323e1190 f33bd93fc9a3d269 | 18 |
| mesh m9_plaza 주인 2명 | 7 | 1 | 6.772 | 98a38bf42da5409c 0461797c5070ba33 a5ce3fd7d1d23c09 fe13c2265bc5e894 | 14 |
| mesh m9_plaza 주인 2명 | 7 | 2 | 4.266 | 98a38bf42da5409c 0461797c5070ba33 a5ce3fd7d1d23c09 fe13c2265bc5e894 | 14 |
| mesh m9_plaza 주인 2명 | 7 | 3 | 4.331 | 98a38bf42da5409c 0461797c5070ba33 a5ce3fd7d1d23c09 fe13c2265bc5e894 | 14 |

종료 코드는 18행 모두 0이다. ci 여섯 호출의 표준 출력은 `M9 감사 루트 일치` 또는 `M9-2owner 감사 루트 일치` 한 줄이다.

## 같은 시드

시드 42에서 구성별 세 회차의 감사 루트 앞 16자는 같다. 주인 3명의 단계 수는 18이고 주인 2명의 단계 수는 14이다. 회차 사이의 루트 차이는 없다.

## 다른 시드

시드 7의 감사 루트 앞 16자는 같은 구성의 시드 42와 같다. 결과 JSON을 비교하면 `seed` 필드만 다르다. `mesh.launch.init`은 seed를 `topology.json`에 기록한다. `mesh.common.new_keypair`와 토큰 생성은 seed 인자를 받지 않고, 감사 레코드에 seed가 들어가지 않는다. 그래서 시드를 바꿔도 감사 루트는 같다. 코드는 고치지 않았다.

## 단계 수와 노드 수

주인 3명은 단계 18개(1~18)와 노드 5개(private-A, gateway, shared, private-B, private-C)이다. 주인 2명은 단계 14개(1~6, 10, 11, 13~18)와 노드 4개(private-A, gateway, shared, private-B)이다. 차이는 단계 4개(7, 8, 9, 12)와 노드 1개(private-C)이다.

[M9 주인 2명 전환 절차서](m9-two-owner-switch-plan.md)의 다음 서술은 이 실행과 같다.

- 12행: 다섯 노드 3명 루트를 네 노드 2명 루트로 바꾼다.
- 25행: 2명 결과의 단계 번호는 1~6, 10, 11, 13~18이다.
- 182행: 2명 고정 포트 실행의 출력은 14행과 루트 4행이다.
- 188행: 2명 결과의 단계 수는 14이고, 배열 14번째 항목은 18단계이다.
- 278행: 7~9·12단계가 없어 15단계는 11번째 항목이다.

어긋난 줄이 없어 `handoff/m9-two-owner-switch-plan.md`는 고치지 않았다.
