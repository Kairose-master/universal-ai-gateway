보안 감사 대상

- `gateway/tests/test_proposal_base_commit.py`에서 기획서 기준 커밋의 존재와 HEAD 조상 관계를 검사한다.
- `security/properties.md`에서 새 속성 ID와 시험 노드의 연결을 확인한다.
- `handoff/q603-report.md`에 기준 커밋과 검증 결과를 기록한다.

시작 시점 `integration/r21`과 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 모두 `18bf70bc26e07624a5915b2942e4fc91f40e3593`이다.

구현 커밋은 `16c640a2820919babe4fc5157815c7862bcccad4`이다. 속성 ID는 `LIVE-P497`이다. 두 기획서의 행 번호와 SHA를 실패 메시지에 표시한다. 제품 코드 변경이 없어 변이 검사는 필요하지 않다.

- 지정된 가상환경에서 `pytest -q -n 4`로 새 시험과 `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`를 실행해 118개가 통과했다. 기획서 두 곳의 `b2f8c56`은 HEAD의 조상이다.
- 별도의 전체 이력 클론에서 `proposal/02_impl_status.md` 4행의 SHA를 임시로 `0000000`으로 바꾸자 새 시험이 종료 코드 1을 반환하고 해당 위치와 SHA를 표시했다.
- 깊이 1 클론에서 같은 재현을 실행하자 시험이 종료 코드 1을 반환했다. 주입한 `0000000`과 얕은 이력에 없는 기존 `b2f8c56`의 실패 메시지에 각각 `git fetch --unshallow 필요`가 표시됐다.
- 지정된 가상환경으로 `scripts/ci_gate.sh --only pytest`를 실행했다. 1508개가 통과했고 1개가 건너뛰어졌으며 29개는 예상 실패로 기록됐다. 게이트는 종료 코드 0을 반환했다.
