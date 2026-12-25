보안 감사 대상

# q615 보고서: M9 주인 2명 전환 절차서

## 변경 파일과 감사 지점

| 변경 파일 | 감사자가 확인할 지점 |
| --- | --- |
| `handoff/m9-two-owner-switch-plan.md` | 전환 대상 파일 표(줄 번호, 값의 출처 명령), 0~8단계의 명령·기대 출력·되돌리기, 임시 복제본 시험 결과 표, 끝의 문서 전환 스크립트. 스크립트는 바꿀 줄의 앞부분을 먼저 대조하고 하나라도 다르면 파일을 쓰지 않고 종료 코드 1로 멈춘다. 쓰는 파일은 `handoff/memory-split/` 아래 두 개뿐이다. 0단계 되돌리기의 `git branch -D`는 그 단계에서 만든 브랜치 하나만 지운다. 절차에 push와 병합은 없다. |
| `handoff/q615-report.md` | 이 보고서. |

제품 코드, 핀(`scripts/scenario_roots.json`), 픽스처, 시험, `security/properties.md`의 변경은 0건이다.

## 작업 기준

- 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `787101640f838e22980512fb78e5495552ef1650`이다. wt-r21은 `feat/r21-multihost`이고 q605~q610 병합 뒤 커밋이다.
- 같은 시각 `integration/r21`은 `6282a0362a9b2b23e5841b12387804359aed6a58`이다. 지시의 `worktree add … integration/r21` 명령대로 이 커밋을 기준으로 삼았다. 두 커밋이 다르다는 점을 적어 둔다. `6282a03..7871016`의 변경 15개 파일에는 이 작업이 읽은 M9 관련 파일이 없다.
- 작업 사본 `/workspace/kakao-gateway/wt-q615`, 브랜치 `q615-m9-two-owner-switch-plan`. push하지 않았다.
- 속성 ID: (속성 ID 없음). 새 시험은 0건이다. `security/properties.md`에 정의를 더하지 않았다. 같은 시드 두 번 실행의 감사 루트 재현 시험은 기존 `mesh/tests/test_scenario_m9_two_owners.py::test_live_p480_p481_m9_owner_roots`이다.

## 절차서의 판단

- q500은 축소 때 `OWNERS`·`PROFILE_SLOTS`에서 C를 빼고 핀과 픽스처를 다시 만든다고 적었다. q565가 `--owners 2`와 `M9-2owner` 핀을 이미 더했으므로 절차서는 제품 코드와 핀을 바꾸지 않는다.
- 2명 픽스처는 새 파일 `web/mesh/fixtures/m9-2owner-state.json`로 둔다. 복제본에서 `m9-state.json`을 2명 결과로 덮어쓰면 기존 시험 4건(LIVE-P330~P334, P338, P480·P481, P461)이 실패했다. 기존 시험 기대값을 바꾸지 않는다는 규칙에 따라 그 변형은 채택하지 않았다.
- `README.md`는 M9와 M9 주인 2명 행(51·52줄), 감사 루트 대조 행(61줄)이 이미 두 런을 다루므로 바꾸지 않는다.

## 발견한 차이

- `mesh.m9_nodes --check`에 `--owners` 옵션이 없어 2명 촬영에서도 private-C(9113)를 띄운다. 절차서는 M9-0을 시나리오 실행이 만든 `$RUN/topology.json`의 포트(`{"gateway":9100,"private-A":9111,"private-B":9112,"shared":9101}`)로 바꾼다.
- 메모리 지도 `layout(state, n)`은 단계 번호가 아니라 배열 위치를 연다. 2명 결과는 7~9·12단계가 없어 `?step=15`가 18단계를 연다. M9 지도 장면은 순서표에 없어 고치지 않았고 절차서와 전환 후 장면 대본에 적었다.
- 셸에 `PYTHONPATH=gateway:.`를 export한 채 pytest를 돌리면 `gateway/tests/test_scenario_roots.py`가 실패한다. `cwd=gateway` 하위 프로세스에서 `gateway/gateway/types.py`가 표준 `types`를 가린다. 절차서는 pytest를 PYTHONPATH 없이 돌리도록 적었다.

## 임시 복제본 시험

`/tmp/m9-switch-dryrun`(원격 제거)에서 실행했다. 결과 표는 절차서의 '임시 복제본 시험 결과' 절에 있다. 요약:

- 기준, 변형 B(새 픽스처), 변형 B와 문서 전환을 모두 적용한 상태에서 `ci_scenario_roots.py M9 M9-2owner`는 두 줄 일치, 종료 코드 0이다. 세 상태의 `ci_gate.sh --only pytest`는 모두 `OVERALL: PASS`, 1487 passed, 22 skipped, 29 xfailed이다.
- 변형 A(`m9-state.json` 덮어쓰기)는 시험 4건 실패다.
- 커밋 뒤 `git revert`로 기준과 차이 0줄이 된다.
- 절차서 커밋 `7167bf5`의 파일에서 4단계 awk로 꺼낸 스크립트는 시험한 스크립트와 바이트가 같고, 2~5단계를 다시 실행해 기대 출력과 같은 값을 얻었다. 복제본의 변경은 모두 버렸다.
- 복제본(`/tmp` 아래)과 작업 사본의 skipped 건수 차이(22 대 1)는 경로에 따른 기존 건너뜀이고 기준 상태에서도 같다.

## 검증(작업 사본)

- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_doc_roots_are_pinned.py -q -n 4`: 종료 코드 0.
- `scripts/ci_gate.sh --only pytest`: `OVERALL: PASS`, 1508 passed, 1 skipped, 29 xfailed.
- `scripts/ci_audit_roots.py`: `ROOTS 3/3 match`. M1 18단계 감사 루트, S1~S3 핀, 기존 시험 기대값의 변경은 0건이다.
- `gateway/gateway` 변경이 0건이라 변이 검사는 필요하지 않다. `handoff/hr/mutlock2.sh`는 실행하지 않았다.
- 고정 포트 실행은 `ss -ltn`으로 9100·9101·9111·9112·9113이 비어 있음을 확인한 뒤 했고, 실행 뒤 남은 프로세스는 0건이다. pkill은 쓰지 않았다.

## 커밋

- 보고서 초안 `e9e4066`
- 절차서 `7167bf5`
- 이 보고서 확정본은 그 다음 커밋이다. SHA는 `git log -1 q615-m9-two-owner-switch-plan`로 확인한다.
