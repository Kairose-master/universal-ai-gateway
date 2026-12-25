보안 감사 대상

# q499 owner-C 개인 노드 :9113 (M9 런 전용)

기준: `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD` = `836d72a668ce359df4e3e73101d8a0460459baab` (integration/r21).
선행 확인: `integration/r21:mesh/rules/plaza_profile.py`, `integration/r21:mesh/rules/meetup_propose.py` 모두 있다. 차단 없이 진행했다.
브랜치: `q499-owner-c-m9-node` (작업 사본 `/workspace/kakao-gateway/wt-q499`). push하지 않았다.
커밋 SHA: 작업 커밋 `a45738adf9ec7d005203987c957d6a258b3fd88f`. 이 줄을 고친 보고서 커밋은 그 바로 뒤에 있다.

## 변경 파일

- `mesh/launch.py`: `init`에 `owner_c`, `host_c` 인자를 더했다. `wants_owner_c(run_id, owner_c)`는 `owner_c` 또는 `run_id in OWNER_C_RUN_IDS(=("m9",))`일 때 참이다. 참일 때만 private-C 노드(포트 `OWNER_C_PORTS["private-C"]=9113`), assistant-C·node-private-C 행위자와 토큰, owner-C Intent·승인 키, private-C 노드 서명 키, machine-C·owner-C 묶음, machine-C 서버 인증서를 만든다. CLI에 `--owner-c`, `--host-c`, `--port-private-c`를 더했다. 플래그가 없으면 기존 경로와 같다.
- `mesh/m9_nodes.py`(새 파일): `topology_roles(topo)`는 위상의 `bundle`·`kind`로 노드별 (묶음, 역할)을 만든다. `start_topology_nodes`는 `mesh.run_demo.start_node`·`wait_healthy`로 위상의 노드를 모두 띄운다. `python -m mesh.m9_nodes --dir D [--check]`는 `run_id="m9"`로 init한 뒤 노드를 띄운다. `mesh/run_demo.py`는 고치지 않았다(`start_node`가 이미 묶음·역할 인자를 받으므로 열 필요가 없었다).
- `mesh/tests/test_m9_owner_c.py`(새 파일): LIVE-P320~LIVE-P325.
- `security/properties.md`: LIVE-P320~LIVE-P325 정의.
- `handoff/q499-report.md`: 이 보고서.

손대지 않은 것: `mesh.common.OWNERS`, `NODE_IDS`, `KEY_RE`, `mesh.launch.DEFAULT_PORTS`, `BUNDLES`, `mesh/run_demo.py`, `mesh/certissue.py`, `mesh/gateway_node.py`, `mesh/verify_audit.py`, 시나리오 파일, 기존 시험·핀·픽스처.

## 감사자가 볼 지점

1. `mesh/launch.py`의 `run_id in OWNER_C_RUN_IDS` 분기. `--run-id m9`만으로 C 묶음이 생긴다. M1~M8의 run_id(m1~m8)는 이 집합에 없다(LIVE-P324).
2. `_issue_owner_c_certs`는 `certissue`의 내부 함수 `_issue_server`, `_copy_ca`, `seal_tree`를 불러 기존 실행 CA로 machine-C 서버 인증서를 발급한다. CA 개인 키는 `ca/`에만 있고 machine-C에는 `ca.pem`만 복사한다. umask 0077, 묶음 0700/0600을 다시 건다.
3. 비밀 배치: 승인 키(`approval_key`)는 owner-C 묶음에만, Intent 키·assistant 토큰·노드 서명 키는 machine-C에만 둔다. 기본 묶음 여섯 개에 C 비밀 값이 없다(LIVE-P322).
4. 권한 경계: private-C의 `authorize`는 기존 `PrivateNode` 코드 그대로이고, 위상에서 owner-C 비서를 찾아 그 토큰만 받는다. A↔C 교차 읽기는 403 `not_owner`, 토큰 없음은 401 `no_token`이다(LIVE-P323). 인증을 완화한 곳은 없다.
5. 알려진 한계: 게이트웨이 taint 표는 `mesh.common.OWNERS`(owner-A, owner-B)로 초기화된다(`mesh/gateway_node.py:31`). M9 묶음에서 assistant-C가 private-C를 읽으면 게이트웨이 `/v1/taint`가 500을 내고 private-C는 503 `taint_report_failed`로 거부한다. 닫힌 쪽으로 실패하므로 유출은 없다. owner-C의 읽기·기밀 해제 흐름을 M9 시나리오에서 쓰려면 게이트웨이가 위상의 주인 집합으로 taint 표를 만들도록 바꾸는 후속 작업이 필요하다. 이 작업의 수정 범위 밖이라 고치지 않았다. 마찬가지로 `verify_audit.NODE_DIRS`·`NODE_IDS`는 private-C 감사 체인을 모르므로 M9 감사 검증도 후속 작업에서 다룬다. `mesh.launch run --role`은 hub|a|b만 받는다. M9 여러 컴퓨터 실행에 c 역할을 더하는 일도 후속이다.

