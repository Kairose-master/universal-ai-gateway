보안 감사 대상

- `gateway/tests/test_rerecord_step_numbers.py`에서 재녹화 문서 세 곳의 단계 표기, 자막 초안과 순서표의 집합 관계, 나란히 보기 URL의 M1 단계 범위를 확인한다.
- `security/properties.md`에서 `LIVE-P501` 정의와 시험 노드 연결을 확인한다.
- `handoff/q629-report.md`에 기준 SHA와 시험 결과를 기록한다.

작업 시작 시 `integration/r21`과 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 모두 `f636ece6986b3b2cb1f847db8da4d032dd4a32e7`이다. 동결일은 2026-12-09다.

기준 자막 초안에는 `step=8`과 `step=16`이 있다. 순서표에는 두 표기가 모두 빠져 있다. 요청된 부분집합 검사를 적용하면 문서 수정 범위 밖의 이 차이로 실패한다.

## 시험 결과

- 시험과 속성 정의를 담은 커밋은 `c0c870fe51cfc7bb0c37d98e193d25953cd12ea9`다.
- 저장소의 M1 샘플은 `mesh/fixtures/m1-state.sample.json`에 있다. 시험은 이 파일의 `steps` 길이를 읽어 현재 범위 1~18을 얻는다. `mesh.run_demo.STEPS`도 18개다.
- 기준 문서에서 새 시험은 순서표에 빠진 단계 번호 `[8, 16]`을 보고하며 실패했다.
- 임시 사본의 자막 초안에서 `step=8`을 `step=99`로 바꾸자 새 시험은 1~18 범위 위반을 보고하며 실패했다. 임시 사본에서 자막을 복원하고 순서표에 `step=8`과 `step=16`을 추가하자 같은 시험이 통과했다.
- `test_docs_property_ids_defined.py`와 `test_design_docs_property_refs.py`를 함께 실행해 117개 시험이 통과했다. 지정된 `rg | sort | uniq -d` 명령의 출력은 비어 있었다.
- 제품 코드 변경이 없어 `handoff/hr/mutlock2.sh` 실행은 필요하지 않았다.
- `scripts/ci_gate.sh --only pytest` 결과는 1513개 통과, 1개 실패, 1개 건너뜀, 오류 0개다. 유일한 실패는 순서표에 단계 8과 16이 빠진 `test_live_p501_rerecord_step_numbers`다.
