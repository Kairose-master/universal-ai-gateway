보안 감사 대상

- `handoff/m9-repeat-runs.md`의 표에서 같은 시드의 감사 루트 앞 16자가 회차마다 같은지, 시드 7의 루트가 시드 42와 같은지, 단계 수가 18과 14로 고정인지 본다.
- `handoff/m9-two-owner-switch-plan.md`는 고치지 않았다. 단계 수와 노드 수 서술이 실행 결과와 같다.
- `handoff/q662-report.md`는 이 보고서이다.

## 변경 파일

- `handoff/q662-report.md`
- `handoff/m9-repeat-runs.md`

`handoff/m9-two-owner-switch-plan.md`, 제품 코드, 시험, 핀, `security/properties.md`는 그대로다.

## 감사자가 봐야 할 지점

- 시드 42의 세 회차는 구성마다 감사 루트가 같다. ci 여섯 호출은 `감사 루트 일치`와 종료 코드 0이다. 루트 앞 16자는 `scripts/scenario_roots.json`의 `M9`, `M9-2owner`와 같다.
- 시드 7의 감사 루트도 같다. 결과 JSON은 `seed` 필드만 다르다. `mesh.launch.init`은 seed를 `topology.json`에 기록하고, `mesh.common.new_keypair`와 토큰 생성은 seed를 받지 않는다. 감사 레코드에 seed가 없다. 코드는 고치지 않았다.
- 주인 3명은 단계 18개, 노드 5개이다. 주인 2명은 단계 14개(1~6, 10, 11, 13~18), 노드 4개이다. 차이는 단계 7·8·9·12와 노드 private-C이다. 절차서 12행, 25행, 182행, 188행, 278행과 같다.
- 포트는 `127.0.0.1`의 19000–19066이다. 각 명령의 세션에 남은 PID는 0개이다. 다른 프로세스는 종료하지 않았다.
- M1 18단계 감사 루트 파일과 공식 S1~S3 핀은 기준 커밋 그대로다. `scripts/ci_audit_roots.py`는 `ROOTS 3/3 match`이다. 앞 16자는 S1 `27183bff058e6df3`, S2 `5a57d162134cb289`, S3 `3f48bae765900949`이다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `716fe5086901c61e695a9e92286536cc2083f235`이다. `integration/r21`도 같은 커밋이다. `f10a87364a1d8675483d64fc48c9004e0a211f36`은 그 조상이다. 동결일은 2026-12-09이다.

작업 사본은 `/workspace/kakao-gateway/wt-q662`, 브랜치 `q662-m9-repeat-runs`이다. push하지 않았다.

속성 ID는 (속성 ID 없음)이다. 새 시험은 없다. `handoff/`는 `gateway/tests/test_docs_property_ids_defined.py`와 `gateway/tests/test_design_docs_property_refs.py`의 검사 대상 밖이라 `security/properties.md`는 바꾸지 않았다. 두 시험은 통과했다. 같은 시드로 두 번 돌려 같은 감사 루트를 확인하는 시험은 기존 `mesh/tests/test_scenario_m9.py::test_live_p330_p334_m9_same_seed` 한 건이다.

## 시험

- 위 시나리오 시험과 `gateway/tests/test_docs_property_ids_defined.py`, `gateway/tests/test_design_docs_property_refs.py`, `gateway/tests/test_handoff_links_exist.py`, `gateway/tests/test_report_commit_shas.py`, `gateway/tests/test_m9_ports_consistent.py`를 `/home/box/gate-venv-t/bin/python -m pytest … -q -n 4`로 실행했다. 종료 코드는 0이다.
- 변이 검사는 필요 없다. `gateway/gateway`를 바꾸지 않았다. `handoff/hr/mutlock2.sh`는 돌리지 않았다.
- `scripts/ci_gate.sh --only pytest`는 `OVERALL: PASS`이다. pytest 요약은 `1600 passed, 1 skipped, 29 xfailed`이다.

## 커밋

- 초안 `ce7c25cbd1fd7e839645f67c9b52439af9b1eaf4`
- 반복 실행 표 `626cc0e8c2a8f06a3e25a5ba3f6131e458adaf78`
- 보고서 본문 `a550541bf414e5b5e70d58aa7ede4621ce215ca7`