## 수용 기준 확인

- M1 18단계 감사 루트: 작업 전후 `python -m mesh.run_demo --seed 42 --run-id m1` 결과가 `mesh/fixtures/m1-state.sample.json`과 같다.
  - private-A `sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088` (9)
  - gateway `sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849` (30)
  - shared `sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3` (7)
  - private-B `sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa` (7)
- 공식 S1~S3 핀(q94): 작업 전후 `scripts/ci_audit_roots.py` 결과 `ROOTS 3/3 match`.
- M3~M8: 각 시나리오를 기본 시드·run_id로 한 번씩 실행해 `mesh-run-m3.json`~`mesh-run-m8.json`이 `web/mesh/fixtures/m3-state.json`~`m8-state.json`과 바이트가 같다(6/6). `mesh/tests/test_scenario_m3.py`~`m8.py`도 통과한다.
- 주인 집합: run_id m1~m8 init 위상의 주인은 owner-A, owner-B다(LIVE-P324). M1 실행 위상도 같다(LIVE-P325).
- 기본 init 출력: stdout, 위상, 비밀 파일에 `private-C`, `owner-C`, `assistant-C`, `machine-C`, `9113`이 없고 포트는 9100/9101/9111/9112다(LIVE-P320).
- M9 묶음: private-C가 9113에서 `/healthz` 200이다. owner-C Intent·승인 키, private-C 서명 키, assistant-C 토큰이 위상의 공개 값과 짝이 맞는다(LIVE-P321~P323). `python -m mesh.m9_nodes --dir D --check`도 노드 다섯 개(9100/9101/9111/9112/9113)의 건강 검사를 통과했다.

## 시험

| ID | 내용 |
| --- | --- |
| LIVE-P320 | 기본 init 위상·출력에 C 없음, 포트 9100/9101/9111/9112, 기본 상수 유지 |
| LIVE-P321 | `--owner-c`, `--run-id m9` 위상에 private-C:9113, owner-C 키, assistant-C |
| LIVE-P322 | C 비밀의 묶음별 배치와 공개 키 짝, 인증서 검증 |
| LIVE-P323 | private-C 9113 건강 검사, 주인 경계(403 `not_owner`, 401 `no_token`) |
| LIVE-P324 | run_id m1~m8 주인 집합 owner-A, owner-B |
| LIVE-P325 | M1 두 번 실행 감사 루트가 서로 같고 핀과 같다(시나리오 재현성 시험은 이것 하나) |

LIVE-P326~P329는 쓰지 않았다.

실행 결과:
- `/home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_m9_owner_c.py -q -n 4`: 14 passed (두 번 실행).
- `gateway/tests/test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_doc_roots_are_pinned.py`, `mesh/tests/test_rules_registry.py`: 통과.
- `GATE_VENV=/home/box/gate-venv-t scripts/ci_gate.sh --only pytest`: PASS, 1471 passed, 0 failed, 1 skipped.

LIVE-P323은 127.0.0.1:9113을 고정으로 쓴다. 다른 프로세스가 그 포트를 쥐고 있으면 `127.0.0.1:9113 is in use`로 실패한다. 직전 실행의 TIME_WAIT는 SO_REUSEADDR로 넘긴다. 나머지 노드는 빈 포트를 쓴다.

## 변이 검사

제품 코드 `gateway/gateway`를 바꾸지 않았다. `handoff/hr/mutlock2.sh`는 필요 없어 돌리지 않았다.

## 프로세스

자기가 띄운 노드 프로세스만 `stop_all`로 종료했다. 작업 전부터 떠 있던 다른 세션의 `mesh.node` 프로세스(PID 812622~812624, q462 venv)는 건드리지 않았다.
