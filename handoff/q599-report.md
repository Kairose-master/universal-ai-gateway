보안 감사 대상

| 변경 파일 | 감사자가 확인할 지점 |
| --- | --- |
| `handoff/m9-fallback-decision.md` | 순서표 축소 절과 q565 보고서의 2명 값을 칸에 채웠다. 직접 실행의 포트, 프로필 건수 2, `signed_by`, 네 노드 루트와 `ci_scenario_roots.py M9 M9-2owner`의 두 일치 줄을 적었다. `미완료` 문자열은 0건이다. 칸에는 값과 근거 파일만 있다. |
| `handoff/q599-report.md` | 작업 기준, 검증 결과, 판단 시트 커밋을 기록한다. |

## 작업 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `58ea131cbb3d9dc979042f99842c1c06ccfb85b8`이다. `integration/r21`과 `feat/r21-multihost`가 같은 커밋이다. 작업 사본은 `/workspace/kakao-gateway/wt-q599`, 브랜치는 `q599-fallback-sheet-fill`이다. 동결일은 2026-12-09다. 속성 ID는 (속성 ID 없음)이다. `security/properties.md`의 변경은 0건이다. 새 시험은 0건이다. 같은 시드로 두 번 실행해 감사 루트를 비교하는 시험은 기존 `mesh/tests/test_scenario_m9_two_owners.py`의 `test_live_p480_p481_m9_owner_roots` 한 건이다.

## 시트에 반영한 측정

`PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m mesh.scenarios.m9_plaza --dir "$RUN" --seed 42 --owners 2 --default-ports`를 빈 디렉터리 두 곳에서 실행했다. 종료 코드는 둘 다 0이고 값이 같다. 포트는 gateway 9100, shared 9101, private-A 9111, private-B 9112이다. `profiles` 건수는 2이고 키는 owner-A, owner-B이다. `meetup.signed_by`는 `["owner-A", "owner-B"]`이다. 네 노드 루트는 private-A 6 `sha256:98a38bf42da5409c12fd8f1aeb1ba7315c77df0a9648b7e07bd6b1d10cd1e1a5`, gateway 25 `sha256:0461797c5070ba33b233b2da33348397f8bc8e66c8ae83a4af69a90cc2204362`, shared 6 `sha256:a5ce3fd7d1d23c099af6ec290ec3b52f4e58a86c9454af3da191eab8212359d5`, private-B 4 `sha256:fe13c2265bc5e89499939614a6f6a7f6aa86950e063a7ccbc29904764d471b19`이다. 근거 파일은 `handoff/q565-report.md`와 `handoff/memory-split/recording-order-r22-final.md`이다.

`PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py M9 M9-2owner`의 종료 코드는 0이다. 표준 출력은 `M9 감사 루트 일치`와 `M9-2owner 감사 루트 일치`이다.

같은 커밋에서 표의 확인 명령을 다시 실행했다. 순서표의 2명 루트 출현은 1이고 명령 출력은 `two_hits=1`이다. 순서표 해시 건수는 1, 장면 대본 해시 건수는 0이다. q560~q574 팁은 HEAD의 조상이고 출력의 q573·q574는 `in`이다. `deploy/endpoint_check.py` 출현은 2, `docker exec` 출현은 3이다. x402 완료 범위와 x402 화면 네트워크의 출력 줄은 표에 적힌 줄과 같다.

## 검증

- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py mesh/tests/test_scenario_m9_two_owners.py -q -n 4`의 종료 코드는 0이다. 수집은 속성 ID 정의 94건, 설계 문서 참조 23건, 2명 재현성 1건이다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_OUT=/tmp/q599-ci scripts/ci_gate.sh --only pytest`는 OVERALL PASS이다. pytest는 1507 passed, 0 failed, 1 skipped, 0 errors이다.
- `scripts/ci_audit_roots.py`는 `ROOTS 3/3 match`이다. S1 `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996`, S2 `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177`, S3 `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0`이다.
- `58ea131cbb3d9dc979042f99842c1c06ccfb85b8` 대비 변경 파일은 이 보고서와 `handoff/m9-fallback-decision.md`이다. M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값 파일의 변경은 0건이다.
- `gateway/gateway` 변경이 0건이라 변이 검사는 필요하지 않다. `handoff/hr/mutlock2.sh`는 실행하지 않았다.

## 커밋

판단 시트 커밋은 `bda542aa0cfda2bf1b27e8567d28334363c057fa`이다. 보고서 초안 커밋은 `34e814679f9e59764fedaeffc119ff4d9a54d5e4`이다. 이 검증 결과를 보고서에 적는 커밋은 그 다음이다. push하지 않았다.
