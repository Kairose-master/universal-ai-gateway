보안 감사 대상

변경 파일:
- `handoff/m9-scene-check.md`
- `handoff/q642-report.md`

감사자가 볼 지점:
- `handoff/m9-scene-check.md`의 표는 세 문서에서 포트, 노드 건수, 루트, 교차 연결, 서명 순서, 거부 사유를 적은 줄마다 판정이 있다. 판정은 모두 일치이다.
- 3명 실행 두 번과 2명 실행 두 번의 표준 출력과 결과 바이트가 서로 같다. 3명 결과는 `web/mesh/fixtures/m9-state.json`과 바이트가 같다.
- `handoff/memory-split/m9-plaza-scene.md`의 어긋난 줄은 없어 그 파일은 고치지 않았다. 다른 두 문서도 고치지 않았다.
- 2명 결과로 픽스처를 덮어 시험 네 건이 실패하는 확인은 작업 사본에서 잠시 덮은 뒤 원본 바이트로 되돌렸다. 커밋의 픽스처 diff는 없다.
- 전환 스크립트는 `/tmp/q642-switch`의 복사본에서만 실행했다.
- 제품 코드, `scripts/scenario_roots.json`, 기존 시험 기대값의 변경은 없다. M1 18단계 감사 루트 파일도 diff에 없다.
- 속성 ID는 (속성 ID 없음)이다. `security/properties.md`는 바꾸지 않았다. 같은 시드 두 번의 감사 루트 시험은 기존 `mesh/tests/test_scenario_m9.py`의 `test_live_p330_p334_m9_same_seed`와 `mesh/tests/test_scenario_m9_two_owners.py`의 `test_live_p480_p481_m9_owner_roots`이다. 새 시험은 없다.
- `gateway/gateway` 변경이 없어 변이 검사는 필요하지 않다. `handoff/hr/mutlock2.sh`는 실행하지 않았다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `f10a87364a1d8675483d64fc48c9004e0a211f36`이다. `integration/r21`도 그 커밋이다. `72748be6854b4b15504800098026dc45dfb94617`은 그 조상이다. 작업 사본은 `/workspace/kakao-gateway/wt-q642`, 브랜치는 `q642-m9-scene-check`이다. 동결일은 2026-12-09이다. push하지 않았다.

## 실행

9100, 9101, 9111, 9112, 9113은 실행 전에 비어 있어 `--default-ports`를 썼다. Python은 `/home/box/gate-venv-t/bin/python`이다.

3명 명령은 `--dir /tmp/q642-m9-3 --seed 42 --default-ports`와 빈 디렉터리 `/tmp/q642-m9-3b`이다. 종료 코드는 둘 다 0이고 표준 출력과 `mesh-run-m9.json`이 같다. sha256은 `28da4310bbb08b32b1a61b84905426a96600408ace9ef08268c00096eaea3d5e`, 20589바이트이다. 노드는 다섯, 루트 접두사는 private-A `59f50bcb`, gateway `5a2a5801`, shared `fa06a925`, private-B `dff16641`, private-C `f33bd93f`이다. `signed_by`는 `["owner-A", "owner-B", "owner-C"]`이다. 15단계 사유는 `missing_owner_signature`, `approvals`는 `["owner-A", "owner-B"]`, `missing_owner`는 `owner-C`이다. `cross_links`는 16이다.

2명 명령은 `--dir /tmp/q642-m9-2a --seed 42 --owners 2 --default-ports`와 `/tmp/q642-m9-2b`이다. 종료 코드는 둘 다 0이고 출력과 `mesh-run-m9-2owner.json`이 같다. sha256은 `4e4b0040a881003f38c485b95ab82221373d522cdf6df55270969b8aad3831ed`, 15089바이트이다. 런 ID는 `m9-2owner`, 노드는 넷이다. 루트 접두사는 private-A `98a38bf4`, gateway `0461797c`, shared `a5ce3fd7`, private-B `fe13c226`이다. `signed_by`는 `["owner-A", "owner-B"]`이다. 15단계 사유는 `missing_owner_signature`, `approvals`는 `["owner-A"]`, `missing_owner`는 `owner-B`이다. `cross_links`는 12이다.

`--default-ports`를 뺀 3명·2명 실행의 결과 바이트도 고정 포트 실행과 같다. 시나리오가 띄운 노드는 종료 처리로 멈췄다.

`scripts/ci_scenario_roots.py M9 M9-2owner`의 종료 코드는 0이고 출력은 `M9 감사 루트 일치`, `M9-2owner 감사 루트 일치`이다.

## 시험

`/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py mesh/tests/test_scenario_m9.py::test_live_p330_p334_m9_same_seed mesh/tests/test_scenario_m9_two_owners.py::test_live_p480_p481_m9_owner_roots -q -n 4`의 종료 코드는 0이다.

`GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`는 `OVERALL: PASS`, 1524 passed, 0 failed, 1 skipped, 0 errors이다. pytest 요약은 1524 passed, 1 skipped, 29 xfailed이다.

`scripts/ci_audit_roots.py`는 `ROOTS 3/3 match`이다. S1 `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996`, S2 `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177`, S3 `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0`이다.

## 커밋

- 보고서 초안 `5e270883962b397917718df077fcb0d0715f4451`
- 대조 표 `c2bde3e2d85fd2188664e4a98722e5c99637a935`
- 보고서 본문 `229ef010b78b4fcc4167285f548e69236d89f59f`
