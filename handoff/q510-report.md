보안 감사 대상

## 변경 파일과 감사 지점

- `web/mesh/static/memory_map.js`는 `args_not_in_plan`과 `body_mismatch`에 한국어 사유를 표시한다. M8 픽스처로 두 문장과 원래 사유 코드를 확인했다. 미등록 코드 `future_reason`은 `사유 확인 필요`를 표시한다.
- `security/properties.md`의 A3 절은 실시간 지도 응답에서 비밀을 제외하는 조건, 번들 없이 재생 지도를 제공하는 조건, 같은 노드 기록의 결정성을 정의한다. `handoff/cloud/a3-live-map-report.md`와 `web/mesh/tests/test_live_map.py`의 시험 함수 네 개를 대조했다.
- `handoff/q510-report.md`는 기준 커밋과 시험 결과를 기록한다.

## 기준과 범위

작업 시작 때 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD`의 결과는 `ad92f5a80781da73b04e2deac4e961f146a32e7e`였다. 같은 커밋에서 `q510-map-reasons-a3-props`를 만들었다. 근거는 `handoff/q508-report.md`다.

A3-P1~P3 모두 대응 시험이 있다. A3-P4에도 시험이 있으며 이번 정의 범위는 A3-P1~P3이다. 기존 시험으로 검증하므로 신규 LIVE ID와 시나리오 시험은 추가하지 않았다.

## 시험

- `gateway/tests/test_docs_property_ids_defined.py`, `gateway/tests/test_design_docs_property_refs.py`, `web/mesh/tests/test_live_map.py`를 지정 가상 환경에서 `-q -n 4 -o addopts=`로 실행했다. 119건이 통과했다.
- `web/mesh/tests/test_reason_table.py::test_live_p350_fixture_reason_display`는 M8 픽스처의 `args_not_in_plan`과 `body_mismatch`를 읽는다. 두 코드가 시험의 `known` 집합에 없어 시험은 `사유 확인 필요`를 요구한다. 새 문구를 표시한 첫 코드에서 단언이 실패했다. 시험과 그 기대값은 수정하지 않았다.
- M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험의 기대값을 수정하지 않았다. 변경 경로가 지도 스크립트와 문서이므로 `handoff/hr/mutlock2.sh` 변이 검사는 필요하지 않다.
- `scripts/ci_gate.sh --only pytest`는 1476건 통과, 1건 건너뜀, 예상 실패 29건으로 통과했다. 게이트는 `gateway/tests`를 수집하므로 위 지도 사유 시험은 별도 실행 결과다.

## 커밋

변경은 `q510-map-reasons-a3-props`에 로컬 커밋으로 남겼다.

변경과 보고서 본문을 담은 커밋은 `c3b9ae20e7aca35f9414254a1206bf3339400329`이다. 다음 커밋에서 이 SHA를 기록했다.
